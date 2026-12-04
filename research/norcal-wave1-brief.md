# Research brief: Northern California rules, wave 1

For: the research runner (web access required). Output comes back to the drone-rules repo as JSONL, which is merged with
`python3 -I scripts/merge_research.py <file>` and spot-checked by hand.
Repo context: `README.md` (Map data, Rules the app enforces), `data/regions.json` (the 48 counties), `data/rules.csv` (existing rows).

## Goal
Write one cited rule row per agency (or per park unit where the agency has no single rule) for the highest-impact landowners
in the 39 Northern California counties outside the Bay Area. About 25–30 rows. Anything you can't cite stays "Not verified".
Nothing is ever shown as allowed without a source and a date: the build refuses any status other than "Not verified" without
`source_url` and `verified_on`.

## Hard rules
1. **Primary sources only:** the agency's own rules page, posted order, compendium, ordinance or regulation (eCFR, CCR,
   county code). Third-party blogs, forums, drone-law sites and search snippets are not sources. If the only evidence is
   secondary, the row is "Not verified" and `flags` says what you found and where.
2. **Quote verbatim.** `quote` must be an exact substring of the text at `source_url` (or at `quote_url` when the text
   lives elsewhere, e.g. a PDF order). Use `...` to join two exact fragments. The weekly job re-opens the page and checks
   the quote is still there.
3. **`verified_on`** = the date you read the page (YYYY-MM-DD, America/Los_Angeles).
4. **Never invent or infer a permission.** "We found no ban" is not "Permitted". A row may be "Permitted" only if the text
   says drones/UAS/model aircraft may be flown or launched there; say any conditions in `permit_path` and `flags`.
   If unsure, "Not verified". Low-confidence "Permitted" is shown as not allowed anyway.
5. Takeoff/landing (`takeoff_landing`) and flying over (`overflight`) are separate. Set `overflight` only when the source
   addresses it; otherwise "Not verified".
6. **No private names:** contacts are offices, public phone numbers, public email inboxes or web forms. No staff names.
7. **Don't contact anyone.** No emails, forms or calls. If a site blocks automated reading (403), say so in `flags`
   and move on; don't work around it.
8. Don't change existing rows. For agencies that already have a Bay-only row (BLM, Reclamation, CDFW, USFWS), write a new
   row with `scope: "norcal-ex-bay"` and a new id ending in `-norcal`.

## JSONL schema (one JSON object per line)
All fields are strings. Field names are the `data/rules.csv` columns.

| field | meaning |
|---|---|
| `id` | new, unique, kebab-case, e.g. `nps-yosemite`, `usfs-norcal`, `sp-pfeiffer-big-sur` |
| `agency_match` | **exact** CPAD `AGNCY_NAME` (see "CPAD names" below). Several: `A \| B` |
| `unit_match` | exact CPAD `UNIT_NAME` for a single park/unit rule; empty for an agency-wide rule. Several: `X \| Y` |
| `scope` | agency-wide rows only: `norcal-ex-bay` (the 39 non-Bay counties), `norcal`, `statewide`, or `county:Placer\|Nevada`. Empty for unit rows |
| `region` | free text, e.g. `Sierra`, `North State`, `Central Coast` |
| `landowner` | agency name as people say it |
| `unit_name` | what the row covers, e.g. `Yosemite National Park` or `National Forest land outside Wilderness` |
| `jurisdiction_type` | e.g. `National park (36 CFR 1.5 compendium)`, `County park (County Code 12.04)` |
| `takeoff_landing` | `Prohibited`, `Permitted`, `Permit needed`, or `Not verified` |
| `overflight` | `Prohibited`, `Permit needed`, `Not restricted`, or `Not verified` |
| `overflight_note` | what the source says about flying over, or why it's unclear |
| `permit_path` | how to get permission (office, form name, lead time); `None` if no path |
| `contact` | public office contact |
| `source_url` | the page you read |
| `quote_url` | optional: where the quoted text is, if not on `source_url` |
| `section_cite` | e.g. `Yosemite Superintendent's Compendium (2025), 36 CFR 1.5(a)(1)` |
| `quote` | verbatim text from the page (see rule 2) |
| `verified_on` | `YYYY-MM-DD` |
| `confidence` | `high` (the rule text itself), `medium` (official agency page, not the rule text), `low` |
| `flags` | anything a reviewer should know: conflicts, seasonal closures, blocked pages, what's still unread |
| `lat`, `lon`, `radius_m`, `spot`, `closed_dates` | leave empty (`radius_m` `"0"`) unless it is a designated launch site |

Example (format only, not a real finding):
```json
{"id": "nps-example", "agency_match": "United States National Park Service", "unit_match": "Example National Park", "scope": "", "region": "Sierra", "landowner": "National Park Service", "unit_name": "Example National Park", "jurisdiction_type": "National park (36 CFR 1.5 compendium)", "takeoff_landing": "Prohibited", "overflight": "Not verified", "overflight_note": "Compendium covers launching, landing or operating from park lands; flying over from outside is not addressed.", "permit_path": "Written approval from the Superintendent only.", "contact": "Park headquarters, public line", "source_url": "https://www.nps.gov/example/learn/management/compendium.htm", "quote_url": "", "section_cite": "Superintendent's Compendium 2025, 36 CFR 1.5", "quote": "exact words copied from the page", "verified_on": "2026-12-05", "confidence": "high", "flags": "", "lat": "", "lon": "", "radius_m": "0", "closed_dates": "", "spot": ""}
```

