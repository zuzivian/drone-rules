"""Build app/map-data.js for the Palo Alto map.

Inputs (fetched once, see NOTES.md for the queries):
  data/raw/cpad_holdings.geojson  CPAD 2026a holdings (GreenInfo Network): public parks/open space with owning agency
  data/raw/stanford_lands.geojson Santa Clara County "Government Jurisdictions On Stanford Lands" (union = all Stanford lands)
  data/raw/osm_paloalto.json      OpenStreetMap: city limits, airport, and named parks that CPAD lacks
  data/raw/faa_uasfm.geojson      FAA UAS Facility Map grid (LAANC ceilings)
  data/rules.csv                  the sheet; each map area points at a rule row by id

Usage: python3 -I scripts/build_map.py
"""
import csv
import json
import math
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
BBOX = [-122.24, 37.33, -122.09, 37.50]

# CPAD owning agency -> rule id. Named units can override (below).
AGENCY_RULE = {
    "Palo Alto, City of": "pa-city-parks", "Menlo Park, City of": "mp-city-parks", "Mountain View, City of": "mv-city-parks",
    "Redwood City, City of": "redwood-city-parks", "East Palo Alto, City of": "epa-parks", "Los Altos, City of": "los-altos-parks",
    "Los Altos Hills, Town of": "lah-parks", "Atherton, Town of": "atherton-parks", "Portola Valley, Town of": "pv-parks",
    "Portola Valley, City of": "pv-parks", "Woodside, Town of": "woodside-parks",
    "Midpeninsula Regional Open Space District": "midpen-district",
    "Santa Clara County Parks and Recreation Dept., County of": "scc-parks",
    "San Mateo County Parks and Recreation Dept., County of": "smc-parks",
    "United States Fish and Wildlife Service": "usfws-don-edwards", "Stanford University": "stanford",
    "National Audubon Society": "private-land", "Trust for Hidden Villa": "private-land",
}
UNIT_RULE = {
    "Baylands Preserve": "pa-openspace-baylands", "Foothills Park": "pa-openspace-foothills",
    "Enid Pearson-Arastradero Preserve": "pa-openspace-arastradero", "Esther Clark Park": "pa-openspace-other",
    "Bedwell Bayfront Park": "mp-bedwell", "Windy Hill Open Space Preserve": "midpen-windy-hill",
    "Rancho San Antonio Open Space Preserve": "midpen-rsa", "Byrne Reserve": "lah-byrne",
    "Cooley Landing Park": "epa-cooley-landing", "Holbrook-Palmer Recreation Park": "atherton-holbrook",
}
CITY_RULE = {
    "Palo Alto": "pa-city-parks", "Menlo Park": "mp-city-parks", "Mountain View": "mv-city-parks",
    "Los Altos": "los-altos-parks", "Los Altos Hills": "lah-parks", "Atherton": "atherton-parks",
    "East Palo Alto": "epa-parks", "Portola Valley": "pv-parks", "Woodside": "woodside-parks", "Redwood City": "redwood-city-parks",
}
PRIVATE_NAME = re.compile(r"\b(Meta|Facebook)\b")


def simplify(pts, tol=0.00004):
    """Douglas-Peucker on [lon, lat] points (tol in degrees, ~4 m)."""
    if len(pts) < 4:
        return pts
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        (x1, y1), (x2, y2) = pts[a], pts[b]
        dx, dy = x2 - x1, y2 - y1
        norm = math.hypot(dx, dy)
        best, idx = 0, None
        for i in range(a + 1, b):
            x, y = pts[i]
            # Closed rings start and end on the same point, so fall back to point distance.
            d = abs(dy * (x - x1) - dx * (y - y1)) / norm if norm else math.hypot(x - x1, y - y1)
            if d > best:
                best, idx = d, i
        if idx is not None and best > tol:
            keep[idx] = True
            stack += [(a, idx), (idx, b)]
    return [[round(x, 5), round(y, 5)] for (x, y), k in zip(pts, keep) if k]


def join_ways(ways):
    """Assemble open OSM way segments into closed rings."""
    segs = [list(w) for w in ways if len(w) > 1]
    rings = []
    while segs:
        ring = segs.pop(0)
        changed = True
        while ring[0] != ring[-1] and changed:
            changed = False
            for i, s in enumerate(segs):
                if s[0] == ring[-1]:
                    ring += s[1:]
                elif s[-1] == ring[-1]:
                    ring += s[::-1][1:]
                elif s[-1] == ring[0]:
                    ring = s + ring[1:]
                elif s[0] == ring[0]:
                    ring = s[::-1] + ring[1:]
                else:
                    continue
                segs.pop(i)
                changed = True
                break
        if len(ring) >= 4 and ring[0] == ring[-1]:
            rings.append(ring)
    return rings


