"""Weekly maintenance job. Runs in GitHub Actions (.github/workflows/weekly.yml); safe to run locally.

  python3 -I scripts/weekly.py fetch        refresh data/raw/* and data/games.json from public sources
  python3 -I scripts/weekly.py check        re-check every rule's source page; update auto_* columns in rules.csv
  python3 -I scripts/weekly.py usage FILE   fold a usage/report export (from scripts/blob_pull.js) into the sheet + stats
  python3 -I scripts/weekly.py report       write data/weekly/<date>.md (the GitHub issue body) and guard.json

What it may change on its own: data/raw/*, data/games.json, and in rules.csv only the machine columns
(auto_checked_on, auto_status, source_hash, pilot_confirmed_on, pilot_reports). It never changes a rule's
takeoff_landing, quote, confidence or verified_on: those need a human or the review agent, via a pull request.
"""
import csv
import gzip
import datetime as dt
import hashlib
import html
import io
import json
import math
import os
import pathlib
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
STATE = ROOT / "data" / "weekly"
# Identify the client by its public site (no personal address in the code); WEEKLY_CONTACT, if set, is appended.
UA = "launch.natwong.dev weekly check (+https://launch.natwong.dev/about.html)" + (
    f" {os.environ['WEEKLY_CONTACT']}" if os.environ.get("WEEKLY_CONTACT") else "")
def today_pt(now=None):
    """Today's date in America/Los_Angeles. Research verified_on dates are Pacific; the Actions runner's clock is UTC, so
    a run at 05:48Z on 2026-12-08 stamped "2026-12-08" on checks made before research dated 2026-12-07 PT (later in real
    time). Machine dates (auto_checked_on, fetched_at) and the weekly file names use this, so dates compare correctly."""
    from zoneinfo import ZoneInfo
    now = now or dt.datetime.now(dt.timezone.utc)
    return now.astimezone(ZoneInfo("America/Los_Angeles")).date().isoformat()


TODAY = today_pt()
BBOX = "-122.24,37.33,-122.09,37.50"          # original Palo Alto prototype area (OSM park fallback)
REGIONS = json.loads((ROOT / "data" / "regions.json").read_text())  # coverage regions; "active" is what the site shows
MACHINE_COLS = ["auto_checked_on", "auto_status", "source_hash", "pilot_confirmed_on", "pilot_reports"]
# quote_url (human-set, optional): where the quoted text lives when it isn't on source_url (e.g. a council packet PDF).


# Time budget (weekly.yml gives the whole job 40 minutes; the statewide fetch alone ran past that on 2026-12-08). Each of
# fetch and check gets a budget; past it, remaining sources keep last week's committed data and are tried first next week.
FETCH_BUDGET_MIN = float(os.environ.get("FETCH_BUDGET_MIN", "18"))
CHECK_BUDGET_MIN = float(os.environ.get("CHECK_BUDGET_MIN", "6"))
_DEADLINE = None  # time.monotonic() value; None = no budget


class BudgetExceeded(BaseException):
    """Raised when the step's time budget runs out. A BaseException, so the per-source 'except Exception' fallbacks
    (first_working, all_sources) don't swallow it and burn more time on alternatives."""


def remaining():
    return None if _DEADLINE is None else _DEADLINE - time.monotonic()


def sleep(sec):
    rem = remaining()
    if rem is not None and rem <= sec:
        raise BudgetExceeded()
    time.sleep(sec)


def progress(*a):
    print("[weekly]", *a, file=sys.stderr, flush=True)


