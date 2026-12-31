import io
import re
import tempfile
import unittest
from pathlib import Path

from rostercheck.web import create_app


class WebTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.app = create_app(self.temp.name)
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp.cleanup()

    def post(self, path, data, page="/"):
        response = self.client.get(page, follow_redirects=True)
        data["csrf"] = re.search(rb'name="csrf" value="([^"]+)"', response.data)[1].decode()
        return self.client.post(path, data=data)

    def test_example_downloads(self):
        for name, mime in (("roster.csv", "text/csv"), ("sites.geojson", "application/geo+json")):
            with self.client.get("/examples/" + name) as response:
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.mimetype, mime)
                self.assertIn("attachment", response.headers["Content-Disposition"])
                self.assertEqual(response.data, Path("fixtures", name).read_bytes())
        self.assertEqual(self.client.get("/examples/expected.csv").status_code, 404)
        self.post("/setup", {"username": "owner", "password": "test-password-123", "park": "Park"}, "/setup")
        page = self.client.get("/").data
        self.assertIn(b"/examples/roster.csv", page)
        self.assertIn(b"/examples/sites.geojson", page)

    def test_workflow(self):
        self.assertEqual(self.client.post("/setup", data={"csrf": ""}).status_code, 400)
        response = self.post("/setup", {"username": "owner", "password": "test-password-123", "park": "Cedar Test"}, "/setup")
        self.assertEqual(response.status_code, 302)
        self.assertIn(b"Cedar Test", self.client.get("/").data)
        self.assertEqual(self.client.get("/setup").status_code, 302)
        response = self.post("/reviews", {"revision": "Spring", "roster": (io.BytesIO(Path("fixtures/roster.csv").read_bytes()), "roster.csv"),
                                         "map": (io.BytesIO(Path("fixtures/sites.geojson").read_bytes()), "map.geojson")})
        self.assertEqual(response.status_code, 302)
        path = response.location
        self.assertIn(b"OVERLAP", self.client.get(path).data)
        self.assertIn(b"OVERLAP", self.client.get(path + "/csv").data)
        self.assertIn(b"Cedar Test", self.client.get(path + "/html").data)
        self.assertEqual(self.post("/admin", {"action": "invite", "username": "reviewer", "password": "test-password-456", "role": "reviewer"}, "/admin").status_code, 302)
        self.post("/logout", {})
        self.assertEqual(self.client.get(path).status_code, 401)
        self.post("/login", {"username": "reviewer", "password": "test-password-456"}, "/login")
        self.assertEqual(self.client.get(path).status_code, 404)
        self.assertEqual(self.client.get("/admin").status_code, 403)
        another = create_app(self.temp.name).test_client()
        self.assertEqual(another.get("/setup").location, "/login")

    def test_password_change_and_recovery(self):
        from rostercheck.recovery import recover

        self.post("/setup", {"username": "owner", "password": "test-password-123", "park": "Park"}, "/setup")
        self.assertEqual(self.post("/account", {"current": "test-password-123", "password": "new-password-123"}, "/account").status_code, 302)
        self.assertEqual(self.client.get("/").location, "/login")
        self.assertEqual(self.post("/login", {"username": "owner", "password": "new-password-123"}, "/login").status_code, 302)
        recover(Path(self.temp.name) / "workspace.sqlite3", "recovered-password")
        self.assertEqual(self.client.get("/").location, "/login")
        self.assertEqual(self.post("/login", {"username": "owner", "password": "recovered-password"}, "/login").status_code, 302)

    def test_rate_limit(self):
        self.post("/setup", {"username": "owner", "password": "test-password-123", "park": "Park"}, "/setup")
        self.post("/logout", {})
        for _ in range(10):
            self.assertEqual(self.post("/login", {"username": "owner", "password": "wrong"}, "/login").status_code, 401)
        self.assertEqual(self.post("/login", {"username": "owner", "password": "test-password-123"}, "/login").status_code, 429)
