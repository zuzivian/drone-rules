# Research brief: SoCal designated flying sites

For: the research runner (web access required).

**Why.** The app shows no Permitted launch places in Los Angeles, San Diego or the other big Southern California cities. The
parks codes we cite ban model aircraft and drones *except in designated areas*. We have never researched those designated
sites, so SoCal has only one spot row. This wave finds the official designations and turns each into a spot row: a small circle
with its own coordinates, the permit path and an airspace note.

**Process.** The hard rules and JSONL schema are the same as earlier waves (`socal-wave4-brief.md` and before). In short:
- **Public agencies only.** No contact with any agency, no private names, no private land.
- **Never invent rules or places.** No designation found means no row.
- **Full primary links.** Official .gov document ids stay in the URL. A relay-shortened document id is not a link.

**Output.** `data/research/socal_sites.jsonl` (spot rows, plus Not verified rows where the brief asks for them) and a short
summary. The summary covers:
- sites found, per agency;
- jurisdictions with no designation found;
- blocked pages;
- each site's airport check (below).

Expect about 15–30 rows.

## What counts as a designated site

- **The agency itself must designate the site.** That means a board or council resolution, a code section, a posted
  superintendent's or director's order, an official parks page, or an official permit page that names the site. A club-run
  field on public land counts only if the agency designates it, for example by naming it on its own page or issuing a
  special-use permit or lease you can link to. A club website, AMA listing, forum or map app alone is not a designation.
- **The site must be for powered model aircraft or drones.** A glider-only or "motorless" site gets no spot row. Mention it in
  the summary.
- **If the designation says "model airplanes" and drones aren't named,** the row may still be written. Say so in `flags`, the
  way the city rows do.
- **Filming permits, special-event permits and commercial-use forms are not designations** for recreational flying.

## Spot row fields

- **`id`:** `<agency-slug>-<site-slug>-field`, for example `county-la-santa-fe-dam-field`.
- **`spot`:** `"yes"`.
- **`lat` / `lon`:** the field's own coordinates, never a street address geocode or a park centre.
  - Acceptable sources: coordinates the agency publishes, or a point read from an official site map that marks the flying area.
  - Say which in `flags`. If you can only place the park, not the field, write no spot row and list the site in the summary.
- **`radius_m`:** small enough to stay on the flying area, normally 40–120 m. Say what bounds it (the runway, the turf field,
  the posted area).
- **`agency_match` / `unit_match`:** the exact CPAD `AGNCY_NAME` and `UNIT_NAME` of the land under the coordinates.
  - Check them on the CPAD service, and also report CPAD's managing agency (`MNG_AGNCY`) there.
  - Why it matters: the app lets a spot win only when every area at that point has the same owner as the spot. If the field
    sits on land owned by another agency (for example a federal flood-control basin leased to a county or city), the
    designation also needs that owner's authorization.
  - Report the owner's rule and any authorization you find. For Corps of Engineers land, that is 36 CFR 327.4(a): aircraft
    "at locations other than those designated by the District Commander" are prohibited. Say whether the Corps itself
    designated or approved the site.
- **`takeoff_landing`:**
  - **Permitted:** anyone may fly there under federal rules without asking the agency. Put the site's caveats in
    `condition`, in one short sentence: hours, AMA membership, club rules, powered or electric only.
  - **Permit needed:** a permit, written authorization, membership the agency requires, or fee is needed first. Put how to
    get it in `permit_path`.
- **`closed_dates` / hours:** any seasonal closures or posted hours.
- **Source fields:** `source_url` (the designation), `section_cite`, `quote` (the designating text), `verified_on`,
  `confidence`.
- **Airspace note:** put it in `flags`, starting with `AIRSPACE:`.
  - The FAA UAS Facility Map ceiling at the coordinates (0, 50, 100 … 400 ft, or "not in a facility map grid").
  - The nearest airport or heliport, its distance in miles and its airspace class.
  - Whether the FAA recognizes the site as a fixed flying site (FRIA or similar), if you can tell from an FAA source.

## The Los Angeles 5-mile rule (LAMC §56.31)

Our row `la-city-uas` quotes LAMC §56.31(b)(1): "No Person shall operate any Model Aircraft within the City of Los Angeles and
within 5 miles of an airport without the prior express authorization of the airport air traffic control tower."

1. Quote §56.31's definition of "airport". Does it include heliports and airports outside the city limits?
2. For every site inside the City of Los Angeles, give the distance to each airport within 5 miles, and say whether the site is
   outside every 5-mile ring.
3. If a site is inside a ring, does the city, the agency or the tower publish a standing authorization for that site? Quote it
   if so. If not, say so plainly. The row then needs that in `permit_path`, and the reviewer will decide whether it can be
   Permitted.

## Targets

These are the jurisdictions whose codes we cite with a designated-area exception, plus the large SoCal park agencies.
One numbered target can yield several rows.

