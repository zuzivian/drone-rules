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
import datetime as dt
import hashlib
import html
import io
import json
import pathlib
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
STATE = ROOT / "data" / "weekly"
UA = "launch.natwong.dev weekly check (contact: natwong@stanford.edu)"
TODAY = dt.date.today().isoformat()
BBOX = "-122.24,37.33,-122.09,37.50"          # original Palo Alto prototype area (OSM park fallback)
BAY_BBOX = "-123.65,36.88,-121.20,38.87"       # nine Bay Area counties
BAY_COUNTIES = ("Alameda", "Contra Costa", "Marin", "Napa", "San Francisco", "San Mateo", "Santa Clara", "Solano", "Sonoma")
MACHINE_COLS = ["auto_checked_on", "auto_status", "source_hash", "pilot_confirmed_on", "pilot_reports"]
# quote_url (human-set, optional): where the quoted text lives when it isn't on source_url (e.g. a council packet PDF).


def get(url, data=None, timeout=90):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": UA, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.headers.get("Content-Type", ""), r.read()


def arcgis_all(base, where="1=1", bbox=None, fields="*", offset_deg=None, keep=None):
    """Page through an ArcGIS layer (2,000 records per request) and return one compact GeoJSON FeatureCollection."""
    feats, start = [], 0
    while True:
        q = {"where": where, "outFields": fields, "outSR": 4326, "f": "geojson", "resultOffset": start, "resultRecordCount": 2000,
             "geometryPrecision": 5}
        if bbox:
            q.update(geometry=bbox, geometryType="esriGeometryEnvelope", inSR=4326, spatialRel="esriSpatialRelIntersects")
        if offset_deg:
            q["maxAllowableOffset"] = offset_deg  # server-side simplification
        page = json.loads(get(f"{base}/query?{urllib.parse.urlencode(q)}", timeout=180)[2])
        batch = page.get("features", [])
        for f in batch:
            if keep:
                f["properties"] = {k: f["properties"].get(k) for k in keep}
            f.pop("id", None)
        feats += batch
        if len(batch) < 2000:
            break
        start += 2000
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
    "osm_paloalto.json": lambda: get("https://overpass-api.de/api/interpreter", urllib.parse.urlencode({"data": OVERPASS_MAIN}).encode(), 180)[2],
    "cpad_holdings.geojson": lambda: arcgis("https://gis.cnra.ca.gov/arcgis/rest/services/Boundaries/CPAD_AgencyLevel/MapServer/0", BBOX,
                                            "HOLDING_ID,UNIT_ID,UNIT_NAME,AGNCY_NAME,AGNCY_LEV,MNG_AGNCY,ACCESS_TYP,SITE_NAME,PARK_URL,CITY,COUNTY,ACRES"),
    "stanford_lands.geojson": lambda: get("https://services2.arcgis.com/tcv2cMrq63AgvbHF/arcgis/rest/services/Stanford_Data_Layers/FeatureServer/1/query?where=1%3D1&outFields=*&outSR=4326&f=geojson")[2],
    "faa_uasfm.geojson": lambda: arcgis("https://services6.arcgis.com/ssFJjBXIUyZDrSYZ/arcgis/rest/services/FAA_UAS_FacilityMap_Data/FeatureServer/0", BBOX),
    "faa_nsufr.geojson": lambda: arcgis("https://services6.arcgis.com/ssFJjBXIUyZDrSYZ/arcgis/rest/services/DoD_Mar_13/FeatureServer/0", "-122.35,37.30,-121.95,37.55"),
    "cpad_bay.geojson": lambda: arcgis_all("https://gis.cnra.ca.gov/arcgis/rest/services/Boundaries/CPAD_AgencyLevel/MapServer/0",
        where="COUNTY IN (%s)" % ",".join(f"'{c}'" for c in BAY_COUNTIES), offset_deg=0.00004,
        fields="HOLDING_ID,UNIT_ID,UNIT_NAME,AGNCY_NAME,AGNCY_LEV,ACCESS_TYP,CITY,COUNTY",
        keep=["HOLDING_ID", "UNIT_ID", "UNIT_NAME", "AGNCY_NAME", "AGNCY_LEV", "ACCESS_TYP", "CITY", "COUNTY"]),
    "faa_uasfm_bay.geojson": lambda: arcgis_all("https://services6.arcgis.com/ssFJjBXIUyZDrSYZ/arcgis/rest/services/FAA_UAS_FacilityMap_Data/FeatureServer/0",
        bbox=BAY_BBOX, keep=["CEILING", "MAP_EFF"] + [f"APT{i}_FAAID" for i in range(1, 6)] + [f"AIRSPACE_{i}" for i in range(1, 6)]),
    "faa_nsufr_bay.geojson": lambda: arcgis_all("https://services6.arcgis.com/ssFJjBXIUyZDrSYZ/arcgis/rest/services/DoD_Mar_13/FeatureServer/0", bbox=BAY_BBOX),
    "osm_bay_airports.json": lambda: get("https://overpass-api.de/api/interpreter", urllib.parse.urlencode({"data":
        '[out:json][timeout:120];(way["aeroway"="aerodrome"](36.88,-123.65,38.87,-121.20);relation["aeroway"="aerodrome"](36.88,-123.65,38.87,-121.20););out geom;'}).encode(), 200)[2],
    "bay_counties.geojson": lambda: get("https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/State_County/MapServer/1/query?" + urllib.parse.urlencode({
        "where": "STATE='06' AND BASENAME IN (%s)" % ",".join(f"'{c}'" for c in BAY_COUNTIES), "outFields": "BASENAME", "outSR": 4326,
        "f": "geojson", "maxAllowableOffset": 0.0002, "geometryPrecision": 5}))[2],
    "faa_fria.geojson": lambda: arcgis("https://services6.arcgis.com/ssFJjBXIUyZDrSYZ/arcgis/rest/services/FAA_Recognized_Identification_Areas/FeatureServer/0", "-122.8,37.0,-121.5,38.0"),
}


