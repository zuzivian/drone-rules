# SoCal designated flying sites — summary (verified 2026-12-06)

Output: `socal_sites.jsonl` (7 rows). All rows verified 2026-12-06; every quote
re-read as an exact substring of its cited page during assembly.

## Rows by status

| Status | Count | Rows |
| --- | --- | --- |
| Permit needed, spot row | 3 | `la-city-apollo-xi-field`, `county-san-bernardino-parks-prado-airpark-field`, `county-orange-parks-bob-swenson-field` |
| Permit needed, non-spot | 1 | `sd-mission-bay-rc-field-v2` |
| Permitted, non-spot | 1 | `long-beach-el-dorado-east-field` |
| Prohibited | 1 | `city-oxnard-parks` |
| Not verified | 1 | `city-ventura-parks` |
| **Total** | **7** | |

## Sites found, per agency

- **City of Los Angeles (Sepulveda Basin, Corps land) — 1 spot row.**
  Apollo XI Model Aircraft Field, 34.174204, -118.479644, radius 100 m.
  Designation: USACE fact sheet names the Model Airplane Field (15 acres,
  radio-controlled and tethered model airplanes); City Bureau of Engineering
  Vision Plan and Apr 4, 2024 Commission Task Force briefing list it as an
  existing amenity. No standalone Board of Recreation and Park Commissioners
  resolution was found. Coords are the centroid of the six polygon corners in
  LOA §6(c) of the Van Nuys ATCT Letter of Agreement (eff. June 21, 2020) —
  not an address geocode. The LOA expressly authorized recreational UAS at
  ≤250 ft AGL, daylight only, but expired by its own terms June 21, 2021;
  a reported June 2022 LOA is unverified (club forum only). No current tower
  authorization found — stated in `permit_path`. Corps fact sheet says
  "model airplanes" only; drones are named only in the 2020 LOA.
- **City of San Diego (Mission Bay Park) — 1 non-spot row.**
  `sd-mission-bay-rc-field-v2` replaces the wave-2 row with the May 17, 2024
  Special Use Permit designation (Electric Powered Radio Controlled Flyers
  Field, South Shores Park; lease area to 2027 per the City's South Shores
  Park General Development Plan). NO spot coords: the only published point
  is the AMA listing (32.762777, -117.214166), which is not an agency source
  and was NOT used as row coordinates. The City's GDP site-analysis map
  marks the lease area boundary but no point could be read from it without
  a live browser — that read is the remaining check. The city notice never
  says "drone"; club rules allow drones <55 lbs, electric only, 200 ft max;
  AMA + club membership required, guests limited.
- **San Bernardino County Regional Parks — 1 spot row.** Prado Airpark,
  Prado Regional Park, 33.934435, -117.631947, radius 120 m. County Code
  §28.0307(u) + county park page naming the Model Airplane Runway & Field
  (800' x 50' runway). Coords are the centroid of the FAA FRIA polygon
  (2023-CBO-00796-FRIA, active to 2027-08-31); the club-listed runway point
  is ~350 m south, inside the same FRIA boundary. CPAD 2026a: owner USACE,
  manager San Bernardino County — Corps land; no District Commander
  designation/approval under 36 CFR 327.4(b) was found. Drones/multirotors
  are not named in the code or county page.
- **Orange County (OC Parks) — 1 spot row.** Bob Swenson Memorial Field,
  east of Irvine Lake, 33.771919, -117.695659, radius 100 m. OC Code
  §2-5-42 + OC Parks Commission agenda Sept. 13, 2024 (county license to
  OCMA since 2019). Coords are the centroid of the FAA FRIA polygon
  (2023-CBO-01891-FRIA, active to 2027-09-30); club GPS ~220 m west,
  inside the same FRIA boundary. CPAD 2026a: Black Star Wilderness Park,
  Orange County (owner and manager) — county land, no Corps issue.
  Drones/multirotors are not named in the county license (club practice
  includes FPV).
- **City of Long Beach — 1 non-spot row, Permitted.** El Dorado East
  Regional Park model aircraft flying area (Area III). City Model Flying
  Field Rules: "Drones and Helicopters are permitted only in the dirt
  field"; AMA membership required; liquid-fuel aircraft and solid-fuel
  rockets prohibited. NO spot coords: the official brochure map marking
  "Glider Field" / "Model Helicopter and Drone Pad" returned 403 (see
  Blocked pages); a third-party point (33.824728, -118.088077) was NOT used.
