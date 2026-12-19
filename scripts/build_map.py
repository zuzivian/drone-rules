"""Build the map data for the active coverage region (data/regions.json):
app/map-data.js (index) + app/tiles/*.json (geometry by 0.2-degree tile, loaded on demand)
+ app/tiles/s/*.json (big shapes, stored once and referenced by every tile they touch) + the search index.

Inputs (data/raw, fetched by scripts/weekly.py fetch; file names per region in data/regions.json):
  cpad       CPAD holdings (GreenInfo Network): public parks/open space with owning agency and county
  counties   Census TIGERweb county outlines (the coverage test uses their union)
  faa        FAA UAS Facility Map grid (LAANC ceilings)
  nsufr      FAA National Security UAS Flight Restrictions
  airports   OpenStreetMap aerodromes
  wilderness federal Wilderness boundaries (optional; CPAD federal units named "... Wilderness" are used too)
  stanford_lands.geojson, osm_paloalto.json: Stanford lands and the Palo Alto OSM park fallback
  data/rules.csv  the sheet; each map area points at a rule row by id. Agency-wide rows apply only inside their
                  `scope` (empty = the nine Bay Area counties, where they were researched).

Usage: python3 -I scripts/build_map.py [--region bay|norcal]
Exits non-zero if a size budget in data/regions.json is exceeded, so the weekly job does not deploy.
"""
import csv
from collections import Counter
import gzip
import json
import math
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
BBOX = [-122.24, 37.33, -122.09, 37.50]      # Palo Alto prototype area: OSM named-park fallback only
REGIONS = json.loads((ROOT / "data" / "regions.json").read_text())
TILE = 0.2                                   # degrees; the app computes the same tile keys
SHAPE_MIN_TILES = 5                          # areas touching this many tiles are stored once, in tiles/s/<id>.json
WILDERNESS_RULE = "wilderness"
tile_key = lambda x, y: f"{math.floor((x + 180) / TILE)}_{math.floor((y + 90) / TILE)}"

CITY_RULE = {
    "Palo Alto": "pa-city-parks-v2", "Menlo Park": "mp-city-parks-v2", "Mountain View": "mv-city-parks",
    "Los Altos": "los-altos-parks", "Los Altos Hills": "lah-parks", "Atherton": "atherton-parks",
    "East Palo Alto": "epa-parks", "Portola Valley": "pv-parks-v2", "Woodside": "woodside-parks", "Redwood City": "redwood-city-parks",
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


def min_rect(ring, pad_m=2.0):
    """Minimum-area rectangle around a ring's convex hull (rotating calipers), padded outward by pad_m and rounded
    outward, as a closed 5-point ring. A superset of the ring: used where only nearness matters (airport advisories)."""
    pts = sorted(set(map(tuple, ring)))
    if len(pts) < 3:
        return ring
    lat0 = sum(p[1] for p in pts) / len(pts)
    kx, ky = 111320 * math.cos(math.radians(lat0)), 111320.0  # metres per degree, so angles are true
    P = [(x * kx, y * ky) for x, y in pts]
    cross = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for q in P:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], q) <= 0:
            lower.pop()
        lower.append(q)
    for q in reversed(P):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], q) <= 0:
            upper.pop()
        upper.append(q)
    hull = lower[:-1] + upper[:-1]
    best = None
    for i in range(len(hull)):
        (x1, y1), (x2, y2) = hull[i], hull[(i + 1) % len(hull)]
        th = math.atan2(y2 - y1, x2 - x1)
        c, s_ = math.cos(th), math.sin(th)
        us = [x * c + y * s_ for x, y in hull]
        vs = [-x * s_ + y * c for x, y in hull]
        area = (max(us) - min(us)) * (max(vs) - min(vs))
        if best is None or area < best[0]:
            best = (area, c, s_, min(us) - pad_m, max(us) + pad_m, min(vs) - pad_m, max(vs) + pad_m)
    _, c, s_, u0, u1, v0, v1 = best
    cx, cy = (u0 + u1) / 2, (v0 + v1) / 2
    out = []
    for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1)):
        x, y = u * c - v * s_, u * s_ + v * c
        X, Y = x / kx, y / ky
        mx, my = (cx * c - cy * s_) / kx, (cx * s_ + cy * c) / ky   # rectangle centre: round each corner away from it
        out.append([math.floor(X * 1e5) / 1e5 if X < mx else math.ceil(X * 1e5) / 1e5,
                    math.floor(Y * 1e5) / 1e5 if Y < my else math.ceil(Y * 1e5) / 1e5])
    return out + [out[0]]


def circle(lat, lon, r_m, n=24):
    dlat = r_m / 111320
    dlon = r_m / (111320 * math.cos(math.radians(lat)))
    pts = [[round(lon + dlon * math.cos(2 * math.pi * i / n), 6), round(lat + dlat * math.sin(2 * math.pi * i / n), 6)] for i in range(n)]
    return pts + [pts[0]]


def in_bbox(ring):
    xs, ys = zip(*ring)
    return max(xs) >= BBOX[0] and min(xs) <= BBOX[2] and max(ys) >= BBOX[1] and min(ys) <= BBOX[3]


def size_tol(rings):
    """Simplification tolerance by size: ~4 m for parks, up to ~15 m for areas spanning tens of km (national forests).
    Always well under the 40 m near-boundary warning, so a point that flips sides gets the 'near a boundary' caution."""
    pts = [p for r in rings for p in r]
    if not pts:
        return 0.00004
    xs, ys = zip(*pts)
    diag = math.hypot(max(xs) - min(xs), max(ys) - min(ys))
    return 0.00004 if diag < 0.1 else 0.0001 if diag < 0.5 else 0.00015


# A launch-site circle can only override land of its own landowner (RouteCore.decide compares area owners), so the spot's
# owner is written as the CPAD agency name. A private or unstated club field gets "" and never overrides anyone's land.
SPOT_OWNER = {"National Park Service": "United States National Park Service",
              "California State Parks": "California Department of Parks and Recreation",
              "Santa Clara Valley Open Space Authority": "Santa Clara Valley Open Space Authority",
              "County of Santa Clara": "Santa Clara County Parks and Recreation Dept., County of",
              "Santa Clara County Parks (field run by SCCMAS)": "Santa Clara County Parks and Recreation Dept., County of",
              "City of Concord": "Concord, City of", "City of Sunnyvale": "Sunnyvale, City of"}


def spot_owner(r):
    ag = [a.strip() for a in (r.get("agency_match") or "").split("|") if a.strip() and a.strip() != "*"]
    return ag[0] if ag else SPOT_OWNER.get((r.get("landowner") or "").strip(), "")


def area_rec(id, name, rule, outer, inner, src, kind="park", owner="", access="", city=""):
    tol = size_tol(outer)
    return {"id": id, "name": name, "rule": rule, "kind": kind, "owner": owner, "access": access, "city": city,
            "outer": [simplify(r, tol) for r in outer], "inner": [simplify(r, tol) for r in inner], "geom_source": src}


# ---------------------------------------------------------------- regions, raw files, scopes
def region(name=None):
    name = name or REGIONS["active"]
    if name not in REGIONS["regions"]:
        raise SystemExit(f"unknown region {name!r} (data/regions.json has {sorted(REGIONS['regions'])})")
    return dict(REGIONS["regions"][name], id=name)


def raw_exists(name):
    """A raw input is there: one file, or (composite region) at least one of its files."""
    names = name if isinstance(name, list) else [name] if name else []
    return any((RAW / n).exists() for n in names)


def load_raw(name, need_all=True):
    """data/raw/<name>, gunzipped if it ends in .gz. None if the region has no such input. A list (composite region, e.g.
    ca = norcal + socal) loads every file and merges them: features / OSM elements de-duplicated (the same FAA cell or
    Wilderness can sit in both parts), dicts (county populations) combined. need_all=False skips missing files."""
    if not name:
        return None
    if isinstance(name, list):
        parts = [load_raw(n) for n in name if need_all or (RAW / n).exists()]
        if not parts:
            raise SystemExit(f"missing data/raw/{name}: run python3 -I scripts/weekly.py fetch (region {REGIONS['active']})")
        return merge_raw(parts)
    path = RAW / name
    if not path.exists():
        raise SystemExit(f"missing data/raw/{name}: run python3 -I scripts/weekly.py fetch (region {REGIONS['active']})")
    return json.loads(gzip.decompress(path.read_bytes()) if name.endswith(".gz") else path.read_bytes())


def merge_raw(parts):
    if all("elements" in p for p in parts):
        seen, els = set(), []
        for p in parts:
            for el in p["elements"]:
                if (el["type"], el["id"]) not in seen:
                    seen.add((el["type"], el["id"]))
                    els.append(el)
        return {"elements": els}
    if all("features" in p for p in parts):
        seen, feats = set(), []
        for p in parts:
            for f in p["features"]:
                k = json.dumps(f, sort_keys=True, separators=(",", ":"))
                if k not in seen:
                    seen.add(k)
                    feats.append(f)
        return {"type": "FeatureCollection", "features": feats}
    out = {}
    for p in parts:
        out.update(p)
    return out


def rule_scope(r):
    """Counties an agency-wide rule applies in (None = everywhere). Empty scope = the Bay counties it was researched for."""
    s = (r.get("scope") or "").strip()
    if s in ("", "bay"):
        return frozenset(REGIONS["regions"]["bay"]["counties"])
    if s == "norcal-ex-bay":  # the Northern California counties outside the Bay (where Bay-scoped rows already exist)
        return frozenset(REGIONS["regions"]["norcal"]["counties"]) - frozenset(REGIONS["regions"]["bay"]["counties"])
    if s == "ca-ex-bay":  # all 58 counties outside the Bay (a statewide agency row where Bay-scoped rows already exist)
        return frozenset(REGIONS["regions"]["ca"]["counties"]) - frozenset(REGIONS["regions"]["bay"]["counties"])
    if s == "statewide":
        return None
    if s in REGIONS["regions"]:
        return frozenset(REGIONS["regions"][s]["counties"])
    if s.startswith("county:"):
        return frozenset(c.strip() for c in s[7:].split("|") if c.strip())
    raise SystemExit(f"rules.csv {r['id']}: bad scope {s!r} (use bay, norcal, norcal-ex-bay, ca, ca-ex-bay, statewide or county:A|B)")