def feature_count(name, blob):
    d = json.loads(blob)
    return len(d.get("features", d.get("elements", [])))


def fetch():
    results = {}
    for name, fn in SOURCES.items():
        path = RAW / name
        old = feature_count(name, path.read_bytes()) if path.exists() else 0
        try:
            blob = fn()
            new = feature_count(name, blob)
            # Don't replace good data with an empty or truncated response.
            if new == 0 or (old and new < old * 0.8):
                results[name] = {"status": "kept-old", "old": old, "new": new}
                continue
            if name.startswith("osm"):
                d = json.loads(blob)
                d.pop("osm3s", None)  # drop the per-request timestamp so unchanged data stays byte-identical
                blob = json.dumps(d, separators=(",", ":")).encode()
            changed = not path.exists() or hashlib.sha256(blob).hexdigest() != hashlib.sha256(path.read_bytes()).hexdigest()
            path.write_bytes(blob)
            results[name] = {"status": "updated" if changed else "unchanged", "old": old, "new": new}
        except Exception as e:  # noqa: BLE001 - one bad source must not stop the rest
            results[name] = {"status": "error", "error": str(e)[:200], "old": old}
    results["games.json"] = fetch_games()
    STATE.mkdir(parents=True, exist_ok=True)
    (STATE / "fetch.json").write_text(json.dumps(results, indent=1))
    print(json.dumps(results, indent=1))