def get(url, data=None, timeout=90):
    rem = remaining()
    if rem is not None:
        if rem <= 1:
            raise BudgetExceeded()
        timeout = min(timeout, max(5, rem))
    req = urllib.request.Request(url, data=data, headers={"User-Agent": UA, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.headers.get("Content-Type", ""), r.read()


def arcgis_page(url, tries=5):
    """One ArcGIS query page. Hosted layers answer 'quota exceeded' as HTTP 429 or as a 200 with error code 429: back off
    (30, 60, 120, 240 s) and retry; any other ArcGIS error is raised at once."""
    for k in range(tries):
        try:
            page = json.loads(get(url, timeout=300)[2])
            code = (page.get("error") or {}).get("code") if isinstance(page, dict) else None
        except urllib.error.HTTPError as err:
            page, code = None, err.code
            if code != 429:
                raise
        if code == 429 and k < tries - 1:
            sleep(30 * 2 ** k)
            continue
        if page is None or "error" in page:
            raise RuntimeError(f"ArcGIS error: {(page or {}).get('error', code)}")
        return page
    raise RuntimeError("ArcGIS: still rate-limited (429) after retries")


def arcgis_all(base, where="1=1", bbox=None, fields="*", offset_deg=None, keep=None, page_size=2000, precision=5, pause=0.0):
    """Page through an ArcGIS layer and return one compact GeoJSON FeatureCollection. Follows exceededTransferLimit, so a
    server whose page limit is below page_size still returns everything."""
    feats, start = [], 0
    while True:
        q = {"where": where, "outFields": fields, "outSR": 4326, "f": "geojson", "resultOffset": start, "resultRecordCount": page_size,
             "geometryPrecision": precision}
        if bbox:
            q.update(geometry=bbox, geometryType="esriGeometryEnvelope", inSR=4326, spatialRel="esriSpatialRelIntersects")
        if offset_deg:
            q["maxAllowableOffset"] = offset_deg  # server-side simplification
        page = arcgis_page(f"{base}/query?{urllib.parse.urlencode(q)}")
        batch = page.get("features", [])
        for f in batch:
            if keep:
                f["properties"] = {k: f["properties"].get(k) for k in keep}
            f.pop("id", None)
        feats += batch
        more = page.get("exceededTransferLimit") or (page.get("properties") or {}).get("exceededTransferLimit")
        if not batch or (len(batch) < page_size and not more):
            break
        sleep(pause)  # spread pages out (hosted layers have per-minute quotas)
        start += len(batch)
    return json.dumps({"type": "FeatureCollection", "features": feats}, separators=(",", ":")).encode()


def first_working(*fns):
    """Try alternative sources in order; return the first non-empty result."""
    errs = []
    for fn in fns:
        try:
            blob = fn()
            if feature_count("", blob):
                return blob
            errs.append("empty")
        except Exception as e:  # noqa: BLE001
            errs.append(str(e)[:120])
    raise RuntimeError("all sources failed: " + " | ".join(errs))


def census_population():
    """2020 Census county populations for California, as {county basename: population}. No key needed.
    Census API first; if it doesn't answer with JSON, the TIGERweb Census 2020 'Counties' layer (POP100)."""
    def api():
        rows = json.loads(get("https://api.census.gov/data/2020/dec/pl?get=NAME,P1_001N&for=county:*&in=state:06")[2])
        head = rows[0]
        return {r[head.index("NAME")].replace(" County, California", ""): int(r[head.index("P1_001N")]) for r in rows[1:]}

    def tigerweb():
        base = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/tigerWMS_Census2020/MapServer"
        layers = json.loads(get(f"{base}?f=json")[2]).get("layers", [])
        lid = next(l["id"] for l in layers if l.get("name") == "Counties")
        q = urllib.parse.urlencode({"where": "STATE='06'", "outFields": "BASENAME,POP100", "returnGeometry": "false", "f": "json"})
        feats = json.loads(get(f"{base}/{lid}/query?{q}")[2])["features"]
        return {f["attributes"]["BASENAME"]: int(f["attributes"]["POP100"]) for f in feats}

    errs = []
    for fn in (api, tigerweb):
        try:
            pop = fn()
            if len(pop) >= 58:
                return json.dumps(pop, indent=0, sort_keys=True).encode()
            errs.append(f"{fn.__name__}: {len(pop)} counties")
        except Exception as e:  # noqa: BLE001
            errs.append(f"{fn.__name__}: {str(e)[:100]}")
    raise RuntimeError("population: " + " | ".join(errs))


OVERPASS_MIRRORS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter",
                    "https://overpass.private.coffee/api/interpreter"]


# OSM airport outlines for the big regions (NorCal, SoCal), fetched cell by cell and cached in git. One query per 1 x 1
# degree cell that holds an FAA airport reference point (about 80 statewide, vs 28 big tiles mostly over empty land and
# sea), so each query is small. A cell that fails keeps last week's copy; the source is assembled from every cached cell
# and is "partial" (never a hold) until all cells have been fetched once. The whole-region and 2-degree-tile queries
# failed every week from the Actions runners (2026-12-04 to 2026-12-08: 502s and non-JSON bodies).
AIRPORT_TILE_BUDGET_MIN = float(os.environ.get("AIRPORT_TILE_BUDGET_MIN", "5"))  # per region, inside FETCH_BUDGET_MIN
AIRPORT_TILE_REFRESH_DAYS = 6  # a cell fetched less than this long ago is not fetched again (re-runs stay cheap)
AIRPORT_QUERY = ('[out:json][timeout:60];(way["aeroway"="aerodrome"]({s},{w},{n},{e});'
                 'relation["aeroway"="aerodrome"]({s},{w},{n},{e}););out geom;')
FETCH_DETAIL = {}  # file name -> extra fields a source adds to its fetch.json entry (e.g. airport cells done)


def airport_cells(faa_points_file, edge=0.02):
    """1-degree cells (south, west) holding an FAA airport point, plus the neighbour when a point is within `edge` degrees
    of a cell side (an outline can straddle it)."""
    d = json.loads(read_raw(RAW / faa_points_file))
    cells = set()
    for f in d.get("features", []):
        g = f.get("geometry") or {}
        if g.get("type") != "Point":
            continue
        lon, lat = g["coordinates"][:2]
        for dy in (-edge, 0, edge):
            for dx in (-edge, 0, edge):
                cells.add((math.floor(lat + dy), math.floor(lon + dx)))
    return sorted(cells)


def overpass_one(body, tries=3):
    """One small Overpass query, trying the mirrors in turn. A body that isn't JSON (a mirror's error or rate-limit page)
    is a failed try; its first 80 bytes are logged so the cause can be seen."""
    errs = []
    for k in range(tries):
        url = OVERPASS_MIRRORS[k % len(OVERPASS_MIRRORS)]
        host = url.split("/")[2]
        try:
            raw = get(url, body, 120)[2]
            try:
                return json.loads(raw)
            except ValueError:
                errs.append(f"{host}: not JSON: {raw[:80]!r}")
        except BudgetExceeded:
            raise
        except Exception as err:  # noqa: BLE001
            errs.append(f"{host}: {str(err)[:80]}")
        if k < tries - 1:
            sleep(10 * (k + 1))
    raise RuntimeError(" | ".join(errs))


def fetch_airport_tiles(region, raw, today=None):
    """Refresh the oldest airport cells within AIRPORT_TILE_BUDGET_MIN, then assemble the region's airports file from all
    cached cells. Cells: data/raw/osm_airport_tiles/<region>/<south>_<west>.json.gz (elements only, so unchanged data stays
    byte-identical) and manifest.json (cell -> fetched_at)."""
    today = today or TODAY
    cache = RAW / "osm_airport_tiles" / region
    cache.mkdir(parents=True, exist_ok=True)
    cells = airport_cells(raw["faa_airports"])
    key = lambda c: f"{c[0]}_{c[1]}"
    mpath = cache / "manifest.json"
    manifest = json.loads(mpath.read_text()) if mpath.exists() else {}
    tile = lambda c: cache / f"{key(c)}.json.gz"
    age = lambda c: (dt.date.fromisoformat(today) - dt.date.fromisoformat(manifest[key(c)])).days if manifest.get(key(c)) and tile(c).exists() else None
    due = sorted((c for c in cells if age(c) is None or age(c) >= AIRPORT_TILE_REFRESH_DAYS), key=lambda c: manifest.get(key(c)) or "")
    stop = time.monotonic() + AIRPORT_TILE_BUDGET_MIN * 60
    fetched, errs = 0, []
    try:
        for c in due:
            if time.monotonic() >= stop:
                break
            s, w = c
            body = urllib.parse.urlencode({"data": AIRPORT_QUERY.format(s=s, w=w, n=s + 1, e=w + 1)}).encode()
            try:
                d = overpass_one(body)
            except BudgetExceeded:
                raise
            except Exception as e:  # noqa: BLE001 - this cell keeps last week's copy
                errs.append(f"{key(c)}: {str(e)[:160]}")
                continue
            els = sorted((el for el in d.get("elements", []) if el.get("type") in ("way", "relation")), key=lambda el: (el["type"], el["id"]))
            blob = gzip.compress(json.dumps({"elements": els}, separators=(",", ":"), sort_keys=True).encode(), 9, mtime=0)
            if not tile(c).exists() or tile(c).read_bytes() != blob:
                tile(c).write_bytes(blob)
            manifest[key(c)] = today
            fetched += 1
            sleep(2)  # be polite between queries
    except BudgetExceeded:
        pass  # the whole fetch step is out of time: assemble what is cached
    mpath.write_text(json.dumps(dict(sorted(manifest.items())), indent=0))
    seen, elements, have = set(), [], 0
    for c in cells:
        if not tile(c).exists():
            continue
        have += 1
        for el in json.loads(gzip.decompress(tile(c).read_bytes()))["elements"]:
            if (el["type"], el["id"]) not in seen:
                seen.add((el["type"], el["id"]))
                elements.append(el)
    detail = {"cells": f"{have}/{len(cells)}", "cells_fetched": fetched, "cells_failed": len(errs)}
    if errs:
        detail["cell_errors"] = errs[:5]
    FETCH_DETAIL[raw["airports"]] = detail
    if not have:
        raise RuntimeError(f"no airport cell cached yet (0/{len(cells)}): " + " | ".join(errs[:3]))
    if have < len(cells):
        detail["partial"] = True
    elements.sort(key=lambda el: (el["type"], el["id"]))
    return json.dumps({"elements": elements}, separators=(",", ":")).encode()


def all_sources(urls, bbox):
    """Union of several Wilderness layers (one agency's layer can miss the others' Wilderness); fails only if none answers."""
    feats, errs = [], []
    for i, u in enumerate(urls):
        try:
            got = json.loads(arcgis_all(u, bbox=bbox, offset_deg=0.00004, page_size=500))["features"]
            for f in got:
                f["properties"]["_src"] = i  # the build keeps a Wilderness from the first layer that has it
            feats += got
        except Exception as e:  # noqa: BLE001
            errs.append(f"{u.split('/services/')[-1]}: {str(e)[:100]}")
    if not feats:
        raise RuntimeError("no Wilderness source answered: " + " | ".join(errs))
    return json.dumps({"type": "FeatureCollection", "features": feats}, separators=(",", ":")).encode()


def arcgis(base, bbox, fields="*"):
    q = urllib.parse.urlencode({"where": "1=1", "geometry": bbox, "geometryType": "esriGeometryEnvelope", "inSR": 4326,
                                "spatialRel": "esriSpatialRelIntersects", "outSR": 4326, "outFields": fields,
                                "f": "geojson", "resultRecordCount": 2000})
    return get(f"{base}/query?{q}")[2]


# ---------------------------------------------------------------- fetch
OVERPASS_MAIN = """[out:json][timeout:90];
(
  way["leisure"~"^(park|nature_reserve|dog_park)$"](37.33,-122.24,37.50,-122.09);
  relation["leisure"~"^(park|nature_reserve)$"](37.33,-122.24,37.50,-122.09);
  way["boundary"="protected_area"](37.33,-122.24,37.50,-122.09);
  relation["boundary"="protected_area"](37.33,-122.24,37.50,-122.09);
  way["amenity"="university"](37.33,-122.24,37.50,-122.09);
  relation["amenity"="university"](37.33,-122.24,37.50,-122.09);
  way["aeroway"="aerodrome"](37.33,-122.24,37.50,-122.09);
  relation["boundary"="administrative"]["admin_level"="8"](37.33,-122.24,37.50,-122.09);
);
out geom;"""

SOURCES = {
    # Through the mirror rotation (overpass_one): a single overpass-api.de 502 held the 2026-12-08 deploy.
    "osm_paloalto.json": lambda: json.dumps(overpass_one(urllib.parse.urlencode({"data": OVERPASS_MAIN}).encode()), separators=(",", ":")).encode(),
    "cpad_holdings.geojson": lambda: arcgis("https://gis.cnra.ca.gov/arcgis/rest/services/Boundaries/CPAD_AgencyLevel/MapServer/0", BBOX,
                                            "HOLDING_ID,UNIT_ID,UNIT_NAME,AGNCY_NAME,AGNCY_LEV,MNG_AGNCY,ACCESS_TYP,SITE_NAME,PARK_URL,CITY,COUNTY,ACRES"),
    "stanford_lands.geojson": lambda: get("https://services2.arcgis.com/tcv2cMrq63AgvbHF/arcgis/rest/services/Stanford_Data_Layers/FeatureServer/1/query?where=1%3D1&outFields=*&outSR=4326&f=geojson")[2],
    "faa_uasfm.geojson": lambda: arcgis("https://services6.arcgis.com/ssFJjBXIUyZDrSYZ/arcgis/rest/services/FAA_UAS_FacilityMap_Data/FeatureServer/0", BBOX),
    "faa_nsufr.geojson": lambda: arcgis("https://services6.arcgis.com/ssFJjBXIUyZDrSYZ/arcgis/rest/services/DoD_Mar_13/FeatureServer/0", "-122.35,37.30,-121.95,37.55"),
    "faa_fria.geojson": lambda: arcgis("https://services6.arcgis.com/ssFJjBXIUyZDrSYZ/arcgis/rest/services/FAA_Recognized_Identification_Areas/FeatureServer/0", "-122.8,37.0,-121.5,38.0"),
}
CPAD = "https://gis.cnra.ca.gov/arcgis/rest/services/Boundaries/CPAD_AgencyLevel/MapServer/0"
# MNG_AGNCY: the managing agency, when it differs from the owner (e.g. DWR land operated by State Parks).
CPAD_FIELDS = ["HOLDING_ID", "UNIT_ID", "UNIT_NAME", "AGNCY_NAME", "AGNCY_LEV", "MNG_AGNCY", "ACCESS_TYP", "CITY", "COUNTY", "ACRES"]
FAA_GRID = "https://services6.arcgis.com/ssFJjBXIUyZDrSYZ/arcgis/rest/services/FAA_UAS_FacilityMap_Data/FeatureServer/0"
NSUFR = "https://services6.arcgis.com/ssFJjBXIUyZDrSYZ/arcgis/rest/services/DoD_Mar_13/FeatureServer/0"
TIGER_COUNTIES = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/State_County/MapServer/1"
# FAA airports (ADDS, same ArcGIS org as the UASFM grid, which answers from Actions). Points with type and use; the build
# uses them for the uncontrolled-airport advisory where no OSM airport outline is available. First one that answers wins.
FAA_AIRPORT_SOURCES = [
    "https://services6.arcgis.com/ssFJjBXIUyZDrSYZ/arcgis/rest/services/US_Airport/FeatureServer/0",
    "https://services6.arcgis.com/ssFJjBXIUyZDrSYZ/arcgis/rest/services/Airports/FeatureServer/0",
]
# Federal Wilderness boundaries. USFS EDW has Forest Service-managed Wilderness only (50 in NorCal, 2026-12-04); the
# wilderness.net layer covers all agencies. Both are fetched and combined; the build dedupes by name.
WILDERNESS_SOURCES = [
    "https://apps.fs.usda.gov/arcx/rest/services/EDW/EDW_Wilderness_01/MapServer/0",
    "https://services1.arcgis.com/ERdCHt0sNM6dENSD/arcgis/rest/services/Wilderness_Areas_in_the_United_States/FeatureServer/0",
]


# BLM California National Landscape Conservation System areas (national monuments, NCAs, national scenic areas). Only the
# named areas some rule in rules.csv is about are fetched (build_map.py NLCS_UNITS maps each to that rule's unit name).
# Layer found by the wave-3 research run (research/norcal_wave3-summary.md, target 2).
NLCS = "https://gis.blm.gov/caarcgis/rest/services/NCL/BLM_CA_National_Monuments_Other/FeatureServer/0"
NLCS_NAMES = ["Alabama Hills National Scenic Area"]


def region_sources(name=None):
    """Raw inputs for one coverage region (data/regions.json): file name -> fetch function. Adding counties there adds data here.
    A composite region (ca = norcal + socal, "compose") fetches its parts' files; the build merges them."""
    reg = REGIONS["regions"][name or REGIONS["active"]]
    if reg.get("compose"):
        out = {}
        for part in reg["compose"]:
            out.update(region_sources(part))
        return out
    raw, counties = reg["raw"], reg["counties"]
    w, s, e, n = reg["bbox"]
    bbox = f"{w},{s},{e},{n}"
    in_list = ",".join(f"'{c}'" for c in counties)
    big = name == "norcal" or len(counties) > 9   # full-detail county outlines (edge-matched, so their union is exact)
    out = {
        raw["cpad"]: lambda: arcgis_all(CPAD, where=f"COUNTY IN ({in_list})", offset_deg=0.00004, fields=",".join(CPAD_FIELDS),
                                        keep=CPAD_FIELDS, page_size=1000 if big else 2000),
        raw["faa"]: lambda: arcgis_all(FAA_GRID, bbox=bbox,
                                       keep=["CEILING", "MAP_EFF"] + [f"APT{i}_FAAID" for i in range(1, 6)] + [f"AIRSPACE_{i}" for i in range(1, 6)]),
        raw["nsufr"]: lambda: arcgis_all(NSUFR, bbox=bbox),
        raw["airports"]: (lambda: get("https://overpass-api.de/api/interpreter", urllib.parse.urlencode({"data":
            f'[out:json][timeout:240];(way["aeroway"="aerodrome"]({s},{w},{n},{e});relation["aeroway"="aerodrome"]({s},{w},{n},{e}););out geom;'}).encode(), 300)[2])
            if not big else (lambda: fetch_airport_tiles(name or REGIONS["active"], raw)),
        raw["counties"]: lambda: arcgis_all(TIGER_COUNTIES, where=f"STATE='06' AND BASENAME IN ({in_list})", fields="BASENAME", keep=["BASENAME"],
                                            offset_deg=None if big else 0.0002, page_size=100),
    }
    if raw.get("faa_airports"):
        out[raw["faa_airports"]] = lambda: first_working(*[lambda u=u: arcgis_all(u, bbox=bbox, page_size=500, pause=3) for u in FAA_AIRPORT_SOURCES])
    if raw.get("wilderness"):
        out[raw["wilderness"]] = lambda: all_sources(WILDERNESS_SOURCES, bbox)
    if raw.get("population"):
        out[raw["population"]] = census_population
    if raw.get("nlcs"):
        names = ",".join("'" + n.replace("'", "''") + "'" for n in NLCS_NAMES)
        out[raw["nlcs"]] = lambda: arcgis_all(NLCS, where=f"NLCS_NAME IN ({names})", fields="NLCS_NAME,NLCS_TYPE,NLCS_ID",
                                              keep=["NLCS_NAME", "NLCS_TYPE", "NLCS_ID"], offset_deg=0.00004, page_size=100)
    return out


def feature_count(name, blob):
    d = json.loads(blob)
    if isinstance(d, dict) and not ("features" in d or "elements" in d):
        return len(d)  # e.g. county_pop.json
    return len(d.get("features", d.get("elements", [])))


def read_raw(path):
    """Uncompressed bytes of a data/raw file (.gz files are stored gzipped: CPAD and the FAA grid get big statewide)."""
    b = path.read_bytes()
    return gzip.decompress(b) if path.name.endswith(".gz") else b


def fetch(args=()):
    """weekly.py fetch [--region NAME] [--only file1,file2] [--no-legacy]: refresh the region's raw inputs (default: the active
    region) plus, unless --no-legacy, the Palo Alto/Stanford inputs and the Stanford game schedule."""
    args = list(args)
    name = args[args.index("--region") + 1] if "--region" in args else REGIONS["active"]
    only = set(args[args.index("--only") + 1].split(",")) if "--only" in args else None
    sources = ({} if "--no-legacy" in args else dict(SOURCES)) | region_sources(name)
    optional_names = set()
    for part in REGIONS["regions"][name].get("compose") or [name]:
        rraw = REGIONS["regions"][part]["raw"]
        if rraw.get("airports_fallback") and (RAW / rraw["airports_fallback"]).exists():
            optional_names.add(rraw["airports"])
        if rraw.get("nlcs"):
            optional_names.add(rraw["nlcs"])  # the build runs without it (the area keeps its agency-wide rule), so it never holds a deploy
        # regions.json raw "optional": inputs the build can do without (e.g. OSM airport outlines, where FAA airport points
        # still give the advisories). A failed fetch keeps whatever file is there and is reported, but never holds the deploy.
        optional_names |= set(rraw.get("optional", []))
    # regions.json "prefetch": other regions' inputs fetched alongside (e.g. socal while norcal is active), so a new region's
    # data arrives through the existing jobs before it goes live. They never hold the active region's deploy.
    for extra in ([] if only else REGIONS.get("prefetch", [])):
        if extra != name:
            pre = region_sources(extra)
            optional_names |= set(pre) - set(sources)
            sources = sources | pre
    global _DEADLINE
    budget = float(args[args.index("--budget-min") + 1]) if "--budget-min" in args else FETCH_BUDGET_MIN
    _DEADLINE = time.monotonic() + budget * 60 if budget > 0 else None
    prev = json.loads((STATE / "fetch.json").read_text()) if (STATE / "fetch.json").exists() else {}
    last = lambda n: (prev.get(n) or {}).get("fetched_at", "")
    # Least recently fetched first (never-recorded first), so a source the budget skipped goes to the front next week.
    order = sorted(sources, key=lambda n: last(n))
    results, t0 = {}, time.monotonic()
    for name in order:
        fn = sources[name]
        if only and name not in only:
            continue
        path = RAW / name
        old = feature_count(name, read_raw(path)) if path.exists() else 0
        ts = time.monotonic()
        if remaining() is not None and remaining() <= 0:
            results[name] = {"status": "skipped-budget", "old": old, "fetched_at": last(name)}
            progress(f"fetch {name}: skipped (budget {budget:g} min used)")
            continue
        try:
            blob = fn()
            new = feature_count(name, blob)
            # Don't replace good data with an empty or truncated response.
            if new == 0 or (old and new < old * 0.8):
                results[name] = {"status": "kept-old", "old": old, "new": new, "fetched_at": last(name)}
                progress(f"fetch {name}: kept-old ({old} -> {new}) in {time.monotonic() - ts:.0f} s")
                continue
            if name.startswith("osm"):
                d = json.loads(blob)
                d.pop("osm3s", None)  # drop the per-request timestamp so unchanged data stays byte-identical
                blob = json.dumps(d, separators=(",", ":")).encode()
            changed = not path.exists() or hashlib.sha256(blob).hexdigest() != hashlib.sha256(read_raw(path)).hexdigest()
            if changed:  # unchanged files are not rewritten, so git sees no change
                path.write_bytes(gzip.compress(blob, 9, mtime=0) if name.endswith(".gz") else blob)
            detail = FETCH_DETAIL.pop(name, {})
            status = "partial" if detail.pop("partial", False) else "updated" if changed else "unchanged"
            results[name] = {"status": status, "old": old, "new": new, "bytes": len(blob), "fetched_at": TODAY, **detail}
            progress(f"fetch {name}: {results[name]['status']} ({new} features) in {time.monotonic() - ts:.0f} s")
        except BudgetExceeded:
            # Ran out of time mid-source: the committed file stays as it is (same data as last week), not an error.
            results[name] = {"status": "skipped-budget", "old": old, "fetched_at": last(name)}
            progress(f"fetch {name}: stopped at the budget after {time.monotonic() - ts:.0f} s; keeps last week's data")
        except Exception as e:  # noqa: BLE001 - one bad source must not stop the rest
            # A source with a committed fallback (NorCal OSM airports -> the Bay file) is reported but doesn't hold the deploy.
            optional = name in optional_names
            results[name] = {"status": "error-optional" if optional else "error", "error": str(e)[:200], "old": old, "fetched_at": last(name),
                             **FETCH_DETAIL.pop(name, {})}
            progress(f"fetch {name}: {results[name]['status']} in {time.monotonic() - ts:.0f} s: {str(e)[:120]}")
    _DEADLINE = None
    if "--no-legacy" not in args and not only:
        results["games.json"] = fetch_games()
    progress(f"fetch done in {time.monotonic() - t0:.0f} s (budget {budget:g} min)")
    STATE.mkdir(parents=True, exist_ok=True)
    (STATE / "fetch.json").write_text(json.dumps(results, indent=1))
    print(json.dumps(results, indent=1))


GAMES = ROOT / "data" / "games.json"
# Months with Stanford home games (late Aug to late Nov). Outside them an empty schedule is the off-season; inside them it
# could be a broken parse, so it still holds the deploy. A hold from Aug 1 also gives warning before a late-Aug opener.
SEASON_MONTHS = (8, 9, 10, 11)


def fetch_games(now=None):
    """Stanford home games (stadium TFR) from the official schedule page's structured data (gostanford.com).
    Kickoff times are usually set ~12 days out, so later games are marked tbd (the app treats the whole day as restricted).
    Statuses: updated; off-season (no games found, the kept file has no future games, and it's Dec-Jul: doesn't hold the
    deploy); kept-old (no games found otherwise: holds); error (holds)."""
    try:
        page = get("https://gostanford.com/sports/football/schedule")[2].decode("utf-8", "replace")
        graph = []
        for block in re.findall(r"<script[^>]*ld\+json[^>]*>(.*?)</script>", page, re.S):
            d = json.loads(block)
            graph += d.get("@graph", []) if isinstance(d, dict) else d
        now = now or dt.datetime.now(dt.timezone.utc)
        games = []
        for e in graph:
            loc = e.get("location") or {}
            loc = loc.get("name", "") if isinstance(loc, dict) else str(loc)
            if "Event" not in str(e.get("@type")) or not e.get("startDate") or "Stanford, CA" not in loc:
                continue
            k = dt.datetime.fromisoformat(e["startDate"].replace("Z", "+00:00"))
            games.append({"name": e.get("name", "Stanford home game"), "kickoff": k.isoformat(), "tbd": (k - now).days > 12})
        games = sorted({g["kickoff"]: g for g in games}.values(), key=lambda g: g["kickoff"])
        if not games:
            kept = json.loads(GAMES.read_text()) if GAMES.exists() else []
            future = [g for g in kept if dt.datetime.fromisoformat(g["kickoff"]) > now]
            if not future and now.month not in SEASON_MONTHS:
                return {"status": "off-season", "old": len(kept), "new": 0}
            return {"status": "kept-old", "old": len(kept), "new": 0, "future_kept": len(future)}
        GAMES.write_text(json.dumps(games, indent=1))
        return {"status": "updated", "new": len(games), "source": "gostanford.com"}
    except Exception as e:  # noqa: BLE001
        return {"status": "error", "error": str(e)[:200]}


# ---------------------------------------------------------------- check sources
def page_text(ctype, body):
    if "pdf" in ctype or body[:4] == b"%PDF":
        try:
            from pypdf import PdfReader  # installed in CI; optional locally
        except ImportError:
            return None
        return " ".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(body)).pages)
    t = body.decode("utf-8", "replace")
    t = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", t)
    return html.unescape(re.sub(r"<[^>]+>", " ", t))


