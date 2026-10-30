# Can I launch here? (Peninsula beta)

Free, mobile, no-login lookup: "can I take off or land here, and where is the nearest legal spot?" Every answer has a citation and a last-verified date.

- `data/rules.csv`: the dataset (the sheet). Edit this.
- `scripts/build.py`: validates the CSV and writes `app/data.js`. It refuses any status other than "Not verified" unless the row has a source and a verified date.
- `app/index.html`: map view (Palo Alto area). Tap anywhere: the smallest mapped area containing the point decides the answer.
- `app/list.html`: the original list view (whole dataset).
- `scripts/build_map.py`: turns `data/raw/` (OpenStreetMap boundaries, FAA UAS Facility Map grid) into `app/map-data.js`, assigning each area a rule id from `rules.csv`.
- `docs/summary.md`: what was verified and what wasn't, plus risks.
- `docs/interviews.md`: pilot interview script and outreach drafts.

## Run
```
python3 scripts/build.py && python3 -I scripts/build_map.py
cd app && python3 -m http.server 8000   # open http://localhost:8000, or ?lat=37.4275&long=-122.1697
```
Geolocation needs https or localhost.

## Deploy
Vercel project imported from this repo; `vercel.json` serves `app/` with no build step. Live at https://launch.natwong.dev (noindex while in beta). Every push to `main` redeploys. `geolocation=(self)` in the Permissions-Policy header is required for "Use my location"; don't copy the `geolocation=()` value from the other natwong.dev projects.

## Map data
- Boundaries: OpenStreetMap (ODbL), fetched 2026-10-29 via Overpass for bbox 37.33,-122.24,37.50,-122.09. Query in NOTES.md. Baylands is hand-drawn (not in OSM).
- Airspace: FAA UAS Facility Map grid (public domain), effective 10/1/2026. Refresh every 56-day cycle.
- Basemap: tile.openstreetmap.org (fine for a low-traffic beta; switch to a keyed provider before real launch, per the OSM tile usage policy).
- Assignment rules live in `build_map.py`: named city parks get their city's rule, Midpen-operated preserves get Midpen's, unnamed green space is "owner unknown", Meta/HOA-type land is private.

## Rules the app enforces
- Three states: Prohibited / Permitted or Permit needed / Not verified.
- Takeoff/landing is shown separately from overflight.
- Low-confidence or seasonally closed "Permitted" entries are shown as not allowed.
- No rule found for your spot means "Not verified," never safe.