def fetch_games():
    """Stanford home games (stadium TFR) from the official schedule page's structured data (gostanford.com).
    Kickoff times are usually set ~12 days out, so later games are marked tbd (the app treats the whole day as restricted)."""
    try:
        page = get("https://gostanford.com/sports/football/schedule")[2].decode("utf-8", "replace")
        graph = []
        for block in re.findall(r"<script[^>]*ld\+json[^>]*>(.*?)</script>", page, re.S):
            d = json.loads(block)
            graph += d.get("@graph", []) if isinstance(d, dict) else d
        now = dt.datetime.now(dt.timezone.utc)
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
            return {"status": "kept-old", "new": 0}
        (ROOT / "data" / "games.json").write_text(json.dumps(games, indent=1))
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
    """Every fragment of the quote (split on '...') must appear in the page text."""
    parts = [norm(p) for p in re.split(r"\.\.\.|…", quote) if norm(p)]
    t = norm(text)
    return bool(parts) and all(p in t for p in parts)


def check():
    path = ROOT / "data" / "rules.csv"
    rows = list(csv.DictReader(open(path, newline="")))
    cols = list(rows[0].keys()) + [c for c in MACHINE_COLS if c not in rows[0]]
    cache, out = {}, []
    for r in rows:
        for c in MACHINE_COLS:
            r.setdefault(c, "")
        url = r.get("quote_url") or r.get("source_url", "")
        if not url.startswith("http"):
            continue
        if url not in cache:
            try:
                status, ctype, body = get(url, timeout=60)
                text = page_text(ctype, body)
                cache[url] = ("ok", text) if text is not None else ("error", None)
            except urllib.error.HTTPError as e:
                cache[url] = ("blocked" if e.code in (401, 403, 429, 503) else "error", None)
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
            status = "match" if quote_found(r["quote"], text) else "missing-quote"
        else:
            status = "baseline" if not prev else "unchanged" if prev == h else "changed"
        if status == "match" and prev and prev != h:
            out.append((r["id"], "page-edited-quote-still-present", url))
        r.update(auto_status=status, auto_checked_on=TODAY, source_hash=h)
        out.append((r["id"], status, url))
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
def report():
    load = lambda n, d: json.loads((STATE / n).read_text()) if (STATE / n).exists() else d
    fetch_r, check_r, review = load("fetch.json", {}), load("check.json", []), load("review.json", [])
    usage_files = sorted(STATE.glob("usage-*.json"))
    stats = json.loads(usage_files[-1].read_text()) if usage_files else None
    needs = [c for c in check_r if c[1] in ("missing-quote", "changed", "page-edited-quote-still-present")]
    blocked = [c for c in check_r if c[1] in ("blocked", "error")]
    fetch_bad = {k: v for k, v in fetch_r.items() if v.get("status") in ("error", "kept-old")}
    # Guard: auto-deploy only when nothing needs human eyes on the data itself.
    guard = {"auto_deploy": not fetch_bad, "review_needed": bool(needs or review), "reasons": list(fetch_bad)}
    (STATE / "guard.json").write_text(json.dumps(guard))
    L = [f"# Weekly check, {TODAY}", "",
         f"**Auto-deploy:** {'yes' if guard['auto_deploy'] else 'held: ' + ', '.join(guard['reasons'])}  ",
         f"**Needs review:** {len(needs)} source changes, {len(review)} pilot reports", "", "## Data sources"]
    L += [f"- `{k}`: {v.get('status')} ({v.get('old', '?')} -> {v.get('new', '?')}){' ' + v['error'] if v.get('error') else ''}" for k, v in fetch_r.items()]
    L += ["", "## Rule sources"]
    counts = {}
    for c in check_r:
        counts[c[1]] = counts.get(c[1], 0) + 1
    L += [f"- {k}: {v}" for k, v in sorted(counts.items())]
    if needs:
        L += ["", "### Review: source changed or quote missing"] + [f"- [ ] `{c[0]}` {c[1]}: {c[2]}" for c in needs]
    if blocked:
        L += ["", "<details><summary>Sites that block automated checks</summary>", ""] + [f"- `{c[0]}`: {c[2]}" for c in blocked] + ["", "</details>"]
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
    {"fetch": fetch, "check": check, "report": report}.get(cmd, lambda: usage(sys.argv[2]) if cmd == "usage" else sys.exit(__doc__))()