def agency_rule(entries, county):
    """entries: [(scope, rule id)] for one agency. The rule whose scope holds this county, or None."""
    return next((rid for sc, rid in entries if sc is None or county in sc), None)


# ---------------------------------------------------------------- coverage outline (union of county polygons)
def signed_area(ring):
    return sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(ring, ring[1:])) / 2


def union_outline(rings):
    """Outline of the union of edge-matched polygons (TIGER county outlines share exact vertices along borders):
    edges used by exactly one polygon are the outside; chain them into rings. Returns None if the input isn't
    edge-matched (e.g. generalized per county), so the caller can fall back to the separate outlines."""
    from collections import Counter, defaultdict
    key = lambda a, b: (a, b) if a <= b else (b, a)
    rings = [[tuple(p) for p in r] for r in rings]
    count = Counter(key(a, b) for r in rings for a, b in zip(r, r[1:]) if a != b)
    if sum(1 for v in count.values() if v > 1) < 0.01 * len(count):
        return None  # outlines don't share vertices (generalized separately): no real union possible
    nxt = defaultdict(list)
    for r in rings:
        for a, b in zip(r, r[1:]):
            if a != b and count[key(a, b)] == 1:
                nxt[a].append(b)
    out = []
    while nxt:
        start = next(iter(nxt))
        ring, cur = [start], start
        while True:
            nb = nxt.get(cur)
            if not nb:
                break
            b = nb.pop()
            if not nb:
                del nxt[cur]
            ring.append(b)
            cur = b
            if cur == start:
                break
        if len(ring) >= 4 and ring[0] == ring[-1]:
            out.append([list(p) for p in ring])
    total = sum(abs(signed_area(r)) for r in rings)
    got = sum(signed_area(r) for r in out)
    sign = 1 if sum(signed_area(r) for r in rings) >= 0 else -1
    if not out or abs(sign * got - total) > 0.005 * total:
        return None
    return out


class RingIndex:
    """Fast point-in-polygon for big outlines: edges bucketed by latitude band, ray cast to the east."""
    def __init__(self, rings, band=0.05):
        self.band, self.b = band, {}
        for r in rings:
            for (x1, y1), (x2, y2) in zip(r, r[1:]):
                for k in range(math.floor(min(y1, y2) / band), math.floor(max(y1, y2) / band) + 1):
                    self.b.setdefault(k, []).append((x1, y1, x2, y2))

    def __contains__(self, pt):
        x, y = pt
        c = False
        for x1, y1, x2, y2 in self.b.get(math.floor(y / self.band), ()):
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
                c = not c
        return c


def wilderness_features(reg, cpad_feats):
    """[(name, agency, outer, inner, source)] for designated federal Wilderness: the federal boundary layer if the region
    has one, plus CPAD federal units named '... Wilderness' that the layer doesn't already cover."""
    out, seen = [], set()
    norm = lambda s: re.sub(r"[^a-z]+", " ", (s or "").lower().replace("wilderness", "")).strip()
    data = load_raw(reg["raw"].get("wilderness"))
    first_src = {}
    for f in (data or {}).get("features", []):
        q = {k.lower(): v for k, v in (f.get("properties") or {}).items()}
        nm = norm(next((str(q[k]) for k in ("wildernessname", "wilderness_name", "name", "wildname", "nwps_name") if q.get(k)), ""))
        first_src.setdefault(nm, q.get("_src", 0))
    for f in (data or {}).get("features", []):
        q = {k.lower(): v for k, v in (f.get("properties") or {}).items()}
        nm = norm(next((str(q[k]) for k in ("wildernessname", "wilderness_name", "name", "wildname", "nwps_name") if q.get(k)), ""))
        if q.get("_src", 0) != first_src.get(nm, 0) and str(q.get("agency") or "FS").upper() in ("FS", "USFS", "FOREST SERVICE"):
            continue  # the Forest Service part again, from the second layer (the first, USFS EDW, already has it)
        # A second-layer piece managed by BLM / NPS / FWS is kept: the Forest Service layer holds only the FS-managed part of a
        # shared Wilderness, so dropping these lost the federal No on e.g. the BLM parts of Domeland and Santa Rosa.
        p, g = {k.lower(): v for k, v in (f.get("properties") or {}).items()}, f.get("geometry")
        if not g:
            continue
        name = next((str(p[k]).strip() for k in ("wildernessname", "wilderness_name", "name", "wildname", "nwps_name") if p.get(k)), "Wilderness")
        if "wilderness" not in name.lower():
            name += " Wilderness"
        agency = next((p[k] for k in ("agency", "adminagency", "managing_agency", "agency_name", "agencyname") if p.get(k)), "")
        o, i = geojson_rings(g)
        out.append((name, agency, o, i, "Federal Wilderness boundary (National Wilderness Preservation System)"))
        seen.add(norm(name))
    for f in cpad_feats:
        p, g = f["properties"], f["geometry"]
        nm = p.get("UNIT_NAME") or ""
        if g and p.get("AGNCY_LEV") == "Federal" and nm.endswith(" Wilderness") and norm(nm) not in seen:
            o, i = geojson_rings(g)
            out.append((nm, p["AGNCY_NAME"], o, i, f"CPAD holding {p['HOLDING_ID']} (unit named as a designated Wilderness)"))
    return out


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


def scope_label(scope, reg):
    if scope is None:
        return "everywhere"
    bay = frozenset(REGIONS["regions"]["bay"]["counties"])
    if scope == bay:
        return "the nine Bay Area counties"
    if len(scope) <= 3:
        return " and ".join(sorted(scope)) + (" County" if len(scope) == 1 else " counties")
    return f"{len(scope & set(reg['counties']))} other counties"


def agency_rules_meta(by_agency, rules, reg):
    """{agency: [[rule id, where it applies]]} for agencies with an agency-wide researched rule (not auto)."""
    out = {}
    for ag, entries in by_agency.items():
        rows = [[rid, scope_label(sc, reg)] for sc, rid in entries if rules.get(rid) and rules[rid].get("source_url")]
        if rows:
            out[ag] = rows
    return out


TILE_FIELDS = ("id", "name", "rule", "kind", "owner", "access", "city", "county", "geom_source", "outer", "inner", "pt")


def encode_tile(t):
    """Tile v2 (decoded by RouteCore.decodeTile): a string table plus one positional array per area, so the owner, rule and
    city strings and the key names aren't repeated thousands of times. A CPAD area's geom_source is rebuilt from its id."""
    strings, index = [], {}

    def ix(v):
        if not v:
            return -1
        if v not in index:
            index[v] = len(strings)
            strings.append(v)
        return index[v]
    rows = []
    for a in t["areas"]:
        src = a.get("geom_source", "")
        default = f"CPAD holding {a['id'][5:]} (GreenInfo Network)" if a["id"].startswith("cpad-") else None
        rows.append([a["id"], ix(a.get("name")), ix(a.get("rule")), ix(a.get("kind")), ix(a.get("owner")), ix(a.get("access")),
                     ix(a.get("city")), ix(a.get("county")), None if src == default else ix(src), a["outer"], a["inner"] or 0, a.get("pt")])
    out = {"v": 2, "s": strings, "a": rows, "faa": t.get("faa", [])}
    if t.get("shapes"):
        out["shapes"] = t["shapes"]
    return out


def decode_tile(t):
    """Python twin of RouteCore.decodeTile (tests, tools)."""
    if t.get("v") != 2:
        return t
    S = t["s"]
    st = lambda i: "" if i is None or i < 0 else S[i]
    areas = []
    for r in t["a"]:
        a = {"id": r[0], "name": st(r[1]), "rule": st(r[2]), "kind": st(r[3]), "owner": st(r[4]), "access": st(r[5]), "city": st(r[6]),
             "outer": r[9], "inner": r[10] or [], "pt": r[11],
             "geom_source": (f"CPAD holding {r[0][5:]} (GreenInfo Network)" if r[0].startswith("cpad-") else "") if r[8] is None else st(r[8])}
        if st(r[7]):
            a["county"] = st(r[7])
        areas.append(a)
    out = {"areas": areas, "faa": t.get("faa", [])}
    if t.get("shapes"):
        out["shapes"] = t["shapes"]
    return out


# Reviewer exceptions to managing-agency inference (data/research/overrides.json "no_manager_copy"): {owner rule id:
# {manager rule id: why}}. A manager copy applies only when the cited rule's own scope covers that manager's land; a
# city-wide CPAD manager name doesn't make one department's code apply (e.g. SF Park Code on SFPUC watershed).
_OV = ROOT / "data" / "research" / "overrides.json"
NO_MANAGER_COPY = json.loads(_OV.read_text()).get("no_manager_copy", {}) if _OV.exists() else {}
# A reviewer's note for one managing-agency copy ("manager_copy_flags": {owner rule id: {manager rule id: note}}), put first in
# that copy's flags. An unresearched owner's rule id is its auto- id (e.g. auto-private-landowner), in both keys above.
MANAGER_COPY_FLAGS = json.loads(_OV.read_text()).get("manager_copy_flags", {}) if _OV.exists() else {}
# Reviewer sign-offs for a Permitted / Permit-needed spot inside an OSM aerodrome outline that is new (not in the Bay file):
# {"osm-w123": {"<spot rule id>": {"decision": "draw" | "exclude", "why": ...}}}. Until signed off, that outline is left out
# (as before outlines were fetched, the FAA reference point still gives the advisory), so a model field mis-tagged as an
# aerodrome never silently loses its answer.
AERODROME_SPOT = json.loads(_OV.read_text()).get("aerodrome_spot", {}) if _OV.exists() else {}
UNITS_ORDER_ONLY = json.loads(_OV.read_text()).get("units_order_only", {}) if _OV.exists() else {}
# Manager-copy scope rule (the SFPUC lesson): an owner's rule reaches only the land its own scope covers. {owner rule id:
# {managing agency (CPAD MNG_AGNCY): {"use": rule id, "why": ...}}}: on that owner's land managed by that agency, the build
# uses "use" as the owner's rule instead (e.g. a city park ordinance that doesn't reach regional-park-district land).
OWNER_RULE_BY_MANAGER = json.loads(_OV.read_text()).get("owner_rule_by_manager", {}) if _OV.exists() else {}
REVIEWED_AIRPORTS = "osm_bay_airports.json"  # outlines already in the map before the NorCal/SoCal cells (2026-12-08)


