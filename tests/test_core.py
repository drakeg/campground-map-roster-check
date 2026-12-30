import csv
import io
import json
import unittest
from pathlib import Path

from rostercheck.core import csv_safe, export_csv, reconcile
from rostercheck.report import render


class CoreTest(unittest.TestCase):
    def test_fixture(self):
        result = reconcile(Path("fixtures/roster.csv").read_text(), Path("fixtures/sites.geojson").read_text())
        expected = list(csv.DictReader(io.StringIO(Path("fixtures/expected.csv").read_text())))
        actual = [{k: r[k] for k in expected[0]} for r in csv.DictReader(io.StringIO(export_csv(result)))]
        self.assertCountEqual(expected, actual)
        self.assertEqual(result["valid_geometry_count"], 6)

    def test_input_validation(self):
        for roster in ("wrong\n1", "site_id\n", "site_id,notes\nX"):
            with self.assertRaises(ValueError):
                reconcile(roster, "{}")
        with self.assertRaises(ValueError):
            reconcile("site_id\nX", "[]")

    def test_escaping(self):
        result = reconcile('site_id\n=1+1\n<script>\n', json.dumps({"type": "FeatureCollection", "features": []}))
        self.assertIn("'=1+1", export_csv(result))
        report = render(result, "<script>", "rev", "r", "g")
        self.assertNotIn("<script>", report)
        self.assertIn("&lt;script&gt;", report)
        self.assertEqual(csv_safe(" \t@SUM(1)"), "' \t@SUM(1)")