- **City of Oxnard — 1 row, Prohibited.** Posted City park-rules sign:
  "Operation of remote controlled or self propelled aircraft is
  prohibited"; OMC §7-301(G) separately bans remotely operated airplanes,
  helicopters, cars and drones at Ormond Beach only.
- **City of Ventura — 1 row, Not verified.** No SBMC parks-code rule or
  designated area found; the only City parks document naming drones is the
  facility-rental application (drones need Risk Manager approval +
  insurance; banned at historic sites).

## Jurisdictions with no designation found (no row)

- **LA County Parks:** the county FAQ designates two PARKS for drones
  (Santa Fe Dam SRA and Whittier Narrows Community Regional Park) but
  names no flying area inside either park, and neither county park page
  names one. Santa Fe Dam: Corps fact sheet names a Model Airplane Field
  (long paved runway, spillway approach area) but no agency-published field
  coords or readable official site map exist — only AMA/club coords
  (34.12972, -117.96527), which do not qualify. Whittier Narrows: no Corps
  document naming a model-airplane area was read; only a third-party point
  (34.044279, -118.069799). Both are Corps basins; no District Commander
  designation/approval under 36 CFR 327.4(b) found for either. County Code
  §§17.04.630, 17.12.425, 12.08.290 texts were never read (Municode 403).
- **San Diego County Parks:** no Department list/map of designated areas;
  the UAS Drone Application is per-flight permission (not a designation):
  issued by DPR via the County Parks Reservation Desk, $50 non-refundable
  fee for commercial use, $1M liability insurance, 4 business days
  commercial / 1 business day recreational. Stelzer and Heise park
  brochures say drones are prohibited.
- **Chula Vista:** no §2.66.180 designated area on any City page or staff
  report. The 375-acre UAV test site (University and Innovation District)
  is commercial-only, not a park area, with no City-published coords.
- **Lancaster / Palmdale:** codes allow flying only in designated areas;
  neither city names one. AVTI Airpark (34.7457, -118.1089) is a private
  club field (FAA fixed site, 700-ft ceiling; FRIA 2023-CBO-03140-FRIA to
  2027-12-31), not a city designation.
- **Walnut:** no area set aside. Note: live ecode360 text now reads
  §3.48.130(D)(12) and expressly includes "drone", vs the wave-4 row's
  §3.48.130(B)(8) without it — possible future `-v2`, not written here.
- **La Verne:** still no city-designated area under Ch. 8.37 (in effect
  Feb 19, 2026); no UAS Activity Permit form published either.
- **Rancho Palos Verdes:** designation CONFIRMED on the City's own
  drone-policy page — motorized RC helicopters/drones at Point Vicente
  Park/Civic Center (30940 Hawthorne Blvd), SCORCH permit, $10 city +
  $20 club annual fees, AMA membership, FAA registration, 400-ft ceiling,
  contact Recreation & Parks (310) 544-5260 — but NO spot row: no city map
  or club source marks the flying area inside the 73-acre park, and the
  wave-3 approx. coords (33.74528, -118.4046) look like a park/address
  geocode. Del Cerro Park is gliders only (summary only).
- **Conejo / COSCA:** Sapwi Trails is motorless gliders only (§304); no
  powered/drone area.
- **Rancho Simi RPD:** Rule 62 names no park areas; Corriganville paddock
  is RC cars only by administrative allowance; no designation.
- **Orange County cities:** no designated area in Irvine, Anaheim, Santa
  Ana, Orange, Mission Viejo, Fullerton; Huntington Beach bans model
  airplanes outright (HBMC §13.48.120); Costa Mesa Fairview Park is
  gliders only since May 2, 2023.
- **Riverside County:** RivCoParks Policy 7.15 is a ban with administrative
  exceptions only; no designated area. City of Riverside (RMC §9.08.090)
  and Palm Springs (PSMC §11.44.060(13)): no designated place found
  (Riverside's Reid Park soaring license expired 2006; Dufferin lot has no
  current designation).
- **Ventura County Parks:** Prohibited (lessee parks excepted); no county
  or lessee RC field designated. Lake Casitas has an RC field under an
  LCRA permission regime (GM written permission; drone permit form), not a
  board-designated site — no row; land is Bureau of Reclamation, operated
  by Casitas MWD.
- **Long Beach (other parks), Glendale, Pasadena, Burbank, Torrance,
  Santa Clarita:** no designated model-aircraft/drone area found in any.
- **Redlands:** the AMA field on San Timoteo Canyon Road (31985) sits on
  or beside the RivCoParks-owned schoolhouse parcel; whether the field is
  on that parcel or adjacent private land is unverified, and no owning
  agency designates it — no row.