1. **Los Angeles County Parks (DPR).** Our row `county-los-angeles-parks` quotes the county FAQ: "Two designated locations
   to fly drones: Santa Fe Dam State Recreation Area and Whittier Narrows Community Regional Park."
   - For each park, find the flying area itself on a county page or site map, with its rules: hours, permit, membership.
   - Give the CPAD owner and manager at the field, and whether the Corps of Engineers designated or approved it under 36 CFR
     327.4 if the land is Corps land.
   - Also read County Code §§17.04.630, 17.12.425 and 12.08.290 on an official host, and quote the designated-area text.
2. **City of Los Angeles, Recreation and Parks.** LAMC §63.44(B)(8) allows model aircraft "only in areas specifically set
   aside therefor".
   - Find any Board of Recreation and Park Commissioners action, Department page or permit that sets aside a model-aircraft
     or drone area. Model-aircraft fields in the Sepulveda Basin are the likely place to look.
   - Give the owner and manager at each field. Sepulveda Basin is a Corps flood-control basin, so check the Corps
     authorization too.
   - Do the §56.31 airport check above.
3. **San Diego County Parks (DPR).** County Code §41.130(d) allows drones "in an area specifically designated by the Department
   for that use and with written authorization".
   - Find the Department's list or map of designated areas, and its UAS Drone Application on sdparks.org: who issues it, cost,
     how long it takes.
   - Give one spot row per designated area that has coordinates.
4. **City of San Diego.**
   - SDMC §63.0201(b) covers motorless model gliders only, so it doesn't count. Confirm whether any city code section,
     Council resolution or Parks and Recreation page designates a powered model-aircraft or drone area.
   - In particular, look at the Mission Bay Park model-aircraft field, which reportedly runs under a city special-use permit.
     The reviewer dropped it earlier because it had no coordinates. Find the city's own designation or permit, and the field's
     location on a city map.
5. **Chula Vista.** CVMC §2.66.180 allows flying in "an area designated with signage by the Director of Public Works". Is any
   such area listed on a city page or in a staff report?
6. **Lancaster** (LMC §12.04.310) and **Palmdale** (PMC Ch. 8.24 §3.15). Both allow model aircraft only in designated areas.
   Find each city's designated areas and the permit path.
7. **Walnut** (WMC §3.48.130(B)(8), "an area specifically set aside"), and **La Verne** (LVMC Ch. 8.37,
   "city-designated area during posted hours", in effect since Feb 19, 2026; none was published at wave 4). Is there now a
   designation for either?
8. **Rancho Palos Verdes.** RPVMC §12.16.040 allows flying "in areas designated for such use".
   - The city lists Point Vicente Park/Civic Center for motorized RC with a club permit. Find a city site map or page that
     marks the flying area there, and the city's permit steps.
   - Del Cerro Park is gliders only: summary only.
9. **San Bernardino County Regional Parks.** County Code §28.0307(u) allows radio-controlled airplanes "in designated areas,
   with liability insurance". Find the designated areas, for example a regional park with an RC field on a county page, and
   the insurance and permit steps.
10. **Conejo Recreation and Park District / COSCA** (Ordinance 2024-1 §304) and **Rancho Simi Recreation and Park District**
    (Ordinance 3, Rule 62).
    - Conejo: Sapwi Trails is listed as motorless gliders only. Is there any powered or drone area?
    - Rancho Simi: which park areas are "specifically designated and set aside" for remote-control flying? That is separate
      from the open space our row already covers.
11. **Orange County.**
    - OC Parks: our row `county-orange-parks` is Not verified. Does OC Parks designate any RC or drone area?
    - The large OC cities with parks codes: Irvine, Anaheim, Santa Ana, Huntington Beach, Costa Mesa, Fullerton, Orange,
      Mission Viejo. Do any designate a model-aircraft area in their parks?
    - Our Huntington Beach row bans model airplanes outright (HBMC §13.48.120). Don't add a site there unless the city
      designates one.
12. **Riverside County.**
    - RivCoParks Policy 7.15 currently gives a ban with administrative exceptions only. Does any county page designate an RC
      or drone area?
    - Same question for the City of Riverside (RMC §9.08.090) and Palm Springs (PSMC §11.44.010(13)).
13. **Ventura County Parks.** Our row is Prohibited (lessee-operated parks excepted). Does the county or a lessee park the
    county names designate an RC field? Also cover the City of Ventura and Oxnard parks codes.
14. **Long Beach, Glendale, Pasadena, Burbank, Torrance and Santa Clarita.** For each city, does the parks code or the
    parks department designate a model-aircraft or drone area? Say "none found" where none is.
15. **Redlands.** The wave-4 summary found an AMA field on San Timoteo Canyon Road from a third-party listing only. Is it on
    city or county land, and does the owning agency designate it? If not, no row.

## Rules for this wave

- **No designation, no row.** List the site in the summary instead.
- **No coordinates from the field's own source, no spot row.** A site that can only be placed at a park centre or street
  address goes in the summary with its source.
- **If the designation is narrower than the park,** for example certain hours or certain days, say so in `condition` or
  `closed_dates`.
- **If the field is on land another agency owns** (for example a Corps flood-control basin), report that owner's rule and any
  authorization. Without the owner's authorization, the reviewer may hold the row.
- **Military land stays summary-only.**
