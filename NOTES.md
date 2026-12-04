# NOTES (handoff between accounts)

## Status
- Done (2026-10-29): verification pass on 28 places, CSV dataset, static prototype, interview script and outreach drafts, one-page summary and risks.
- In progress: nothing.
- Next:
  1. Nat opens the 403-blocked code pages in a browser (PAMC 22.04.200, MVCC 38.18, Sunnyvale, LAH, SCC B14, SMC 3.68, SF Park Code 3.09) and pastes the text. Then update the CSV.
  2. Nat approves the outreach drafts, then interviews (target 8 to 10).
  3. Swap point+radius for real park polygons. Add an error-report link. Phone-test "Use my location" on the live site.

## Northern California scale-up, PR 1 plumbing (2026-12-04)
- Scope decision: "Northern California" = the standard 48-county definition, i.e. all 58 counties except the 10 Southern California ones (Imperial, Kern, Los Angeles, Orange, Riverside, San Bernardino, San Diego, San Luis Obispo, Santa Barbara, Ventura). Source: Wikipedia "Northern California" / "Southern California" (the common 48/10 split). It keeps Inyo, Mono, Tulare, Kings, Fresno and Monterey. List and source in `data/regions.json`.
- Region-driven: `data/regions.json` has `bay` and `norcal` (counties, raw file names, search groups) and `active` (still `bay` until the NorCal raw data has been fetched and checked once off main). `weekly.py fetch [--region X] [--only f1,f2] [--no-legacy]` and `build_map.py [--region X]` read it. Big raw files are stored gzipped (`*.geojson.gz`, deterministic mtime 0) to stay under GitHub's 100 MB file limit.
- This container could only reach GitHub (proxy 403 for CPAD, FAA, TIGERweb, Overpass, agency sites), so PR 1 was built and tested on the Bay data plus a synthetic two-county fixture (`tests/test_build_map.py`). NorCal raw data comes from the one-off `fetch-norcal` workflow (separate PR, needs Nat's OK) on branch `data/norcal-raw`.
- Honesty guarantees kept: agency-wide rules now have a `scope` (empty = Bay, where they were researched), so e.g. `blm-general` (low-confidence "Permitted", Bay contacts) and `usbr-general` do NOT spread to new counties; those holdings get the automatic Not verified. Wilderness overlay (rule `wilderness`, Prohibited) cites the Wilderness Act text as read on BLM's Cedar Roughs page (2026-10-31, matched 2026-11-24); flagged for re-verification against 16 U.S.C. 1133(c) and 36 CFR 261.18 in research wave 1. Federal no-fly (NSUFR) stays in the index, never in tiles.
- Coverage test: union of the county outlines (edges used by exactly one county), simplified at ~20 m; falls back to the separate outlines if they don't share vertices. On the Bay data the union gave 0 differences on a 150x150 grid vs the old per-county test, and the index's coverage dropped 127 KB -> 60 KB. NorCal counties are fetched at full detail so the union is exact.
- Size work: auto rules compacted in `map-data.js` (expanded by a tiny loader in the same file); areas touching 5+ tiles stored once in `tiles/s/<id>.json`; simplification 4 m for parks, 10–15 m for areas spanning tens of km (under the 40 m near-boundary warning); FAA cells and airports outside the coverage dropped (airports kept within ~5 km for the uncontrolled-airport advisory). Budgets in `data/regions.json`; the build fails if any is exceeded.
- Bay before -> after (same data): tiles 95 / 11,991 KB (max 658 KB) -> 82 / ~10,280 KB + 2 shapes 83 KB (max 659 KB); map-data.js 641 KB -> ~534 KB; search.json 307 KB (75 KB gz) unchanged in shape; FAA cells 5,331 -> 3,649 (cells outside the nine counties); 18 airports outside the counties dropped; 3 Wilderness overlay areas (Cedar Roughs).
- Weekly UA no longer embeds a personal address: it identifies the site (`+https://launch.natwong.dev/about.html`), plus `WEEKLY_CONTACT` if that env var is set.
- Airports outside the Bay (2026-12-04): Overpass (overpass-api.de) returned 502 to the Actions runners on both fetch runs, even split into 2° chunks, so the NorCal OSM airport outlines are still missing. The build now also reads the FAA's own airports layer (ADDS `US_Airport` on services6.arcgis.com, the same org as the UASFM grid; fallback layer name `Airports`). FAA points feed only the uncontrolled-airport advisory: open aerodromes (no heliports, nothing closed) with no FAA grid cell within 1 km, drawn as a 1 km stand-in circle around the reference point, so the 3 km advisory reaches about 4 km from it. They never become airport property ("No"), because we don't invent boundaries. Airport property stays OSM-only: `osm_norcal_airports.json.gz` when Overpass answers, else `airports_fallback` (the Bay file). Controlled airports are covered by the FAA grid's 0 ft cells either way. Outside the Bay, airport land without an OSM outline is "Unknown", never allowed.
- Wave 1 merged in #9 with corrections in `data/research/overrides.json`. Unit rows may use `agency_match: "*"` (any holder of that CPAD unit name; State Parks districts). `usbr-general` downgraded to Not verified (#10, quoted 43 CFR 423.41 text removed in 2023).
- `npm test` now also runs `python3 -I tests/test_build_map.py`. `node scripts/region_checks.js URL OUT` = point checks + 1440/390 screenshots (Node Playwright; Python Playwright couldn't be installed here).

## Airports and airspace class (2026-11-02, classmate feedback)
- Feedback: "add airport boundaries; the rule used to be x distance from an airport, now it's airspace class." Half right: the app already used airspace class (FAA grid = controlled airspace, shown as "Class D airspace (SQL)") and already had OSM airport property outlines (51, landowner rule "airport-property"). The real gap: non-towered airports in uncontrolled airspace have no grid, so just outside the fence (e.g. the HAF beach) airspace showed a green ✓ with no airport mentioned.
- Fix: build_map.py emits `uncontrolled_airports` (30: no grid cell touches the airport bbox). Within 3 km of one with no grid cell at the spot, the airspace row is "!" ("No LAANC needed, but stay out of approach/departure paths and give way"), a "Yes" verdict becomes yellow, and the route ceiling row is "cond". Never a "no": the law doesn't ban flying near them.
- Follow-up (Nat: "clicking over SFO shows Unknown"): verdict precedence bug. A 0 ft FAA cell was checked after the landowner, so airport land (rule "airport-property", Not verified) said Unknown. Now a 0 ft cell is a "No. Class B airspace at 0 ft (SFO)" right after federal no-fly, matching route mode. Airport property itself (any airport, incl. non-towered) is "No" unless the pilot ticks permission; route launch/landing rows likewise (U34).
- Map (Nat OK, 2026-11-02): airport property is drawn red (Prohibited color); FAA 0 ft cells are always shown (dark-red tint, thin red outline, zeroLayer) even with the ✈︎ grid off; other ceilings stay behind ✈︎. No ring is drawn around non-towered airports (a ring would read as a legal distance). Legend updated.
- Tests: U33 (route, HAF). e2e check added for HAF point (not run here: no PyPI in this container; checked the same spot with Node Playwright instead).
- Open: 3 km is a judgment call. Heliports (hospitals) aren't in the OSM query. Class airspace outlines (FAA Class_Airspace layer) could be drawn on the ✈︎ layer if pilots want to see the shapes, but the grid already carries the class.

## Route mode (2026-10-31) — not committed or deployed yet
- Review fixes after the build workflow (6 confirmed findings): FAA ceilings now compared against max(height above takeoff, height above ground) when terrain is known (U27); a planned time that has passed is checked for now with a note (U28); missing gust = weather unknown (U29); a stored draft is kept one Undo away when a link or spot starts a new route; stale results re-check instead of blanking; route status/toasts are sticky under the bar; Over layer state restored on Done; elevation cache keyed by positions; re-renders keep open sections and focus.
- County outlines refetched at ~20 m (maxAllowableOffset 0.0002) to close slivers between counties that read as "outside the Bay Area".
- What shipped: app/route-core.js (pure checks, `#route=` link codec, GPX/KML/Litchi exports; 29 Node unit tests in tests/route-core.test.js, `npm test`) and app/route.js (route mode UI: sticky bar with undo / altitude stepper / delete / Done, numbered draggable pins, colored leg pieces, verdict + issue rows with leg chips and fixes, saved routes, share link, route card, exports). Spec: docs/route-spec.json. Entry: "Plan a route" on a point check (#btn-route) or the home sheet ([data-route]), or a `#route=` link.
- Small app.js hooks only (Route.active / tap / refresh / enter); behavior outside route mode is unchanged except the two answer changes below. Also: last now keeps GPS accuracy, and live TFR outlines go in one layer that is cleared on refresh (they used to stack on every reload).
- Constants and why:
  - 15 m federal buffer: NSUFR outlines are simplified (Douglas–Peucker ~11.1 m) plus GPS error, so a leg within 15 m counts as crossing. 15–100 m = condition.
  - 10 m FAA cell buffer: a leg near a cell edge counts the lower ceiling; overlapping or shared-edge cells use the lowest ceiling.
  - 100 m tile margin: FAA cells and areas can straddle tile edges, so the route bbox is padded before choosing tiles. More than 9 tiles is refused ("split it").
  - 40 m near-miss for no-fly-over areas; VLOS 400 m warn / 800 m likely beyond; 20 min battery warning; WP1 default altitude min(200, launch cell ceiling), 100 in a 0 ft cell.
- Answer changes (call out in the commit):
  - api/tfr.js AREA widened from [-122.6,37.1,-121.7,37.8] to the whole map bbox plus 0.3° ([-123.95,36.58,-120.9,39.17]). TFRs in Marin, Napa, Sonoma, Solano, most of Contra Costa and south/east Santa Clara were silently dropped while the app said "none active nearby". Point checks there can now show TFRs. scripts/serve.py stub returns the same area.
  - Low-confidence or expired "Not restricted" fly-over is no longer a green ✓ on point checks (RouteCore.overStatusOf in checkNow): blm-general and concord-hillcrest now show "not verified". cellAt now returns the lowest ceiling where cells overlap.
- Decisions applied (Nat, 2026-10-31): fly-over over Not verified or unmapped land = condition with a "?" icon, never yes; export blocked on overall Don't fly only; TFR AREA widened; fly-over gated by confidence/expiry; lowest ceiling wins; WP1 default as above.
- Manual steps before advertising exports: import a Litchi CSV into Litchi Mission Hub (column meanings, altitudemode 0 = above takeoff, speed 0 = cruise, are from memory), open a KML in Google Earth, and test iOS navigator.share({files}) on a real iPhone.
- sw.js VERSION recomputed with the build_map.py hash formula (no data rebuild needed). scripts/e2e.py has the route section (R1–R20, 51 checks; full suite 95 PASS on 2026-10-31). Test-side deviations from the spec: the elevation stub is flat by default and only R13 uses the 60 m/2 m slope (with the slope on, R3's 300 ft fix is still a 490 ft-above-ground no); R4 skips 0 ft cells when picking its Stanford launch (under a 0 ft cell every piece is red, so no gray street piece); the R19 zigzag avoids 37.4361,-122.184, which falls in a gap between the San Mateo and Santa Clara county outlines (a data issue: points there are called "outside the nine counties").
- Open questions for Nat: is 200 ft the right default WP1 altitude for hobby and real-estate pilots? OK to send route points to Open-Meteo (elevation + forecast; covered in about.html Privacy)? Should export also be blocked on "Not confirmed"?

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
