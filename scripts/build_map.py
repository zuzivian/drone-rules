"""Build the Bay Area map data: app/map-data.js (index) + app/tiles/*.json (geometry, loaded on demand) + app/search.json.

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
BBOX = [-122.24, 37.33, -122.09, 37.50]      # Palo Alto prototype area: OSM named-park fallback only
BAY_BBOX = [-123.65, 36.88, -121.20, 38.87]  # nine Bay Area counties
TILE = 0.2                                   # degrees; the app computes the same tile keys
tile_key = lambda x, y: f"{math.floor((x + 180) / TILE)}_{math.floor((y + 90) / TILE)}"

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


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:60]


def auto_rule(agency, level):
    """Not-verified placeholder for a landowner we haven't researched (generated, not in the sheet)."""
    if agency == "California Department of Parks and Recreation":
        flags = "State Parks allow drones unless a district superintendent's order prohibits them. We haven't checked this park's order yet."
    elif level in ("Non Profit", "Private"):
        flags = "Nonprofit or private landowner: you need their permission. We haven't researched their rule yet."
    else:
        flags = "We haven't researched this landowner's drone rule yet."
    return {"id": "auto-" + slug(agency), "landowner": agency, "unit_name": f"{agency} land", "jurisdiction_type": level or "Public agency",
            "takeoff_landing": "Not verified", "overflight": "Not verified", "overflight_note": "", "permit_path": "Ask the landowner.",
            "contact": "", "source_url": "", "section_cite": "", "quote": "", "verified_on": "", "confidence": "low", "flags": flags,
            "lat": "", "lon": "", "radius_m": "0", "closed_dates": "", "spot": "", "auto": "yes"}


AIRPORT_RULE = {"id": "airport-property", "landowner": "Airport operator", "unit_name": "Airport property", "jurisdiction_type": "Airport",
                "takeoff_landing": "Not verified", "overflight": "Not verified", "overflight_note": "Airport traffic pattern: check the FAA grid.",
                "permit_path": "Written permission from the airport manager.", "contact": "", "source_url": "", "section_cite": "", "quote": "",
                "verified_on": "", "confidence": "low", "flags": "Airport property: never launch here without the airport's permission.",
                "lat": "", "lon": "", "radius_m": "0", "closed_dates": "", "spot": "", "auto": "yes"}


