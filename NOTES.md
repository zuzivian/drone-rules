# NOTES (handoff between accounts)

## Status
- Done (2026-10-29): verification pass on 28 places, CSV dataset, static prototype, interview script and outreach drafts, one-page summary and risks.
- In progress: nothing.
- Next:
  1. Nat opens the 403-blocked code pages in a browser (PAMC 22.04.200, MVCC 38.18, Sunnyvale, LAH, SCC B14, SMC 3.68, SF Park Code 3.09) and pastes the text. Then update the CSV.
  2. Nat approves the outreach drafts, then interviews (target 8 to 10).
  3. Swap point+radius for real park polygons. Add an error-report link. Phone-test "Use my location" on the live site.

## Usability pass (2026-10-29, later)
- One combined verdict (landowner + FAA grid + national security + stadium TFR + live TFRs), Recreational/Part 107 toggle.
- Places you can fly: Stanford Flight Club sites (Lake Lagunita beach, Coyote Hill field, from the club's #fly-day rules post, Dec 2025, updated Oct 16 2026), SCCMAS Coyote Creek, OSA by permit, Fort Funston, Tick Point, Seacliff.
- Lake Lagunita is outside the FAA grid; 0 ft PAO cells start just north of it.
- Field-ready: GPS accuracy, near-boundary warning (40 m or GPS accuracy), park/address search (Nominatim, on submit only), offline service worker, home-screen manifest.
- Trust loop: Report a problem (mailto to REPORT_TO in app.js), staleness (90 days re-check chip, 180 days Permitted becomes Not verified), About page with privacy and draft disclaimer [not lawyer-reviewed].
- Vercel Web Analytics: script tag is in index.html, but it must be enabled in the Vercel dashboard (API doesn't expose it).
- Refetch CPAD: gis.cnra.ca.gov/arcgis/rest/services/Boundaries/CPAD_AgencyLevel/MapServer/0/query (bbox envelope, outSR=4326, f=geojson). Stanford lands: services2.arcgis.com/tcv2cMrq63AgvbHF/arcgis/rest/services/Stanford_Data_Layers/FeatureServer/1. NSUFR: services6.arcgis.com/ssFJjBXIUyZDrSYZ/arcgis/rest/services/DoD_Mar_13/FeatureServer/0.
- Bump VERSION in app/sw.js whenever data or app files change.
- Untracked agent leftovers: dl/ (downloaded PDFs) and scripts/pdftxt.py are gitignored; delete when Nat OKs.

## Map prototype (2026-10-29)
- index.html is now a Leaflet map of the Palo Alto area (186 areas, 187 FAA grid cells). Old list view is list.html.
- Refetch OSM: POST the Overpass query (parks/nature_reserve/protected_area/university/aerodrome + admin_level 8, bbox 37.33,-122.24,37.50,-122.09) to overpass-api.de, save to data/raw/osm_paloalto.json.
- Refetch FAA: services6.arcgis.com/ssFJjBXIUyZDrSYZ/arcgis/rest/services/FAA_UAS_FacilityMap_Data/FeatureServer/0/query with the bbox envelope, f=geojson.
- CARTO basemap now needs an API key; using OSM tiles for the beta.
- (Superseded by CPAD + SCC Stanford lands: Baylands and all Stanford lands now have real boundaries; unnamed OSM green space without a CPAD owner is dropped.)

## Gotchas / decisions
- Municode, amlegal, ecode360, mountainview.gov and sunnyvale.ca.gov return 403 to automated fetches. Don't try to bypass that; read them manually.
- SUAVE = Stanford Flight Club (renamed, per Stanford UFV FAQ Feb 2026).
- No Peninsula park has a verified legal drone spot. Nearest verified: Fort Funston, Seacliff SB.
- Coordinates are hand-entered centroids and approximate.

## Deploy
- Live: https://launch.natwong.dev (Vercel project `drone-rules`, team zuzivian, linked to GitHub zuzivian/drone-rules, private). Push to `main` redeploys.
- Vercel API token lives in `~/code/.env.local` (VERCEL_TOKEN, shared across projects, chmod 600). Never print or commit it.
- Site is noindex + robots Disallow while rules are unverified.

## Run / test
- `python3 scripts/build.py` then open `app/index.html` (or serve `app/` with `python3 -m http.server`).
- No Node on this machine. Logic was tested with `osascript -l JavaScript` and a stub DOM.
