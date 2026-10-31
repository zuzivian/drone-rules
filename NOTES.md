# NOTES (handoff between accounts)

## Status
- Done (2026-10-29): verification pass on 28 places, CSV dataset, static prototype, interview script and outreach drafts, one-page summary and risks.
- In progress: nothing.
- Next:
  1. Nat opens the 403-blocked code pages in a browser (PAMC 22.04.200, MVCC 38.18, Sunnyvale, LAH, SCC B14, SMC 3.68, SF Park Code 3.09) and pastes the text. Then update the CSV.
  2. Nat approves the outreach drafts, then interviews (target 8 to 10).
  3. Swap point+radius for real park polygons. Add an error-report link. Phone-test "Use my location" on the live site.

## UX round 1 (2026-10-31, stopped at 4pm PT per Nat)
- FAA grid now off by default (still in every verdict; the ✈︎ button turns it on). Panel collapses by tapping its handle. Taps show "Checking this spot…" while tiles load.
- Audit screenshots script: /tmp/drtest/audit.py (not in repo). Next UX candidates: shorter header (move pilot toggle), drag-to-resize panel, plain-language glossary for LAANC/TFR/Class D, fewer check rows above the fold, first-run color legend, desktop layout pass.

## Bay Area expansion (2026-10-31)
- Map covers all nine counties: CPAD bay (cpad_bay.geojson), FAA grid bay (5,331 cells), NSUFR bay (41), OSM airports bay, county outlines (TIGERweb). OSM park fallback still only in the Palo Alto bbox.
- Build: app/map-data.js index (rules, cautions, counties, games, history, tile list) + app/tiles/<tx>_<ty>.json (0.2 deg) + app/search.json. Canvas renderer; areas drawn from zoom 11; check() loads tiles within ~500 m first.
- Rule mapping moved to rules.csv agency_match / unit_match. Unresearched agencies get generated auto-<slug> Not verified rules (not in the sheet).
- Research: data/research/*.jsonl from four agents (state_federal, north_bay, east_bay, south_peninsula_sf); merge with scripts/merge_research.py <file> only after an agent finishes.
- Run the build with uv's Python 3.12 locally (system Python 3.9 fails TLS to Overpass): uv run --python 3.12 python -I scripts/build_map.py.
- Research merged (2026-10-31): state_federal 36, east_bay 40, north_bay 24 (2 GGNRA duplicates dropped), south_peninsula_sf 35. Areas: 6,519 Prohibited, 1,692 Permit needed, 5,879 Not verified (148 unresearched agencies).
- 19 rows cite gocodebook.com (third-party code copy) because official code hosts block us; flagged in each row. Replace with official text when possible (clerk requests in docs/outreach-drafts.md).
- Clash guard in build_map.py: two rules for the same agency/unit fail the build. Spot rows never map whole agencies; low-confidence spots get no circle.
- Fixed: service worker cloned responses too late (runtime caching never worked); version hash now includes sw.js.

## 5 product fixes (2026-10-31)
- Time-aware verdict: live stadium game (or TBD game today) = hard No near the stadium; dark = condition; wind now (Open-Meteo, cached 15 min).
- Overflight: rules.csv `overflight` column (Prohibited / Permit needed / Not restricted / Not verified, only where the source supports it). Check lists restricted areas + FAA no-fly zones within 400 m; "Over" map layer.
- Permission mode: checkbox on Not verified / Permit needed spots; applies to that exact spot only; card says "permission stated by pilot". Never overrides Prohibited.
- Ask the landowner: phone/email/site links parsed from contact + permit_path, prefilled request email, Copy a request.
- Finder: "Where can I fly?" (header + home), filters All / Open to anyone / Membership or permit, fits map to nearest 3.
- Layout: FABs shrunk and sheet capped so they never overlap (tested iPhone SE and 13).

## Automation + next-5 (2026-10-30)
- Weekly job: .github/workflows/weekly.yml (Mondays 14:17 UTC, or run manually). Steps: weekly.py fetch (OSM, CPAD, Stanford lands, FAA grid, NSUFR, FRIA, gostanford.com schedule), weekly.py check (re-open every source_url or quote_url; auto_status match/missing-quote/changed/blocked), blob_pull.js + weekly.py usage (anonymous events + reports from the private Vercel Blob store), rebuild, Playwright e2e, weekly.py report, commit + deploy hook, summary issue (label weekly). If a data fetch fails or shrinks >20%, it holds the refresh in a PR instead of deploying.
- The job never changes takeoff_landing/quote/confidence/verified_on. Optional review job (needs ANTHROPIC_API_KEY secret) researches flagged rows and opens a PR; never merges.
- Staleness: lastChecked = max(verified_on, auto_checked_on if auto_status == match). 27 of 32 cited rules auto-verify today.
- Secrets needed in GitHub (not yet set, blocked for the agent): BLOB_READ_WRITE_TOKEN, VERCEL_DEPLOY_HOOK; optional ANTHROPIC_API_KEY.
- Vercel: private Blob store drone-rules-private (store_4JZRxz8K96LHpEU3) connected to the project; deploy hook "weekly-job" on main.
- Usage events: /api/event (sendBeacon batches; lat/lon rounded to 2 dp; random device id; no IP). Reports: /api/report (kept private, never committed; contact info stays in Blob).
- Flight plan + card: app/plan.js (daylight via NOAA formula, Open-Meteo wind, stadium game windows from data/games.json, paperwork). Card deep link ?lat&long&t=ISO&card=1.
- Per-rule history comes from git log of data/rules.csv (build_map.py rule_history); service worker VERSION is a content hash set by build_map.py.
- New spots: SACRC Union City, East Bay RC Livermore, SF Drone School Treasure Island (all members only). SBSS Coyote Hills / Mission Peak are inside EBRPD (no drones).
- Outreach drafts in docs/outreach-drafts.md (field day, clerks, legal read). Not sent.

## Usability pass (2026-10-29, later)
- One combined verdict (landowner + FAA grid + national security + stadium TFR + live TFRs), Recreational/Part 107 toggle.
- Places you can fly: SCCMAS Coyote Creek, OSA by permit, Fort Funston, Tick Point, Seacliff.
- Stanford Flight Club sites were removed (2026-10-30, Nat's call): their locations and rules come only from the members-only Slack, so the public site cites only Stanford's public FAQ and the public Fly Days page. Never publish members-only club info.
- Field-ready: GPS accuracy, near-boundary warning (40 m or GPS accuracy), park/address search (Nominatim, on submit only), offline service worker, home-screen manifest.
- Trust loop: Report a problem (mailto to REPORT_TO in app.js), staleness (90 days re-check chip, 180 days Permitted becomes Not verified), About page with privacy and draft disclaimer [not lawyer-reviewed].
- Vercel Web Analytics: script tag is in index.html, but it must be enabled in the Vercel dashboard (API doesn't expose it).
- Refetch CPAD: gis.cnra.ca.gov/arcgis/rest/services/Boundaries/CPAD_AgencyLevel/MapServer/0/query (bbox envelope, outSR=4326, f=geojson). Stanford lands: services2.arcgis.com/tcv2cMrq63AgvbHF/arcgis/rest/services/Stanford_Data_Layers/FeatureServer/1. NSUFR: services6.arcgis.com/ssFJjBXIUyZDrSYZ/arcgis/rest/services/DoD_Mar_13/FeatureServer/0.
- Bump VERSION in app/sw.js whenever data or app files change.
- dl/ deleted 2026-10-30 (Nat OK). scripts/pdftxt.py still gitignored (not shipped).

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
