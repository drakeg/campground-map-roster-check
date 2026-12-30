"""Local operator-only owner password recovery; no remote recovery endpoint."""
import getpass
import os
import sqlite3
from pathlib import Path

from werkzeug.security import generate_password_hash


def recover(path, password):
    if not 12 <= len(password) <= 128:
        raise ValueError("Use 12–128 characters.")
    if not path.is_file():
        raise ValueError("Workspace database not found.")
    db = sqlite3.connect(path)
    try:
        with db:
            owner = db.execute("SELECT id FROM users WHERE role='owner'").fetchone()
            if not owner:
                raise ValueError("Owner not found; use browser setup.")
            db.execute("UPDATE users SET password=?,active=1 WHERE id=?", (generate_password_hash(password), owner[0]))
            db.execute("DELETE FROM sessions WHERE user_id=?", (owner[0],))
            db.execute("INSERT INTO audit(actor,action) VALUES (?,'Operator owner recovery')", (owner[0],))
    finally:
        db.close()


def main():
    password = getpass.getpass("New owner password: ")
    if password != getpass.getpass("Confirm password: "):
        raise SystemExit("Passwords do not match.")
    recover(Path(os.environ.get("DATA_DIR", "data")) / "workspace.sqlite3", password)
    print("Owner password reset; prior sessions revoked.")


if __name__ == "__main__":
    main()
