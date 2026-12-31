# Sprints
- Sprint 1: Input validation/ID normalization, original labels, duplicate/missing/collision findings. Synthetic expected list and tests implemented.
- Sprint 2: Shapely polygon validity and positive-area overlaps; source-linked printable HTML, formula-safe CSV, CLI and one-shot Compose implemented. Verify CI and local Compose.
- Sprint 3: Local web workspace (approved follow-up): atomic owner setup, DB auth/revocable sessions, delegated roles, per-user results, customer-per-install separation, name branding, uploads/downloads/deletion. Acceptance: functional tests, local deployment and visual review. See backlog for release gates.

Local verification on MacBook Pro, ARM64 Docker: image built, Ruff passed, four unittest cases passed, badge check passed, Compose generated exactly seven expected findings, LAN health and first-owner setup route responded at port 8106. CI passed; see follow-up.

- Follow-up: six tests, local Compose smoke, two green CI runs on 8e17c81, mobile and desktop viewport checks, print-media preview. Added account password changes, owner recovery and local rate limiting with regression tests, passed eight tests locally and both CI runs; PR #1 merged at 40fb810 and LAN health verified.
- Sprint 4: Configurable accessible customer accent, concurrent owner bootstrap regression and SQLite backup/restore verification.

- Sprint 4 security follow-up: update Flask to 3.1.3 and Werkzeug to 3.1.9 in response to GitHub Dependabot alerts; rerun checks.

- Sprint 5: In-app downloadable synthetic CSV and GeoJSON example inputs, including Docker packaging and download regression tests.