def norm(s):
    s = s.lower().replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def quote_found(quote, text):
    """Every fragment of the quote (split on '...') must appear in the page text. Scanned PDFs often lose or add spaces
    between words ('ofany', 'sk ate'), so a fragment also counts when it matches with all spaces removed; the fragment
    still has to appear whole and in order, so nothing looser than the words themselves is accepted."""
    parts = [norm(p) for p in re.split(r"\.\.\.|…", quote) if norm(p)]
    t = norm(text)
    t0 = t.replace(" ", "")
    return bool(parts) and all(p in t or p.replace(" ", "") in t0 for p in parts)


# Document-viewer pages (Laserfiche WebLink, Granicus, CivicPlus AgendaCenter) usually serve a viewer shell, not the
# document's text: 0 of 10 Laserfiche quotes ever matched (2026-12-08). A quote not found there is "unreadable", not
# "missing-quote"; like every status but "match", it never extends a rule's freshness.
VIEWER_RE = re.compile(r"DocView\.aspx|/WebLink/|MetaViewer\.php|DocumentViewer\.php|AgendaCenter/ViewFile", re.I)


def quote_status(r, text, url, h):
    """Status of a row with a quote. "page-edited": the quote is still there but the page changed since the last check, so
    the edit may postdate verified_on; it does not extend freshness, and stays until the row is re-verified (verified_on
    later than the check that saw the edit). Only "match" (quote there, page unchanged or re-verified since) extends."""
    if not quote_found(r["quote"], text):
        return "unreadable" if VIEWER_RE.search(url) else "missing-quote"
    prev, last = r.get("source_hash") or "", r.get("auto_checked_on") or ""
    if prev and prev != h:
        return "page-edited"
    if r.get("auto_status") == "page-edited" and (r.get("verified_on") or "") <= last:
        return "page-edited-pending"
    return "match"