def osm_rings(el):
    """Return (outer_rings, inner_rings) as lists of [lon, lat] points."""
    if el["type"] == "way":
        g = [[p["lon"], p["lat"]] for p in el.get("geometry", [])]
        return ([g], []) if len(g) >= 4 and g[0] == g[-1] else ([], [])
    outer, inner = [], []
    for m in el.get("members", []):
        if m["type"] == "way" and "geometry" in m:
            (inner if m.get("role") == "inner" else outer).append([[p["lon"], p["lat"]] for p in m["geometry"]])
    return join_ways(outer), join_ways(inner)


def geojson_rings(geom):
    """GeoJSON Polygon/MultiPolygon -> (outer_rings, inner_rings)."""
    polys = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
    return [p[0] for p in polys], [r for p in polys for r in p[1:]]


def inside(pt, ring):
    x, y = pt
    c = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def interior_point(ring):
    """A point inside the ring (centroid if it is inside, else a scan)."""
    xs, ys = zip(*ring)
    c = [sum(xs) / len(xs), sum(ys) / len(ys)]
    if inside(c, ring):
        return c
    for i in range(1, 20):
        for j in range(1, 20):
            p = [min(xs) + (max(xs) - min(xs)) * i / 20, min(ys) + (max(ys) - min(ys)) * j / 20]
            if inside(p, ring):
                return p
    return c


def label_point(ring, n=14):
    """Interior point farthest from the edge (coarse grid search), for search results and labels."""
    xs, ys = zip(*ring)
    ml = math.cos(math.radians(37.43))

    def edge_d(pt):
        best = float("inf")
        for (x1, y1), (x2, y2) in zip(ring, ring[1:]):
            ax, ay, bx, by = (x1 - pt[0]) * ml, y1 - pt[1], (x2 - pt[0]) * ml, y2 - pt[1]
            dx, dy = bx - ax, by - ay
            L2 = dx * dx + dy * dy
            t = max(0, min(1, -(ax * dx + ay * dy) / L2)) if L2 else 0
            best = min(best, math.hypot(ax + t * dx, ay + t * dy))
        return best
    cands = [[min(xs) + (max(xs) - min(xs)) * (i + .5) / n, min(ys) + (max(ys) - min(ys)) * (j + .5) / n] for i in range(n) for j in range(n)]
    cands = [c for c in cands if inside(c, ring)] or [interior_point(ring)]
    b = max(cands, key=edge_d)
    return [round(b[0], 5), round(b[1], 5)]


def ring_area(ring):
    return abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(ring, ring[1:]))) / 2


def circle(lat, lon, r_m, n=24):
    dlat = r_m / 111320
    dlon = r_m / (111320 * math.cos(math.radians(lat)))
    pts = [[round(lon + dlon * math.cos(2 * math.pi * i / n), 6), round(lat + dlat * math.sin(2 * math.pi * i / n), 6)] for i in range(n)]
    return pts + [pts[0]]


def in_bbox(ring):
    xs, ys = zip(*ring)
    return max(xs) >= BBOX[0] and min(xs) <= BBOX[2] and max(ys) >= BBOX[1] and min(ys) <= BBOX[3]


def area_rec(id, name, rule, outer, inner, src, kind="park", owner="", access="", city=""):
    return {"id": id, "name": name, "rule": rule, "kind": kind, "owner": owner, "access": access, "city": city,
            "outer": [simplify(r) for r in outer], "inner": [simplify(r) for r in inner], "geom_source": src}


