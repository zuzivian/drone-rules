# Can I launch here? (Bay Area beta, expanding to Northern California)

Free, mobile, no-login lookup: "can I take off or land here, and where is the nearest legal spot?" Every answer has a citation and a last-verified date.

- `data/rules.csv`: the dataset (the sheet). Edit this.
- `scripts/build.py`: validates the CSV and writes `app/data.js`. It refuses any status other than "Not verified" unless the row has a source and a verified date.
- `app/index.html`: map view for the active coverage region (`data/regions.json`: the nine Bay Area counties today, the 48 Northern California counties next). Geometry loads in 0.2-degree tiles (`app/tiles/*.json`) as you pan; areas spanning 5+ tiles (national forests, big parks) are stored once in `app/tiles/s/<id>.json` and listed by id in each tile. `app/search.json` (or `app/search/<group>.json` when it passes 300 KB gzipped) is the name index.
- `app/list.html`: the original list view (whole dataset).
- `scripts/build_map.py`: turns `data/raw/` (CPAD public lands, Stanford lands, OSM, FAA facility map and national-security restrictions) plus `data/cautions.json` into `app/map-data.js`, assigning each area a rule id from `rules.csv`.
- `app/app.js` / `app.css`: the map app. `app/plan.js`: flight plan + flight card. `app/sw.js`: offline cache (version set by the build).
- `app/route-core.js`: pure route checks, link codec and GPX/KML/Litchi exports (no DOM; runs in Node for tests). `app/route.js`: route mode UI. Spec: `docs/route-spec.json`. Tests: `tests/route-core.test.js`.
- `api/tfr.js`: live FAA TFR proxy. `api/event.js`, `api/report.js`: anonymous usage events and pilot reports into a private Vercel Blob store.
- `scripts/weekly.py`, `scripts/blob_pull.js`, `.github/workflows/weekly.yml`: the automated weekly refresh, source re-check, usage roll-up, test, deploy and report.
- `scripts/serve.py`: local server with production headers and a stubbed `/api/tfr`. `scripts/e2e.py`: Playwright test in installed Chrome (phone emulation, fake GPS, offline).
- `docs/summary.md`: what was verified and what wasn't, plus risks.
- `docs/interviews.md`: pilot interview script and outreach drafts.

## Run
```
python3 scripts/build.py && python3 -I scripts/build_map.py
python3 -I scripts/serve.py 8765 &                                   # http://localhost:8765
python3 -I scripts/serve.py 8766 /tmp/drtest/tfr_fixture.json &      # same, with a fake TFR (for e2e)
uv run --with playwright python -I scripts/e2e.py                    # 20 checks
TZ=America/Los_Angeles ~/.local/bin/fnm exec --using=24 node --test tests/route-core.test.js   # route core unit tests (or: npm test)
```
Geolocation needs https or localhost.

## Deploy
Vercel project imported from this repo; `vercel.json` serves `app/` with no build step. Live at https://launch.natwong.dev (noindex while in beta). Every push to `main` redeploys. `geolocation=(self)` in the Permissions-Policy header is required for "Use my location"; don't copy the `geolocation=()` value from the other natwong.dev projects.