def check():
    path = ROOT / "data" / "rules.csv"
    rows = list(csv.DictReader(open(path, newline="")))
    cols = list(rows[0].keys()) + [c for c in MACHINE_COLS if c not in rows[0]]
    global _DEADLINE
    _DEADLINE = time.monotonic() + CHECK_BUDGET_MIN * 60 if CHECK_BUDGET_MIN > 0 else None
    t0 = time.monotonic()
    cache, out = {}, []
    for r in rows:
        for c in MACHINE_COLS:
            r.setdefault(c, "")
    # Oldest automated check first, so rows the budget didn't reach are checked first next week. Rows not reached keep
    # their machine columns unchanged (their freshness is never extended without a check).
    for r in sorted(rows, key=lambda r: r.get("auto_checked_on") or ""):
        url = r.get("quote_url") or r.get("source_url", "")
        if not url.startswith("http"):
            continue
        if url not in cache and remaining() is not None and remaining() <= 0:
            out.append((r["id"], "not-checked", url))
            continue
        if url not in cache:
            try:
                status, ctype, body = get(url, timeout=60)
                text = page_text(ctype, body)
                cache[url] = ("ok", text) if text is not None else ("error", None)
            except urllib.error.HTTPError as e:
                cache[url] = ("blocked" if e.code in (401, 403, 429, 503) else "error", None)
            except BudgetExceeded:
                out.append((r["id"], "not-checked", url))
                continue
            except Exception:  # noqa: BLE001
                cache[url] = ("error", None)
        kind, text = cache[url]
        if kind != "ok":
            r["auto_status"], r["auto_checked_on"] = kind, TODAY
            out.append((r["id"], kind, url))
            continue
        h = hashlib.sha256(norm(text).encode()).hexdigest()[:16]
        prev = r["source_hash"]
        if r.get("quote"):
            status = quote_status(r, text, url, h)
        else:
            status = "baseline" if not prev else "unchanged" if prev == h else "changed"
        # "page-edited-pending" (an earlier edit, not yet re-verified) is stored as page-edited; the review list shows only
        # new edits, and the report counts the pending ones.
        r.update(auto_status="page-edited" if status == "page-edited-pending" else status, auto_checked_on=TODAY, source_hash=h)
        out.append((r["id"], status, url))
    _DEADLINE = None
    progress(f"check done in {time.monotonic() - t0:.0f} s: {len(cache)} pages, "
             f"{sum(1 for o in out if o[1] == 'not-checked')} rows not reached (budget {CHECK_BUDGET_MIN:g} min)")
    w = csv.DictWriter(open(path, "w", newline=""), fieldnames=cols)
    w.writeheader()
    w.writerows(rows)
    STATE.mkdir(parents=True, exist_ok=True)
    (STATE / "check.json").write_text(json.dumps(out, indent=1))
    for row in out:
        print(*row, sep=" | ")


