# Research brief: SoCal designated flying sites, wave 2

For: the research runner (web access required).

**Process.** The process, hard rules, spot-row fields and airspace note are the same as wave 1 (`socal-sites-brief.md`). In
short:
- **Public agencies only.** No contact with any agency, no private names.
- **Agency designation required.** No designation means no row.
- **Own coordinates.** A spot row needs the field's own coordinates, or a point read from an official site map. AMA, club or
  map-app points don't qualify; put them in `flags` only, as wave 1 did.

**Output.**
- `data/research/socal_sites_2.jsonl`.
- A short summary with the same sections as wave 1.

**Why this wave.** Wave 1 found three fields with coordinates, but the reviewer held two of them:
- **Apollo XI (Sepulveda Basin) and Prado Airpark:** both sit on Army Corps of Engineers land, and no Corps approval was found.
  Apollo XI is also inside Van Nuys Airport's 5-mile ring under LAMC §56.31, and the only tower authorization found expired in
  June 2021.
- **Mission Bay and El Dorado East:** both are designated fields with no agency-sourced location.

This wave looks for the missing pieces, then adds 10 more cities.

## (a) Army Corps of Engineers approval (Los Angeles District)

The app shows a spot as a yes only when the land's owner allows it. At these basins the owner is the Corps.
- 36 CFR 327.4(a) prohibits aircraft on project lands "at locations other than those designated by the District Commander".
- 327.4(b) covers aircraft activities under a permit, lease or other written authorization.

For each basin, find any written Corps action that authorizes or designates the model-aircraft or drone field:
- an outgrant (lease or license) to the city or county that includes the field or model-aircraft use;
- a District Commander designation;
- a master plan or master plan update that designates the field as an approved use;
- a special-use permit.

Quote the operative text and give the document date, the parties and the term. Say whether the authorization covers powered
model aircraft and drones, or only "model airplanes".

| Basin | Field | Lessee or operator to report |
|---|---|---|
| Sepulveda Basin | Apollo XI Model Aircraft Field (34.174204, -118.479644; from wave 1) | City of Los Angeles |
| Santa Fe Dam | the Model Airplane Field the Corps fact sheet mentions | LA County |
| Whittier Narrows | any model-airplane area | LA County |
| Prado Basin | Prado Airpark, Prado Regional Park (33.934435, -117.631947; from wave 1) | San Bernardino County |
| Hansen Dam | any model-aircraft area | City of Los Angeles |

For Santa Fe Dam, Whittier Narrows and Hansen Dam, also give coordinates or an official site map for the field if the Corps or
the operating agency publishes one.

A lease that only lets the city or county run a park doesn't count as a designation of the field. Quote what the document
actually says and the reviewer will decide.

## (b) Official locations for two designated fields

1. **Mission Bay: Electric Powered Radio Controlled Flyers Field, South Shores Park, City of San Diego.**
   - Wave 1 confirmed the designation: the May 17, 2024 special use permit, row `sd-mission-bay-rc-field-v2`.
   - What's missing is a point from a city source. Use the City's South Shores Park General Development Plan site-analysis
     map, which marks the lease area, or any other city document that maps it: a staff report exhibit, a GIS layer or a permit
     exhibit.
   - Give coordinates read from that city map, how you read them, and a radius that stays inside the lease area.
2. **El Dorado East Regional Park model aircraft flying area (Area III), City of Long Beach.**
   - Wave 1 confirmed the City Model Flying Field Rules.
   - The official brochure map returned 403. Don't re-request that same URL; try other official sources: the city GIS, a parks
     master plan, a council or commission staff report, or a different copy of the park map on a city host.
   - Give the coordinates of the drone pad and dirt field, read from a city map.
   - Confirm the CPAD owner at the point. Long Beach owns El Dorado; check whether that part is Corps or flood-control land.

## (c) LAMC §56.31: Van Nuys tower authorization for Apollo XI

- Wave 1 found the Van Nuys ATCT Letter of Agreement (effective June 21, 2020; UAS ≤250 ft AGL, daylight). It expired
  June 21, 2021.
- A June 2022 renewal is reported only on a club forum.
- Find any current written authorization on a primary source: an FAA, LAWA, LADOT, LA Recreation and Parks or city document,
  or a copy of the LOA itself posted by an official body. Give its effective dates and terms.
- If the only copies are on club sites, say so. The row then stays held.
- Also list every heliport within 5 miles of Apollo XI that you can find in FAA data (wave 1 checked only Sherman Oaks Hospital,
  CL80), with distances.

## (d) The next 10 large cities

None of these was covered in wave 1. For each city, give its parks code on drones and model aircraft (one agency row, as in
earlier waves) and any designated model-aircraft or drone area (a spot row when it has coordinates):
- Fontana
- Moreno Valley
- Ontario
- Rancho Cucamonga
- City of San Bernardino
- Oceanside: our row `city-oceanside-parks` already gives the ban. Look only for a designated area.
- Escondido: our row `city-escondido-parks` exists. Look only for a designated area.
- Corona
- Temecula
- Pomona

Where a city already has a row, write a `-v2` only if the code text has changed.

## Also

- Confirm the CPAD `AGNCY_NAME` / `UNIT_NAME` / `MNG_AGNCY` at the Apollo XI, Mission Bay and El Dorado points. These were
  unconfirmed in wave 1.
- FAA UAS Facility Map ceilings and FRIA status from an FAA source, where you can query them, for Apollo XI, Mission Bay,
  El Dorado, Santa Fe Dam and Whittier Narrows.
- **Walnut:** wave 1 noted the live code now reads §3.48.130(D)(12) and names drones. Give `city-walnut-parks-v2` with the
  current text and official link. It stays Prohibited unless the text says otherwise.
