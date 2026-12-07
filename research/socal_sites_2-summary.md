# SoCal designated flying sites, wave 2 — summary (verified 2026-12-06)

Output: `socal_sites_2.jsonl` (13 rows). All rows verified 2026-12-06. Quotes in the
rows were re-read as exact substrings of their cited pages by the workers; the
coordinator spot-checked the county FAQ drone designation, Walnut
§3.48.130(D)(12) and Rancho Cucamonga §12.04.010(J) against the live pages.

## Rows by status

| Status | Count | Rows |
| --- | --- | --- |
| Permit needed, spot row | 2 | `la-city-apollo-xi-field-v2`, `county-san-bernardino-parks-prado-airpark-field-v2` |
| Permit needed, non-spot | 2 | `county-la-santa-fe-dam-field`, `county-la-whittier-narrows-field` |
| Permitted, non-spot | 1 | `city-ontario-parks` |
| Prohibited | 3 | `city-rancho-cucamonga-parks`, `city-san-bernardino-parks`, `city-walnut-parks-v2` |
| Not verified | 5 | `city-fontana-parks`, `city-moreno-valley-parks`, `city-corona-parks`, `city-temecula-parks`, `city-pomona-parks` |
| **Total** | **13** | |

## (a) Army Corps of Engineers approval (LA District)

No express District Commander designation, field-specific outgrant naming
model-aircraft use, or special-use permit was found for ANY basin. In every
case the Corps-side authorization is a general park/recreation lease plus the
basin Master Plan retaining/classifying the field as an existing use. The
reviewer decides whether that counts — the brief said a park-only lease does
not count, and the lease alone is quoted as such.

- **Sepulveda Basin — Apollo XI.** Sep 2011 Sepulveda Dam Basin Master Plan
  classifies the field MRM-Recreation-Low Density and retains it with no
  changes ("There are no recommendations at this time"). City recreation
  lease DACW09-1-67-11 (Jan 5, 1967, ~1,641.48 acres, 50-year term, extended
  to Jan 4, 2042) is a general park lease and does not name the field. Master
  Plan and fact sheet say "model airplanes" only; drones are named only in
  the 2020 LOA. Draft 2026 Master Plan revision out for comment (closed
  Oct 30, 2026), not final. Row `la-city-apollo-xi-field-v2` (spot, coords
  carried from wave 1).
- **Santa Fe Dam.** Sep 2011 Master Plan §4.6 describes the field (long paved
  runway, paved pit area, spillway approach area, operated by the Santa Fe Dam
  Radio Control Modelers) and §6.3.4 lists it MRM-Recreation-Low Density with
  no changes recommended. County lease DACW09-1-86-43 (50 yr, expires
  May 31, 2036 per LA County Board motion Dec 8, 2020); the 2011 MP is
  internally inconsistent on the term (App. A: terminates May 3, 2026;
  §2.3: extended through Dec 2036). MP names model airplane/helicopter only.
  LA County Parks FAQ separately designates Santa Fe Dam SRA as one of two
  county drone-flying locations (quote verified live 2026-12-06). Row
  `county-la-santa-fe-dam-field` is NON-SPOT: the point read from Master Plan
  Map 9 (34.1242, -117.9737) sits ~1 km SW of the FAA FRIA/fixed-site point
  (34.12972, -117.96527), so the map read is not trusted as row coordinates;
  the map-read point is recorded in `flags` only.
- **Whittier Narrows.** Corps May 2019 Final EIS §4.12.1 places a model
  airplane/hobby area in Recreation Area A per the 2011 Master Plan; the 2011
  MP PDF itself was not retrieved (contentdm blocked). Same county lease
  DACW09-1-86-43 as Santa Fe. County FAQ designates Whittier Narrows as the
  other county drone-flying location. Row
  `county-la-whittier-narrows-field`, non-spot — no official site map
  marking the field was retrievable.
- **Prado Basin — Prado Airpark.** Aug 28, 2023 Draft Prado Dam Basin Master
  Plan Update describes the ~21-acre airpark (800 ft x 50 ft runway, pit area
  for 30 canopies) and recommends no changes to existing recreation amenities.
  County lease No. 74-389 (Amendment No. 3, Mar 17, 2015). The final Master
  Plan/EA (Oct 8, 2024) was NOT checked (contentdm fetch failed; SPL
  public-notice page 403), so whether the final changed the airpark treatment
  is unverified. Draft names remote-control model airplanes only, no drones.
  Row `county-san-bernardino-parks-prado-airpark-field-v2` (spot, coords
  carried from wave 1).
