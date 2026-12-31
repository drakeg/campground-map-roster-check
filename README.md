# Campground Map Roster Check

<!-- madmallard-badges:start -->
[![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python)](https://www.python.org/) [![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker)](https://docs.docker.com/compose/) [![Flask](https://img.shields.io/badge/Flask-web-000000?logo=flask)](https://flask.palletsprojects.com/)
[![CI](https://img.shields.io/github/actions/workflow/status/drakeg/campground-map-roster-check/ci.yml)](https://github.com/drakeg/campground-map-roster-check/actions/workflows/ci.yml) [![License](https://img.shields.io/github/license/drakeg/campground-map-roster-check)](LICENSE) [![Issues](https://img.shields.io/github/issues/drakeg/campground-map-roster-check)](https://github.com/drakeg/campground-map-roster-check/issues) [![PRs](https://img.shields.io/github/issues-pr/drakeg/campground-map-roster-check)](https://github.com/drakeg/campground-map-roster-check/pulls)
<!-- madmallard-badges:end -->

Local preprint review for independent campground operators and map designers. Compare site IDs and polygon geometry, review exceptions, and export source-linked HTML and spreadsheet-safe CSV.

## Quick start

Private trusted LAN only until owner setup is complete. Docker Compose is the intended portable runtime; no paid or cloud services are required.

```sh
docker compose up -d --build web
# Open http://localhost:8106 or the Docker host's private LAN IP on port 8106.
```

Create the first owner in the browser; then download both example files directly from the New review panel, then upload the synthetic fixture pair or your own files. The example pair intentionally produces seven findings. Owner/admin can manage accounts, campground name and an accessible brand accent. Every reviewer sees only their own saved reviews. Deploy separate instances/volumes for separate customers. No default credentials. Do not expose this private LAN configuration to the internet; use a TLS reverse proxy, COOKIE_SECURE=1, private bootstrap access, firewall and rate limiting for any separately approved public deployment. Set PORT and BIND_ADDRESS as needed.

### Batch CLI
```sh
mkdir -p output
docker compose --profile cli run --rm --build check
python scripts/check_fixture.py output/exceptions.csv
```
Output filenames must not exist; choose a fresh OUTPUT_DIR per run. Set INPUT_DIR, OUTPUT_DIR, PARK_NAME and MAP_REVISION. The batch job has no network and read-only input mount.
Native: Python 3.13, `pip install -r requirements.txt`, then `python -m rostercheck --roster fixtures/roster.csv --map fixtures/sites.geojson --out output`.

## Input contract and limits
UTF-8 CSV with text site_id (up to 150 records); GeoJSON FeatureCollection with text properties.site_id, Polygon/MultiPolygon, up to 300 features. Each source up to 5 MiB. Normalization is NFKC, trim and casefold, without removing punctuation or leading zeroes. Original labels preserved. Duplicate normalized IDs, within-source normalization collisions, omissions on either side, invalid geometry, and positive-area intersections are findings. Shared edges/points are not overlaps. Planar coordinates only: no CRS conversion, antimeridian handling, survey or actual site verification. Source references use CSV physical ending line and 1-based feature index. Raw uploads are not stored by the web app; results and labels persist locally.
Use a new revision for a recheck; review exceptions manually before approving a print. No drawing, digitizing, routing, booking, billing or publishing.
## Operations
SQLite single-instance deployment with persistent web-data volume. Stop web before making a filesystem-level backup of the volume, then restart. Restore to a separate volume and validate before switching. Keep backups private; they contain user data and source labels. Owner recovery: from a trusted terminal run `docker compose exec web python -m rostercheck.recovery` and enter a new password twice; all prior owner sessions are revoked. Users can change their own passwords; delegated admins can reset reviewer passwords via UI. Local login attempts are limited per source IP; a TLS proxy must apply its own appropriate rate limits. No public deployment asserted. No telemetry.
## Pilot
$175 hypothesis: one park, one map revision, one roster of up to 150 sites, one recheck. Target designers and independent operators currently comparing roster and editable map by hand or using general GIS. Deliver findings, not map certification. Demand and price remain unvalidated.
