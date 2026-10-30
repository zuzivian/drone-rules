"""Build app/map-data.js for the Palo Alto map from raw OSM + FAA data.

Inputs (fetched once, see NOTES.md):
  data/raw/osm_paloalto.json   Overpass export: parks, preserves, campuses, airport, city limits
  data/raw/faa_uasfm.geojson   FAA UAS Facility Map grid (LAANC ceilings)
  data/rules.csv               the sheet; each map area points at a rule row by id

Usage: python3 -I scripts/build_map.py
"""
import csv
import json
import math
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"

# Baylands Nature Preserve has no boundary in OSM. Hand-drawn from the basemap, so the
# outline is approximate; the rule attached to it is the verified Baylands row.
BAYLANDS_APPROX = [[-122.1215, 37.4670], [-122.1120, 37.4655], [-122.1030, 37.4630], [-122.0960, 37.4575],
                   [-122.0905, 37.4490], [-122.0880, 37.4400], [-122.0960, 37.4380], [-122.1020, 37.4470],
                   [-122.1060, 37.4540], [-122.1110, 37.4580], [-122.1190, 37.4605], [-122.1215, 37.4670]]

CITY_RULE = {
    "Palo Alto": "pa-city-parks", "Menlo Park": "mp-city-parks", "Mountain View": "mv-city-parks",
    "Los Altos": "los-altos-parks", "Los Altos Hills": "lah-parks", "Atherton": "atherton-parks",
    "East Palo Alto": "epa-parks", "Portola Valley": "pv-parks", "Woodside": "woodside-parks",
    "Redwood City": "redwood-city-parks",
}
PA_OPEN_SPACE = {"Foothills Nature Preserve": "pa-openspace-foothills", "Enid Pearson-Arastradero Preserve": "pa-openspace-arastradero",
                 "Esther Clark Park": "pa-openspace-other", "Byxbee Park": "pa-openspace-other"}
PRIVATE_OPERATORS = re.compile(r"^(Meta|Trust for Hidden Villa)$")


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
    """Assemble open way segments into closed rings."""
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


def rings_of(el):
    """Return (outer_rings, inner_rings) as lists of [lon, lat] points."""
    if el["type"] == "way":
        g = [[p["lon"], p["lat"]] for p in el.get("geometry", [])]
        return ([g], []) if len(g) >= 4 and g[0] == g[-1] else ([], [])
    outer, inner = [], []
    for m in el.get("members", []):
        if m["type"] == "way" and "geometry" in m:
            (inner if m.get("role") == "inner" else outer).append([[p["lon"], p["lat"]] for p in m["geometry"]])
    return join_ways(outer), join_ways(inner)


def inside(pt, ring):
    x, y = pt
    c = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def centroid(ring):
    xs, ys = zip(*ring)
    return [sum(xs) / len(xs), sum(ys) / len(ys)]


def area(ring):
    return abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(ring, ring[1:]))) / 2