## CPAD names
`agency_match` must equal CPAD's `AGNCY_NAME` exactly, and `unit_match` its `UNIT_NAME`. Confirmed from the Bay CPAD data:
`California Department of Parks and Recreation`, `United States National Park Service`, `United States Bureau of Land Management`,
`United States Bureau of Reclamation`, `United States Fish and Wildlife Service`, `California Department of Fish and Wildlife`,
`United States Army Corps of Engineers`, `California State Lands Commission`, `California Department of Water Resources`.
Not in the Bay data, so **confirm before use**: the Forest Service (expected `United States Forest Service`) and every county
park system below. Check names on the CPAD service (read-only, public):
`https://gis.cnra.ca.gov/arcgis/rest/services/Boundaries/CPAD_AgencyLevel/MapServer/0/query?where=COUNTY%3D%27Placer%27&outFields=AGNCY_NAME,UNIT_NAME&returnDistinctValues=true&returnGeometry=false&f=json`
(change the county). If a name can't be confirmed, still return the row and put `CPAD name unconfirmed` in `flags`.

## Wave 1 targets, in priority order
Priority = acres x nearby population (provisional: the exact ranking comes from `scripts/rank_agencies.py` once the NorCal
CPAD data is in). Rows per target are a guide.

1. **National Park Service, agency-wide** (1 row, `scope: "norcal-ex-bay"`): the NPS-wide rule (36 CFR 1.5 compendia /
   Policy Memorandum 14-05: launching, landing or operating UAS on NPS lands prohibited unless approved in writing).
   Cite an nps.gov page or the eCFR/compendium text that states it.
2. **NPS units** (up to 9 rows, one per unit, `unit_match` = CPAD unit name, from each park's Superintendent's Compendium):
   Yosemite, Lassen Volcanic, Redwood (joint with State Parks: note it), Pinnacles, Sequoia and Kings Canyon, Whiskeytown NRA,
   Lava Beds NM, Devils Postpile NM, Death Valley (Inyo County part). Only where the compendium text is readable; otherwise
   the agency row covers them.
3. **Forest Service, outside Wilderness** (1 row, `scope: "norcal-ex-bay"`): what fs.usda.gov says about recreational drones
   on National Forest System land outside Wilderness (and wildfire TFRs). Wilderness is already a separate no-launch overlay;
   don't repeat it. If the page only says "check with the local office", this is "Not verified".
4. **Wilderness overlay re-check** (no new row; note in your summary): confirm the Wilderness Act text at
   16 U.S.C. 1133(c) (law.cornell.edu or govinfo) and 36 CFR 261.18 (eCFR) so the existing `wilderness` row can cite the
   statute directly. Return the exact quotes and URLs.
5. **California State Parks, by district** (8–12 rows): for each district posted order that covers drones, one row with
   `unit_match` listing the CPAD unit names it covers (from the district's order or parks.ca.gov unit pages). Priorities:
   Monterey District (Big Sur coast: Pfeiffer Big Sur, Julia Pfeiffer Burns, Andrew Molera, Point Lobos), Sierra District
   (Lake Tahoe: Emerald Bay, D.L. Bliss, Ed Z'berg Sugar Pine Point, Donner Memorial), North Coast Redwoods, Sonoma-Mendocino
   Coast (Mendocino units), Santa Cruz District, Gold Fields, Capital, Northern Buttes, Central Valley.
   Statewide page: parks.ca.gov page_id=29229 (allowed unless a posted order prohibits; banned in natural/cultural preserves
   and state wilderness). A unit with no order you can read stays "Not verified".
6. **BLM, outside the Bay** (1 row, `blm-norcal`, `scope: "norcal-ex-bay"`): a primary BLM text on recreational drones
   outside wilderness. The Bay row (`blm-general`) is low-confidence and inferred from absence; don't copy that.
7. **Bureau of Reclamation** (1 row, `usbr-norcal`, `scope: "norcal-ex-bay"`): 43 CFR 423.41 (eCFR), plus any NorCal
   reservoir-specific order (Shasta Lake is USFS-managed: say so).
8. **CDFW** (1–2 rows, `-norcal`, `scope: "norcal-ex-bay"`): wildlife areas and ecological reserves (14 CCR 550 / 630) as
   they apply to drones.
9. **USFWS National Wildlife Refuges** (1 row, `usfws-norcal`, `scope: "norcal-ex-bay"`): 50 CFR (e.g. 27.34) or the
   refuge-system UAS policy; Sacramento NWR complex, Klamath Basin refuges, San Luis NWR.
10. **County park systems outside the Bay** (5–10 rows, agency-wide, `scope: "county:<County>"`): Sacramento County
    Regional Parks (incl. American River Parkway), Placer County Parks, Monterey County Parks, Santa Cruz County Parks,
    San Joaquin County Parks, Fresno County Parks, El Dorado County Parks, Nevada County, Shasta County, Humboldt County Parks.
    Cite the county code section or the parks department's rules page.

Stop at about 30 rows. Lower-priority agencies keep the automatic "Not verified - owner X" answer.

## Deliverable
- `data/research/norcal_wave1.jsonl` (one row per line, UTF-8), plus a short summary: rows by status, anything blocked,
  any CPAD names you couldn't confirm, and the Wilderness quotes from target 4.
- About 10% of rows get re-read by hand before merge; a row whose quote isn't on its page is dropped.
