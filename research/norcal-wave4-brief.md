# Research brief: Northern California rules, wave 4

For: the research runner (web access required). The process, hard rules and JSONL schema are the same as in
[`norcal-wave1-brief.md`](norcal-wave1-brief.md), plus these additions from [`norcal-wave2-brief.md`](norcal-wave2-brief.md):
- `agency_match: "*"` for State Parks unit rows;
- the `norcal-ex-bay` and `county:A|B` scopes;
- `-v2` ids for replacements.

**Output:** `data/research/norcal_wave4.jsonl`, plus a short summary: rows by status, blocked pages, and unconfirmed CPAD
names. At most 14 targets, about 15–25 rows.

**Every row needs a `source_url`** (or a `quote_url`) pointing at the primary page or regulation you read, even when the row
is Not verified. A Not verified row then cites what was checked and found nothing. A row with no source is dropped at merge.

**Quote the order, regulation or code section itself wherever one exists**, and put its number in `section_cite`, for
example "Order No. 651-24-002" or "14 CCR 4319". Rows whose rule comes only from a FAQ, a brochure or a web page are
kept, but the app treats them as weaker evidence. If a page only *cites* an order you could not read, say "order text not
read" in `section_cite`.

Confirm every `AGNCY_NAME` and `UNIT_NAME` on the CPAD service, as in wave 2. The names below come from CPAD 2026a
(fetched 2026-12-04).

## Targets

1. **UC Natural Reserve System units not covered yet** (`University of California`). Wave 3's `uc-nature-reserves-norcal`
   (Permit needed under the UC UAS safety policy) covers only Merced Vernal Pools, Landels-Hill Big Creek, Angelo Coast Range
   and Hastings. For each unit below, confirm that it is a UC NRS reserve (or say what it is). Quote any reserve-specific
   drone or access rule. One `-v2` row for `uc-nature-reserves-norcal` that lists every confirmed NRS unit is fine. The units:
   - McLaughlin Natural Reserve (Lake)
   - Fort Ord Natural Reserve (Monterey)
   - Younger Lagoon Reserve (Santa Cruz)
   - Valentine Eastern Sierra Reserve - Valentine Camp (Mono)
   - Hans Jenny Pygmy Forest Reserve (Mendocino)
   - UC Santa Cruz Campus Natural Reserve (Santa Cruz)
2. **BLM: the gap wave 3 left open.**
   - **Northwest California Integrated RMP** (approved Nov 8, 2024; BLM ePlanning project 2012803). Wave 3 couldn't read the
     plan text. Find the approved plan or its Record of Decision as a PDF, and quote any UAS, drone or aircraft decision
     (allowable uses, closures, special recreation management areas).
   - Also check whether **Eagle Lake, Applegate or Alturas** has issued supplementary rules since wave 3 (Federal Register,
     43 CFR 8365.1-6).
   - Write a row only where a rule exists; otherwise just the summary. `blm-norcal` stays the fallback.
3. **State Parks, North Coast units with no district row yet** (`agency_match: "*"`). Wave 3 added district rows for the
   Sonoma-Mendocino Coast District (`sp-sonoma-mendocino-coast-district-v2`, Order 651-24-002) and the North Coast Redwoods
   District (`sp-north-coast-redwoods-district-v2`). For each unit below, find which district operates it and whether that
   district's order or notice covers it.
   - Mendocino: Manchester SP, Hendy Woods SP, Jug Handle SNR, Navarro River Redwoods SP, Mendocino Woodlands SP,
     Smithe Redwoods SNR, Standish-Hickey SRA.
   - Humboldt: Benbow SRA, John B. Dewitt Redwoods SNR, Harry A. Merlo SRA, Sue-meg SP, Little River SB, Trinidad SB.

   Return `-v3` rows for the two district rows, each listing its full unit set (keep every unit from the -v2 row).