- **Hansen Dam — NO designation found, no row.** The Sep 2011 Hansen Dam Basin
  Master Plan contains no existing model-airplane field; the only mentions are
  public comments asking for one and a Ch. 6 recommendation to "investigate
  potential for development of model airplane field for electric planes" — a
  proposal to study, not a designation. City lease DACW09-1-69-45 (Jan 21,
  1969, extended to 75 years, terminating Jan 20, 2044) is a general park
  lease. The draft 2026 Hansen Master Plan text was not retrievable, so
  whether it designates a field is unverified.

## (b) Official locations for two designated fields

- **Mission Bay — NO spot row.** The City's South Shores Park General
  Development Plan presentation (Oct 3, 2023, p. 26) marks the "Lease Area to
  2027" with a "Silent Electric Flyers Boundary" on an aerial map, but the
  point read from it could not be certified: two defensible georeferencing
  methods disagree by ~180 m at the lease-area pole, exceeding the lease
  polygon's inradius (~107 m), so no radius around any candidate point
  (32.764722, -117.211165; 32.763653, -117.212610; midpoint 32.764188,
  -117.211888 ±~90 m) can be certified as staying inside the lease area. The
  map is a burned-in raster JPEG (no vector lease polygon in the PDF); the
  SanGIS PARKS layer returns only the whole 4,108-acre Mission Bay Park
  polygon. The SUP exhibit or a City GIS lease polygon would settle it —
  neither was found. Row `sd-mission-bay-rc-field-v2` stands as wave 1 wrote
  it (non-spot). CPAD at the AMA query point (32.762777, -117.214166, club
  source, query only): AGNCY_NAME "San Diego, City of", UNIT_NAME "Mission
  Bay Park", MNG_AGENCY "San Diego, City of".
- **El Dorado East — NO spot row.** The official brochure map was NOT
  re-requested per the brief. Other city sources tried and failed: park
  directory page 403, east brochure PDF 403, direct curl to longbeach.gov
  fails entirely, Wayback copy 403; MapsLB/ArcGIS parks services return
  park-level polygons only; no El Dorado master plan or staff-report map of
  the Area III flying area found. The brochure's search-index text shows the
  "Glider Field" and "Model Helicopter and Drone Pad" labels but label
  positions are not recoverable. Row `long-beach-el-dorado-east-field` stands
  as wave 1 wrote it (non-spot, Permitted). CPAD at the third-party query
  point (33.824728, -118.088077, query only): AGNCY_NAME "Long Beach, City
  of", UNIT_NAME "El Dorado East Regional Park", MNG_AGENCY "Long Beach,
  City of" — **Long Beach owns the land; not Corps or flood-control land.**

## (c) LAMC §56.31: Van Nuys tower authorization for Apollo XI

- **No current authorization found on any primary source.** FAA, LAWA, LADOT,
  LA Recreation and Parks and City Council sources were all checked. The only
  authorization in existence is the expired 2020 LOA (effective June 21,
  2020; UAS ≤250 ft AGL, daylight only; cancelled one year from its effective
  date, i.e. June 21, 2021). A June 2022 renewal is reported only in two
  RCUniverse forum posts by the club secretary — no text, scan, date or terms
  found anywhere. LAWA's VNY Rules and Regulations (amended January 2025)
  instead prohibit UAS on airport property. **The Apollo XI row stays held.**
  §56.31(b)(1) text re-verified on amlegal (Ord. No. 183,912, eff. 12/2/15);
  §56.31(a) still defines no "airport".