def main():
    rows = list(csv.DictReader(open(ROOT / "data" / "rules.csv", newline="")))
    rules = {r["id"]: r for r in rows}
    by_unit, by_agency, clashes = {}, {}, []
    for r in rows:
        if r.get("spot") == "yes" and not r.get("unit_match"):
            continue  # a designated spot covers its own circle only, never a whole agency's land
        for ag in filter(None, (x.strip() for x in r.get("agency_match", "").split("|"))):
            units = [u.strip() for u in r.get("unit_match", "").split("|") if u.strip()]
            for key, table in ([((ag, u), by_unit) for u in units] or [(ag, by_agency)]):
                if key in table and table[key] != r["id"]:
                    clashes.append(f"{key}: {table[key]} vs {r['id']}")
                table[key] = r["id"]
    if clashes:
        raise SystemExit("Two rules claim the same land (fix agency_match/unit_match in rules.csv):\n  " + "\n  ".join(clashes))
    areas, auto = [], {}

    # 1. CPAD: every public holding in the nine counties, with its owning agency.
    cpad_rings = []
    for f in json.load(open(RAW / "cpad_bay.geojson"))["features"]:
        p, g = f["properties"], f["geometry"]
        if not g:
            continue
        outer, inner = geojson_rings(g)
        ag, unit = p["AGNCY_NAME"], p["UNIT_NAME"]
        rid = by_unit.get((ag, unit)) or by_agency.get(ag)
        if not rid:
            ar = auto.setdefault(ag, auto_rule(ag, p.get("AGNCY_LEV")))
            rid = ar["id"]
        access = {"No Public Access": "CPAD lists no public access.", "Restricted Access": "CPAD lists restricted access."}.get(p["ACCESS_TYP"], "")
        rec = area_rec(f"cpad-{p['HOLDING_ID']}", unit, rid, outer, inner, f"CPAD holding {p['HOLDING_ID']} (GreenInfo Network)",
                       owner=ag, access=access, city=p.get("CITY") or p.get("COUNTY") or "")
        rec["county"] = p.get("COUNTY") or ""
        areas.append(rec)
        cpad_rings += [(r, ring_bbox(r)) for r in outer]

    # 2. Stanford University lands (all jurisdictions), as one area.
    st_outer, st_inner = [], []
    for f in json.load(open(RAW / "stanford_lands.geojson"))["features"]:
        o, i = geojson_rings(f["geometry"])
        st_outer += o
        st_inner += i
    areas.append(area_rec("stanford-lands", "Stanford University lands", "stanford", st_outer, st_inner,
                          "Santa Clara County Planning, Government Jurisdictions On Stanford Lands (2023)", owner="Stanford University"))

    # 3. Airports (OSM aerodromes), and in the Palo Alto prototype area, named OSM parks CPAD lacks.
    in_cpad = lambda pt: any(b[0] <= pt[0] <= b[2] and b[1] <= pt[1] <= b[3] and inside(pt, r) for r, b in cpad_rings)
    for el in json.load(open(RAW / "osm_bay_airports.json"))["elements"]:
        outer, inner = osm_rings(el)
        name = el.get("tags", {}).get("name", "Airport")
        if outer:
            areas.append(area_rec(f"osm-{el['type'][0]}{el['id']}", name, "pao-airport" if name == "Palo Alto Airport" else "airport-property",
                                  outer, inner, f"OpenStreetMap {el['type']}/{el['id']}", kind="airport", owner=el.get("tags", {}).get("operator", "")))
    osm = json.load(open(RAW / "osm_paloalto.json"))["elements"]
    cities = [(el["tags"]["name"], r) for el in osm if el["tags"].get("admin_level") == "8" for r in osm_rings(el)[0]]
    city_at = lambda pt: next((n for n, r in cities if inside(pt, r)), "")
    for el in osm:
        t = el["tags"]
        if t.get("admin_level") == "8" or (t.get("leisure") not in ("park", "nature_reserve")) or not t.get("name"):
            continue
        outer, inner = osm_rings(el)
        if not outer:
            continue
        name, op = t["name"], t.get("operator", "")
        pt = interior_point(max(outer, key=ring_area))
        if in_cpad(pt):
            continue
        if PRIVATE_NAME.search(name) or PRIVATE_NAME.search(op):
            rule, owner = "private-land", op or "Private"
        elif "Midpeninsula Regional Open Space" in op and name != "Cooley Landing Park":
            rule, owner = ("midpen-windy-hill" if name.startswith("Windy Hill") else "midpen-district"), op
        elif any(inside(pt, r) for r in st_outer):
            rule, owner = "stanford", "Stanford University"
        else:
            rule, owner = CITY_RULE.get(city_at(pt), "unknown-owner"), op
            if re.match(r"Holbro+k[- ]Palmer", name):
                rule = "atherton-holbrook"
        areas.append(area_rec(f"osm-{el['type'][0]}{el['id']}", name, rule, outer, inner,
                              f"OpenStreetMap {el['type']}/{el['id']} (not in CPAD, so ownership is unconfirmed)", owner=owner, city=city_at(pt)))

    # 4. Designated launch sites inside bigger parks (e.g. Fort Funston in GGNRA): small circles that take precedence.
    for r in rows:
        # Low-confidence spots never get a circle: it would override a verified rule underneath (e.g. Midpen at Rancho San Antonio).
        if r.get("spot") == "yes" and int(r.get("radius_m") or 0) > 0 and r["takeoff_landing"] in ("Permitted", "Permit needed") and r.get("confidence") != "low":
            areas.append(area_rec(f"spot-{r['id']}", r["unit_name"], r["id"], [circle(float(r["lat"]), float(r["lon"]), int(r["radius_m"]))], [],
                                  f"{r['radius_m']} m around the designated area (approximate)", kind="launch_site", owner=r["landowner"]))

    rules.update({a["id"]: a for a in auto.values()})
    rules["airport-property"] = AIRPORT_RULE
    missing = sorted({a["rule"] for a in areas} - rules.keys())
    if missing:
        raise SystemExit(f"rules.csv is missing rule ids: {missing}")

    # FAA facility map grid (LAANC ceilings)
    grid, eff = [], set()
    for f in json.load(open(RAW / "faa_uasfm_bay.geojson"))["features"]:
        p = f["properties"]
        xs, ys = zip(*f["geometry"]["coordinates"][0])
        apts = [p.get(f"APT{i}_FAAID") for i in range(1, 6) if p.get(f"APT{i}_FAAID")]
        air = sorted({p.get(f"AIRSPACE_{i}") for i in range(1, 6) if p.get(f"AIRSPACE_{i}")})
        grid.append([round(min(xs), 5), round(min(ys), 5), round(max(xs), 5), round(max(ys), 5), p["CEILING"], "/".join(apts), "/".join(air)])
        eff.add(p.get("MAP_EFF"))

    # Airports in uncontrolled airspace: no FAA grid cell touches the airport. The legal test is airspace class
    # (LAANC/authorization only in controlled airspace), not distance from an airport; these get an advisory, not a "no".
    uncontrolled_apts = []
    for el in json.load(open(RAW / "osm_bay_airports.json"))["elements"]:
        outer, _ = osm_rings(el)
        if not outer:
            continue
        xs = [q[0] for r in outer for q in r]
        ys = [q[1] for r in outer for q in r]
        if any(c[0] <= max(xs) and c[2] >= min(xs) and c[1] <= max(ys) and c[3] >= min(ys) for c in grid):
            continue
        t = el.get("tags", {})
        uncontrolled_apts.append({"name": t.get("name", "Airport"), "code": t.get("faa") or t.get("icao") or "",
                                  "outer": [simplify(r, 0.0002) for r in outer],
                                  "bbox": [round(min(xs), 5), round(min(ys), 5), round(max(xs), 5), round(max(ys), 5)]})

    # Federal cautions: static event TFRs (data/cautions.json) plus FAA National Security UAS Flight Restrictions.
    cautions = json.load(open(ROOT / "data" / "cautions.json"))
    for f in json.load(open(RAW / "faa_nsufr_bay.geojson"))["features"]:
        p = f["properties"]
        outer, inner = geojson_rings(f["geometry"])
        site = p["FAA_ID"].split("-DOD-")[-1].replace("-", " ")
        cautions.append({"id": p["FAA_ID"], "name": f"FAA national security restriction: {site}", "severity": "no",
                         "detail": f"Drone flight is prohibited from the {p['Floor'].lower()} to {p['Ceiling']} (FAA National Security UAS Flight Restriction, 14 CFR 99.7). Applies to everyone, all the time.",
                         "source_url": "https://www.faa.gov/uas/getting_started/where_can_i_fly/airspace_restrictions",
                         "outer": [simplify(r, 0.0001) for r in outer], "inner": [simplify(r, 0.0001) for r in inner]})

    # Tiles: each area goes in every tile its bbox touches; FAA cells by center.
    tiles = {}
    for a in areas:
        a["pt"] = interior_point(max(a["outer"], key=ring_area))
        xs = [p[0] for r in a["outer"] for p in r]
        ys = [p[1] for r in a["outer"] for p in r]
        for tx in range(math.floor((min(xs) + 180) / TILE), math.floor((max(xs) + 180) / TILE) + 1):
            for ty in range(math.floor((min(ys) + 90) / TILE), math.floor((max(ys) + 90) / TILE) + 1):
                tiles.setdefault(f"{tx}_{ty}", {"areas": [], "faa": []})["areas"].append(a)
    for c in grid:
        tiles.setdefault(tile_key((c[0] + c[2]) / 2, (c[1] + c[3]) / 2), {"areas": [], "faa": []})["faa"].append(c)
    tdir = ROOT / "app" / "tiles"
    tdir.mkdir(exist_ok=True)
    for old in tdir.glob("*.json"):
        old.unlink()
    meta_tiles = {}
    for k, t in tiles.items():
        blob = json.dumps(t, separators=(",", ":"))
        (tdir / f"{k}.json").write_text(blob)
        meta_tiles[k] = len(blob)

    # Search index: one entry per named unit (largest holding), with a point well inside it.
    best = {}
    for a in areas:
        if not a["name"] or a["name"] == "Unnamed park" or a["kind"] == "launch_site":
            continue
        k = (a["name"], a["rule"])
        size = ring_area(max(a["outer"], key=ring_area))
        if k not in best or size > best[k][0]:
            best[k] = (size, a)
    search = []
    for (name, rid), (size, a) in sorted(best.items()):
        pt = label_point(max(a["outer"], key=ring_area), n=6) if size > 1e-6 else a["pt"]
        if any(inside(pt, h) for h in a["inner"]) or not any(inside(pt, r) for r in a["outer"]):
            pt = next((q for q in (interior_point(r) for r in a["outer"]) if not any(inside(q, h) for h in a["inner"])), a["pt"])
        search.append([name, round(pt[1], 5), round(pt[0], 5), rid, a.get("county") or a.get("city") or ""])
    (ROOT / "app" / "search.json").write_text(json.dumps(search, separators=(",", ":")))

    spots = [r["id"] for r in rows if r.get("spot") == "yes"]
    used = sorted({a["rule"] for a in areas} | set(spots))
    out = {
        "cautions": cautions, "uncontrolled_airports": uncontrolled_apts, "rules": {k: rules[k] for k in used}, "spots": spots,
        "games": json.load(open(ROOT / "data" / "games.json")) if (ROOT / "data" / "games.json").exists() else [],
        "history": {k: v for k, v in rule_history().items() if k in used},
        "counties": [{"name": f["properties"]["BASENAME"], "outer": geojson_rings(f["geometry"])[0]} for f in json.load(open(RAW / "bay_counties.geojson"))["features"]],
        "meta": {"osm_fetched": "2026-10-31", "cpad": "2026a", "faa_effective": sorted(e for e in eff if e), "bbox": BAY_BBOX,
                 "tile": TILE, "tiles": meta_tiles},
    }
    (ROOT / "app" / "map-data.js").write_text("window.MAP = " + json.dumps(out, separators=(",", ":")) + ";\n")
    # Bump the service worker cache version whenever any shipped file changes, so phones pick up new rules.
    import hashlib
    sw = ROOT / "app" / "sw.js"
    shipped = sorted(p for p in (ROOT / "app").rglob("*") if p.is_file() and p.name != "sw.js")
    sw_body = re.sub(r'const VERSION = "[^"]*";', "", sw.read_text()).encode()  # sw.js changes count too
    digest = hashlib.sha256(b"".join(p.read_bytes() for p in shipped) + sw_body).hexdigest()[:10]
    sw.write_text(re.sub(r'const VERSION = "[^"]*";', f'const VERSION = "{digest}";', sw.read_text()))

    by_status = {}
    for a in areas:
        st = rules[a["rule"]]["takeoff_landing"]
        by_status[st] = by_status.get(st, 0) + 1
    print(f"{len(areas)} areas ({len(auto)} unresearched agencies), {len(grid)} FAA cells, {len(cautions)} cautions, {len(uncontrolled_apts)} uncontrolled airports, {len(tiles)} tiles "
          f"(max {max(meta_tiles.values()) // 1024} KB, total {sum(meta_tiles.values()) // 1024} KB), index {(ROOT / 'app' / 'map-data.js').stat().st_size // 1024} KB, "
          f"search {(ROOT / 'app' / 'search.json').stat().st_size // 1024} KB")
    print("areas by status:", by_status)


def ring_bbox(r):
    xs, ys = zip(*r)
    return (min(xs), min(ys), max(xs), max(ys))


if __name__ == "__main__":
    main()