- Glider-only sites noted, no rows: Torrey Pines Gliderport (San Diego),
  Del Cerro Park (RPV), Sapwi Trails (Conejo), Fairview Park (Costa Mesa).

## The Los Angeles 5-mile rule (LAMC §56.31)

- §56.31(a) defines NO "airport": its six definitions are Uncrewed
  Aircraft, Uncrewed Aircraft System, Person, Model Aircraft, Civil UAS,
  Public UAS (amlegal, Ord. No. 183,912, eff. 12/2/15). §56.31(b)(1):
  "No Person shall operate any Model Aircraft within the City of Los
  Angeles and within 5 miles of an airport without the prior express
  authorization of the airport air traffic control tower." The text puts
  NO geographic limit on the airport (nothing says "in the city") and says
  nothing about heliports. LAPD Operations Order No. 3 (Apr 20, 2016)
  reads: "(For the purpose of this section, airports and heliports are
  synonymous.)" — LAPD's reading, not code text.
- **Apollo XI (the only site inside the City of Los Angeles): INSIDE two
  5-mile rings** — Van Nuys Airport (KVNY) 2.53 mi, Sherman Oaks Hospital
  heliport (CL80) 1.99 mi; outside Burbank (7.15 mi), Whiteman (6.99 mi),
  Santa Monica (11.06 mi), LAX (16.52 mi). Standing authorization: the
  only one found in a primary source is the Van Nuys ATCT LOA eff.
  June 21, 2020 (UAS ≤250 ft AGL, daylight only, no ops when KVNY is in
  north configuration), which expired June 21, 2021 by its own terms. A
  reported June 2022 LOA is unverified (club forum only). **No current
  tower authorization was found** — stated in the row's `permit_path`.
- Santa Fe Dam and Whittier Narrows are outside City of Los Angeles
  limits, so §56.31 does not apply to them (Santa Fe Dam field sits
  ~4.996 mi from El Monte Airport, essentially on the edge of its
  Class D; Whittier Narrows ~3.51 mi from El Monte, inside its Class D).

## Airport checks per site (AIRSPACE flags in rows)

- **Apollo XI:** Van Nuys (KVNY) 2.5 mi, Class D surface to 3,000 ft MSL;
  LOA caps UAS at 250 ft AGL. FAA UAS Facility Map ceiling NOT verified
  from an FAA source; FRIA status not determinable from an FAA source
  (club sources: FRIA not received as of Mar 2024; Remote ID exception
  for club members).
- **Mission Bay field:** FAA UAS Facility Map ceiling reported at 100 ft
  over much of Mission Bay (third-party reading of the FAA map eff.
  Nov 26, 2026 — NOT verified against the FAA map itself). Nearest airport
  San Diego International (SAN) ~2.5 mi SE, Class B; Montgomery-Gibbs
  (MYF) ~5.5 mi NE, Class D. FRIA status not determinable from an FAA
  source. Note: a temporary FAA TFR covered Mission Bay Dec 4–5, 2026
  (FDC 6/0073), now expired.
- **Prado Airpark:** UAS Facility Map ceiling 400 ft; Chino Airport (CNO)
  2.8 mi north, Class D, LAANC available; Corona Municipal (AJO) 3.1 mi.
  FRIA 2023-CBO-00796-FRIA active to 2027-08-31.
- **Bob Swenson Memorial Field:** no UAS Facility Map grid cell — Class G,
  no ceiling; nearest facility Loma Ridge Communication Center heliport
  (57CA) 2.8 mi west; nearest airport Corona Municipal (AJO) 10.2 mi
  north; John Wayne (SNA) Class C 11.9 mi southwest. FRIA
  2023-CBO-01891-FRIA active to 2027-09-30.
- **El Dorado East field:** nearest airport Long Beach (KLGB) ~4 mi west
  (towered); club sources report a strict 400-ft limit. UAS Facility Map
  ceiling and FRIA status NOT read from an FAA source.
- **Oxnard parks / Ormond Beach:** nearby airports Oxnard (KOXR) and
  Point Mugu (KNTD); distances and airspace class not verified.
- **Point Vicente (RPV, no row):** ~4.8 nm SW of Torrance Municipal
  (KTOA, Class D); City states all of RPV is within 5 nm of Torrance
  Airport. No UAS Facility Map grid cell at the point; no FRIA.
- **AVTI Airpark (Lancaster, no row):** no UAS Facility Map grid cell
  (Class G); Fox Field (KWJF) ~5.4 nm W, Plant 42 (KPMD) ~7.1 nm SE;
  FAA fixed-site ceiling 700 ft; FRIA 2023-CBO-03140-FRIA to 2027-12-31.