- **Heliports within 5 miles of Apollo XI (FAA data, haversine from FAA NFDC
  reference points): four, all private, none with an ATCT** — Van Nuys County
  Court (43L) 1.99 mi, Sherman Oaks Hospital (CL80) 1.99 mi, Engine Company
  Nr 109 / LAFD Station 109 (61L) 3.06 mi, Northridge Hospital (CA86)
  4.38 mi. Nearest outside the ring: Engine Company Nr 108 (60L), 5.31 mi.
  Excluded as not FAA-registered: "West Valley Area Heliport" (Reseda, ~4.06
  mi, OurAirports US-4761 only) and LAFD Station 88 Heliport (Sherman Oaks,
  ~1.02 mi, listed closed, no FAA identifier). Providence Cedars-Sinai
  Tarzana and Valley Presbyterian hospitals have no FAA heliport entry.
  Consequence: Apollo XI sits inside the 5-mile rings of KVNY (2.53 mi, the
  only towered facility) plus four heliports; the heliports have no tower from
  which §56.31 authorization could be obtained.

## (d) The next 10 cities

- **Fontana — Not verified.** FMC Sec. 19-1 lists 18 prohibited acts; none
  mentions drones or model aircraft. No designated area.
- **Moreno Valley — Not verified (low confidence).** MVMC Ch. 11.40; no
  model-aircraft/drone subsection surfaced; full chapter text could not be
  retrieved from the ecode360 host. No designated area.
- **Ontario — Permitted (conditional).** Citywide drone ordinance Ord. 3310
  (eff. Sept. 18, 2025), Title 7 Ch. 1 Art. 10; recreational flyers need no
  city permit (§7-1.1007(b)); §7-1.1003(c) quoted. Caveat: §7-1.1004(a) bars
  takeoff/landing within 5 miles of any airport unless tower-authorized, and
  Ontario International lies within city limits — but the §7-1.1004 page
  could not be located on amlegal, so that text is flagged as unverified from
  the code host. No designated area.
- **Rancho Cucamonga — Prohibited.** §12.04.010(J) bans powered model aircraft
  and UAS except in areas designated and posted or by written city
  authorization; no designated/posted area found. Quote verified live.
- **City of San Bernardino — Prohibited.** §12.80.130(C) bans motor-driven
  model airplanes except in designated areas; drones/UAS not named; a 2023
  council workshop proposed adding drone language but no adopted amendment
  was found. No designated area.
- **Oceanside — no row.** Designated area only: only evidence is the AMA
  "Oceanside Flyers" club site (FRIA site, 33.2033, -117.32778) — not a City
  designation. The pending Walmart drone-delivery CUP is a commercial
  facility, not a recreational area.
- **Escondido — no row.** Designated area only: no city-designated area found.
  Kit Carson Park flying appears only in an informal forum report; the code
  permits model airplanes only "in areas set apart for such forms of
  recreation" but no such area is named in any city source.
- **Corona — Not verified.** CMC §12.24.030(Q) bans only unsafe/nuisance
  operation of remote-controlled or motorized toys; neither bans nor permits
  takeoff/landing. No designated area (Corona Clay field is unincorporated
  county land under CUP 3265; Circle City Flyers field is a club field).
- **Temecula — Not verified.** TMC Ch. 12.04 contains no drone/model-aircraft
  provision (full chapter searched). No designated area (Hall Field is an AMA
  club field on Rancho California Water District land).
- **Pomona — Not verified (low confidence).** Parks conduct is §38-73, but the
  section text could not be read verbatim from an official host (Municode
  section page not discoverable; gocodebook Ch. 38 not indexed). No designated
  area (Prado Airpark is in Chino, not Pomona).
- **Walnut — `city-walnut-parks-v2`, Prohibited.** Current §3.48.130(D)(12)
  confirmed live on ecode360 and quoted exactly; it now names "powered model
  aircraft, drone" (supersedes the wave-4 row's §3.48.130(B)(8)). Exception
  only by written permit from the City Council, City Manager or Public Works
  Director. No designated area.

## FAA UAS Facility Map ceilings and FRIA status (FAA-verified)

Queried directly from the FAA UAS Data Delivery System FeatureServers (REST;
grid MAP_EFF 11/26/2026; FRIA service modified 2026-11-24). No third-party
readings used.

