import json
import unittest

from rostercheck.core import reconcile


class GeometryTest(unittest.TestCase):
    def test_invalid_unclosed_ring_and_missing_id(self):
        feature = {"type": "Feature", "properties": {"site_id": None},
                   "geometry": {"type": "Polygon", "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 1]]]}}
        result = reconcile("site_id\n001", json.dumps({"type": "FeatureCollection", "features": [feature]}))
        self.assertCountEqual([i["code"] for i in result["issues"]],
                              ["INVALID_ID", "INVALID_GEOMETRY", "MISSING_FROM_MAP"])

    def test_leading_zero_preserved(self):
        feature = {"type": "Feature", "properties": {"site_id": "1"},
                   "geometry": {"type": "Polygon", "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 0]]]}}
        result = reconcile("site_id\n001", json.dumps({"type": "FeatureCollection", "features": [feature]}))
        self.assertCountEqual([i["code"] for i in result["issues"]], ["MISSING_FROM_MAP", "MISSING_FROM_ROSTER"])