## Blocked pages

- LA County Code §§17.04.630, 17.12.425, 12.08.290: Municode 403
  (both curl and browser.open); no mirror of the section texts found.
  Only the county FAQ's reference to them is quoted.
- Long Beach El Dorado East park page and brochure/map PDF: 403 via
  browser.open (park page) and 403 / empty download (brochure, curl
  exit 52) on 2026-12-06 — do not re-request. This is why the El Dorado
  row has no spot coords.
- OC Code §2-5-42: official Municode host 403; text verified on the
  gocodebook mirror (flagged in the row).
- 36 CFR 327.4: eCFR bot/CAPTCHA wall; text cited via Cornell LII.
- FAA FRIA page (faa.gov/uas/recreational_fliers/where_can_i_fly/fria):
  404. FAA FRIA locations map and UAS Facility Map are interactive and
  were not queried (no live browser in this pass).
- Prado Regional Park official map PNG: image file, no extractable text.
- USACE contentdm (Whittier Narrows Dam master plan): fetch failed twice.
- CPAD ArcGIS service (services1.arcgis.com): HTTP 400 on root/query
  for one worker; CNRA CPAD 2026a MapServer worked for the Prado/Swenson
  checks. CPAD names remain unconfirmed for Apollo XI, Mission Bay
  (MNG_AGNCY), El Dorado, Oxnard and Ventura rows.
- The T3–T5 worker reported the sites brief itself 404'd at its raw
  GitHub URL during its pass; targets were taken from the task handoff.
  (The brief was read successfully by the coordinator from the GitHub
  connector at the start of this pass.)

## Assembly changes (coordinator, 2026-12-06)

- `sd-mission-bay-rc-field-v2` was submitted as a spot row with AMA-listed
  coordinates (32.762777, -117.214166). AMA/club coordinates are not an
  agency source under the brief, so the row was downgraded to non-spot
  (`spot=""`, lat/lon empty, `radius_m="0"`); the AMA point is recorded
  in `flags` only, and the City GDP map point read remains open.
- `county-san-bernardino-parks-prado-airpark-field`: `agency_match` and
  `landowner` corrected to "United States Army Corps of Engineers" per
  the CPAD 2026a owner at the coordinates (the brief's rule); the county
  is the manager, already noted in `flags`.
- `la-city-apollo-xi-field`: `quote_url` cleared — the quote is from the
  Corps fact sheet (`source_url`); the previous URL pointed at the LOA
  PDF on a Sanity CDN.
- All 7 quotes were spot-checked by the coordinator against the cited
  pages (Corps fact sheet, San Diego SUP notice, Prado park page, OC
  Parks Commission agenda, Long Beach rules doc, Oxnard park-rules sign,
  Ventura rental application) and are exact substrings.

## Unverified / open items

- FAA UAS Facility Map ceilings from an FAA source: Apollo XI, Santa Fe
  Dam, Whittier Narrows, Mission Bay (exact grid cell), El Dorado.
- FRIA status from an FAA source: Apollo XI, Mission Bay, El Dorado,
  Santa Fe Dam, Whittier Narrows.
- June 2022 Van Nuys ATCT LOA for Apollo XI (club-forum report only).
- Corps District Commander designation/approval under 36 CFR 327.4(b):
  none found for Apollo XI, Santa Fe Dam, Whittier Narrows or Prado.
- Whether multirotor drones are covered at Prado, Swenson, Santa Fe Dam
  and Whittier Narrows (designations name model airplanes / RC aircraft).
- CPAD AGNCY_NAME / UNIT_NAME / MNG_AGNCY at the Apollo XI, Mission Bay,
  El Dorado, Oxnard and Ventura coordinates.
- City-map point reads still outstanding (live browser): Mission Bay
  field on the City's South Shores GDP site-analysis map; El Dorado field
  on the City brochure map (once accessible); Point Vicente flying area
  inside Point Vicente Park/Civic Center (no city map marks it).
- Walnut §3.48.130 renumbering / "drone" addition — possible future `-v2`.
- Exhaustive heliport check within 5 mi of Apollo XI (only Sherman Oaks
  Hospital CL80 checked).

Relay edits (Fleet Ops): none needed. JSONL saved verbatim; official agency doc ids in source URLs kept (rules.md line 229); agency office phone numbers only, no personal data.

Source: Minny (Muse) Sheet row(s) 1164-1166, 11:52 PT, relayed by Fleet Ops.
