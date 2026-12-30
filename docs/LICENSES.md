# Dependency notices and image inventory

Original project code: MIT. The build uses the official Python 3.13 slim Bookworm image pinned to the verified manifest digest in Dockerfile. Image components have their own licenses, not MIT as a whole. The image retains the Python distribution license, Debian package copyright files under /usr/share/doc (97 files observed in the ARM64 build), and installed package dist-info notices without stripping.

Runtime packages are individually pinned. Observed wheel metadata and bundled notices on ARM64:
- Shapely 2.1.2: BSD-3-Clause; LICENSE.txt and LICENSE_GEOS (bundled GEOS LGPL).
- Jinja2 3.1.6: BSD-3-Clause; LICENSE.txt.
- Flask 3.1.2, Werkzeug 3.1.3, Click 8.2.1, MarkupSafe 3.0.2, ItsDangerous 2.2.0, Blinker 1.9.0: BSD license notices present.
- NumPy 2.2.6: BSD-3-Clause plus bundled component notices in distribution license.
- Gunicorn 23.0.0: MIT; packaging 25.0: Apache-2.0 or BSD-2-Clause.
- pip and base OS have additional bundled notices; test-only Ruff has its own MIT notice.
Run scripts/license_inventory.py inside the built image with the project mounted to inspect installed metadata. Upstream: https://github.com/shapely/shapely/blob/main/LICENSE.txt and https://github.com/pallets/jinja.

Source repository does not distribute built OCI images or binary wheels. Before redistribution of images, complete component-level obligations review (including GEOS and Debian copyleft source/offer obligations). This inventory is not a complete legal audit or a security/vulnerability scan.