def manager_rule_for(owner_rid, mrid):
    """The manager's rule id, unless a reviewer exception says that rule doesn't reach this owner's land."""
    return None if mrid and owner_rid and mrid in NO_MANAGER_COPY.get(owner_rid, {}) else mrid


MANAGER_OK = ("Prohibited", "Permit needed")  # statuses a managing agency's rule may pass on to land it operates


# A manager's rule may override an owner's own researched "Not verified" only if it is cited, not low confidence, and its
# section_cite names an order, regulation or code section (not a FAQ, brochure, web notice, or a code that wasn't read).
ORDER_BASED = re.compile(r"\border\b|compendium|\bC\.?F\.?R\b|\bCCR\b|U\.S\.C|\b\d+ FR \d|§|\bOrd(inance)?\b"
                         r"|\bcode\s+(§|\d|ch|title|app|sec|b\d)|\b[A-Z]{2,6}C\s+\d|\bSec\.\s*\d", re.I)
NOT_ORDER = re.compile(r"not (loaded|read|given)|no (regulation|code section)|\bFAQ\b|brochure|know before you go|web page"
                       r"|\bciting\b|cited on|as cited", re.I)  # an order only cited by a web page was not itself read


def order_based(r):
    cite = r.get("section_cite") or ""
    return bool(r.get("source_url") and r.get("verified_on") and r.get("confidence") in ("high", "medium")
                and ORDER_BASED.search(cite) and not NOT_ORDER.search(cite))


OVER_RANK = {"Prohibited": 2, "Permit needed": 1}  # stricter overflight answers; anything else counts as none


def managed_rule(rules, derived, mr, manager, owner, owner_rule=None):
    """Copy of the managing agency's rule for land another agency owns (id mgr-<rule>-<owner>), labeled so it never reads
    as the owner's researched rule. Only Prohibited / Permit needed rules are passed on. owner_rule: the owner's own
    researched rule when that rule is Not verified (the copy says so; id gets -nv) or Permit needed while the manager prohibits
    (id gets -pn)."""
    own_st = rules[owner_rule]["takeoff_landing"] if owner_rule else ""
    own_txt = {"Permit needed": "permit needed", "Permitted": "allowed"}.get(own_st, "not verified")
    did = f"mgr-{mr['id']}-{slug(owner)}"[:87] + ({"Permit needed": "-pn", "Permitted": "-p"}.get(own_st, "-nv") if owner_rule else "")
    if did not in derived:
        d = dict(mr)
        why = ((f"{owner}'s own rule ({owner_rule}) says {own_txt}, but the managing agency bans it; " if own_st in ("Permit needed", "Permitted")
                else f"{owner}'s own rule ({owner_rule}) is researched but not verified; ") if owner_rule else
               f"This is {manager}'s rule, not a researched rule of {owner}. ")
        d.update({"id": did, "landowner": owner, "managed_by": manager, "derived_from": mr["id"],
                  "jurisdiction_type": ((f"Owner's own rule: {own_txt}. " if owner_rule else "") +
                                        f"Rule of the managing agency ({manager}), applied because it operates this land"),
                  "flags": (f"{owner} owns this land and {manager} manages it (CPAD). " + why + (
                      f"{manager}'s rule applies here. " if owner_rule else "") + (mr.get("flags") or "")).strip()})
        note = MANAGER_COPY_FLAGS.get(owner_rule or "auto-" + slug(owner), {}).get(mr["id"])
        if note:
            d["flags"] = f"{note} {d['flags']}".strip()
        if owner_rule:
            d["owner_rule"] = owner_rule
            if own_st in ("Permit needed", "Permitted"):
                d["owner_status"] = own_st
                own_r = rules[owner_rule]
                d["owner_cite"] = own_r.get("section_cite") or own_r.get("source_url") or owner_rule
        for k in ("auto_checked_on", "auto_status", "source_hash", "pilot_confirmed_on", "pilot_reports", "lat", "lon", "spot"):
            d[k] = "" if k != "pilot_reports" else ""
        d["radius_m"] = "0"
        if d.get("overflight") not in MANAGER_OK:
            d["overflight"] = "Not verified"  # inference never passes on a "yes", for flying over either
        own = rules.get(owner_rule) if owner_rule else None
        if own and OVER_RANK.get(own.get("overflight"), 0) > OVER_RANK.get(d["overflight"], 0):
            # The owner's own overflight answer is stricter (e.g. Reclamation's 400 ft rule): keep it, with its note.
            d["overflight"], d["overflight_note"] = own["overflight"], own.get("overflight_note") or ""
            base = mr.get("flags") or ""  # the note goes before the base rule's flags (the index ships only that prefix)
            pre = d["flags"][: len(d["flags"]) - len(base)].strip() if base and d["flags"].endswith(base) else d["flags"]
            d["flags"] = f"{pre} Flying over: {owner}'s own rule ({owner_rule}) is stricter and applies. {base}".strip()
        derived[did] = d
    return did


def over_rule(rules, derived, rid, mr, manager):
    """Overflight is most-restrictive-wins too. When the owner's own rule wins on takeoff but has no fly-over answer
    (Not verified), and the agency that manages the land has an order-based (order_based) Prohibited / Permit needed overflight rule,
    the area gets a copy of the owner's rule (id <rule>-ovr-<manager>) carrying the manager's overflight answer. Takeoff and
    landing, wording and sources stay the owner's. A manager's "Not restricted" is never passed on."""
    own = rules[rid]
    if (own.get("overflight") or "Not verified") != "Not verified" or not OVER_RANK.get(mr.get("overflight"), 0):
        return rid
    if not order_based(mr):  # cited, confident, and an order, regulation or code section (not a FAQ, web page or film form)
        return rid
    did = f"{rid}-ovr-{slug(manager)}"[:100]
    if did not in derived:
        d = dict(own)
        cite = mr.get("section_cite") or mr["id"]
        d.update({"id": did, "derived_from": rid, "over_from": mr["id"], "over_by": manager, "overflight": mr["overflight"],
                  "overflight_note": f"{manager} manages this land; its rule ({cite}) covers flying over it. {mr.get('overflight_note') or ''}".strip(),
                  "flags": f"Flying over: {own.get('landowner')}'s own rule has no fly-over answer; {manager}, which manages this land, "
                           f"has a stricter cited one ({mr['id']}), so it applies. {own.get('flags') or ''}".strip()})
        for k in DERIVED_CLEAR:
            d[k] = ""
        d["radius_m"] = "0"
        derived[did] = d
    return did


# BLM areas that CPAD has no unit for (e.g. Alabama Hills): NLCS_NAME in the BLM NLCS layer (weekly.py NLCS_NAMES) -> the
# unit name a rules.csv row uses. A BLM holding mostly inside that boundary takes that row's rule.
NLCS_UNITS = {"Alabama Hills National Scenic Area": "Alabama Hills Recreation Area"}
NLCS_AGENCY = "United States Bureau of Land Management"
NLCS_INSIDE = 0.8  # share of a holding's outline vertices (and its label point) that must fall inside the boundary


def nlcs_index(raw, warnings):
    """[(unit name, RingIndex)] for the NLCS areas in data/raw (optional input: missing -> warning, no change)."""
    name = raw.get("nlcs")
    if not name:
        return []
    if not raw_exists(name):
        warnings.append(f"data/raw/{name} missing: BLM areas without a CPAD unit (Alabama Hills) keep the agency-wide BLM rule")
        return []
    out = []
    for f in load_raw(name, need_all=False)["features"]:
        unit = NLCS_UNITS.get((f.get("properties") or {}).get("NLCS_NAME"))
        if unit and f.get("geometry"):
            outer, _ = geojson_rings(f["geometry"])
            out.append((unit, RingIndex(outer)))
    return out


def nlcs_rule(nlcs_areas, by_unit, agency, outer):
    """Rule id for a BLM holding mostly inside an NLCS area that a rules.csv row names (by unit), else None."""
    if agency != NLCS_AGENCY or not outer:
        return None
    ring = max(outer, key=ring_area)
    pts = [p for r in outer for p in r[:-1]]
    for unit, ix in nlcs_areas:
        rid = by_unit.get((agency, unit))
        if rid and tuple(interior_point(ring)) in ix and sum(tuple(p) in ix for p in pts) >= NLCS_INSIDE * len(pts):
            return rid
    return None


# Index vs detail. The index (map-data.js, first load) keeps what decides an answer: status, confidence, dates, source,
# closures, owner. Display text a person reads after tapping goes to app/rules-detail.json, which the app loads together
# with the first tiles (every answer waits for tiles anyway). Spot rows keep their text: the intro list shows them at once.
DETAIL_FIELDS = ("flags", "overflight_note", "quote", "permit_path", "contact", "jurisdiction_type", "section_cite")
DROP_FIELDS = ("unit_match", "agency_match", "source_hash", "pilot_reports", "scope", "quote_url", "region", "flags_pre")  # never read by the app


def index_rules(rules, used, detail):
    out = {}
    for k in used:
        r, ent = rules[k], compact_rule(rules[k], rules)
        if r.get("auto") == "yes":
            ent = {f: v for f, v in ent.items() if f != "id"}  # the key is the id; the loader puts it back
        elif r.get("spot") != "yes" and k != "airport-property":
            d = {f: r[f] for f in DETAIL_FIELDS if r.get(f)}
            if d:
                detail[k] = d
            ent = {f: v for f, v in ent.items() if f not in DETAIL_FIELDS and f not in DROP_FIELDS}
        out[k] = ent
    return out


DERIVED_KEEP = ("id", "landowner", "managed_by", "derived_from", "owner_rule", "owner_status", "owner_cite", "jurisdiction_type", "overflight", "overflight_note", "over_from", "over_by")
DERIVED_CLEAR = ("auto_checked_on", "auto_status", "source_hash", "pilot_confirmed_on", "pilot_reports", "lat", "lon", "spot")


