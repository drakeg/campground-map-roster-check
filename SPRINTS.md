# Sprints
- Sprint 1: Input validation/ID normalization, original labels, duplicate/missing/collision findings. Synthetic expected list and tests implemented.
- Sprint 2: Shapely polygon validity and positive-area overlaps; source-linked printable HTML, formula-safe CSV, CLI and one-shot Compose implemented. Verify CI and local Compose.
- Sprint 3: Local web workspace (approved follow-up): atomic owner setup, DB auth/revocable sessions, delegated roles, per-user results, customer-per-install separation, name branding, uploads/downloads/deletion. Acceptance: functional tests, local deployment and visual review. See backlog for release gates.

Local verification on MacBook Pro, ARM64 Docker: image built, Ruff passed, four unittest cases passed, badge check passed, Compose generated exactly seven expected findings, LAN health and first-owner setup route responded at port 8106. CI and visual checks pending at time of this record.