def rule_history(path="data/rules.csv"):
    """Per-rule change log from git history of the sheet (newest first). Machine-only columns are ignored."""
    import subprocess
    fields = {"takeoff_landing": "status", "confidence": "confidence", "quote": "quoted text", "source_url": "source",
              "section_cite": "citation", "verified_on": "verified date"}
    try:
        log = subprocess.run(["git", "log", "--reverse", "--format=%H %ad", "--date=short", "--", path], cwd=ROOT,
                             capture_output=True, text=True, check=True).stdout.split("\n")
    except Exception:  # noqa: BLE001 - no git (e.g. tarball build): skip history
        return {}
    hist, prev = {}, {}
    for line in filter(None, log):
        sha, day = line.split()
        blob = subprocess.run(["git", "show", f"{sha}:{path}"], cwd=ROOT, capture_output=True, text=True).stdout
        cur = {r["id"]: r for r in csv.DictReader(blob.splitlines())}
        for rid, r in cur.items():
            old = prev.get(rid)
            if old is None:
                msg = f"added as {r.get('takeoff_landing', '?')}"
            else:
                diffs = []
                for k, label in fields.items():
                    if (old.get(k) or "") != (r.get(k) or ""):
                        diffs.append(f"{label} {old.get(k) or '(none)'} to {r.get(k)}" if k in ("takeoff_landing", "confidence") else f"{label} updated")
                msg = "; ".join(diffs)
            if msg:
                hist.setdefault(rid, []).insert(0, {"date": day, "change": msg})
        prev = cur
    return hist