def compact_rule(r, rules=None):
    """Auto (unresearched) rules repeat the same text; the index stores only what differs and map-data.js expands it.
    A managing-agency copy (derived_from) stores only what differs from its base rule; the loader copies the rest."""
    if r.get("derived_from") and rules is not None:
        base = rules[r["derived_from"]]
        keep = {k: r[k] for k in DERIVED_KEEP if k in r and (k in ("id", "derived_from") or r[k] != base.get(k))}
        pre = r["flags"][: len(r["flags"]) - len(base.get("flags") or "")].strip() if (base.get("flags") or "") and r["flags"].endswith(base["flags"]) else r["flags"]
        keep["flags_pre"] = pre
        return keep
    if r.get("auto") != "yes" or r["id"] == "airport-property":
        return r
    keep = {k: r[k] for k in ("id", "landowner", "unit_name", "jurisdiction_type", "flags") if r.get(k)}
    if keep.get("unit_name") == f"{r.get('landowner')} land":
        del keep["unit_name"]  # the loader rebuilds it
    if keep.get("flags") == "We haven't researched this landowner's drone rule yet.":
        del keep["flags"]
    keep["auto"] = "yes"
    return keep


AUTO_EXPAND = ("(function(){"
               # federal cautions: detail and source text are shipped once in caution_text and referenced by index
               "var T=window.MAP.caution_text||[];(window.MAP.cautions||[]).forEach(function(c){if('dt' in c){c.detail=T[c.dt];delete c.dt;}"
               "if('su' in c){c.source_url=T[c.su];delete c.su;}});delete window.MAP.caution_text;"
               "var R0=window.MAP.rules,C=['auto_checked_on','auto_status','source_hash','pilot_confirmed_on','pilot_reports','lat','lon','spot'];"
               # managing-agency copies: base rule's fields, then the copy's own (landowner, labels, overflight), flags prefixed
               "for(var j in R0){var x=R0[j];if(!x.derived_from||!R0[x.derived_from])continue;var b=R0[x.derived_from],y={};for(var f0 in b)y[f0]=b[f0];"
               "for(var f1 in x)y[f1]=x[f1];C.forEach(function(c){y[c]='';});y.radius_m='0';"
               "if(y.overflight!=='Prohibited'&&y.overflight!=='Permit needed')y.overflight='Not verified';"
               "var fl=((x.flags_pre||'')+' '+(b.flags||'')).trim();if(fl)y.flags=fl;delete y.flags_pre;R0[j]=y;}"
               "var d={takeoff_landing:'Not verified',overflight:'Not verified',overflight_note:'',permit_path:'Ask the landowner.',"
               "contact:'',source_url:'',section_cite:'',quote:'',verified_on:'',confidence:'low',flags:\"We haven't researched this landowner's drone rule yet.\","
               "lat:'',lon:'',radius_m:'0',closed_dates:'',spot:''};var R=window.MAP.rules;for(var k in R){if(R[k].auto==='yes'){R[k].id=R[k].id||k;for(var f in d)"
               "{if(!(f in R[k]))R[k][f]=d[f];}if(!R[k].unit_name)R[k].unit_name=R[k].landowner+' land';}}"
               # FAA airport points: the 1 km stand-in circle (24 points) and its bbox are built here, not shipped.
               # With an OSM outline too (union rule, 2026-12-08), the circle is added as one more ring and the bbox grows to cover it.
               "(window.MAP.uncontrolled_airports||[]).forEach(function(a){if(!a.pt||a.cx)return;var la=a.pt[1],lo=a.pt[0],"
               "dy=a.r/111320,dx=a.r/(111320*Math.cos(la*Math.PI/180)),o=[];for(var i=0;i<24;i++){var t=2*Math.PI*i/24;"
               "o.push([+(lo+dx*Math.cos(t)).toFixed(6),+(la+dy*Math.sin(t)).toFixed(6)]);}o.push(o[0]);"
               "var bb=[+(lo-dx).toFixed(5),+(la-dy).toFixed(5),+(lo+dx).toFixed(5),+(la+dy).toFixed(5)];"
               "if(a.outer){a.outer.push(o);a.bbox=[Math.min(a.bbox[0],bb[0]),Math.min(a.bbox[1],bb[1]),Math.max(a.bbox[2],bb[2]),Math.max(a.bbox[3],bb[3])];}"
               "else{a.outer=[o];a.bbox=bb;}a.cx=1;});})();\n")


STATUS_WORDS = ("Prohibited", "Permit needed", "Permitted", "Not verified")


