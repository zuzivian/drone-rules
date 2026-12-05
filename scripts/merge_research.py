"""Merge research rows (data/research/*.jsonl) into data/rules.csv. Safe to re-run.

Each JSONL row follows the rules.csv columns plus agency_match / unit_match (exact CPAD names) and scope
(where an agency-wide rule applies: empty or "bay" = the nine Bay Area counties, "norcal", "statewide", or "county:A|B").
Rows whose id already exists in the sheet are left alone (human edits win). Invalid rows are reported, not merged.

Usage: python3 -I scripts/merge_research.py [file.jsonl ...]   (default: all files in data/research/)
"""
import sys
import csv
import gzip
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
STATUS = {"Prohibited", "Permitted", "Permit needed", "Not verified"}
OVER = {"Prohibited", "Permit needed", "Not restricted", "Not verified"}


def main():
    path = ROOT / "data" / "rules.csv"
    rows = list(csv.DictReader(open(path, newline="")))
    cols = list(rows[0].keys())
    have = {r["id"] for r in rows}
    # Validate names against the CPAD file of every region we have data for (active region first).
    regions = json.loads((ROOT / "data" / "regions.json").read_text())
    agencies = []
    seen_files = set()
    for reg in regions["regions"].values():
        cp = reg["raw"]["cpad"]
        for name in (cp if isinstance(cp, list) else [cp]):  # a composite region (ca) lists its parts' files
            p = ROOT / "data" / "raw" / name
            if name not in seen_files and p.exists():
                seen_files.add(name)
                b = p.read_bytes()
                agencies += json.loads(gzip.decompress(b) if p.name.endswith(".gz") else b)["features"]
    scopes = {"", "bay", "statewide", "norcal-ex-bay", "ca-ex-bay", *regions["regions"]}
    known_ag = {f["properties"]["AGNCY_NAME"] for f in agencies}
    known_unit = {(f["properties"]["AGNCY_NAME"], f["properties"]["UNIT_NAME"]) for f in agencies}
    # Reviewer corrections, kept apart so the research JSONL stays verbatim: per row id, null/{"drop": true} (skip the row),
    # "drop_units" (remove units another row already covers), "rename_units" (research name -> exact CPAD UNIT_NAME), "set" (a "flags_prefix" key goes in front of flags).
    op = ROOT / "data" / "research" / "overrides.json"
    overrides = json.loads(op.read_text()).get("rows", {}) if op.exists() else {}
    added, skipped, problems = 0, 0, []
    files = [pathlib.Path(a) for a in sys.argv[1:]] or sorted((ROOT / "data" / "research").glob("*.jsonl"))
    for src in files:
        for n, line in enumerate(src.read_text().splitlines(), 1):
            if not line.strip():
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError as e:
                problems.append(f"{src.name}:{n} bad JSON ({e})")
                continue
            rid = r.get("id", "")
            if rid in overrides:
                o = overrides[rid]
                if o is None or o.get("drop"):
                    problems.append(f"{src.name}:{n} {rid}: dropped by overrides.json ({(o or {}).get('why', 'no reason given')})")
                    continue
                drop = set(o.get("drop_units", []))
                if drop:
                    r["unit_match"] = " | ".join(u.strip() for u in (r.get("unit_match") or "").split("|") if u.strip() and u.strip() not in drop)
                for old, new in o.get("rename_units", {}).items():
                    r["unit_match"] = " | ".join(new if u.strip() == old else u.strip() for u in (r.get("unit_match") or "").split("|") if u.strip())
                r.update(o.get("set", {}))
                if "flags_prefix" in r:  # reviewer note put in front of the researcher's flags (the JSONL stays verbatim)
                    r["flags"] = r.pop("flags_prefix") + (r.get("flags") or "")
            if not rid or rid in have:
                skipped += 1
                continue
            st, ov = r.get("takeoff_landing"), r.get("overflight") or "Not verified"
            errs = []
            if st not in STATUS:
                errs.append(f"status {st!r}")
            if ov not in OVER:
                errs.append(f"overflight {ov!r}")
            if st in ("Permitted", "Permit needed", "Prohibited") and not (r.get("source_url") and r.get("verified_on")):
                errs.append("status without source/verified_on")
            ags = [a.strip() for a in (r.get("agency_match") or "").split("|") if a.strip()]
            units = [u.strip() for u in (r.get("unit_match") or "").split("|") if u.strip()]
            sc = (r.get("scope") or "").strip()
            if sc not in scopes and not sc.startswith("county:"):
                errs.append(f"scope {sc!r} (use bay, norcal, norcal-ex-bay, ca, ca-ex-bay, statewide or county:A|B)")
            if ags and "*" not in ags and not any(a in known_ag for a in ags):
                errs.append(f"agency not in CPAD: {ags}")
            any_unit = {u for _, u in known_unit}
            missing_units = [u for u in units if not (u in any_unit if "*" in ags else any((a, u) in known_unit for a in ags))] if ags else []
            if missing_units:
                # Not fatal (a unit may be outside the covered counties or named differently): keep it, but say which units
                # won't map, so they can be fixed with rename_units in overrides.json.
                problems.append(f"{src.name}:{n} {rid}: unit_match {missing_units} not found in CPAD for {ags} (row kept; those units won't map)")
            if errs:
                problems.append(f"{src.name}:{n} {rid}: " + "; ".join(errs))
                continue
            row = {c: "" for c in cols}
            for c in cols:
                v = r.get(c)
                if v is not None:
                    row[c] = str(v) if not isinstance(v, str) else v
            row["agency_match"] = " | ".join(ags)
            row["unit_match"] = " | ".join(units)
            row["overflight"] = ov
            row["radius_m"] = row["radius_m"] or ("150" if r.get("spot") == "yes" else "0")
            rows.append(row)
            have.add(rid)
            added += 1
    w = csv.DictWriter(open(path, "w", newline=""), fieldnames=cols)
    w.writeheader()
    w.writerows(rows)
    print(f"added {added}, skipped {skipped} (already in sheet), {len(rows)} rows total")
    for p in problems:
        print("  !", p)


if __name__ == "__main__":
    main()
