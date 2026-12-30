import csv
import sys
from pathlib import Path

with Path("fixtures/expected.csv").open(newline="") as f:
    expected = list(csv.DictReader(f))
with Path(sys.argv[1]).open(newline="") as f:
    actual = [{k: row[k] for k in expected[0]} for row in csv.DictReader(f)]
key = lambda row: tuple(row.values())  # noqa: E731
assert sorted(map(key, expected)) == sorted(map(key, actual)), (expected, actual)
print("Hand-checked fixture matches:", len(actual), "findings")