def check_rule_rows(rows, today=None):
    """Fail the build on a rule row the app could misread: an unknown status, or a non-Not-verified row without a full ISO
    verified_on (not in the future) and a confidence of high, medium or low. The app treats such rows as Not verified anyway."""
    import datetime
    today = today or datetime.date.today()
    bad = []
    for r in rows:
        st = r.get("takeoff_landing", "")
        if st not in STATUS_WORDS:
            bad.append(f"{r['id']}: takeoff_landing {st!r}")
            continue
        if st == "Not verified":
            continue
        d = r.get("verified_on", "")
        try:
            ok_date = bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", d)) and datetime.date.fromisoformat(d) <= today + datetime.timedelta(days=1)
        except ValueError:
            ok_date = False
        if not ok_date:
            bad.append(f"{r['id']}: verified_on {d!r} (needs YYYY-MM-DD, not in the future)")
        if r.get("confidence") not in ("high", "medium", "low"):
            bad.append(f"{r['id']}: confidence {r.get('confidence')!r}")
    if bad:
        raise SystemExit("rules.csv rows the app would misread:\n  " + "\n  ".join(bad))


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    reg = region(argv[argv.index("--region") + 1] if "--region" in argv else None)
    raw, budgets = reg["raw"], REGIONS["budgets"]
    rows = list(csv.DictReader(open(ROOT / "data" / "rules.csv", newline="")))
    check_rule_rows(rows)
    rules = {r["id"]: r for r in rows}
    for key, table in (("no_manager_copy", NO_MANAGER_COPY), ("manager_copy_flags", MANAGER_COPY_FLAGS)):
        for orid, by_mr in table.items():
            for mrid in by_mr:
                if mrid not in rules or not (orid in rules or orid.startswith("auto-")):
                    raise SystemExit(f"overrides.json {key}: unknown rule {orid} or {mrid}")
    for orid, by_mgr in OWNER_RULE_BY_MANAGER.items():
        for mg, spec in by_mgr.items():
            if orid not in rules or spec["use"] not in rules:
                raise SystemExit(f"overrides.json owner_rule_by_manager: unknown rule {orid} or {spec['use']}")
    # Units whose own page is silent: the verdict strip says the ban rests on the cited order (overrides.json units_order_only).
    for rid, spec in UNITS_ORDER_ONLY.items():
        r = rules.get(rid)
        if r is None:
            raise SystemExit(f"overrides.json units_order_only: unknown rule {rid}")
        if r["takeoff_landing"] != "Prohibited":
            raise SystemExit(f"overrides.json units_order_only: {rid} is {r['takeoff_landing']}, not Prohibited")
        listed = {u.strip() for u in (r.get("unit_match") or "").split("|") if u.strip()}
        missing = [u for u in spec["units"] if u not in listed]
        if missing:
            raise SystemExit(f"overrides.json units_order_only: {rid} unit_match lacks {missing}")
        r["units_order_only"] = " | ".join(spec["units"])
    if WILDERNESS_RULE not in rules:
        raise SystemExit(f"rules.csv needs the '{WILDERNESS_RULE}' row (designated Wilderness overlay)")
    by_unit, by_agency, clashes = {}, {}, []
    by_unit_any = {}  # agency_match "*": the unit's rule applies to every holding with that UNIT_NAME, whoever holds it
                      # (CPAD splits a state park unit across fee owners: Forest Service, State Lands, DWR ...)
    for r in rows:
        if r.get("spot") == "yes":
            continue  # a designated spot covers its own circle only, never a whole unit or agency's land (even with unit_match)
        units = [u.strip() for u in r.get("unit_match", "").split("|") if u.strip()]
        scope = rule_scope(r)
        for ag in filter(None, (x.strip() for x in r.get("agency_match", "").split("|"))):
            if ag == "*":
                if not units:
                    raise SystemExit(f"rules.csv {r['id']}: agency_match '*' needs unit_match")
                for u in units:
                    if u in by_unit_any and by_unit_any[u] != r["id"]:
                        clashes.append(f"('*', {u!r}): {by_unit_any[u]} vs {r['id']}")
                    by_unit_any[u] = r["id"]
                continue
            for u in units:  # a named unit is one place: its rule applies wherever that unit is
                if (ag, u) in by_unit and by_unit[(ag, u)] != r["id"]:
                    clashes.append(f"{(ag, u)}: {by_unit[(ag, u)]} vs {r['id']}")
                by_unit[(ag, u)] = r["id"]
            if not units:
                for sc, other in by_agency.get(ag, []):
                    if other != r["id"] and (sc is None or scope is None or sc & scope):
                        clashes.append(f"{ag}: {other} vs {r['id']} (overlapping scope)")
                by_agency.setdefault(ag, []).append((scope, r["id"]))
    if clashes:
        raise SystemExit("Two rules claim the same land (fix agency_match/unit_match/scope in rules.csv):\n  " + "\n  ".join(clashes))
    areas, auto, derived = [], {}, {}

    # Coverage: the union of the region's county outlines (falls back to the separate outlines if they aren't edge-matched).
    county_feats = [f for f in load_raw(raw["counties"])["features"] if f["properties"].get("BASENAME") in reg["counties"]]
    missing_c = sorted(set(reg["counties"]) - {f["properties"]["BASENAME"] for f in county_feats})
    if missing_c:
        raise SystemExit(f"county outlines missing for {missing_c}")
    c_outer = [r for f in county_feats for r in geojson_rings(f["geometry"])[0]]
    union = union_outline(c_outer)
    if union:
        coverage = [{"name": reg["label"], "outer": [simplify(r, 0.0002) for r in union]}]
    else:
        coverage = [{"name": f["properties"]["BASENAME"], "outer": geojson_rings(f["geometry"])[0]} for f in county_feats]
    cov_rings = [r for c in coverage for r in c["outer"]]
    # Same test as the app: inside if any ring contains the point (union leftovers such as slivers between generalized
    # county outlines then count as covered, and islands count too).
    cov_idx = [RingIndex([r]) for r in cov_rings]
    cov_index = type("AnyRing", (), {"__contains__": lambda self, pt: any(pt in ix for ix in cov_idx)})()
    xs = [p[0] for r in cov_rings for p in r]
    ys = [p[1] for r in cov_rings for p in r]
    bbox = [round(min(xs) - 0.01, 2), round(min(ys) - 0.01, 2), round(max(xs) + 0.01, 2), round(max(ys) + 0.01, 2)]
    in_cov = lambda pt: bbox[0] <= pt[0] <= bbox[2] and bbox[1] <= pt[1] <= bbox[3] and pt in cov_index

    cov_sample = [q for r in cov_rings for q in r[::10]]

    def touches_cov(rings, margin=0.02):
        """Generous test: a vertex or the bbox center is inside the coverage, or the coverage outline passes near the bbox."""
        pts = [p for r in rings for p in r]
        if not pts:
            return False
        bx = [min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)]
        if any(in_cov(p) for p in pts[:: max(1, len(pts) // 50)]) or in_cov(((bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2)):
            return True
        return any(bx[0] - margin <= x <= bx[2] + margin and bx[1] - margin <= y <= bx[3] + margin for x, y in cov_sample)

    # 1. CPAD: every public holding in the region's counties, with its owning agency.
    cpad_feats = [f for f in load_raw(raw["cpad"])["features"] if f.get("geometry") and (f["properties"].get("COUNTY") or "") in reg["counties"]]
    nlcs_warnings = []
    nlcs_areas = nlcs_index(raw, nlcs_warnings)
    nlcs_holdings = 0
    cpad_rings = []
    for f in cpad_feats:
        p, g = f["properties"], f["geometry"]
        outer, inner = geojson_rings(g)
        ag, unit, county = p["AGNCY_NAME"], p["UNIT_NAME"], p.get("COUNTY") or ""
        rid = by_unit.get((ag, unit)) or by_unit_any.get(unit)
        if not rid and nlcs_areas:
            rid = nlcs_rule(nlcs_areas, by_unit, ag, outer)
            nlcs_holdings += bool(rid)
        rid = rid or agency_rule(by_agency.get(ag, []), county)
        alt = OWNER_RULE_BY_MANAGER.get(rid, {}).get((p.get("MNG_AGNCY") or "").strip()) if rid else None
        if alt:
            rid = alt["use"]
        if not rid:
            # Owner not researched: if another agency manages this land (CPAD MNG_AGNCY) and that agency's rule here says
            # Prohibited or Permit needed, apply it, labeled as the managing agency's rule. Never a Permitted / "yes".
            mgr = (p.get("MNG_AGNCY") or "").strip()
            mrid = (by_unit.get((mgr, unit)) or agency_rule(by_agency.get(mgr, []), county)) if mgr and mgr != ag else None
            mrid = manager_rule_for("auto-" + slug(ag), mrid)
            if mrid and rules[mrid].get("takeoff_landing") in MANAGER_OK and rules[mrid].get("source_url"):
                rid = managed_rule(rules, derived, rules[mrid], mgr, ag)
        elif rules[rid].get("takeoff_landing") in ("Not verified", "Permit needed", "Permitted") and rules[rid].get("spot") != "yes":
            # Owner researched, but its own rule is Not verified: an order-based, cited Prohibited / Permit needed rule of the
            # agency that manages this land applies instead. Owner says Permit needed: only a stricter (Prohibited) order-based
            # rule of the managing agency applies, so a weaker owner answer never hides the manager's ban (most restrictive wins).
            own = rules[rid]["takeoff_landing"]
            mgr = (p.get("MNG_AGNCY") or "").strip()
            mrid = (by_unit.get((mgr, unit)) or agency_rule(by_agency.get(mgr, []), county)) if mgr and mgr != ag else None
            mrid = manager_rule_for(rid, mrid)
            # (For the Permit-needed case a cited ban is enough, as for unresearched owners: it can only make the answer stricter.)
            # Owner says Permitted: a cited, order-based ban of the operator still wins (most restrictive wins), labeled as such;
            # never the reverse. Designated spots (spot=yes, own coordinates) keep their launch-site logic and are skipped above.
            ok_st = MANAGER_OK if own == "Not verified" else ("Prohibited",)
            cite_ok = rules[mrid].get("source_url") if mrid and own == "Permit needed" else (mrid and order_based(rules[mrid]))
            if mrid and rules[mrid].get("takeoff_landing") in ok_st and cite_ok:
                rid = managed_rule(rules, derived, rules[mrid], mgr, ag, owner_rule=rid)
        if rid and rid not in derived and rules[rid].get("spot") != "yes":
            # The owner's rule won on takeoff: a stricter, cited fly-over rule of the managing agency still applies to overflight.
            mgr = (p.get("MNG_AGNCY") or "").strip()
            mrid = manager_rule_for(rid, (by_unit.get((mgr, unit)) or agency_rule(by_agency.get(mgr, []), county)) if mgr and mgr != ag else None)
            if mrid:
                rid = over_rule(rules, derived, rid, rules[mrid], mgr)
        if not rid:
            ar = auto.setdefault(ag, auto_rule(ag, p.get("AGNCY_LEV")))
            rid = ar["id"]
        access = {"No Public Access": "CPAD lists no public access.", "Restricted Access": "CPAD lists restricted access."}.get(p["ACCESS_TYP"], "")
        rec = area_rec(f"cpad-{p['HOLDING_ID']}", unit, rid, outer, inner, f"CPAD holding {p['HOLDING_ID']} (GreenInfo Network)",
                       owner=ag, access=access, city=p.get("CITY") or county)
        rec["county"] = county
        rec["level"] = p.get("AGNCY_LEV") or ""
        areas.append(rec)
        cpad_rings += [(r, ring_bbox(r)) for r in outer]

    # 1b. Designated federal Wilderness: no takeoff or landing (Wilderness Act). Drawn and decided like any other area;
    # the most restrictive area wins, so it overrides an agency-wide "Permitted" (e.g. BLM, Forest Service) underneath.
    for n, (name, agency, outer, inner, src) in enumerate(wilderness_features(reg, cpad_feats)):
        if not touches_cov(outer):
            continue
        areas.append(area_rec(f"wild-{slug(name)}-{n}", name, WILDERNESS_RULE, outer, inner, src, kind="wilderness", owner=agency))

    # 2. Stanford University lands (all jurisdictions), as one area.
    if "Santa Clara" in reg["counties"]:
        st_outer, st_inner = [], []
        for f in json.load(open(RAW / "stanford_lands.geojson"))["features"]:
            o, i = geojson_rings(f["geometry"])
            st_outer += o
            st_inner += i
        areas.append(area_rec("stanford-lands", "Stanford University lands", "stanford", st_outer, st_inner,
                              "Santa Clara County Planning, Government Jurisdictions On Stanford Lands (2023)", owner="Stanford University"))
    else:
        st_outer = []

    # 3. Airports (OSM aerodromes), and in the Palo Alto prototype area, named OSM parks CPAD lacks.
    in_cpad = lambda pt: any(b[0] <= pt[0] <= b[2] and b[1] <= pt[1] <= b[3] and inside(pt, r) for r, b in cpad_rings)
    # Airports within ~5 km of the coverage too: their property is drawn, and an uncontrolled one still gets its advisory
    # for spots just inside the line.
    # OSM airport outlines: the region's own file, else its fallback (e.g. the Bay file while the NorCal Overpass fetch fails).
    apt_file = next((n for n in (raw.get("airports"), raw.get("airports_fallback")) if n and raw_exists(n)), raw.get("airports"))
    if raw_exists(apt_file):
        airports = [el for el in load_raw(apt_file, need_all=False)["elements"] if osm_rings(el)[0] and touches_cov(osm_rings(el)[0], margin=0.05)]
    else:  # Overpass often fails from CI; FAA airport points (below) still give the uncontrolled-airport advisory
        airports = []
        nlcs_warnings.append(f"missing data/raw/{apt_file}: no OSM airport outlines (airport property not drawn)")
    # A new outline over a Permitted / Permit-needed spot needs a reviewer's sign-off (overrides.json "aerodrome_spot").
    reviewed = {(el["type"], el["id"]) for el in load_raw(REVIEWED_AIRPORTS)["elements"]} if (RAW / REVIEWED_AIRPORTS).exists() else set()
    spot_rows = [r for r in rows if r.get("spot") == "yes" and r.get("lat") and r.get("lon") and r["takeoff_landing"] in ("Permitted", "Permit needed")]
    aerodrome_spot_conflicts, held = [], set()
    for el in airports:
        if (el["type"], el["id"]) in reviewed:
            continue
        outer, _ = osm_rings(el)
        oid = f"osm-{el['type'][0]}{el['id']}"
        for r in spot_rows:
            lat, lon = float(r["lat"]), float(r["lon"])
            ring = circle(lat, lon, max(int(r.get("radius_m") or 0), 1))
            if not (any(inside(q, o) for o in outer for q in ring + [[lon, lat]]) or any(inside(q, ring) for o in outer for q in o)):
                continue
            decision = AERODROME_SPOT.get(oid, {}).get(r["id"], {}).get("decision")
            if decision != "draw":
                held.add((el["type"], el["id"]))
            if not decision:
                aerodrome_spot_conflicts.append({"aerodrome": oid, "name": el.get("tags", {}).get("name", "Airport"), "spot": r["id"],
                                                 "spot_status": r["takeoff_landing"], "aeroway_tags": {k: v for k, v in el.get("tags", {}).items() if k in ("aeroway", "aerodrome:type", "aerodrome", "model_aerodrome", "leisure")}})
                nlcs_warnings.append(f"OSM aerodrome {oid} ({aerodrome_spot_conflicts[-1]['name']}) overlaps spot {r['id']} ({r['takeoff_landing']}): "
                                     "outline left out until signed off in overrides.json aerodrome_spot")
    airports = [el for el in airports if (el["type"], el["id"]) not in held]
    for el in airports:
        outer, inner = osm_rings(el)
        name = el.get("tags", {}).get("name", "Airport")
        areas.append(area_rec(f"osm-{el['type'][0]}{el['id']}", name, "pao-airport" if name == "Palo Alto Airport" else "airport-property",
                              outer, inner, f"OpenStreetMap {el['type']}/{el['id']}", kind="airport", owner=el.get("tags", {}).get("operator", "")))
    osm = json.load(open(RAW / "osm_paloalto.json"))["elements"] if "Santa Clara" in reg["counties"] else []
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
            ring = circle(float(r["lat"]), float(r["lon"]), int(r["radius_m"]))
            if not touches_cov([ring]):
                continue  # a spot outside this region's coverage (e.g. a Bay field in a socal-only build)
            areas.append(area_rec(f"spot-{r['id']}", r["unit_name"], r["id"], [ring], [],
                                  f"{r['radius_m']} m around the designated area (approximate)", kind="launch_site", owner=spot_owner(r)))

    rules.update({a["id"]: a for a in auto.values()})
    rules.update(derived)
    rules["airport-property"] = AIRPORT_RULE
    missing = sorted({a["rule"] for a in areas} - rules.keys())
    if missing:
        raise SystemExit(f"rules.csv is missing rule ids: {missing}")

    # FAA facility map grid (LAANC ceilings), cells whose center is in the coverage (or within one cell of it).
    grid, eff = [], set()
    for f in load_raw(raw["faa"])["features"]:
        p = f["properties"]
        xs, ys = zip(*f["geometry"]["coordinates"][0])
        c = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)
        if not any(in_cov((c[0] + dx, c[1] + dy)) for dx in (-0.02, 0, 0.02) for dy in (-0.02, 0, 0.02)):
            continue
        apts = [p.get(f"APT{i}_FAAID") for i in range(1, 6) if p.get(f"APT{i}_FAAID")]
        air = sorted({p.get(f"AIRSPACE_{i}") for i in range(1, 6) if p.get(f"AIRSPACE_{i}")})
        grid.append([round(min(xs), 5), round(min(ys), 5), round(max(xs), 5), round(max(ys), 5), p["CEILING"], "/".join(apts), "/".join(air)])
        eff.add(p.get("MAP_EFF"))

    # Airports in uncontrolled airspace: no FAA grid cell touches the airport. The legal test is airspace class
    # (LAANC/authorization only in controlled airspace), not distance from an airport; these get an advisory, not a "no".
    uncontrolled_apts, unc_by_el = [], {}
    for el in airports:
        outer, _ = osm_rings(el)
        xs = [q[0] for r in outer for q in r]
        ys = [q[1] for r in outer for q in r]
        if any(c[0] <= max(xs) and c[2] >= min(xs) and c[1] <= max(ys) and c[3] >= min(ys) for c in grid):
            continue
        t = el.get("tags", {})
        uncontrolled_apts.append({"name": t.get("name", "Airport"), "code": t.get("faa") or t.get("icao") or "",
                                  "outer": [simplify(r, 0.0002) for r in outer],
                                  "bbox": [round(min(xs), 5), round(min(ys), 5), round(max(xs), 5), round(max(ys), 5)]})
        unc_by_el[(el["type"], el["id"])] = uncontrolled_apts[-1]

    # FAA airport reference points for airports with no OSM outline (outside the OSM file's area, or missing from OSM):
    # only for the advisory, never as airport property. A 1 km circle around the reference point stands in for the field,
    # so the 3 km advisory reaches ~4 km from it. Heliports, closed and outside-coverage airports are skipped.
    faa_pts, unioned, warnings = 0, 0, list(nlcs_warnings)
    faa_apt = raw.get("faa_airports")
    if faa_apt and not raw_exists(faa_apt):
        # Non-fatal: one flaky upstream must not block the tiles. Without it, non-towered airports outside the OSM airport
        # file get no advisory, so the region must not be made active until this file exists (see sizes.json warnings).
        warnings.append(f"missing data/raw/{faa_apt}: no uncontrolled-airport advisory outside {apt_file}")
        print("WARNING:", warnings[-1], file=sys.stderr)
        faa_apt = None
    if faa_apt and isinstance(faa_apt, list) and not all((RAW / n).exists() for n in faa_apt):
        warnings.append(f"missing some of data/raw/{faa_apt}: no uncontrolled-airport advisory from the missing part")
    for f in (load_raw(faa_apt, need_all=False) or {}).get("features", []) if faa_apt else []:
        p = {k.upper(): v for k, v in (f.get("properties") or {}).items()}
        g = f.get("geometry") or {}
        if g.get("type") != "Point":
            continue
        lon, lat = g["coordinates"][:2]
        kind = str(p.get("TYPE_CODE") or p.get("FAC_TYPE") or "AD").upper()
        if kind not in ("AD", "AIRPORT", "UL", "ULTRALIGHT", "GL", "GLIDERPORT") or "CLOSED" in str(p.get("OPERSTATUS") or "").upper():
            continue
        if not touches_cov([[[lon, lat]]], margin=0.05):
            continue
        ring = circle(lat, lon, 1000)
        xs, ys = [q[0] for q in ring], [q[1] for q in ring]
        bb = [round(min(xs), 5), round(min(ys), 5), round(max(xs), 5), round(max(ys), 5)]
        if any(c[0] <= bb[2] and c[2] >= bb[0] and c[1] <= bb[3] and c[3] >= bb[1] for c in grid):
            continue  # in controlled airspace: the FAA grid decides there
        near_osm = [el for el in airports
                    if min(q[0] for r in osm_rings(el)[0] for q in r) - 0.01 <= lon <= max(q[0] for r in osm_rings(el)[0] for q in r) + 0.01 and
                    min(q[1] for r in osm_rings(el)[0] for q in r) - 0.01 <= lat <= max(q[1] for r in osm_rings(el)[0] for q in r) + 0.01]
        entry = next((unc_by_el[(el["type"], el["id"])] for el in near_osm if (el["type"], el["id"]) in unc_by_el), None)
        if entry is not None:
            # Union rule (Sinny, 2026-12-08): an outline that replaces an FAA point never shrinks the advisory. The entry's
            # area becomes outline + 1 km stand-in circle, or just the circle when the outline lies inside it.
            # Shipped compactly: the entry keeps its outline (if any) plus "pt"/"r", and map-data.js adds the circle on load.
            pt_r = {"pt": [round(lon, 5), round(lat, 5)], "r": 1000}
            entry["code"] = entry["code"] or str(p.get("IDENT") or p.get("ICAO_ID") or "")
            if "pt" in entry:  # a second FAA point on the same outline: ship its circle in full
                entry.setdefault("outer", []).append(circle(lat, lon, 1000))
                q = [v for r in entry["outer"] for v in r]
                entry["bbox"] = [round(min(v[0] for v in q), 5), round(min(v[1] for v in q), 5), round(max(v[0] for v in q), 5), round(max(v[1] for v in q), 5)]
            elif all(inside(q, ring) for r in entry["outer"] for q in r):
                del entry["outer"], entry["bbox"]  # the circle alone is the union
                entry.update(pt_r, src="FAA airport reference point (1 km stand-in, advisory only); OSM outline inside it")
            else:
                entry.update(pt_r)
            unioned += 1
            continue
        # No outline, or its outline is in controlled airspace while the reference point isn't: the point keeps its own entry.
        uncontrolled_apts.append({"name": str(p.get("NAME") or "Airport").title(), "code": str(p.get("IDENT") or p.get("ICAO_ID") or ""),
                                  "pt": [round(lon, 5), round(lat, 5)], "r": 1000, "src": "FAA airport reference point (1 km stand-in, advisory only)"})
        faa_pts += 1

    # Federal cautions: static event TFRs (data/cautions.json) plus FAA National Security UAS Flight Restrictions.
    # Kept in the index (never in tiles), so a federal no-fly area is known before any tile loads.
    cautions = json.load(open(ROOT / "data" / "cautions.json"))
    for f in load_raw(raw["nsufr"])["features"]:
        p = f["properties"]
        outer, inner = geojson_rings(f["geometry"])
        if not touches_cov(outer, margin=0.05):
            continue
        # Clip to the coverage box (+ CLIP_MARGIN): e.g. the West Coast 12 nm territorial-waters area runs to Washington.
        # Edges inside the box are untouched, so the restriction is exact wherever the app can answer.
        clip_box = (bbox[0] - CLIP_MARGIN, bbox[1] - CLIP_MARGIN, bbox[2] + CLIP_MARGIN, bbox[3] + CLIP_MARGIN)
        outer = [c for c in (clip_ring(r, clip_box) for r in outer) if len(c) >= 4]
        inner = [c for c in (clip_ring(r, clip_box) for r in inner) if len(c) >= 4]
        if not outer:
            continue
        site = p["FAA_ID"].split("-DOD-")[-1].replace("-", " ")
        if is_vessel_waters(p):
            # The West Coast 12 nm band (USN/USCG) protects military vessels; its own record says operators needing to
            # approach a military vessel must coordinate. Shown as a caution, not a blanket "No" over all coastal water.
            cautions.append({"id": p["FAA_ID"], "name": "Military vessels: FAA national security restriction offshore", "severity": "caution",
                             "detail": "Over waters from the shore out to 12 nautical miles, an FAA national security restriction (14 CFR 99.7, US Navy and "
                                       "Coast Guard) protects military vessels. Don't fly near a military vessel. Per the FAA record, operators who need to "
                                       "approach one for overriding reasons of public interest or necessity must coordinate and get advance authorization "
                                       "from FAA System Operations Security.",
                             "source_url": "https://www.faa.gov/uas/getting_started/where_can_i_fly/airspace_restrictions",
                             # an advisory, not a "No": ~200 m precision is plenty, and it saves ~90 KB of the index statewide
                             "outer": [simplify(r, VESSEL_TOL) for r in outer], "inner": [simplify(r, VESSEL_TOL) for r in inner]})
            continue
        cautions.append({"id": p["FAA_ID"], "name": f"FAA national security restriction: {site}", "severity": "no",
                         "detail": f"Drone flight is prohibited from the {p['Floor'].lower()} to {p['Ceiling']} (FAA National Security UAS Flight Restriction, 14 CFR 99.7). Applies to everyone, all the time.",
                         "source_url": "https://www.faa.gov/uas/getting_started/where_can_i_fly/airspace_restrictions",
                         "outer": [simplify(r, 0.0001) for r in outer], "inner": [simplify(r, 0.0001) for r in inner]})

    # Tiles: each area goes in every tile its bbox touches; FAA cells by center. Areas touching SHAPE_MIN_TILES or more
    # tiles are written once to tiles/s/<id>.json and the tiles list their ids (the app loads them with the tile).
    tiles, shapes = {}, {}
    new_tile = lambda: {"areas": [], "faa": []}
    for a in areas:
        a["pt"] = interior_point(max(a["outer"], key=ring_area))
        xs = [p[0] for r in a["outer"] for p in r]
        ys = [p[1] for r in a["outer"] for p in r]
        keys = [f"{tx}_{ty}" for tx in range(math.floor((min(xs) + 180) / TILE), math.floor((max(xs) + 180) / TILE) + 1)
                for ty in range(math.floor((min(ys) + 90) / TILE), math.floor((max(ys) + 90) / TILE) + 1)]
        if len(keys) >= SHAPE_MIN_TILES:
            shapes[a["id"]] = a
            for k in keys:
                tiles.setdefault(k, new_tile()).setdefault("shapes", []).append(a["id"])
        else:
            for k in keys:
                tiles.setdefault(k, new_tile())["areas"].append(a)
    for c in grid:
        tiles.setdefault(tile_key((c[0] + c[2]) / 2, (c[1] + c[3]) / 2), new_tile())["faa"].append(c)
    tdir = ROOT / "app" / "tiles"
    (tdir / "s").mkdir(parents=True, exist_ok=True)
    for old in list(tdir.glob("*.json")) + list((tdir / "s").glob("*.json")):
        old.unlink()
    meta_tiles, shape_sizes = {}, {}
    for k, t in tiles.items():
        blob = json.dumps(encode_tile(t), separators=(",", ":"), ensure_ascii=False)
        (tdir / f"{k}.json").write_text(blob)
        meta_tiles[k] = len(blob)
    for sid, a in shapes.items():
        blob = json.dumps(encode_tile({"areas": [a], "faa": []}), separators=(",", ":"), ensure_ascii=False)
        (tdir / "s" / f"{sid}.json").write_text(blob)
        shape_sizes[sid] = len(blob)

    # Search index: one entry per named unit (largest holding), with a point well inside it.
    best, extent = {}, {}  # extent: bounding box of all of that owner's holdings of the unit
    for a in areas:
        if not a["name"] or a["name"] == "Unnamed park" or a["kind"] == "launch_site":
            continue
        k = (a["name"], a["rule"])
        size = ring_area(max(a["outer"], key=ring_area))
        if k not in best or size > best[k][0]:
            best[k] = (size, a)
        b = ring_bbox([q for r in a["outer"] for q in r])
        u = extent.get(k)
        extent[k] = b if not u else (min(u[0], b[0]), min(u[1], b[1]), max(u[2], b[2]), max(u[3], b[3]))
    search = []
    county_ix = [(f["properties"]["BASENAME"], RingIndex(geojson_rings(f["geometry"])[0])) for f in county_feats]
    county_at = lambda pt: next((n for n, ix in county_ix if tuple(pt) in ix), "")
    named = {n for (n, _), (_, a) in best.items() if a["kind"] != "wilderness"}
    for (name, rid), (size, a) in sorted(best.items()):
        if a["kind"] == "wilderness" and name in named:
            continue  # the CPAD unit of the same name is already listed
        pt = label_point(max(a["outer"], key=ring_area), n=6) if size > 1e-6 else a["pt"]
        if any(inside(pt, h) for h in a["inner"]) or not any(inside(pt, r) for r in a["outer"]):
            pt = next((q for q in (interior_point(r) for r in a["outer"]) if not any(inside(q, h) for h in a["inner"])), a["pt"])
        place = a.get("county") or county_at(pt)  # always a county name (search results say "<X> County")
        search.append([name, round(pt[1], 5), round(pt[0], 5), rid, place, place_type(a), size, extent[(name, rid)]])
    search = merge_split_units(search)
    search_files = write_search(search, reg, budgets)

    # Only spots whose designated area is actually mapped (a drawn circle) are offered as places to fly.
    spots = sorted({a["rule"] for a in areas if a["kind"] == "launch_site"})
    used = {a["rule"] for a in areas} | set(spots)
    used = sorted(used | {rules[k]["derived_from"] for k in used if rules[k].get("derived_from")})  # copies need their base
    detail = {}  # rule id -> display text, shipped in app/rules-detail.json (loaded with the first tiles)
    tfr_area = [round(bbox[0] - 0.3, 2), round(bbox[1] - 0.3, 2), round(bbox[2] + 0.3, 2), round(bbox[3] + 0.3, 2)]
    ctext, cidx, cshipped = [], {}, []
    for c in cautions:  # 193 federal areas share 3 detail texts and 1 source URL: ship each string once
        c = dict(c)
        for f, short in (("detail", "dt"), ("source_url", "su")):
            if isinstance(c.get(f), str):
                v = c.pop(f)
                if v not in cidx:
                    cidx[v] = len(ctext); ctext.append(v)
                c[short] = cidx[v]
        cshipped.append(c)
    out = {
        "cautions": cshipped, "caution_text": ctext, "uncontrolled_airports": uncontrolled_apts, "rules": index_rules(rules, used, detail), "spots": spots,
        "games": json.load(open(ROOT / "data" / "games.json")) if (ROOT / "data" / "games.json").exists() else [],
        "counties": coverage,
        "meta": {"osm_fetched": "2026-10-31", "cpad": "2026a", "faa_effective": sorted(e for e in eff if e), "bbox": bbox,
                 "tile": TILE, "tiles": meta_tiles, "search": search_files, "tfr_area": tfr_area,
                 "region": {"id": reg["id"], "label": reg["label"], "long": reg["long"], "counties": len(reg["counties"])},
                 # Agency-wide researched rules and where they apply, so an "Unknown" answer can say "researched for X, not here".
                 "agency_rules": agency_rules_meta(by_agency, rules, reg)},
    }
    js = "window.MAP = " + json.dumps(out, separators=(",", ":")) + ";\n" + AUTO_EXPAND
    advisory_outlines = "outline"
    if len(js.encode()) / 1024 > REGIONS["budgets"]["index_max_kb"]:
        # Over the index cap: ship each advisory outline as its minimum-area rectangle (4 corners, padded 2 m), a superset
        # of the outline, so no advisory shrinks and none is dropped (Sinny, 2026-12-08). The tiles keep the full outline.
        for a in uncontrolled_apts:
            if a.get("outer"):
                a["outer"] = [min_rect(r) for r in a["outer"]]
                q = [v for r in a["outer"] for v in r] + ([[a["pt"][0], a["pt"][1]]] if a.get("pt") else [])
                a["bbox"] = [min(v[0] for v in q), min(v[1] for v in q), max(v[0] for v in q), max(v[1] for v in q)]
        out["uncontrolled_airports"] = uncontrolled_apts
        js = "window.MAP = " + json.dumps(out, separators=(",", ":")) + ";\n" + AUTO_EXPAND
        advisory_outlines = "rectangle"
    (ROOT / "app" / "map-data.js").write_text(js)
    # Change history is shown only in a tapped answer, so it ships with the display text (loaded with the first tiles).
    detail["_history"] = {k: v for k, v in rule_history().items() if k in used}
    (ROOT / "app" / "rules-detail.json").write_text(json.dumps(detail, separators=(",", ":"), ensure_ascii=False))
    # The TFR proxy filters the FAA feed to the same area (plus 0.3 degrees).
    (ROOT / "api" / "_area.json").write_text(json.dumps(tfr_area) + "\n")
    region_copy(reg, page_stats(cpad_feats, rules, areas, auto, reg))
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
    index_kb = (ROOT / "app" / "map-data.js").stat().st_size / 1024
    sizes = {
        "region": reg["id"], "counties": len(reg["counties"]), "cpad_holdings": len(cpad_feats), "areas": len(areas),
        "agencies": len({f["properties"]["AGNCY_NAME"] for f in cpad_feats}), "unresearched_agencies": len(auto),
        "wilderness_areas": sum(1 for a in areas if a["kind"] == "wilderness"), "osm_airports": len(airports), "osm_airports_file": apt_file,
        "uncontrolled_airports": len(uncontrolled_apts), "uncontrolled_from_faa_points": faa_pts, "uncontrolled_outline_plus_point": unioned, "advisory_outlines": advisory_outlines,
        "aerodrome_spot_conflicts": aerodrome_spot_conflicts, "faa_cells": len(grid), "cautions": len(cautions),
        "coverage": "union" if union else "per-county",
        "managed_by_inference": {st: sum(1 for a in areas if a["rule"] in derived and not rules[a["rule"]].get("over_from") and rules[a["rule"]]["takeoff_landing"] == st) for st in MANAGER_OK}, "overflight_from_manager": sum(1 for a in areas if rules.get(a["rule"], {}).get("over_from")), "tiles": len(meta_tiles), "tiles_total_kb": round(sum(meta_tiles.values()) / 1024),
        "tile_max_kb": round(max(meta_tiles.values()) / 1024), "shapes": len(shape_sizes), "shapes_total_kb": round(sum(shape_sizes.values()) / 1024),
        "shape_max_kb": round(max(shape_sizes.values(), default=0) / 1024), "index_kb": round(index_kb),
        "search": search_files, "search_entries": len(search), "areas_by_status": by_status, "nlcs_holdings": nlcs_holdings, "warnings": warnings,
        # Holdings that fell to the automatic Not verified answer although their agency has a researched agency-wide row
        # elsewhere (the row's scope stops short, e.g. an empty scope = the Bay, or ca-ex-bay with only unit rows in the Bay).
        "agency_rows_leave_auto": dict(sorted(Counter(a["owner"] for a in areas if a["rule"].startswith("auto-") and a["owner"] in by_agency).items())),
    }
    sizes |= coverage_stats(cpad_feats, rules, areas, auto)
    print(json.dumps(sizes))
    (ROOT / "data" / "weekly").mkdir(parents=True, exist_ok=True)
    (ROOT / "data" / "weekly" / "sizes.json").write_text(json.dumps(sizes, indent=1) + "\n")
    over = check_budgets(sizes, meta_tiles, shape_sizes, budgets)
    if over:
        raise SystemExit("Size budget exceeded (data/regions.json budgets):\n  " + "\n  ".join(over))


def check_budgets(sizes, meta_tiles, shape_sizes, b):
    over = []
    if max(meta_tiles.values(), default=0) / 1024 > b["tile_max_kb"]:  # exact size, not the rounded figure in sizes.json
        big = max(meta_tiles, key=meta_tiles.get)
        over.append(f"largest tile {big} is {sizes['tile_max_kb']} KB > {b['tile_max_kb']} KB")
    if max(shape_sizes.values(), default=0) / 1024 > b["shape_max_kb"]:
        over.append(f"largest shape {max(shape_sizes, key=shape_sizes.get)} is {sizes['shape_max_kb']} KB > {b['shape_max_kb']} KB")
    if (sizes["tiles_total_kb"] + sizes["shapes_total_kb"]) / 1024 > b["tiles_total_mb"]:
        over.append(f"tiles + shapes total {(sizes['tiles_total_kb'] + sizes['shapes_total_kb']) / 1024:.1f} MB > {b['tiles_total_mb']} MB")
    if sizes["tiles"] > b["tile_count"]:
        over.append(f"{sizes['tiles']} tiles > {b['tile_count']}")
    if sizes["index_kb"] > b["index_max_kb"]:
        over.append(f"map-data.js {sizes['index_kb']} KB > {b['index_max_kb']} KB")
    for f in sizes["search"]:
        gz = len(gzip.compress((ROOT / "app" / f).read_bytes(), 9)) / 1024
        if gz > b["search_gz_kb_per_file"]:
            over.append(f"{f} is {gz:.0f} KB gzipped > {b['search_gz_kb_per_file']} KB")
    return over


LEVEL_TYPE = {"Federal": "Federal land", "State": "State land", "County": "County land", "City": "City land",
              "Special District": "District land", "Non Profit": "Nonprofit land", "Joint": "Joint agency land",
              "Tribal": "Tribal land", "Home Owners Association": "HOA land", "Private": "Private land"}


def place_type(a):
    """Short land-type label for search results, from what CPAD says about the owner (never a guess at the rule)."""
    if a["kind"] == "wilderness":
        return "Wilderness"
    if a["kind"] != "park":
        return a["kind"].replace("_", " ").capitalize()
    return LEVEL_TYPE.get(a.get("level", ""), "Public land" if a.get("level") is not None else "Park")


SPLIT_GAP = 0.005  # degrees (~0.5 km): pieces this close are parts of one unit, not two parks that share a name


def merge_split_units(search):
    """CPAD splits one park across fee owners, so one unit can have several search entries (one per owner's rule).
    Same name, same county and touching (bounding boxes within SPLIT_GAP, chained) -> one entry at the largest piece,
    carrying the other pieces' rule ids so the app says when the rule varies by part. Same-named parks that don't
    touch stay separate. Entries out: [name, lat, lon, rid, place, type] (+ [other rule ids] when merged)."""
    near = lambda a, b: (a[0] - SPLIT_GAP <= b[2] and b[0] - SPLIT_GAP <= a[2] and
                         a[1] - SPLIT_GAP <= b[3] and b[1] - SPLIT_GAP <= a[3])
    groups = {}
    for e in search:
        groups.setdefault((e[0], e[4]), []).append(e)
    out = []
    for es in groups.values():
        left = sorted(es, key=lambda e: -e[6])
        while left:
            part, left = [left[0]], left[1:]
            grew = True
            while grew:
                grew = False
                for e in list(left):
                    if any(near(e[7], q[7]) for q in part):
                        part.append(e)
                        left.remove(e)
                        grew = True
            big = part[0]
            types = {e[5] for e in part}
            ent = big[:5] + [big[5] if len(types) == 1 else "Several owners"]
            others = sorted({e[3] for e in part} - {big[3]})
            if others:
                ent.append(others)
            out.append(ent)
    return sorted(out, key=lambda e: (e[0], e[4], e[1]))


def write_search(search, reg, budgets):
    """One search.json, or (if it would pass the gzip budget and the region defines groups) one file per county group."""
    sdir = ROOT / "app" / "search"
    for old in sdir.glob("*.json") if sdir.exists() else []:
        old.unlink()
    blob = json.dumps(search, separators=(",", ":")).encode()
    groups = reg.get("search_groups")
    if len(gzip.compress(blob, 9)) / 1024 <= budgets["search_gz_kb_per_file"] or not groups:
        (ROOT / "app" / "search.json").write_bytes(blob)
        return ["search.json"]
    (ROOT / "app" / "search.json").unlink(missing_ok=True)
    of = {c: g for g, cs in groups.items() for c in cs}
    by = {}
    for e in search:
        by.setdefault(of.get(e[4], "other"), []).append(e)
    sdir.mkdir(exist_ok=True)
    files = []
    for g, entries in sorted(by.items()):
        (sdir / f"{g}.json").write_text(json.dumps(entries, separators=(",", ":")))
        files.append(f"search/{g}.json")
    return files


def coverage_stats(cpad_feats, rules, areas, auto):
    """Counts for PR bodies: share of CPAD acreage whose rule is researched (cited), not an auto placeholder."""
    rid_of = {a["id"]: a["rule"] for a in areas}
    acres = lambda f: float(f["properties"].get("ACRES") or 0) or ring_area(max(geojson_rings(f["geometry"])[0], key=ring_area)) * 2.47e-4 * 111320 ** 2 * 0.79
    tot = res = det = 0.0
    for f in cpad_feats:
        ac = acres(f)
        tot += ac
        r = rules[rid_of[f"cpad-{f['properties']['HOLDING_ID']}"]]
        if r.get("auto") != "yes" and r.get("source_url") and r.get("verified_on"):
            res += ac
            if r.get("takeoff_landing") != "Not verified":
                det += ac  # cited and gives a definite answer (Prohibited / Permit needed / Permitted)
    researched = sorted({rules[rid_of[f"cpad-{f['properties']['HOLDING_ID']}"]]["landowner"] for f in cpad_feats
                         if rules[rid_of[f"cpad-{f['properties']['HOLDING_ID']}"]].get("auto") != "yes"})
    return {"cpad_acres": round(tot), "acres_with_researched_rule_pct": round(100 * res / tot, 1) if tot else 0,
            "acres_with_definite_cited_rule_pct": round(100 * det / tot, 1) if tot else 0,
            "agencies_with_researched_rule": len(researched)}


def page_stats(cpad_feats, rules, areas, auto, reg):
    """Numbers the About page quotes (between <!--stat:NAME-->...<!--/stat--> markers), so its copy never goes stale."""
    cov = coverage_stats(cpad_feats, rules, areas, auto)
    used = {a["rule"] for a in areas}
    dates = sorted(r["verified_on"] for k, r in rules.items() if k in used and r.get("verified_on") and r.get("auto") != "yes")
    fmt = lambda d: dt_date(d).strftime("%B %-d, %Y") if d else ""
    return {"researched_pct": f"{cov['acres_with_researched_rule_pct']:g}%", "definite_pct": f"{cov['acres_with_definite_cited_rule_pct']:g}%",
            "agencies": f"{cov['agencies_with_researched_rule']:,}", "counties": str(len(reg["counties"])),
            "wilderness": str(sum(1 for a in areas if a["kind"] == "wilderness")),
            "first_checked": fmt(dates[0] if dates else ""), "last_checked": fmt(dates[-1] if dates else ""),
            **area_verdict_stats(areas, rules)}


VERDICT_STATS = (("areas_prohibited", "Prohibited"), ("areas_permit", "Permit needed"), ("areas_permitted", "Permitted"),
                 ("areas_not_verified", "Not verified"))


def area_verdict_stats(areas, rules):
    """Mapped areas by takeoff verdict for the About page, counted exactly as sizes.json "areas_by_status" (one per area)."""
    n = {}
    for a in areas:
        st = rules[a["rule"]]["takeoff_landing"]
        n[st] = n.get(st, 0) + 1
    return {"areas_total": f"{len(areas):,}", **{k: f"{n.get(st, 0):,}" for k, st in VERDICT_STATS}}


def dt_date(s):
    import datetime
    return datetime.date.fromisoformat(s)


def region_copy(reg, stats=None):
    """Region name in the static pages, between <!--region-->...<!--/region--> markers (the app reads MAP.meta.region),
    and the About page's coverage numbers (<!--stat:NAME-->...<!--/stat-->)."""
    for name in ("index.html", "about.html"):
        p = ROOT / "app" / name
        s = p.read_text()
        s2 = re.sub(r"<!--region-->.*?<!--/region-->", f"<!--region-->{reg['label']}<!--/region-->", s)
        for k, v in (stats or {}).items():
            s2 = re.sub(rf"<!--stat:{k}-->.*?<!--/stat-->", lambda m, k=k, v=v: f"<!--stat:{k}-->{v}<!--/stat-->", s2)
        s2 = re.sub(r"<!--region-long-->.*?<!--/region-long-->", f"<!--region-long-->{reg['long']}<!--/region-long-->", s2)
        s2 = re.sub(r"(<title>Can I launch here\? ).*?( drone rules map)", lambda m: m.group(1) + reg["label"] + m.group(2), s2)
        if s2 != s:
            p.write_text(s2)


CLIP_MARGIN = 0.05  # degrees (~5 km) beyond the coverage box


def clip_ring(ring, box):
    """Sutherland-Hodgman clip of a closed ring [[lon, lat], ...] to box (w, s, e, n). Vertices inside are kept exactly."""
    w, s, e, n = box
    pts = ring[:-1] if len(ring) > 1 and ring[0] == ring[-1] else list(ring)
    edges = [(lambda p: p[0] >= w, lambda a, b: (w, a[1] + (b[1] - a[1]) * (w - a[0]) / (b[0] - a[0]))),
             (lambda p: p[0] <= e, lambda a, b: (e, a[1] + (b[1] - a[1]) * (e - a[0]) / (b[0] - a[0]))),
             (lambda p: p[1] >= s, lambda a, b: (a[0] + (b[0] - a[0]) * (s - a[1]) / (b[1] - a[1]), s)),
             (lambda p: p[1] <= n, lambda a, b: (a[0] + (b[0] - a[0]) * (n - a[1]) / (b[1] - a[1]), n))]
    if all(w <= x <= e and s <= y <= n for x, y in pts):
        return ring
    for inside, cross in edges:
        if not pts:
            break
        out, prev = [], pts[-1]
        for cur in pts:
            if inside(cur):
                if not inside(prev):
                    out.append(cross(prev, cur))
                out.append(cur)
            elif inside(prev):
                out.append(cross(prev, cur))
            prev = cur
        pts = out
    pts = [[round(x, 6), round(y, 6)] for x, y in pts]
    return pts + pts[:1] if pts else []


VESSEL_TOL = 0.002  # degrees


def is_vessel_waters(p):
    """The NSUFR record for military vessels in US territorial waters ('Airspace over waters from US shore to line (12NM)')."""
    return "territorial waters" in str(p.get("FAA_ID", "")).lower() or str(p.get("Airspace", "")).lower().startswith("airspace over waters")


def ring_bbox(r):
    xs, ys = zip(*r)
    return (min(xs), min(ys), max(xs), max(ys))


if __name__ == "__main__":
    main()