4. **State Parks, Sierra and Tahoe units.** Does Sierra District Order 683-25-005 ("any State Park unit owned or operated as
   part of the Sierra District") cover these units?
   - Bodie SHP (Mono)
   - Washoe Meadows SP (El Dorado)
   - Lake Valley SRA (El Dorado)
   - Ward Creek Property (Placer)

   If Bodie belongs to another district, name the district and quote its rule.
5. **State Parks, Diablo Range District outside the Bay.** Order 004-25-680-680 names 14 units, and wave 3's
   `sp-diablo-range-district` row lists only Hollister Hills SVRA. Add Brannan Island SRA and Delta Meadows (CPAD:
   "Delta Meadows Park Property"), both in Sacramento County, quoting the same order. Return a `-v2` row.
6. **State Parks, Monterey District additions.** Is Point Lobos Ranch (CPAD "Point Lobos Ranch") or Fort Ord Dunes SP covered
   by District Superintendent's Order 720-26-004 (the order behind `sp-monterey-district-v2`)? Return a `-v3` row if so.
7. **State Parks, other districts.** For each unit, give its district and that district's drone rule:
   - Dos Rios Ranch (Stanislaus; CPAD "Dos Rios Ranch")
   - Colonel Allensworth SHP (Tulare)
   - Sunset SB (Santa Cruz)
   - Deer Creek Hills (Sacramento; CPAD lists State Parks as owner, so confirm who operates it)
8. **Dye Creek Preserve** (Tehama; CPAD owner `California State Controller`, 37,902 acres; also Kopta Slough, 662 acres).
   Who operates it, and what are its public-access and drone rules? If it is a Nature Conservancy preserve, say so and write
   no row; the app already asks for the landowner's permission there.
9. **Contra Costa Water District outside the Bay** (Corral Hollow, San Joaquin; 3,860 acres). The Bay row `ccwd-los-vaqueros`
   quotes CCWD Ordinance 14-01. Does that ordinance, or another CCWD rule, cover Corral Hollow? New id `ccwd-norcal`,
   `scope: "county:San Joaquin"`.
10. **City of Sacramento parks** (`Sacramento, City of`; e.g. Ueda Parkway, North Natomas Regional Park, Hansen Ranch). Sacramento
    City Code (parks chapter) on model aircraft or drones, or the parks department rules page.
11. **Natomas Basin Conservancy** (Sutter, Sacramento; 4,692 acres of habitat preserves, e.g. Sills, Fisherman's Lake,
    Lucich South). Public-access rules for its preserves.
12. **City of Chico** (`Chico, City of`; Bidwell Park 3,591 acres, Bidwell Ranch Preserve, Foothill Preserve). Chico Municipal
    Code (Bidwell Park and Playground chapter) on model aircraft or drones.
13. **City of Santa Cruz** (`Santa Cruz, City of`; Loch Lomond Recreation Area, Pogonip Open Space Preserve, DeLaveaga Park).
    Santa Cruz Municipal Code (parks chapter) and Loch Lomond's posted rules.
14. **California Tahoe Conservancy** (Placer and El Dorado; 6,537 acres of unnamed sites). The Conservancy's public-use rules
    for its lands (regulation, board policy or posted rules).

## Not needed this wave
- **Alabama Hills boundary.** Wave 3 found the official layer: the BLM CA NLCS FeatureServer, layer 0, with
  `NLCS_NAME = 'Alabama Hills National Scenic Area'`. Mapping it is a code change on our side, not research.
- **Nonprofit and private landowners** (The Nature Conservancy, Wildlands Conservancy, land trusts). The app already tells
  pilots they need the landowner's permission there.

## Not in scope
- Anything already covered: NPS, the Forest Service, Wilderness, USFWS, CDFW, Reclamation, USACE, or any row in
  `data/rules.csv`, except the `-v2`/`-v3` replacements named above.
- Paid, members-only or sign-in pages. Municode or other code hosts that block automated reading: say so, and don't use
  mirrors.
