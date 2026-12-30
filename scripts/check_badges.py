from pathlib import Path

readme = Path("README.md").read_text()
for filename in ["ci.yml"]:
    assert Path(".github/workflows", filename).exists()
    assert f"github/actions/workflow/status/drakeg/campground-map-roster-check/{filename}" in readme
for badge in ["github/license/", "github/issues/", "github/issues-pr/"]:
    assert badge in readme
assert Path("LICENSE").exists()
print("Badge configuration matches local files")
