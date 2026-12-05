"""Rank CPAD landowners that still have no researched rule, to pick the next research wave.

score = sum over the agency's holdings of (acres x population of the holding's county), from 2020 Census county
populations (data/raw/county_pop.json, fetched by weekly.py). A big agency next to many people ranks first; everything
not researched keeps the automatic "Not verified - owner X" answer.

Usage: python3 -I scripts/rank_agencies.py [--region norcal] [--top 60] [--all]   (--all: include agencies that have a rule)
Writes data/weekly/agency_rank.json and prints a markdown table.
"""
import csv
import gzip
import json
import math
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"


def load(name):
    """One raw file, or (composite region) the list of its parts' files concatenated."""
    if isinstance(name, list):
        feats = []
        for n in name:
            if (RAW / n).exists():
                feats += load(n)["features"]
        return {"features": feats}
    b = (RAW / name).read_bytes()
    return json.loads(gzip.decompress(b) if name.endswith(".gz") else b)


def scope_of(r, regions):
    s = (r.get("scope") or "").strip()
    if s in ("", "bay"):
        return set(regions["bay"]["counties"])
    if s == "norcal-ex-bay":
        return set(regions["norcal"]["counties"]) - set(regions["bay"]["counties"])
    if s == "ca-ex-bay":
        return set(regions["ca"]["counties"]) - set(regions["bay"]["counties"])
    if s == "statewide":
        return None
    if s in regions:
        return set(regions[s]["counties"])
    return {c.strip() for c in s[7:].split("|")} if s.startswith("county:") else set()


def acres_of(f):
    a = f["properties"].get("ACRES")
    if a:
        return float(a)
    g = f["geometry"]
    polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
    tot = 0.0
    for p in polys:
        r = p[0]
        lat = sum(y for _, y in r) / len(r)
        deg2 = abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(r, r[1:]))) / 2
        tot += deg2 * 111320 ** 2 * math.cos(math.radians(lat)) / 4046.86
    return tot


def main(argv):
    cfg = json.loads((ROOT / "data" / "regions.json").read_text())
    name = argv[argv.index("--region") + 1] if "--region" in argv else cfg["active"]
    top = int(argv[argv.index("--top") + 1]) if "--top" in argv else 60
    reg = cfg["regions"][name]
    pop = load(reg["raw"]["population"]) if reg["raw"].get("population") and (RAW / reg["raw"]["population"]).exists() else {}
    rows = list(csv.DictReader(open(ROOT / "data" / "rules.csv", newline="")))
    covered = []  # (agency, unit or None, scope)
    for r in rows:
        units = [u.strip() for u in (r.get("unit_match") or "").split("|") if u.strip()]
        for ag in (a.strip() for a in (r.get("agency_match") or "").split("|") if a.strip()):
            covered += [(ag, u, None) for u in units] or [(ag, None, scope_of(r, cfg["regions"]))]

    def has_rule(ag, unit, county):
        # agency_match "*" (State Parks district rows): the unit's rule applies whoever holds it
        return any((a == ag or (a == "*" and u)) and (u == unit if u else (sc is None or county in sc)) for a, u, sc in covered)

    stats = {}
    for f in load(reg["raw"]["cpad"])["features"]:
        p = f["properties"]
        if not f.get("geometry") or p.get("COUNTY") not in reg["counties"]:
            continue
        ac = acres_of(f)
        s = stats.setdefault(p["AGNCY_NAME"], {"agency": p["AGNCY_NAME"], "level": p.get("AGNCY_LEV"), "acres": 0.0, "holdings": 0,
                                               "uncovered_acres": 0.0, "score": 0.0, "counties": {}})
        s["acres"] += ac
        s["holdings"] += 1
        if not has_rule(p["AGNCY_NAME"], p["UNIT_NAME"], p["COUNTY"]):
            s["uncovered_acres"] += ac
            s["score"] += ac * pop.get(p["COUNTY"], 1)
            s["counties"][p["COUNTY"]] = s["counties"].get(p["COUNTY"], 0) + ac
    ranked = sorted((s for s in stats.values() if "--all" in argv or s["uncovered_acres"] > 0), key=lambda s: -s["score"])
    for s in ranked:
        s["acres"], s["uncovered_acres"] = round(s["acres"]), round(s["uncovered_acres"])
        s["counties"] = [c for c, _ in sorted(s["counties"].items(), key=lambda x: -x[1])][:5]
    total = sum(s["acres"] for s in stats.values())
    (ROOT / "data" / "weekly").mkdir(parents=True, exist_ok=True)
    out = {"region": name, "population_source": "2020 Census P1_001N" if pop else "none (score = acres)", "total_acres": round(total),
           "ranked": ranked[:top]}
    (ROOT / "data" / "weekly" / "agency_rank.json").write_text(json.dumps(out, indent=1) + "\n")
    print(f"| # | CPAD agency | level | uncovered acres | top counties |\n|---|---|---|---|---|")
    for i, s in enumerate(ranked[:top], 1):
        print(f"| {i} | {s['agency']} | {s['level']} | {s['uncovered_acres']:,} | {', '.join(s['counties'][:3])} |")


if __name__ == "__main__":
    main(sys.argv[1:])
