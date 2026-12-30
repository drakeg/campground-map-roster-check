"""Deterministic roster reconciliation and polygon review."""
import csv
import io
import json
import math
import unicodedata
from collections import defaultdict
from itertools import combinations

from shapely.errors import GEOSException
from shapely.geometry import shape
from shapely.validation import explain_validity


def normalize(label):
    return unicodedata.normalize("NFKC", label).strip().casefold()


def validate_coordinates(raw):
    polygons = [raw["coordinates"]] if raw["type"] == "Polygon" else raw["coordinates"]
    if not isinstance(polygons, list) or not polygons:
        raise ValueError("Missing polygon coordinates.")
    for polygon in polygons:
        if not isinstance(polygon, list) or not polygon:
            raise ValueError("Missing polygon rings.")
        for ring in polygon:
            if not isinstance(ring, list) or len(ring) < 4 or ring[0] != ring[-1]:
                raise ValueError("Polygon rings must have at least four positions and be closed.")
            for pos in ring:
                if (not isinstance(pos, list) or len(pos) not in (2, 3)
                        or not all(type(x) in (int, float) and math.isfinite(x) for x in pos)):
                    raise ValueError("Positions must contain finite numeric coordinates.")


def reconcile(roster, geojson):
    issues = []
    indexes = {"roster": defaultdict(list), "map": defaultdict(list)}
    polygons = []
    sources = []

    def issue(code, entries, detail):
        issues.append({"code": code, "labels": " | ".join(e["label"] for e in entries),
                       "sources": [e["ref"] for e in entries], "detail": detail})

    def add(side, label, ref):
        valid = isinstance(label, str)
        entry = {"label": label if valid else repr(label), "ref": ref}
        sources.append(entry)
        key = normalize(label) if valid else ""
        if not key:
            issue("INVALID_ID", [entry], "Expected a nonempty text site_id.")
        else:
            indexes[side][key].append(entry)
        return entry

    reader = csv.DictReader(io.StringIO(roster, newline=""), strict=True)
    if not reader.fieldnames or reader.fieldnames.count("site_id") != 1:
        raise ValueError("Roster CSV must contain exactly one site_id column.")
    for row in reader:
        if None in row or any(v is None for v in row.values()):
            raise ValueError(f"Malformed CSV record ending at line {reader.line_num}.")
        add("roster", row["site_id"], f"roster-{reader.line_num}")
    roster_count = len(sources)
    if roster_count > 150:
        raise ValueError("Pilot limit is 150 roster records.")
    if not roster_count:
        raise ValueError("Roster has no site records.")
    data = json.loads(geojson)
    if not isinstance(data, dict) or data.get("type") != "FeatureCollection" or not isinstance(data.get("features"), list):
        raise ValueError("Map must be a GeoJSON FeatureCollection.")
    features = data["features"]
    if len(features) > 300:
        raise ValueError("Map limit is 300 features.")
    for i, feature in enumerate(features, 1):
        if not isinstance(feature, dict) or feature.get("type") != "Feature":
            raise ValueError(f"Map feature {i} is not a GeoJSON Feature.")
        props = feature.get("properties")
        entry = add("map", props.get("site_id") if isinstance(props, dict) else None, f"map-{i}")
        try:
            raw = feature.get("geometry")
            if not isinstance(raw, dict) or raw.get("type") not in ("Polygon", "MultiPolygon"):
                raise ValueError("Expected Polygon or MultiPolygon.")
            validate_coordinates(raw)
            geom = shape(raw)
            if geom.is_empty or not all(math.isfinite(x) for x in geom.bounds):
                raise ValueError("Empty or nonfinite geometry.")
            if not geom.is_valid:
                raise ValueError(explain_validity(geom))
            if geom.area <= 0:
                raise ValueError("Zero area geometry.")
            polygons.append((entry, geom))
        except (ValueError, TypeError, KeyError, GEOSException, IndexError, OverflowError) as exc:
            issue("INVALID_GEOMETRY", [entry], str(exc))
    for side, index in indexes.items():
        for key, entries in index.items():
            if len(entries) > 1:
                issue("DUPLICATE_" + side.upper(), entries, f"Repeated normalized ID: {key}")
                if len({e["label"] for e in entries}) > 1:
                    issue("NORMALIZATION_COLLISION", entries, f"Distinct labels normalize to {key}")
        other = indexes["map" if side == "roster" else "roster"]
        for key, entries in index.items():
            if key not in other:
                issue("MISSING_FROM_" + ("MAP" if side == "roster" else "ROSTER"), entries,
                      "ID has no match in the other source.")
    for (a, p), (b, q) in combinations(polygons, 2):
        try:
            if p.intersection(q).area > 0:
                issue("OVERLAP", [a, b], "Positive planar intersection area; review site outlines.")
        except GEOSException:
            issue("GEOMETRY_REVIEW", [a, b], "Intersection could not be evaluated.")
    return {"roster_count": roster_count, "map_count": len(features), "valid_geometry_count": len(polygons),
            "issues": issues, "sources": sources}


def csv_safe(value):
    value = str(value)
    if value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n")):
        return "'" + value
    return value


def export_csv(result):
    out = io.StringIO(newline="")
    writer = csv.writer(out)
    writer.writerow(["code", "original_labels", "source_refs", "detail"])
    for issue in result["issues"]:
        writer.writerow([csv_safe(issue["code"]), csv_safe(issue["labels"]),
                         csv_safe(" | ".join(issue["sources"])), csv_safe(issue["detail"])])
    return out.getvalue()
