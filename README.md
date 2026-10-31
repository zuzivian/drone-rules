# Can I launch here? (Bay Area beta)

Free, mobile, no-login lookup: "can I take off or land here, and where is the nearest legal spot?" Every answer has a citation and a last-verified date.

- `data/rules.csv`: the dataset (the sheet). Edit this.
- `scripts/build.py`: validates the CSV and writes `app/data.js`. It refuses any status other than "Not verified" unless the row has a source and a verified date.
- `app/index.html`: map view, all nine Bay Area counties. Geometry loads in 0.2-degree tiles (`app/tiles/*.json`) as you pan; `app/search.json` is the Bay-wide name index.
- `app/list.html`: the original list view (whole dataset).
- `scripts/build_map.py`: turns `data/raw/` (CPAD public lands, Stanford lands, OSM, FAA facility map and national-security restrictions) plus `data/cautions.json` into `app/map-data.js`, assigning each area a rule id from `rules.csv`.
- `app/app.js` / `app.css`: the map app. `app/plan.js`: flight plan + flight card. `app/sw.js`: offline cache (version set by the build).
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
```
Geolocation needs https or localhost.

## Deploy
Vercel project imported from this repo; `vercel.json` serves `app/` with no build step. Live at https://launch.natwong.dev (noindex while in beta). Every push to `main` redeploys. `geolocation=(self)` in the Permissions-Policy header is required for "Use my location"; don't copy the `geolocation=()` value from the other natwong.dev projects.

## Map data
- Public land: CPAD 2026a holdings for the nine counties (14,202 holdings, 250 agencies) with owning agency and access type. Which rule applies is set in the sheet: `agency_match` (and optional `unit_match`) hold exact CPAD names. Agencies without a researched rule get an automatic "Not verified" entry naming the owner.
- Research rows arrive as JSONL in `data/research/` and are added with `python3 -I scripts/merge_research.py <file>` (validated against CPAD names; existing ids are never overwritten).
- Coverage test uses Census TIGERweb county outlines (`data/raw/bay_counties.geojson`). Stanford: SCC "Government Jurisdictions On Stanford Lands". OSM (ODbL) only for the airport and named parks CPAD lacks. Fetched 2026-10-29; queries in NOTES.md.
- Decision rule: if you're inside a designated launch site (kind `launch_site`), it decides; otherwise the most restrictive area you're in decides (a city park on Stanford land follows Stanford).
- Airspace: FAA UAS Facility Map grid (effective 10/1/2026; refresh every 56-day cycle), FAA National Security UAS Flight Restrictions, Stanford Stadium sporting-event TFR (`data/cautions.json`), live TFRs via `/api/tfr`.
- Basemap: tile.openstreetmap.org (fine for a low-traffic beta; switch to a keyed provider before real launch, per the OSM tile usage policy).
- Assignment rules live in `build_map.py`: named city parks get their city's rule, Midpen-operated preserves get Midpen's, unnamed green space is "owner unknown", Meta/HOA-type land is private.

## Weekly automation
Runs every Monday in GitHub Actions (or Actions > weekly > Run workflow). It may refresh data and the machine columns in `rules.csv` (`auto_checked_on`, `auto_status`, `source_hash`, `pilot_confirmed_on`, `pilot_reports`) and deploy if tests pass. It never changes a rule's legal status; anything needing judgment goes to the weekly issue, or to a PR from the optional review agent.

## Rules the app enforces
- Three states: Prohibited / Permitted or Permit needed / Not verified.
- Takeoff/landing is shown separately from overflight.
- Low-confidence or seasonally closed "Permitted" entries are shown as not allowed.
- No rule found for your spot means "Not verified," never safe.
