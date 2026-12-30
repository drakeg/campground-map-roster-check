import argparse
import csv
from pathlib import Path

from rostercheck.core import export_csv, reconcile
from rostercheck.report import render


def main():
    parser = argparse.ArgumentParser(description="Review campground roster and map before reprinting.")
    parser.add_argument("--roster", type=Path, required=True)
    parser.add_argument("--map", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--park", default="Campground")
    parser.add_argument("--revision", default="Unspecified")
    parser.add_argument("--accent", default="#21635e")
    args = parser.parse_args()
    try:
        targets = [args.out / "report.html", args.out / "exceptions.csv"]
        if any(t.resolve() in {args.roster.resolve(), args.map.resolve()} for t in targets):
            raise ValueError("Output must not overwrite inputs.")
        if any(t.exists() or t.is_symlink() for t in targets):
            raise ValueError("Output files already exist; use a fresh directory.")
        for p in (args.roster, args.map):
            if p.stat().st_size > 5 * 1024 * 1024:
                raise ValueError("Input exceeds 5 MiB.")
        result = reconcile(args.roster.read_text(encoding="utf-8-sig"), args.map.read_text(encoding="utf-8-sig"))
        args.out.mkdir(parents=True, exist_ok=True)
        for target, content in zip(targets, (render(result, args.park, args.revision,
                                                   args.roster.name, args.map.name, args.accent), export_csv(result))):
            with target.open("x", encoding="utf-8", newline="") as stream:
                stream.write(content)
        print(f"{len(result['issues'])} findings; reports written to {args.out}")
    except (ValueError, OSError, csv.Error) as exc:
        parser.exit(2, f"Input/output error: {exc}\n")


if __name__ == "__main__":
    main()