def main():
    rules = {r["id"]: r for r in csv.DictReader(open(ROOT / "data" / "rules.csv", newline=""))}
    osm = json.load(open(RAW / "osm_paloalto.json"))["elements"]

    cities, stanford = [], None
    for el in osm:
        t = el["tags"]
        if t.get("admin_level") == "8":
            outer, _ = rings_of(el)
            cities += [(t["name"], r) for r in outer]
        if el["id"] == 29268613:  # Stanford University main campus way
            stanford = rings_of(el)[0][0]

    def city_at(pt):
        for name, r in cities:
            if inside(pt, r):
                return name
        return None

    areas, skipped = [], []
    for el in osm:
        t = el["tags"]
        kind = t.get("leisure") or t.get("boundary") or t.get("amenity") or t.get("aeroway")
        if t.get("admin_level") == "8" or kind in ("dog_park", None):
            continue
        name, op = t.get("name", ""), t.get("operator", "")
        if kind == "university" and name != "Stanford University":
            continue  # small private campuses: treat as private land (default)
        outer, inner = rings_of(el)
        if not outer:
            skipped.append(name or el["id"])
            continue
        c = centroid(max(outer, key=area))
        city = city_at(c)
        if name == "Stanford University" or "Stanford" in t.get("owner", "") or (stanford and city is None and inside(c, stanford)):
            rule = "stanford"
        elif kind == "aerodrome":
            rule = "pao-airport"
        elif name in PA_OPEN_SPACE:
            rule = PA_OPEN_SPACE[name]
        elif name == "Bedwell Bayfront Park":
            rule = "mp-bedwell"
        elif name == "Rancho San Antonio County Park":
            rule = "midpen-rsa"
        elif name.startswith("Windy Hill"):
            rule = "midpen-windy-hill"
        elif op == "Midpeninsula Regional Open Space District" and name != "Cooley Landing Park":
            rule = "midpen-district"
        elif "County Park" in name and city in ("Menlo Park", "Atherton", None) and c[1] > 37.44:
            rule = "smc-parks"  # San Mateo County side
        elif "Fish and Wildlife" in op:
            rule = "usfws-don-edwards"
        elif PRIVATE_OPERATORS.match(op) or re.search(r"\b(Meta|Facebook)\b", name) or (kind == "protected_area" and t.get("owner", "").endswith("Society")):
            rule = "private-land"
        elif not name:
            rule = "unknown-owner"  # unnamed green space: often HOA or corporate land, never assume a city park
        elif city in CITY_RULE:
            rule = CITY_RULE[city]
        else:
            rule = None
        if rule is None:
            skipped.append(f"{name or '(unnamed)'} [{city}]")
            continue
        areas.append({
            "id": f"osm-{el['type'][0]}{el['id']}", "name": name or "Unnamed park", "rule": rule,
            "city": city or "Unincorporated", "kind": kind,
            "outer": [simplify(r) for r in outer], "inner": [simplify(r) for r in inner],
            "geom_source": f"OpenStreetMap {el['type']}/{el['id']}",
        })
    areas.append({"id": "hand-baylands", "name": "Palo Alto Baylands Nature Preserve", "rule": "pa-openspace-baylands",
                  "city": "Palo Alto", "kind": "nature_reserve", "outer": [BAYLANDS_APPROX], "inner": [],
                  "geom_source": "Hand-drawn, approximate (not in OSM)"})

    missing = sorted({a["rule"] for a in areas} - rules.keys())
    if missing:
        raise SystemExit(f"rules.csv is missing rule ids: {missing}")

    faa = json.load(open(RAW / "faa_uasfm.geojson"))["features"]
    grid, eff = [], set()
    for f in faa:
        p = f["properties"]
        xs, ys = zip(*f["geometry"]["coordinates"][0])
        grid.append([round(min(xs), 5), round(min(ys), 5), round(max(xs), 5), round(max(ys), 5), p["CEILING"], p.get("APT1_FAAID") or ""])
        eff.add(p.get("MAP_EFF"))

    used = sorted({a["rule"] for a in areas} | {"pa-openspace-baylands"})
    out = {
        "areas": areas,
        "cities": [{"name": n, "ring": simplify(r, 0.0002)} for n, r in cities if n in ("Palo Alto", "Menlo Park", "East Palo Alto", "Los Altos Hills", "Mountain View", "Los Altos", "Atherton", "Portola Valley")],
        "faa": grid,
        "rules": {k: rules[k] for k in used},
        "meta": {"osm_fetched": "2026-10-29", "faa_effective": sorted(e for e in eff if e), "bbox": [-122.24, 37.33, -122.09, 37.50]},
    }
    (ROOT / "app" / "map-data.js").write_text("window.MAP = " + json.dumps(out, separators=(",", ":")) + ";\n")
    by_rule = {}
    for a in areas:
        by_rule[a["rule"]] = by_rule.get(a["rule"], 0) + 1
    print(f"{len(areas)} areas, {len(grid)} FAA cells, size {(ROOT / 'app' / 'map-data.js').stat().st_size // 1024} KB")
    print("by rule:", dict(sorted(by_rule.items())))
    print("skipped:", skipped)


if __name__ == "__main__":
    main()