# ---------------------------------------------------------------- usage + reports
def usage(export_file):
    """export_file: JSON from scripts/blob_pull.js: {"events": [batch...], "reports": [record...]}"""
    data = json.loads(pathlib.Path(export_file).read_text())
    batches, reports = data.get("events", []), data.get("reports", [])
    events = [dict(e, device=b.get("device"), session=b.get("session")) for b in batches for e in b.get("events", [])]
    hist_path = STATE / "devices.json"
    seen = set(json.loads(hist_path.read_text())) if hist_path.exists() else set()
    # Only salted hashes of the random device ids are kept (to count returning devices), never the ids themselves.
    devices = {hashlib.sha256(("drone-rules:" + e["device"]).encode()).hexdigest()[:12] for e in events if e.get("device")}
    count = lambda k: sum(1 for e in events if e["event"] == k)
    top = {}
    for e in events:
        if e["event"] == "check" and e.get("area"):
            top[e["area"]] = top.get(e["area"], 0) + 1
    stats = {
        "week_ending": TODAY, "sessions": len({e["session"] for e in events if e.get("session")}),
        "devices": len(devices), "returning_devices": len(devices & seen), "new_devices": len(devices - seen),
        "checks": count("check"), "plans": count("plan"), "cards": count("card"), "spot_clicks": count("spot"),
        "directions": count("directions"), "searches": count("search"), "shares": count("share"),
        "finder_opens": count("finder"), "ask_landowner": count("ask"), "permission_mode": count("permission"),
        "verdicts": {v: sum(1 for e in events if e["event"] == "check" and e.get("verdict") == v) for v in ("no", "unk", "cond", "yes")},
        "pilot_types": {p: sum(1 for e in events if e.get("pilot") == p) for p in ("rec", "107")},
        "top_areas": sorted(top.items(), key=lambda x: -x[1])[:10], "reports": len(reports),
    }
    hist_path.write_text(json.dumps(sorted(seen | devices)))
    (STATE / f"usage-{TODAY}.json").write_text(json.dumps(stats, indent=1))

    # Pilot reports: "flew with no issue" confirms the rule row; everything else goes to the review queue.
    path = ROOT / "data" / "rules.csv"
    rows = list(csv.DictReader(open(path, newline="")))
    cols = list(rows[0].keys()) + [c for c in MACHINE_COLS if c not in rows[0]]
    by_id = {r["id"]: r for r in rows}
    review = []
    for rep in reports:
        r = by_id.get(rep.get("rule", ""))
        day = dt.datetime.fromtimestamp(rep.get("t", 0) / 1000, dt.timezone.utc).date().isoformat()
        if r is not None:
            r["pilot_reports"] = str(int(r.get("pilot_reports") or 0) + 1)
            if rep.get("kind") == "I flew here with no issue":
                r["pilot_confirmed_on"] = max(r.get("pilot_confirmed_on") or "", day)
        if rep.get("kind") != "I flew here with no issue":
            review.append({k: rep.get(k) for k in ("kind", "details", "area", "area_id", "rule", "app_said", "lat", "lon", "pilot")}
                          | {"date": day, "has_contact": bool(rep.get("contact"))})
    w = csv.DictWriter(open(path, "w", newline=""), fieldnames=cols)
    w.writeheader()
    w.writerows(rows)
    (STATE / "review.json").write_text(json.dumps(review, indent=1))
    print(json.dumps(stats, indent=1))


