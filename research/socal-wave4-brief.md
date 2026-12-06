# Research brief: Southern California rules, wave 4

For: the research runner (web access required).

**Process.** The process, hard rules and JSONL schema are the same as waves 1–3 (`socal-wave3-brief.md` and earlier):
- `agency_match: "*"` for State Parks unit or district rows.
- `county:A|B`, `socal`, `ca` and `ca-ex-bay` scopes.
- `-vN` ids for replacements; a wave-3 row you improve gets a `-v2` id.

**Output.** `data/research/socal_wave4.jsonl`, plus a short summary listing rows by status, blocked pages and unconfirmed CPAD
names. 15 targets, about 25–35 rows.

**Out of scope.** Public agencies only. Nonprofit land, private land, homeowner associations, utilities' private land and
private names are out of scope. Military land stays summary-only.

**Sources.** Same rules as before:
- Every row needs a primary `source_url` (or `quote_url`), even a Not verified row. A relay-shortened document id is not a link.
- Official agency or .gov document ids stay in the URL; give the full link.
- Quote the order, regulation or code section itself, and put its number in `section_cite`.
- A FAQ, brochure or web page is weaker evidence: say so in `flags`.
- If the rule says nothing about drones, UAS or model aircraft, the row is Not verified. Say what you read in `flags`. Never
  infer permission from silence.
- A filming permit, special-event guideline or commercial-use form is not a rule for recreational flying: Not verified.
- A rule limited to part of a unit (a sub-area, a season, an emergency period) says so in `flags`. The reviewer won't apply it
  to the whole unit without a boundary.

**Names.** Confirm every `AGNCY_NAME` and `UNIT_NAME` on the CPAD service, limited to the SoCal counties.

**Scope.** An agency-wide row (empty `unit_match`) needs an explicit `scope`, because an empty scope means the Bay counties. A
row that should cover only some of an agency's units lists them in `unit_match`.

**Spots.** A designated flying field is a spot row only with its own coordinates (not a street address or an approximate
centre) and a radius that stays on the field. Coordinates from a club or city map page are fine if you cite the page.

**Already handled, so no rows needed:**
- Every wave-1 to wave-3 row.
- NPS, USFWS, CDFW wildlife areas, USACE and Reclamation, which have statewide rows.
- The five named SoCal national forests (`usfs-socal`).

## Part A: wave-3 pages that were blocked or unclear

1. **Baylis Park Picnic Area** (Forest Service, San Bernardino NF). The fs.usda.gov unit page returned 403.
   - Retry it, or use the San Bernardino NF alerts or recreation pages, to confirm which forest unit administers it and whether
     a picnic-area rule mentions drones.
   - Also find the administering agency and CPAD name for "Southern California Edison mitigation" (Los Angeles).
2. **Rancho Palos Verdes and Sierra Madre municipal codes.** Municode returned 403.
   - RPVMC §12.16.040 (and the parks chapter) on drones or model aircraft. Read it on another mirror (amlegal, ecode360,
     codepublishing, or the city clerk's PDF).
   - Sierra Madre's parks chapter, the same way.
   - The Point Vicente Park / Civic Center RC field (wave 3 summary: motorized drones with a SCORCH permit, approx. 33.74528,
     -118.4046). If the city or club publishes the field's own location, give it as a spot row with that source.
3. **Glendora.** The qcode table of contents is JavaScript-only. Find the parks chapter text (a PDF, a codified-ordinance
   mirror, or council ordinance) on drones or model aircraft.
4. **Chino Hills §12.40.110**, adopted text. Wave 3 quoted the January 2020 staff-report draft. Read the adopted section
   (city code host or certified ordinance PDF) and confirm:
   - the list of parks where drones are banned (is English Springs Park on it?);
   - the operating conditions.

   Give `city-chino-hills-parks-v2`.
5. **Chuckwalla National Monument** (BLM). CPAD lists it as "Unnamed site - Other Federal" (Riverside about 3,900 acres,
   Imperial). Find:
   - the proclamation or BLM interim management guidance on aircraft or UAS;
   - whether BLM is the manager.

   Give one row, Not verified if the guidance is silent.

## Part B: next public-agency gaps (rank_agencies on the live statewide build, main bee0ed4)

6. **State Parks units still without a row** (`agency_match: "*"`):
   - Harmony Headlands SP and Estero Bluffs SP (SLO);
   - Tomo-Kahni SHP (Kern);
   - Arthur B. Ripley Desert Woodland SP, Nicholas Flat Natural Preserve, Kenneth Hahn SRA and Placerita Canyon SP (Los Angeles);
   - San Elijo SB (San Diego);
   - Heber Dunes SVRA (Imperial);
   - McGrath SB (Ventura).

   Give each unit's posted superintendent's order on drones, or its district order if the unit is in that order's list. Where a
   unit has no posted order, give a Not verified row citing the orders index you read.
7. **Imperial Irrigation District**, lands outside the Salton Sea unit (Imperial, about 18,000 acres). Public-use rules, if any.
   Closed operational land without a drone rule is Not verified.
8. **City of Santa Barbara** parks and open space (about 7,700 acres). Municipal code on drones or model aircraft in parks.
9. **Western Riverside County Regional Conservation Authority**, conserved lands beyond the unit covered in wave 1.
   - Does RCA have one public-use rule for all its conserved lands?
   - Agency-wide row, scope `county:Riverside`.
10. **Santa Clarita Watershed Recreation and Conservation Authority, Los Cerritos Wetlands Authority and Watershed
    Conservation Authority** (joint powers authorities, Los Angeles and Orange). Each one's rules on drones. Some adopt the MRCA
    ordinance: say which. One row each.
11. **Orange County cities:** Laguna Beach, San Juan Capistrano, Anaheim, Fullerton and Huntington Beach. Each city's code on
    drones or model aircraft in parks or open space, one row per city.
12. **North San Diego County:** Carlsbad and San Marcos parks and open space, plus Olivenhain, Ramona and Yuima municipal water
    districts (reservoir and open-space public-use rules). One row each.
13. **Inland water and flood agencies:**
    - Orange County Water District (Riverside lands);
    - San Bernardino Valley Water Conservation District;
    - San Bernardino County Flood Control District;
    - Coachella Valley Water District.

    Public-use rules, one row each. Closed land without a drone rule is Not verified.
14. **Los Angeles County cities:** Palos Verdes Estates, Malibu, Calabasas, Walnut, Palmdale, Lancaster, Duarte, West Covina
    and La Verne. Each city's code on drones or model aircraft in parks, one row per city.
15. **Orange County Transportation Authority preserves** (Measure M2 Environmental Mitigation preserves) **and the City of
    Redlands** (San Bernardino). The preserves' public-use rules and Redlands' parks code. One row each.

**Also note in the summary (no rows needed):**
- Designated model-aircraft or drone fields you find, with their own coordinates and source.
- Any rule that covers only part of a unit, so the reviewer can decide whether a boundary exists.
