"""Convert data/rules.csv (the sheet) into app/data.js for the prototype.

Usage: python3 scripts/build.py
"""
import csv
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
STATUSES = {"Prohibited", "Permitted", "Permit needed", "Not verified"}
REQUIRED = ["id", "unit_name", "lat", "lon", "takeoff_landing"]


def main():
    rows, errors = [], []
    with open(ROOT / "data" / "rules.csv", newline="") as f:
        for n, r in enumerate(csv.DictReader(f), start=2):
            if (r.get("agency_match") or r.get("scope")) and not (r.get("lat") and r.get("lon")):
                # Agency-wide or overlay rule (e.g. designated Wilderness) with no single location: used by the map, not the list view.
                # The citation rule still holds for these.
                if r["takeoff_landing"] not in STATUSES:
                    errors.append(f"line {n}: bad status {r['takeoff_landing']!r}")
                elif r["takeoff_landing"] != "Not verified" and not (r["source_url"] and r["verified_on"]):
                    errors.append(f"line {n}: {r['id']} has a status but no source/verified_on")
                continue
            missing = [k for k in REQUIRED if not r.get(k)]
            if missing:
                errors.append(f"line {n}: missing {missing}")
                continue
            if r["takeoff_landing"] not in STATUSES:
                errors.append(f"line {n}: bad status {r['takeoff_landing']!r}")
            # Rule: nothing is shown as allowed without a citation and a verified date.
            if r["takeoff_landing"] != "Not verified" and not (r["source_url"] and r["verified_on"]):
                errors.append(f"line {n}: {r['id']} has a status but no source/verified_on")
            r["lat"], r["lon"] = float(r["lat"]), float(r["lon"])
            r["radius_m"] = int(r["radius_m"] or 0)
            rows.append(r)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        sys.exit(1)
    out = ROOT / "app" / "data.js"
    out.write_text("window.PLACES = " + json.dumps(rows, indent=1) + ";\n")
    print(f"wrote {len(rows)} places to {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