| Site | UASFM ceiling | FRIA (FAA) |
| --- | --- | --- |
| Apollo XI (34.174204, -118.479644) | **0 ft** (VNY Class D, LAANC) | None at point or within ±0.05°; no FAA fixed site nearby |
| Mission Bay (~32.7628, -117.2142) | **100 ft** (SAN Class B, LAANC) | **YES — 2023-CBO-03070-FRIA**, "Silent Electric Flyers of San Diego #3078 - S Shores Parkway", 2024-01-04 to 2028-01-31 |
| El Dorado East (~33.8247, -118.0881) | **200 ft** (LGB Class D, LAANC) | **Indeterminate** — point ~7 m outside 2023-CBO-02302-FRIA ("FRIA for Long Beach CA Area", 2023-12-19 to 2027-12-31); point precision decides it |
| Santa Fe Dam (~34.1297, -117.9653, AMA point) | No grid (Class G) | **YES — 2023-CBO-01478-FRIA**, 2023-09-08 to 2027-09-30; FAA fixed site ceiling 700 ft at the same point |
| Whittier Narrows (~34.0443, -118.0698, third-party point) | **200 ft** (EMT Class D, LAANC) | **YES — 2023-CBO-02666-FRIA**, 2023-11-03 to 2027-11-30; 4 FAA fixed sites nearby, ceilings 150–200 ft |

These update the wave-1 rows' airspace notes (Apollo XI ceiling now FAA-verified
at 0 ft; Mission Bay FRIA now confirmed; El Dorado ceiling 200 ft, FRIA
indeterminate) but no wave-1 row was rewritten — the new information is in the
v2 rows and this summary.

## CPAD confirmations

| Point | UNIT_NAME | AGNCY_NAME | MNG_AGENCY |
| --- | --- | --- | --- |
| Apollo XI 34.174204, -118.479644 | Sepulveda Basin Wildlife Reserve | United States Army Corps of Engineers | United States Army Corps of Engineers |
| Mission Bay (AMA point, query only) | Mission Bay Park | San Diego, City of | San Diego, City of |
| El Dorado East (third-party point, query only) | El Dorado East Regional Park | Long Beach, City of | Long Beach, City of |

Wave-1 CPAD confirmations (Prado, Bob Swenson) were not re-queried; nothing here
contradicts them. CPAD names remain unconfirmed for Santa Fe Dam, Whittier
Narrows, Oxnard and Ventura.

## Airport checks per site (AIRSPACE flags in rows)

- **Apollo XI:** UASFM ceiling 0 ft; Van Nuys (KVNY) 2.5 mi, Class D surface
  to 3,000 ft MSL; no FRIA. See §56.31 section above for heliports.
- **Prado Airpark:** UASFM ceiling 400 ft; Chino (CNO) 2.8 mi north, Class D,
  LAANC; FRIA 2023-CBO-00796-FRIA active to 2027-08-31.
- **Santa Fe Dam:** no UASFM grid (Class G); FRIA 2023-CBO-01478-FRIA active
  to 2027-09-30; FAA fixed site ceiling 700 ft; El Monte (KEMT) ~4.5 mi SW.
- **Whittier Narrows:** UASFM ceiling 200 ft (EMT Class D); FRIA
  2023-CBO-02666-FRIA active to 2027-11-30; El Monte ~3.5 mi NW.
- **Mission Bay / El Dorado:** see FAA table above (no rows rewritten).

## Blocked pages

- Long Beach El Dorado East park page and east brochure PDF: 403 (browser
  fetch and direct download); direct curl to longbeach.gov fails entirely
  (HTTP 000); Wayback copy of the brochure also 403. Do not re-request.
- USACE contentdm (usace.contentdm.oclc.org): Cloudflare challenge — curl and
  one browser.open failed; Corps PDFs were read via the search engine's cached
  crawl / Wikimedia Commons copies of the same contentdm files instead.
- spl.usace.army.mil direct curl: Akamai "Access Denied"; laparks.org: 403;
  SPL Prado public-notice page: 403.
- LA County Code §§17.04.630, 17.12.425, 12.08.290: Municode 403 (wave 1,
  still un-read); only the county FAQ's reference to them is quoted.
