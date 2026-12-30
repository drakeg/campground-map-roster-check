import concurrent.futures
import re
import sqlite3
import tempfile
import unittest
from pathlib import Path

from rostercheck.web import create_app


def post(client, page, endpoint, **data):
    response = client.get(page, follow_redirects=True)
    data["csrf"] = re.search(rb'name="csrf" value="([^"]+)"', response.data)[1].decode()
    return client.post(endpoint, data=data)


class FoundationTest(unittest.TestCase):
    def test_concurrent_owner_and_brand_backup(self):
        with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as restored:
            app = create_app(folder)

            def first_owner(number):
                client = app.test_client()
                post(client, "/setup", "/setup", username=f"owner{number}", password="synthetic-test-password",
                     park="Test Park")

            with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
                list(pool.map(first_owner, range(4)))
            db = sqlite3.connect(Path(folder) / "workspace.sqlite3")
            try:
                owners = db.execute("SELECT username FROM users").fetchall()
                self.assertEqual(len(owners), 1)
                client = app.test_client()
                post(client, "/login", "/login", username=owners[0][0], password="synthetic-test-password")
                self.assertEqual(post(client, "/admin", "/admin", action="brand", park="Cedar Test", accent="#ffffff").status_code, 200)
                self.assertNotIn(b"Cedar Test", client.get("/").data)
                self.assertEqual(post(client, "/admin", "/admin", action="brand", park="Cedar Test", accent="#123456").status_code, 302)
                self.assertIn(b"#123456", client.get("/").data)
                backup = sqlite3.connect(Path(restored) / "workspace.sqlite3")
                try:
                    db.backup(backup)
                finally:
                    backup.close()
            finally:
                db.close()
            resumed = create_app(restored).test_client()
            self.assertEqual(resumed.get("/setup").location, "/login")
            post(resumed, "/login", "/login", username=owners[0][0], password="synthetic-test-password")
            self.assertIn(b"Cedar Test", resumed.get("/").data)
            self.assertIn(b"#123456", resumed.get("/").data)