# ---------------------------------------------------------------- report
EXPIRE_DAYS = 180   # same as app/route-core.js: a rule not re-checked for this long is shown as Not verified
RECHECK_DAYS = 45   # report rules whose definite answer would lapse within this many days


def last_checked(r):
    """Same as route-core.js lastChecked: verified_on, or the automated check date when the quote was still on the page."""
    return max([d for d in (r.get("verified_on"), r.get("auto_checked_on") if r.get("auto_status") == "match" else "") if d] or [""])


def freshness(rows, today=None):
    """Rules whose answer depends on staying fresh (a definite, not-low-confidence takeoff or overflight answer), with the
    date that answer lapses to Not verified. Writes data/weekly/freshness.json; report() summarises it."""
    today = today or dt.date.fromisoformat(TODAY)
    out = []
    for r in rows:
        definite = r.get("takeoff_landing") in ("Prohibited", "Permit needed", "Permitted") or r.get("overflight") == "Not restricted"
        if not definite or r.get("confidence") == "low":
            continue
        lc = last_checked(r)
        if not lc:
            out.append({"id": r["id"], "last_checked": "", "lapses_on": "", "days_left": -1, "status": r.get("takeoff_landing")})
            continue
        lapse = dt.date.fromisoformat(lc) + dt.timedelta(days=EXPIRE_DAYS)
        out.append({"id": r["id"], "last_checked": lc, "lapses_on": lapse.isoformat(), "days_left": (lapse - today).days,
                    "status": r.get("takeoff_landing"), "auto_status": r.get("auto_status") or ""})
    out.sort(key=lambda x: (x["days_left"], x["id"]))
    return out


