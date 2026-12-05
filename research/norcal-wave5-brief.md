# Research brief: Northern California rules, wave 5

For: the research runner (web access required).

**Process.** The process, hard rules and JSONL schema are those in [`norcal-wave1-brief.md`](norcal-wave1-brief.md), plus these
additions from wave 2 onward:
- `agency_match: "*"` for State Parks unit rows;
- the `norcal-ex-bay` and `county:A|B` scopes;
- `-vN` ids for replacements.

**Output.** `data/research/norcal_wave5.jsonl`, plus a short summary: rows by status, blocked pages, and unconfirmed CPAD
names. At most 14 targets, about 15–25 rows.

**Sources.**
- Every row needs a `source_url` (or `quote_url`) pointing at the primary page or regulation you read, even a Not verified row.
- Quote the order, regulation or code section itself wherever one exists, and put its number in `section_cite`. A rule that
  rests only on a FAQ, a brochure or a web page is kept, but the app treats it as weaker evidence.
- If a page only *cites* an order you could not read, write "order text not read" in `section_cite`.
- If a code section says nothing about model aircraft, drones or UAS, say so in `flags` ("read in full; no drone/model aircraft
  provision").

**Names.** Confirm every `AGNCY_NAME` and `UNIT_NAME` on the CPAD service. The names below come from CPAD 2026a, fetched
2026-12-04, and the targets were picked from what is still unresearched after wave 4.

## Targets

1. **BLM Northwest California Integrated RMP.** The ROD was signed Sept 18, 2024; the Notice of Availability is 89 FR 89656
   (Nov 13, 2024). Wave 4 could not read the plan text, because BLM ePlanning project 2012803 is a JavaScript app. Try:
   - the Federal Register notice's linked documents;
   - govinfo.gov;
   - a direct PDF link to the Approved RMP or the ROD.

   Quote any UAS, drone or aircraft decision. Write a row only if one exists; otherwise the summary only. `blm-norcal` stays
   the fallback.
2. **Santa Cruz Municipal Code ch. 13.08 (Beaches and Parks).** Code Publishing returned 403 in wave 4. Try the city clerk's
   ordinance PDFs or council agenda packets for the parks chapter; don't use mirrors. If the code can be read, return
   `city-santa-cruz-parks-v2`.
3. **State Parks, Mendocino coast units still without a district row** (`agency_match: "*"`):
   - Caspar Headlands SB
   - Westport-Union Landing SB
   - Greenwood SB
   - Schooner Gulch SB
   - Reynolds Wayside Campgrounds
   - Admiral William Standley SRA

   Name the district for each: Sonoma-Mendocino Coast (Order 651-24-002) or North Coast Redwoods. Return `-v4` rows for whichever district rows change
   listing every unit (keep all v3 units).
4. **State Parks, other units still without a row:**
   - Fremont Peak SP (Monterey/San Benito): is it among the 14 units named in Diablo Range District Order 004-25-680-680? If so,
     return `sp-diablo-range-district-v3`.
   - Monterey SB (Monterey): Monterey District Order 720-26-004.
   - Thornton SB (San Mateo): Santa Cruz District.
   - California Indian Heritage Center (Yolo): Capital District.
   - Sonoma SHP (Sonoma) and Marconi Conference Center SHP (Marin): Bay Area District Order 660-16-038.

   Seacliff SB is **not** a target: it already has its designated-field spot row.
5. **Hoopa Valley Tribe** (Hupa Mountain, Humboldt; 9,568 acres). Any published tribal code or natural-resources rule on
   drones or aircraft on tribal land. Public documents only. If none is published, write a Not verified row that cites what
   was checked.
6. **Fall River Resource Conservation District** (Shasta; McArthur Swamp 5,879 acres, North Fall River Lake, Hat Creek Gun
   Club). Public-access rules.
7. **Kaweah Delta Water Conservation District** (Tulare; "Mitigation Preserve", 4,601 acres). Public-access rules.
8. **City of Roseville parks** (Placer; Ravine Trail and other open space). Roseville Municipal Code (parks chapter) on model
   aircraft or drones.
9. **California State University** (Swanton Pacific Ranch, Santa Cruz, 3,202 acres; Cal Poly). The CSU or Cal Poly UAS policy
   for its property.
10. **San Joaquin River Conservancy** (Fresno and Madera; Spano River Ranch, Sycamore Island, Van Buren Unit). Conservancy
    regulations (14 CCR) or posted rules. Several units are managed by the San Joaquin River Parkway and Conservation Trust,
    so name the operator.
11. **Sacramento Regional County Sanitation District** (Bufferlands, 1,908 acres). Public-access rules.
12. **SMUD, Rancho Seco Recreational Area** (Sacramento, 1,484 acres). Posted park rules.
13. **City of Modesto parks** (Tuolumne River Regional Park, 477 acres). Modesto Municipal Code (parks).
14. **City of Fresno parks** (Woodward Regional Park, Jensen-West, Roeding Park). Fresno Municipal Code (parks).

## Not in scope
- **Nonprofit and private landowners** (The Nature Conservancy, Wildlands Conservancy, land trusts; e.g. Dye Creek Preserve,
  which is a TNC preserve).
- **Central Valley Flood Protection Board wildlife areas.** CDFW manages them, and the managing-agency rule (14 CCR 550)
  already applies.
- **State Lands Commission and DWR land in the Bay counties.** Their rows say no rule exists, so that is a scope change on our
  side, not research.
- **Anything already covered by a row** in `data/rules.csv`, except the `-vN` replacements named above.
- **Paid, members-only or sign-in pages.** Say so if a code host blocks automated reading, and don't use mirrors.