## Route mode
"Plan a route" (after a point check, or on the home sheet) plans a launch, 1 to 25 waypoints and an optional separate landing (default: return to launch). Tap the map to add points, drag to move, tap a pin to select it; the bar has undo, a 10 ft altitude stepper, delete and Done.
- Limits: 25 waypoints, every point within 3 km of the launch and inside the covered counties, points at least 2 m apart, 10 to 400 ft above takeoff in 10 ft steps.
- The whole path is checked exactly (each leg is split where it crosses a boundary, an FAA cell edge or the stadium circle; no sampling): landowner rule at the launch and landing, fly-over along every leg, FAA ceilings and LAANC, national security no-fly areas (15 m buffer), live TFRs and whether the feed covers the route, Stanford game windows, terrain (Open-Meteo elevation), weather, daylight, line of sight and flight time.
- Precedence: the overall answer is the worst row (Don't fly > Not confirmed > conditions > Looks good). The reason comes from the first row at that level in a fixed order that starts with federal no-fly, so a federal "no" always wins over missing data. Missing map tiles make the affected rows "Not confirmed"; they are never computed from partial data.
- Link: `#route=1~LAT,LON~LAT,LON,ALT~...~R` (or `~LLAT,LON` for a separate landing), then `&t=ISO&w=15|30|60|120[&card=1]`. Coordinates have exactly 5 decimals. A damaged link is rejected as a whole. The route lives after the `#`, so it never reaches our server. Permission ticks, pilot type and names are never put in links.
- Exports: GPX 1.1 (altitudes in a `cil:alt_ft` extension, never `<ele>`), KML 2.2 (relative to ground, or absolute when terrain loaded) and Litchi CSV (46 columns, altitudes above takeoff, a final waypoint over the landing point). Export is off when the answer is Don't fly. Route card: the existing card dialog with a sketch, point table and every check.
- Saved routes: in this browser only (`localStorage` `routes`, up to 20; draft in `route-draft`). Opening a saved route always checks it again.

## Map data
- Public land: CPAD 2026a holdings for the covered counties (Bay: 14,202 holdings, 250 agencies) with owning agency and access type. Which rule applies is set in the sheet: `agency_match` (and optional `unit_match`) hold exact CPAD names. An agency-wide row applies only inside its `scope` column (empty or `bay` = the nine Bay counties it was researched for; `norcal`, `statewide`, or `county:A|B`), so a Bay-researched agency rule never spreads to new counties by accident; a `unit_match` row applies wherever that unit is. Agencies without a researched rule get an automatic "Not verified" entry naming the owner (stored compactly in `map-data.js` and expanded on load).
- Designated Wilderness: a no-launch overlay (rule `wilderness`, Wilderness Act 4(c): no landing of aircraft) from the federal Wilderness boundaries plus CPAD federal units named "... Wilderness". It is an ordinary area, so the most-restrictive rule wins over an agency-wide "Permitted" underneath.
- Regions and budgets: `data/regions.json` lists each region's counties, raw file names and the size budgets. `build_map.py` fails (exit 1, so the weekly job does not deploy) if a tile, shape, the index or a search file goes over budget; sizes go to `data/weekly/sizes.json`. `scripts/rank_agencies.py` ranks unresearched agencies by acres x county population for the next research wave. `scripts/region_checks.js` does point checks + 1440/390 screenshots with Node Playwright.
- Research rows arrive as JSONL in `data/research/` and are added with `python3 -I scripts/merge_research.py <file>` (validated against CPAD names; existing ids are never overwritten).
- Coverage test uses Census TIGERweb county outlines (`data/raw/bay_counties.geojson`). Stanford: SCC "Government Jurisdictions On Stanford Lands". OSM (ODbL) only for the airport and named parks CPAD lacks. Fetched 2026-10-29; queries in NOTES.md.
- Point verdict order: federal no-fly / live TFR, then a 0 ft FAA cell, then airport property (no without written permission), then the landowner rule.
- Decision rule: if you're inside a designated launch site (kind `launch_site`), it decides; otherwise the most restrictive area you're in decides (a city park on Stanford land follows Stanford).
- Airspace: FAA UAS Facility Map grid (effective 10/1/2026; refresh every 56-day cycle). The grid only exists in controlled airspace (Class B, C, D, surface E), which is what decides whether you need LAANC; distance from an airport does not (the old 5-mile notice rule for hobbyists ended in 2018). Airports with no grid cell touching them (non-towered, uncontrolled: Half Moon Bay, Gnoss, Petaluma, Byron and 26 others, `uncontrolled_airports` in `map-data.js`) get a "!" advisory within 3 km (`BUF.APT_ADV_M`, a traffic-pattern rule of thumb, not a legal limit) in point checks, flight cards and routes. FAA National Security UAS Flight Restrictions, Stanford Stadium sporting-event TFR (`data/cautions.json`), live TFRs via `/api/tfr`.
- Basemap: tile.openstreetmap.org (fine for a low-traffic beta; switch to a keyed provider before real launch, per the OSM tile usage policy).
- Assignment rules live in `build_map.py`: named city parks get their city's rule, Midpen-operated preserves get Midpen's, unnamed green space is "owner unknown", Meta/HOA-type land is private.

## Weekly automation
Runs every Monday in GitHub Actions (or Actions > weekly > Run workflow). It may refresh data and the machine columns in `rules.csv` (`auto_checked_on`, `auto_status`, `source_hash`, `pilot_confirmed_on`, `pilot_reports`) and deploy if tests pass. It never changes a rule's legal status; anything needing judgment goes to the weekly issue, or to a PR from the optional review agent.

## Rules the app enforces
- Three states: Prohibited / Permitted or Permit needed / Not verified.
- Takeoff/landing is shown separately from overflight.
- Low-confidence or seasonally closed "Permitted" entries are shown as not allowed.
- No rule found for your spot means "Not verified," never safe.
- Fly-over that isn't verified (or over unmapped land) is never shown as allowed; low-confidence or expired "Not restricted" fly-over counts as Not verified.
- A route that crosses a federal no-fly area (or is otherwise Don't fly) can't be exported.
