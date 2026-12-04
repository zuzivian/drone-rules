# Research brief: Northern California rules, wave 3

For: the research runner (web access required). The process, hard rules and JSONL schema are the same as
[`norcal-wave1-brief.md`](norcal-wave1-brief.md), with the additions in [`norcal-wave2-brief.md`](norcal-wave2-brief.md):
`agency_match: "*"` for State Parks unit rows, the `norcal-ex-bay` and `county:A|B` scopes, and `-v2` ids for replacements.
Output: `data/research/norcal_wave3.jsonl` plus a short summary (rows by status, blocked pages, unconfirmed CPAD names).
At most 15 targets, about 15–25 rows.

**Every row needs a `source_url`** (or a `quote_url`) pointing at the primary page or regulation you read, even when the row
is Not verified. A Not verified row then cites what was checked and found nothing. A row with no source is dropped at merge.

Confirm every `AGNCY_NAME` and `UNIT_NAME` on the CPAD service as in wave 2. Names listed below come from CPAD 2026a
(fetched 2026-12-04).

## Targets (1–3 fixed; 4–15 ranked by uncited CPAD acreage outside the Bay, from `scripts/rank_agencies.py`)

1. **Sierra District or Gold Fields District?** For Empire Mine SHP, Malakoff Diggins SHP and South Yuba River SP: which district
   operates each unit, and does Sierra District Superintendent's Order 683-25-005 (the Emerald Bay order, which covers "any State
   Park unit owned or operated as part of the Sierra District") apply to them? Today Malakoff Diggins is Prohibited under
   `sp-sierra-district`, while Empire Mine and South Yuba are Permit needed ("Drones are not permitted unless a special permit is
   granted"). Return a `-v2` row for whichever is wrong, quoting the order or the district page that lists the unit.
2. **Alabama Hills boundary.** `blm-bishop-alabama-hills` (Permit needed) has no map area, because CPAD has no "Alabama Hills
   Recreation Area" unit. Find an official boundary layer: BLM National Landscape Conservation System, the BLM California
   ArcGIS hub, or the Alabama Hills National Scenic Area designation. Give its **REST or GeoJSON URL** and the layer and field
   that identify the area. No row needed; put it in the summary. Don't download data.
3. **BLM field offices with no readable rule** (Redding, Arcata, Ukiah, Eagle Lake, Applegate, Alturas, Mother Lode). Look
   for drone/UAS language in each office's **supplementary rules** (Federal Register, 43 CFR 8365.1-6), in recreation-area
   rules (e.g. King Range NCA, Fort Ord NM, Berryessa Snow Mountain NM, Headwaters Forest Reserve), or on official pages.
   One row per unit that has a rule. Use `unit_match` with the CPAD unit name if there is one; otherwise use a
   `scope: "county:..."` agency row for that office's counties, and say which counties.
4. **LA Department of Water and Power, Inyo and Mono** (`Los Angeles - Department of Water and Power, City of`; 372k acres,
   mostly a unit named "Los Angeles Department of Water and Power"). LADWP's Owens Valley recreation-use rules for its land.
5. **California State Lands Commission** (273k acres; e.g. Mono Lake Tufa State Reserve, and unnamed State Lands parcels
   in Inyo, Lassen, Mendocino, Modoc, Mono, Lake and Shasta). The State Lands Commission's rules for public use of its lands.
   Mono Lake Tufa SNR is operated by State Parks, so check its unit page.
6. **California State Parks, units no district row lists yet** (257k acres; `agency_match: "*"`). Largest: Sinkyone Wilderness
   SP, Mendocino Headlands SP, MacKerricher SP and Montgomery Woods SNR (all Mendocino); Hollister Hills SVRA (San Benito);
   Tolowa Dunes SP (Del Norte); Humboldt Lagoons SP and Grizzly Creek Redwoods SP (Humboldt); Burton Creek SP (Placer).
   Add each to its district's order where the order covers it. The Sonoma-Mendocino Coast, North Coast Redwoods and
   Sierra orders already exist: quote the same order and list the extra units in a new row per district.
7. **CAL FIRE demonstration state forests** (`California Department of Forestry and Fire Protection`; 85k acres): Jackson
   (Mendocino), Latour, Big Bend, Miller and Noble (Shasta), Mountain Home (Tulare), Boggs Mountain (Lake), Soquel (Santa Cruz),
   Emigrant Gap (Placer). State forest public-use rules (14 CCR, or each forest's visitor rules).
8. **California Department of Water Resources** (58k acres outside the Bay; e.g. Sherman Island and Twitchell Island in
   Sacramento, Arroyo Pasajero in Fresno). DWR's public-access or recreation rules for its lands.
9. **US Army Corps of Engineers outside the Bay** (`United States Army Corps of Engineers`; new id `usace-norcal`,
   `scope: "norcal-ex-bay"`): 36 CFR 327 as it applies to UAS at Corps lakes (New Hogan, Pine Flat, Black Butte, Success,
   Lake Mendocino, Hensley, Eastman), or each lake's posted rules. The Bay row is `usace-general`.
10. **University of California reserves** (`University of California`; 32k acres outside the Bay: Merced Vernal Pools,
    Sierra Foothill REC, Landels-Hill Big Creek, Angelo Coast Range, Hastings). UC Natural Reserve System access rules.
11. **EBMUD outside the Bay** (`East Bay Municipal Utility District`; Pardee and Camanche reservoirs in Amador, Calaveras and
    San Joaquin). The Bay row `ebmud-watershed` is Bay-scoped. New id `ebmud-foothills`, `scope: "county:Amador|Calaveras|San Joaquin"`.
12. **Metropolitan Water District of Southern California** (20k acres in San Joaquin and Contra Costa, Delta islands). Public-access rules.
13. **Monterey County Water Resources Agency** (12k acres, Monterey). Public-use rules for its lands.
14. **Monterey Peninsula Regional Park District** (12k acres, Monterey). District ordinance or park rules on drones or model aircraft.
15. **Stanislaus County parks** (`Stanislaus, County of`; 8k acres). County code (parks chapter) or the parks department rules page.

Nonprofit and private landowners (The Nature Conservancy, Wildlands Conservancy, land trusts) are out of scope. The app
already tells pilots they need the landowner's permission there.

## Not in scope
- Anything already covered: NPS, the Forest Service, Wilderness, USFWS, CDFW, Reclamation, or any row in `data/rules.csv`,
  except a `-v2` replacement under target 1.
- Paid, members-only or sign-in pages; Municode or other code hosts that block automated reading (say so; don't use mirrors).
