"""Single-customer, self-hosted review workspace."""
import csv
import hashlib
import json
import os
import secrets
import sqlite3
import time
from contextlib import closing
from pathlib import Path

from flask import (Flask, Response, abort, g, redirect, render_template, request,
                   send_file, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

from rostercheck.branding import validate_accent
from rostercheck.core import export_csv, reconcile
from rostercheck.report import render

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS users (
 id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, password TEXT NOT NULL,
 role TEXT NOT NULL CHECK(role IN ('owner','admin','reviewer')), active INTEGER NOT NULL DEFAULT 1
);
CREATE UNIQUE INDEX IF NOT EXISTS one_owner ON users(role) WHERE role='owner';
CREATE TABLE IF NOT EXISTS sessions (
 token TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), expires INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS login_attempts (ip TEXT NOT NULL, at INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS attempts_ip ON login_attempts(ip,at);
CREATE TABLE IF NOT EXISTS reviews (
 id INTEGER PRIMARY KEY, owner_id INTEGER NOT NULL REFERENCES users(id), revision TEXT NOT NULL,
 roster_name TEXT NOT NULL, map_name TEXT NOT NULL, result TEXT NOT NULL, created TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS audit (
 id INTEGER PRIMARY KEY, actor INTEGER, action TEXT NOT NULL, created TEXT DEFAULT CURRENT_TIMESTAMP
);
"""


def create_app(data_dir=None):
    app = Flask(__name__)
    folder = Path(data_dir or os.environ.get("DATA_DIR", "data"))
    folder.mkdir(parents=True, exist_ok=True)
    database = folder / "workspace.sqlite3"

    def connect():
        db = sqlite3.connect(database, timeout=15)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        return db

    with closing(connect()) as db, db:
        db.executescript(SCHEMA)
        db.execute("INSERT OR IGNORE INTO settings VALUES ('secret',?)", (secrets.token_hex(32),))
        db.execute("INSERT OR IGNORE INTO settings VALUES ('park','Campground')")
        db.execute("INSERT OR IGNORE INTO settings VALUES ('accent','#21635e')")
        app.secret_key = db.execute("SELECT value FROM settings WHERE key='secret'").fetchone()[0]
    app.config.update(MAX_CONTENT_LENGTH=11 * 1024 * 1024, SESSION_COOKIE_HTTPONLY=True,
                      SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE") == "1")

    def conn():
        if "db" not in g:
            g.db = connect()
        return g.db

    @app.teardown_appcontext
    def close(_error):
        if "db" in g:
            g.db.close()

    def setting(key):
        return conn().execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()[0]

    def digest(token):
        return hashlib.sha256(token.encode()).hexdigest()

    @app.before_request
    def identify():
        g.user = None
        if session.get("auth"):
            g.user = conn().execute(
                "SELECT users.* FROM users JOIN sessions ON users.id=sessions.user_id "
                "WHERE token=? AND expires>? AND active=1", (digest(session["auth"]), int(time.time()))
            ).fetchone()
        if request.method == "POST" and (not session.get("csrf") or not secrets.compare_digest(
            session.get("csrf", ""), request.form.get("csrf", "missing")
        )):
            abort(400, "Invalid form token.")

    @app.context_processor
    def context():
        if "csrf" not in session:
            session["csrf"] = secrets.token_hex(32)
        return {"csrf": session["csrf"], "park": setting("park"), "accent": setting("accent")}

    @app.after_request
    def headers(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'"
        return response

    def page(view, error=None, **kwargs):
        return render_template("workspace.html", view=view, error=error, **kwargs)

    def credentials():
        username = request.form.get("username", "").strip().casefold()
        password = request.form.get("password", "")
        if not username or len(username) > 80 or not 12 <= len(password) <= 128:
            raise ValueError("Use a username of 1–80 characters and a password of 12–128 characters.")
        return username, generate_password_hash(password)

    def sign_in(user_id):
        token = secrets.token_urlsafe(32)
        with conn() as db:
            db.execute("DELETE FROM sessions WHERE expires<=?", (int(time.time()),))
            db.execute("INSERT INTO sessions VALUES (?,?,?)", (digest(token), user_id, int(time.time()) + 43200))
        session.clear()
        session["auth"] = token

    @app.get("/health")
    def health():
        conn().execute("SELECT 1")
        return {"status": "ok"}

    @app.route("/setup", methods=["GET", "POST"])
    def setup():
        if conn().execute("SELECT 1 FROM users LIMIT 1").fetchone():
            return redirect(url_for("login"))
        if request.method == "POST":
            try:
                username, hashed = credentials()
                park = request.form.get("park", "").strip()
                if not 1 <= len(park) <= 120:
                    raise ValueError("Enter a campground name.")
                db = conn()
                with db:
                    db.execute("BEGIN IMMEDIATE")
                    if db.execute("SELECT 1 FROM users LIMIT 1").fetchone():
                        return redirect(url_for("login"))
                    user_id = db.execute("INSERT INTO users(username,password,role) VALUES (?,?,'owner')",
                                         (username, hashed)).lastrowid
                    db.execute("UPDATE settings SET value=? WHERE key='park'", (park,))
                    db.execute("INSERT INTO audit(actor,action) VALUES (?,'Owner created')", (user_id,))
                sign_in(user_id)
                return redirect(url_for("home"))
            except ValueError as exc:
                return page("setup", str(exc)), 400
        return page("setup")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if not conn().execute("SELECT 1 FROM users LIMIT 1").fetchone():
            return redirect(url_for("setup"))
        if request.method == "POST":
            ip = request.remote_addr or "unknown"
            now = int(time.time())
            with conn() as db:
                db.execute("BEGIN IMMEDIATE")
                db.execute("DELETE FROM login_attempts WHERE at<=?", (now - 300,))
                attempts = db.execute("SELECT COUNT(*) FROM login_attempts WHERE ip=?", (ip,)).fetchone()[0]
                if attempts >= 10:
                    return page("login", "Too many attempts. Try again in five minutes."), 429
                db.execute("INSERT INTO login_attempts VALUES (?,?)", (ip, now))
            user = conn().execute("SELECT * FROM users WHERE username=? AND active=1",
                                  (request.form.get("username", "").strip().casefold(),)).fetchone()
            password = request.form.get("password", "")
            if user and len(password) <= 128 and check_password_hash(user["password"], password):
                with conn() as db:
                    db.execute("DELETE FROM login_attempts WHERE ip=?", (ip,))
                sign_in(user["id"])
                return redirect(url_for("home"))
            return page("login", "Incorrect username or password."), 401
        return page("login")

    @app.post("/logout")
    def logout():
        if session.get("auth"):
            with conn() as db:
                db.execute("DELETE FROM sessions WHERE token=?", (digest(session["auth"]),))
        session.clear()
        return redirect(url_for("login"))

    @app.route("/account", methods=["GET", "POST"])
    def account():
        if not g.user:
            return redirect(url_for("login"))
        if request.method == "POST":
            current = request.form.get("current", "")
            new = request.form.get("password", "")
            if len(current) > 128 or not check_password_hash(g.user["password"], current):
                return page("account", "Current password is incorrect."), 400
            if not 12 <= len(new) <= 128:
                return page("account", "Use 12–128 characters."), 400
            with conn() as db:
                db.execute("UPDATE users SET password=? WHERE id=?", (generate_password_hash(new), g.user["id"]))
                db.execute("DELETE FROM sessions WHERE user_id=?", (g.user["id"],))
                db.execute("INSERT INTO audit(actor,action) VALUES (?,'Password changed')", (g.user["id"],))
            session.clear()
            return redirect(url_for("login"))
        return page("account")

    @app.get("/")
    def home():
        if not g.user:
            return redirect(url_for("login"))
        reviews = conn().execute("SELECT id,revision,created FROM reviews WHERE owner_id=? ORDER BY id DESC",
                                 (g.user["id"],)).fetchall()
        return page("home", reviews=reviews)

    @app.get("/examples/<name>")
    def example(name):
        examples = {"roster.csv": "text/csv", "sites.geojson": "application/geo+json"}
        if name not in examples:
            abort(404)
        fixture = Path(__file__).resolve().parent.parent / "fixtures" / name
        return send_file(fixture, mimetype=examples[name], as_attachment=True, download_name=name)

    @app.post("/reviews")
    def create_review():
        if not g.user:
            abort(401)
        try:
            files = [request.files.get(key) for key in ("roster", "map")]
            if any(not f or not f.filename for f in files):
                raise ValueError("Choose both input files.")
            revision = request.form.get("revision", "").strip()
            if not 1 <= len(revision) <= 120:
                raise ValueError("Enter a map revision.")
            payloads = [f.read(5 * 1024 * 1024 + 1) for f in files]
            if any(len(p) > 5 * 1024 * 1024 for p in payloads):
                raise ValueError("Each file must be at most 5 MiB.")
            result = reconcile(*(p.decode("utf-8-sig") for p in payloads))
            with conn() as db:
                review_id = db.execute(
                    "INSERT INTO reviews(owner_id,revision,roster_name,map_name,result) VALUES (?,?,?,?,?)",
                    (g.user["id"], revision, files[0].filename[:200], files[1].filename[:200],
                     json.dumps(result))).lastrowid
            return redirect(url_for("review", review_id=review_id))
        except (ValueError, csv.Error) as exc:
            return page("home", str(exc), reviews=[]), 400

    def get_review(review_id):
        if not g.user:
            abort(401)
        row = conn().execute("SELECT * FROM reviews WHERE id=? AND owner_id=?",
                             (review_id, g.user["id"])).fetchone()
        if not row:
            abort(404)
        return row

    @app.get("/reviews/<int:review_id>")
    def review(review_id):
        row = get_review(review_id)
        return page("review", review=row, result=json.loads(row["result"]))

    @app.get("/reviews/<int:review_id>/<kind>")
    def download(review_id, kind):
        row = get_review(review_id)
        result = json.loads(row["result"])
        if kind == "html":
            content = render(result, setting("park"), row["revision"], row["roster_name"], row["map_name"], setting("accent"))
            name, mime = "report.html", "text/html"
        elif kind == "csv":
            content, name, mime = export_csv(result), "exceptions.csv", "text/csv"
        else:
            abort(404)
        return Response(content, mimetype=mime, headers={"Content-Disposition": f'attachment; filename="{name}"'})

    @app.post("/reviews/<int:review_id>/delete")
    def delete(review_id):
        get_review(review_id)
        with conn() as db:
            db.execute("DELETE FROM reviews WHERE id=?", (review_id,))
        return redirect(url_for("home"))

    @app.route("/admin", methods=["GET", "POST"])
    def admin():
        if not g.user or g.user["role"] not in ("owner", "admin"):
            abort(403)
        error = None
        if request.method == "POST":
            try:
                action = request.form.get("action")
                with conn() as db:
                    if action == "brand":
                        park = request.form.get("park", "").strip()
                        if not 1 <= len(park) <= 120:
                            raise ValueError("Enter a campground name.")
                        accent = validate_accent(request.form.get("accent", setting("accent")))
                        db.execute("UPDATE settings SET value=? WHERE key='park'", (park,))
                        db.execute("UPDATE settings SET value=? WHERE key='accent'", (accent,))
                    elif action == "invite":
                        username, hashed = credentials()
                        role = request.form.get("role")
                        if role not in ("reviewer", "admin") or (role == "admin" and g.user["role"] != "owner"):
                            abort(403)
                        db.execute("INSERT INTO users(username,password,role) VALUES (?,?,?)", (username, hashed, role))
                    elif action in ("disable", "reset", "enable", "role"):
                        target = db.execute("SELECT * FROM users WHERE id=?", (request.form.get("user_id"),)).fetchone()
                        if not target or target["role"] == "owner" or target["id"] == g.user["id"]:
                            abort(403)
                        if target["role"] == "admin" and g.user["role"] != "owner":
                            abort(403)
                        if action == "reset":
                            pwd = request.form.get("password", "")
                            if not 12 <= len(pwd) <= 128:
                                raise ValueError("Password must be 12–128 characters.")
                            db.execute("UPDATE users SET password=? WHERE id=?", (generate_password_hash(pwd), target["id"]))
                        elif action == "role":
                            role = request.form.get("role")
                            if g.user["role"] != "owner" or role not in ("admin", "reviewer"):
                                abort(403)
                            db.execute("UPDATE users SET role=? WHERE id=?", (role, target["id"]))
                        else:
                            db.execute("UPDATE users SET active=? WHERE id=?", (int(action == "enable"), target["id"]))
                        db.execute("DELETE FROM sessions WHERE user_id=?", (target["id"],))
                    else:
                        abort(400)
                    db.execute("INSERT INTO audit(actor,action) VALUES (?,?)", (g.user["id"], action))
                return redirect(url_for("admin"))
            except (ValueError, sqlite3.IntegrityError) as exc:
                error = str(exc) if isinstance(exc, ValueError) else "Username already exists."
        users = conn().execute("SELECT id,username,role,active FROM users ORDER BY username").fetchall()
        audit = conn().execute("SELECT action,created FROM audit ORDER BY id DESC LIMIT 30").fetchall()
        return page("admin", error, users=users, audit=audit)

    return app


app = create_app()
