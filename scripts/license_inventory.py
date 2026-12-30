"""Inventory installed package declarations and retained notices (not a legal audit)."""
from importlib.metadata import distributions
from pathlib import Path

for d in sorted(distributions(), key=lambda item: item.metadata["Name"].lower()):
    notices = [str(f) for f in d.files or [] if any(x in str(f).lower() for x in ("license", "copying", "notice"))]
    print(d.metadata["Name"], d.version, d.metadata.get("License-Expression") or
          str(d.metadata.get("License", "")).splitlines()[0:1], "; ".join(notices[:12]))
print("Debian package copyright files:", len(list(Path("/usr/share/doc").glob("*/copyright"))))