def main():
    rules = {r["id"]: r for r in csv.DictReader(open(ROOT / "data" / "rules.csv", newline=""))}
    osm = json.load(open(RAW / "osm_paloalto.json"))["elements"]
    areas, notes = [], []

    cities = []
    for el in osm:
        if el["tags"].get("admin_level") == "8":
            cities += [(el["tags"]["name"], r) for r in osm_rings(el)[0]]
    city_at = lambda pt: next((n for n, r in cities if inside(pt, r)), "")

    # 1. CPAD: authoritative public lands with owning agency.
    cpad_outers = []
    for f in json.load(open(RAW / "cpad_holdings.geojson"))["features"]:
        p, g = f["properties"], f["geometry"]
        if not g:
            continue
        outer, inner = geojson_rings(g)
        cpad_outers += outer
        agency, unit = p["AGNCY_NAME"], p["UNIT_NAME"]
        if agency in ("Santa Clara County Parks and Recreation Dept., County of",) and unit.startswith("Rancho San Antonio"):
            rule = "midpen-rsa"  # county park run by Midpen under an operating agreement
        else:
            rule = UNIT_RULE.get(unit) or AGENCY_RULE.get(agency) or "other-public"
        access = {"No Public Access": "CPAD lists no public access.", "Restricted Access": "CPAD lists restricted access."}.get(p["ACCESS_TYP"], "")
        areas.append(area_rec(f"cpad-{p['HOLDING_ID']}", unit, rule, outer, inner, f"CPAD 2026a holding {p['HOLDING_ID']} (GreenInfo Network)",
                              owner=agency, access=access, city=p.get("CITY") or ""))

    # 2. Stanford University lands (all jurisdictions), as one area.
    st_outer, st_inner = [], []
    for f in json.load(open(RAW / "stanford_lands.geojson"))["features"]:
        o, i = geojson_rings(f["geometry"])
        st_outer += o
        st_inner += i
    areas.append(area_rec("stanford-lands", "Stanford University lands", "stanford", st_outer, st_inner,
                          "Santa Clara County Planning, Government Jurisdictions On Stanford Lands (2023)", owner="Stanford University"))

    # 3. OSM: the airport, and named parks CPAD doesn't have (often private or HOA land, so say so).
    in_cpad = lambda pt: any(inside(pt, r) for r in cpad_outers)
    for el in osm:
        t = el["tags"]
        kind = t.get("leisure") or t.get("aeroway")
        if t.get("admin_level") == "8" or kind not in ("park", "nature_reserve", "aerodrome"):
            continue
        name = t.get("name", "")
        outer, inner = osm_rings(el)
        if not outer:
            continue
        pt = interior_point(max(outer, key=ring_area))
        if kind == "aerodrome":
            areas.append(area_rec(f"osm-{el['id']}", name, "pao-airport", outer, inner, f"OpenStreetMap way/{el['id']}", kind="airport"))
            continue
        if not name or in_cpad(pt):
            continue  # unnamed green space with no public owner on record: falls through to "no park mapped"
        if PRIVATE_NAME.search(name) or PRIVATE_NAME.search(t.get("operator", "")):
            rule, owner = "private-land", t.get("operator", "Private")
        elif "Midpeninsula Regional Open Space" in t.get("operator", "") and name != "Cooley Landing Park":
            rule, owner = ("midpen-windy-hill" if name.startswith("Windy Hill") else "midpen-district"), t["operator"]
        elif any(inside(pt, r) for r in st_outer):
            rule, owner = "stanford", "Stanford University"
        else:
            rule, owner = CITY_RULE.get(city_at(pt), "unknown-owner"), t.get("operator", "")
            if re.match(r"Holbro+k[- ]Palmer", name):
                rule = "atherton-holbrook"
        areas.append(area_rec(f"osm-{el['type'][0]}{el['id']}", name, rule, outer, inner,
                              f"OpenStreetMap {el['type']}/{el['id']} (not in CPAD, so ownership is unconfirmed)", owner=owner, city=city_at(pt)))
        notes.append(name)

    areas = [a for a in areas if any(in_bbox(r) for r in a["outer"])]
    for a in areas:
        a["pt"] = label_point(max(a["outer"], key=ring_area))
    missing = sorted({a["rule"] for a in areas} - rules.keys())
    if missing:
        raise SystemExit(f"rules.csv is missing rule ids: {missing}")

    grid, eff = [], set()
    for f in json.load(open(RAW / "faa_uasfm.geojson"))["features"]:
        p = f["properties"]
        xs, ys = zip(*f["geometry"]["coordinates"][0])
        apts = [p.get(f"APT{i}_FAAID") for i in range(1, 6) if p.get(f"APT{i}_FAAID")]
        air = sorted({p.get(f"AIRSPACE_{i}") for i in range(1, 6) if p.get(f"AIRSPACE_{i}")})
        grid.append([round(min(xs), 5), round(min(ys), 5), round(max(xs), 5), round(max(ys), 5), p["CEILING"], "/".join(apts), "/".join(air)])
        eff.add(p.get("MAP_EFF"))

    # Federal cautions: static event TFRs (data/cautions.json) plus FAA National Security UAS Flight Restrictions.
    cautions = json.load(open(ROOT / "data" / "cautions.json"))
    for f in json.load(open(RAW / "faa_nsufr.geojson"))["features"]:
        p = f["properties"]
        outer, inner = geojson_rings(f["geometry"])
        site = p["FAA_ID"].split("-DOD-")[-1].replace("-", " ")
        cautions.append({"id": p["FAA_ID"], "name": f"FAA national security restriction: {site}", "severity": "no",
                         "detail": f"Drone flight is prohibited from the {p['Floor'].lower()} to {p['Ceiling']} (FAA National Security UAS Flight Restriction, 14 CFR 99.7). Applies to everyone, all the time.",
                         "source_url": "https://www.faa.gov/uas/getting_started/where_can_i_fly/airspace_restrictions",
                         "outer": [simplify(r) for r in outer], "inner": [simplify(r) for r in inner]})
    spots = [r["id"] for r in rules.values() if r.get("spot") == "yes"]
    used = sorted({a["rule"] for a in areas} | set(spots))
    out = {
        "areas": areas,
        "cities": [{"name": n, "ring": simplify(r, 0.0002)} for n, r in cities if n in CITY_RULE],
        "faa": grid, "cautions": cautions,
        "rules": {k: rules[k] for k in used}, "spots": spots,
        "games": json.load(open(ROOT / "data" / "games.json")) if (ROOT / "data" / "games.json").exists() else [],
        "history": {k: v for k, v in rule_history().items() if k in used},
        "meta": {"osm_fetched": "2026-10-29", "cpad": "2026a", "faa_effective": sorted(e for e in eff if e), "bbox": BBOX},
    }
    (ROOT / "app" / "map-data.js").write_text("window.MAP = " + json.dumps(out, separators=(",", ":")) + ";\n")
    # Bump the service worker cache version whenever any shipped file changes, so phones pick up new rules.
    import hashlib
    shipped = sorted(p for p in (ROOT / "app").rglob("*") if p.is_file() and p.name != "sw.js")
    digest = hashlib.sha256(b"".join(p.read_bytes() for p in shipped)).hexdigest()[:10]
    sw = ROOT / "app" / "sw.js"
    sw.write_text(re.sub(r'const VERSION = "[^"]*";', f'const VERSION = "{digest}";', sw.read_text()))
    by_rule = {}
    for a in areas:
        by_rule[a["rule"]] = by_rule.get(a["rule"], 0) + 1
    print(f"{len(areas)} areas, {len(grid)} FAA cells, {len(cautions)} cautions, size {(ROOT / 'app' / 'map-data.js').stat().st_size // 1024} KB")
    print("by rule:", dict(sorted(by_rule.items())))
    print("OSM-only named parks:", notes)


if __name__ == "__main__":
    main()
