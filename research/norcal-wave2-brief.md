# Research brief: Northern California rules, wave 2

For: the research runner (web access required). Same process, rules and JSONL schema as
[`research/norcal-wave1-brief.md`](norcal-wave1-brief.md): primary sources only, verbatim quotes, `verified_on` = the
date read, never infer a permission, no staff names, contact no one, and don't work around blocked pages (say so in `flags`).
Output: `data/research/norcal_wave2.jsonl` plus a short summary (rows by status, blocked pages, unconfirmed CPAD names).
About 15–25 rows.

## What's new since wave 1
- **`agency_match: "*"`** is allowed on unit rows (with `unit_match`): the rule then applies to every CPAD holding with
  that exact `UNIT_NAME`, whoever holds it. Use it for State Parks district rows (CPAD splits units across State Lands,
  DWR, the Forest Service, BLM and CDFW), and say so in `flags`.
- **Scopes:** `norcal-ex-bay` (39 non-Bay counties), `county:<Name>` (exact CPAD county name), `norcal`, `statewide`.
  Two agency-wide rows for the same agency must not overlap in scope.
- **Ids:** new and unique. To replace an existing row, use a new id ending in `-v2` and say in `flags` which row it
  replaces: the reviewer retires the old one by hand (merge never overwrites).
- **CPAD names:** confirm every `AGNCY_NAME` / `UNIT_NAME` on the CPAD service (read-only):
  `https://gis.cnra.ca.gov/arcgis/rest/services/Boundaries/CPAD_AgencyLevel/MapServer/0/query?where=COUNTY%3D%27Fresno%27&outFields=AGNCY_NAME,UNIT_NAME&returnDistinctValues=true&returnGeometry=false&f=json`
  (change the county; add `AND AGNCY_NAME='...'` to list one agency's units).

## Targets, in priority order
1. **Bureau of Reclamation, Bay row re-research** (1 row, id `usbr-general-v2`, scope empty = Bay, `agency_match`
   `United States Bureau of Reclamation`). The existing `usbr-general` quoted 43 CFR 423.41 text ("You must not operate
   any aircraft within 400 feet near or over dams") that wave 1 reports was removed by the 2023 amendment
   (88 FR 80992); it has been downgraded to Not verified. Read the **current** 43 CFR part 423 (eCFR) for anything on
   aircraft/UAS, and Lake Berryessa's (Reclamation, Napa County) current visitor rules or special-use-area orders.
   If nothing current addresses drones, the row is Not verified and `flags` says so.
2. **Monterey County parks** (1 row, id `county-monterey-parks-v2`, `scope: "county:Monterey"`, `agency_match`
   `Monterey, County of`): Monterey County Code § 14.12.050(A)(19), as read on Municode
   (`library.municode.com/ca/monterey_county`). Wave 1 had only a secondary source. If Municode blocks automated reading,
   stop and say so; don't use a mirror site as the source.
3. **County park systems** (1 row each, agency-wide, `scope: "county:<County>"`): **Fresno**, **Nevada**, **Shasta**,
   **Humboldt**. Cite the county code section or the parks department's own rules page. Confirm the CPAD agency name
   (pattern seen so far: `<County>, County of`).
4. **State Parks Capital District** and **Central Valley District** (1 row per district posted order, `agency_match: "*"`,
   `unit_match` = the CPAD unit names it covers). Wave 1 found no posted drone order for either. Look again on
   parks.ca.gov district and unit pages (notice text like "closed to the use of Model Aircraft, Unmanned Aircraft
   Systems (UAS), and Gliders in flight"). If there is no order, record one Not verified row per district with what you
   checked in `flags`.
5. **State Parks Gold Fields District, remaining units** (1 row, `agency_match: "*"`): wave 1 covered only Prairie City
   SVRA (`sp-gold-fields-prairie-city-svra`). Find the district order and list the other units it covers (e.g. Folsom
   Lake SRA, Marshall Gold Discovery SHP, Empire Mine SHP, Malakoff Diggins SHP, Auburn SRA). Don't repeat Prairie City.
6. **State Parks Monterey District, remaining units** (1 row, id `sp-monterey-district-v2`, `agency_match: "*"`): the
   wave-1 order (No. 720-26-004) covers "all lands owned or operated as part of Monterey District", but only the four Big
   Sur units were listed. List the other district units from parks.ca.gov (e.g. Garrapata SP, Point Sur SHP,
   Limekiln SP, Carmel River SB, Asilomar SB, Marina SB, Moss Landing SB, Zmudowski SB, Salinas River SB) and
   quote the same order.
7. **BLM California field offices** (1 row per field office with a readable rule, `scope: "county:A|B|..."`, the
   counties that office manages): Redding, Arcata, Ukiah, Eagle Lake, Applegate, Alturas, Mother Lode, Central Coast,
   Bishop. Look for drone or UAS rules in field-office supplementary rules (Federal Register / 43 CFR 8365.1-6) or on
   official BLM pages. Wave 1 found only a Utah fact sheet, so `blm-norcal` is Not verified. If a field office has
   nothing, skip it: `blm-norcal` keeps covering it. **Scopes must not overlap** `blm-norcal` (`norcal-ex-bay`). So
   for each field-office row, also return a list of its counties; the reviewer will narrow `blm-norcal` to the rest.

## Not in scope
- National forests, NPS units and Wilderness: done in wave 1.
- Anything in the nine Bay counties except target 1.
- Paid or members-only sources; any page that needs a sign-in.