def report():
    load = lambda n, d: json.loads((STATE / n).read_text()) if (STATE / n).exists() else d
    fetch_r, check_r, review = load("fetch.json", {}), load("check.json", []), load("review.json", [])
    usage_files = sorted(STATE.glob("usage-*.json"))
    stats = json.loads(usage_files[-1].read_text()) if usage_files else None
    needs = [c for c in check_r if c[1] in ("missing-quote", "changed", "page-edited", "page-edited-quote-still-present")]
    blocked = [c for c in check_r if c[1] in ("blocked", "error", "unreadable")]
    fetch_bad = {k: v for k, v in fetch_r.items() if v.get("status") in ("error", "kept-old")}
    # New OSM aerodrome outlines over a Permitted / Permit-needed spot: left out of the map until a reviewer signs off
    # (data/research/overrides.json "aerodrome_spot"), so they don't hold the deploy, but they need eyes.
    apt_spot = load("sizes.json", {}).get("aerodrome_spot_conflicts", [])
    # Guard: auto-deploy only when nothing needs human eyes on the data itself.
    # "date" is the report's file name (data/weekly/<date>.md). weekly.yml reads it from here for the commit message, held
    # branch and PR/issue body instead of recomputing it, so a run that crosses Pacific midnight still finds the file.
    guard = {"date": TODAY, "auto_deploy": not fetch_bad, "review_needed": bool(needs or review or apt_spot), "reasons": list(fetch_bad)}
    (STATE / "guard.json").write_text(json.dumps(guard))
    L = [f"# Weekly check, {TODAY}", "",
         f"**Auto-deploy:** {'yes' if guard['auto_deploy'] else 'held: ' + ', '.join(guard['reasons'])}  ",
         f"**Needs review:** {len(needs)} source changes, {len(review)} pilot reports", "", "## Data sources"]
    L += [f"- `{k}`: {v.get('status')} ({v.get('old', '?')} -> {v.get('new', '?')}){' ' + v['error'] if v.get('error') else ''}"
          + (f" (airport cells {v['cells']}, {v.get('cells_fetched', 0)} fetched, {v.get('cells_failed', 0)} failed)" if v.get("cells") else "")
          + (f" (time budget; last fetched {v.get('fetched_at') or 'before Dec 2026'}; tried first next week)" if v.get("status") == "skipped-budget" else "")
          for k, v in fetch_r.items()]
    if apt_spot:
        L += ["", "### Review: new airport outline over a spot (outline left out until signed off)"]
        L += [f"- [ ] `{c['aerodrome']}` {c['name']} overlaps spot `{c['spot']}` ({c['spot_status']}); OSM tags {c.get('aeroway_tags', {})}. "
              "Sign off in data/research/overrides.json aerodrome_spot: draw (real airport) or exclude (e.g. a model field tagged as an aerodrome)."
              for c in apt_spot]
    L += ["", "## Rule sources"]
    counts = {}
    for c in check_r:
        counts[c[1]] = counts.get(c[1], 0) + 1
    L += [f"- {k}: {v}" for k, v in sorted(counts.items())]
    if needs:
        L += ["", "### Review: source changed or quote missing"] + [f"- [ ] `{c[0]}` {c[1]}: {c[2]}" for c in needs]
    if blocked:
        L += ["", "<details><summary>Sources the automated check can't read (blocked, failed, or a document viewer)</summary>", ""] + [f"- `{c[0]}`: {c[2]}" for c in blocked] + ["", "</details>"]
    rows = list(csv.DictReader(open(ROOT / "data" / "rules.csv", newline="")))
    fresh = freshness(rows)
    (STATE / "freshness.json").write_text(json.dumps(fresh, indent=1))
    lapsed = [x for x in fresh if x["days_left"] < 0]
    soon = [x for x in fresh if 0 <= x["days_left"] <= RECHECK_DAYS]
    next_lapse = next((x["lapses_on"] for x in fresh if x["days_left"] >= 0), "none")
    L += ["", "## Freshness", f"- {len(fresh)} rules give a definite answer; it lapses to Not verified {EXPIRE_DAYS} days after the last check.",
          f"- Already lapsed: {len(lapsed)}. Lapsing within {RECHECK_DAYS} days: {len(soon)}. Next lapse: {next_lapse}."]
    if lapsed or soon:
        L += ["", "### Re-check (oldest first)"] + [
            f"- [ ] `{x['id']}` ({x['status']}): last checked {x['last_checked'] or 'never'}, "
            + (f"lapsed {x['lapses_on']}" if x["days_left"] < 0 and x["lapses_on"] else "lapses " + (x["lapses_on"] or "now"))
            + (f", automated check: {x['auto_status']}" if x.get("auto_status") else "") for x in lapsed + soon]
    if review:
        L += ["", "## Pilot reports to review"] + [f"- [ ] {r['date']} **{r['kind']}** at {r.get('area') or 'unmapped'} (`{r.get('rule')}`; app said {r.get('app_said')}): {r.get('details') or ''}" for r in review]
    if stats:
        L += ["", "## Usage this week", f"- {stats['devices']} devices ({stats['returning_devices']} returning), {stats['sessions']} sessions",
              f"- {stats['checks']} checks, {stats['plans']} plans, {stats['cards']} flight cards, {stats['spot_clicks']} spot taps, {stats['directions']} directions",
              f"- {stats.get('finder_opens', 0)} finder opens, {stats.get('ask_landowner', 0)} ask-the-landowner taps, {stats.get('permission_mode', 0)} permission toggles",
              f"- Verdicts: {stats['verdicts']}", f"- Top areas: {stats['top_areas'][:5]}"]
    body = "\n".join(L) + "\n"
    (STATE / f"{TODAY}.md").write_text(body)
    print(body)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    {"fetch": lambda: fetch(sys.argv[2:]), "check": check, "report": report}.get(cmd, lambda: usage(sys.argv[2]) if cmd == "usage" else sys.exit(__doc__))()
