# Research brief: Southern California rules, wave 1 (DRAFT: fixed targets; ranked targets follow the SoCal fetch)

For: the research runner (web access required).

**Process.** The process, hard rules and JSONL schema are those in [`norcal-wave1-brief.md`](norcal-wave1-brief.md), with these
later additions:
- `agency_match: "*"` for State Parks district rows;
- `county:A|B` scopes, and the new scopes `socal` (the 10 SoCal counties) and `ca` (all 58);
- `-vN` ids for replacements.

**Output.** `data/research/socal_wave1.jsonl`, plus a short summary: rows by status, blocked pages, and unconfirmed CPAD names.
At most 15 targets, about 20–30 rows.

**The SoCal counties.** Imperial, Kern, Los Angeles, Orange, Riverside, San Bernardino, San Diego, San Luis Obispo, Santa
Barbara, Ventura.

**Sources.**
- Every row needs a `source_url` (or `quote_url`) pointing at the primary page or regulation you read, even a Not verified row.
- Quote the order, regulation, compendium or code section itself, and put its number in `section_cite`. A rule that rests only
  on a FAQ, a brochure or a web page is kept, but the app treats it as weaker evidence.
- If a page only *cites* an order you could not read, write "order text not read" in `section_cite`.
- If a code section says nothing about model aircraft, drones or UAS, say so in `flags`.

**Names.** Confirm every `AGNCY_NAME` and `UNIT_NAME` on the CPAD service, limited to the SoCal counties.

**Already covered.** Rules already in `data/rules.csv` that reach SoCal through a unit name need no new row:
- the Death Valley NP compendium (`death-valley-norcal`);
- designated Wilderness (statewide overlay);
- any `unit_match` row whose park extends south.

Agency-wide NorCal rows (NPS, Forest Service, BLM, CDFW, USFWS, USACE) are scoped to NorCal on purpose. Each needs either a
SoCal row from this wave or a reviewer re-scope, where the cited regulation is statewide.

## Fixed targets (1–10)

1. **National Park Service, SoCal units.** Quote each superintendent's compendium (36 CFR 1.5) UAS closure, one row per unit:
   - Joshua Tree NP
   - Channel Islands NP
   - Santa Monica Mountains NRA
   - Cabrillo NM
   - Mojave National Preserve
   - Castle Mountains NM

   Note any designated launch area, which becomes a spot row with lat/lon.
2. **Forest Service, SoCal forests.** For Angeles, San Bernardino, Cleveland and Los Padres (its SoCal ranger districts), give
   each forest's current UAS position and any forest orders that close areas to UAS (36 CFR 261.50), for example the San Gabriel
   Mountains National Monument or fire-related orders.
   - Is the national "Recreational Drone Tips" page the operative rule there, or does a forest order restrict it?
   - Return `usfs-socal` (scope `socal`) plus one unit or county row per forest order.
3. **BLM California Desert District (CDCA).**
   - Supplementary rules (43 CFR 8365.1-6) or plan decisions on UAS for: the Barstow, Needles, Ridgecrest, El Centro and Palm
     Springs-South Coast field offices; Mojave Trails, Sand to Snow, and Santa Rosa and San Jacinto Mountains national
     monuments; Imperial Sand Dunes RA and Rasor OHV.
   - Also Carrizo Plain NM (Bakersfield FO, SLO/Kern).
   - Return `blm-socal` (scope `socal`) plus unit rows where a rule exists.
4. **State Parks, SoCal coast districts** (`agency_match: "*"`). Find the drone or UAS superintendent's order, if any, for each
   district and list its units: Channel Coast, Angeles, Orange Coast, San Diego Coast, and San Luis Obispo Coast (incl. Oceano
   Dunes SVRA under OHMVR). One row per district order.
5. **State Parks, SoCal inland and desert** (`agency_match: "*"`): Colorado Desert (Anza-Borrego Desert SP, Salton Sea SRA,
   Ocotillo Wells SVRA), Tehachapi, Inland Empire, and the Mojave Desert units (Red Rock Canyon SP, Antelope Valley poppy
   reserve). Same as target 4.
6. **Los Angeles County parks** (County Code Title 17 or the parks department rules) on model aircraft or drones. Separately,
   LA County beaches (Beaches and Harbors).
7. **Orange County (OC Parks), San Diego County (DPR) and Riverside County Regional Parks.** Each county code's parks chapter on
   model aircraft or drones. One row per county.
8. **San Bernardino, Ventura, Santa Barbara, San Luis Obispo, Kern and Imperial county parks.** Same as target 7. A Not
   verified row with sources is fine where nothing is found.
9. **Mountains Recreation and Conservation Authority / Santa Monica Mountains Conservancy** (Santa Monica Mountains, Verdugos,
   Puente Hills). The MRCA ordinance on drones.
10. **Military land (no-fly context).** The FAA National Security UAS Flight Restrictions already cover many installations in
    our data, so don't write rows for those. Instead:
    - list SoCal DoD installations whose land appears in CPAD or is publicly visible but has **no** NSUFR: Edwards AFB, NAWS
      China Lake, MCAGCC Twentynine Palms, Fort Irwin, MCB Camp Pendleton, Vandenberg SFB (SLO/Santa Barbara), NBVC Point Mugu,
      MCAS Miramar, Naval Base Coronado/North Island, March ARB;
    - quote each one's public drone or UAS policy.

    Summary only, unless an installation's land is in CPAD under a public owner.

## Ranked targets (11–15)
The top uncited public agencies by acreage × population from `scripts/rank_agencies.py --region ca` on the statewide build,
**added after the SoCal data fetch**. Likely candidates are LA City Recreation and Parks, the City of San Diego, and SoCal water
districts (MWD SoCal reservoirs, IID).

## Not in scope
- Nonprofit and private landowners (e.g. Catalina Island Conservancy, land trusts). The app already asks for the landowner's
  permission there.
- Anything already covered by a row in `data/rules.csv`.
- Paid, members-only or sign-in pages. Say so if a code host blocks automated reading, and don't use mirrors.