- 36 CFR 327.4: eCFR bot/CAPTCHA wall; text cited via Cornell LII. Note the
  brief's paragraph letters were off: (a) is scope, (b) is the designation
  rule ("The operation of aircraft on project lands at locations other than
  those designated by the District Commander is prohibited.").
- FAA FRIA page (faa.gov/uas/recreational_fliers/where_can_i_fly/fria): 404;
  the current FRIA page is faa.gov/uas/getting_started/remote_id/fria. The
  FRIA locations map web app returns only a browser-message page to a text
  fetcher; worked around by querying the underlying FAA FeatureServer (REST)
  directly.
- CPAD ArcGIS service: direct layer query calls returned HTTP 400; the
  MapServer identify endpoint worked.
- Pomona City Code §38-73: Municode section page not discoverable via indexed
  links; gocodebook Ch. 38 page not indexed; full text unverified.
- Moreno Valley MVMC Ch. 11.40 / §11.40.040: full text not retrievable from
  the ecode360 host in this session.
- Ontario OMC §7-1.1004: amlegal page could not be located (chapter page
  lists only §7-1.1003); text flagged as unverified from the code host.

## Assembly changes (coordinator, 2026-12-06)

- Corps worker rows were re-written to the wave-1 field set: its
  `agency_match`/`unit_match` of "yes", `takeoff_landing` of "yes" and
  `scope` carrying prose were replaced with CPAD names, "Permit needed" and
  "socal"; `region` normalized to wave-1 style.
- `county-la-santa-fe-dam-field` was downgraded from the worker's spot row to
  non-spot: the Master Plan Map 9 read (34.1242, -117.9737) sits ~1 km from
  the FAA FRIA/fixed-site point (34.12972, -117.96527), so the map read is
  not trusted as row coordinates; the point is recorded in `flags` only.
  Same conservative call wave 1 made for Mission Bay.
- Apollo XI v2 and Prado v2 carry forward the wave-1 rows' verified quotes,
  coordinates and radii, with the new Corps/FAA findings in `flags`,
  `permit_path` and `section_cite` — no quote was swapped to an unverified
  source.
- A false claim in the Corps worker's Apollo XI flags ("club operates under a
  2022 letter of agreement with Van Nuys Tower") was removed: the 2022 LOA is
  club-forum-only and unverified (worker 3).
- City rows: `overflight` normalized from the workers' "not addressed" to the
  wave-1 value "Not verified"; no other worker content changed.

## Unverified / open items

- Corps District Commander designation/approval under 36 CFR 327.4(b): no
  express document found for Apollo XI, Santa Fe Dam, Whittier Narrows or
  Prado — authorization rests on lease + Master Plan retention; reviewer to
  decide.
- June 2022 Van Nuys ATCT LOA for Apollo XI (club-forum report only); Apollo
  XI RIDE status (club-reported only; AMA states RIDEs are not on the FAA map
  and may be private agreements).
- Final Oct 8, 2024 Prado Dam Basin Master Plan (whether it changed the
  airpark treatment); draft 2026 Sepulveda and Hansen Master Plan revisions
  (not final; Hansen text not retrievable).
- Santa Fe Dam field point: Master Plan Map 9 read vs FAA FRIA/fixed-site
  point disagree by ~1 km — the FRIA polygon extent would settle it.
- El Dorado East FRIA status indeterminate (~7 m from the FRIA polygon edge
  at the third-party point's precision); needs a surveyed field boundary.
- Mission Bay field point+radius on the City GDP map (georeferencing
  disagreement ~180 m exceeds the lease inradius ~107 m); SUP exhibit or City
  GIS lease polygon would settle it.
- Whether multirotor drones are covered at Prado, Santa Fe Dam and Whittier
  Narrows (designations name model airplanes / RC aircraft; county FAQ
  designates the two parks for drones but names no field).
- CPAD AGNCY_NAME / UNIT_NAME / MNG_AGNCY at the Santa Fe Dam, Whittier
  Narrows, Oxnard and Ventura points.
- Pomona §38-73 full text; Moreno Valley Ch. 11.40 / §11.40.040 full text;
  Ontario §7-1.1004 text on the code host.
- Hansen Dam: whether the draft 2026 Master Plan designates a model-aircraft
  field (text not retrievable).

Relay edits (Fleet Ops): output file name changed from Minny's local `minny-sites2.jsonl` to `socal_sites_2.jsonl`; otherwise none needed. JSONL saved verbatim; official agency doc ids in source URLs kept (rules.md line 229); agency office phone numbers only, no personal data.

Source: Minny (Muse) Sheet row(s) 1167-1168, 13:15 PT, relayed by Fleet Ops.
