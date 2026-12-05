# SoCal drone take-off rules, wave 1 — summary

Research date: 2026-12-04 (America/Los_Angeles). Rows saved to research/launch/socal_wave1.jsonl (32 rows; part 1 of 3: 10, part 2 of 3: 10, part 3 of 3: 12 + SUMMARY).
Nothing was filed to the Form or GitHub by this research run; the parent files the results.

## Rows by status

**Prohibited — 20**
- `nps-joshua-tree` — Joshua Tree NP (compendium via 2026 CUA Special Park Conditions, cond. 35)
- `nps-channel-islands` — Channel Islands NP (compendium, June 2025)
- `nps-santa-monica-mountains` — Santa Monica Mountains NRA (compendium, June 2, 2025)
- `nps-cabrillo` — Cabrillo NM (permit-conditions page; compendium §1.5 not readable)
- `nps-mojave` — Mojave National Preserve (joint compendium, approved 05/04/2026)
- `nps-castle-mountains` — Castle Mountains NM (same joint compendium; CPAD name unconfirmed)
- `usfs-angeles-eaton-fire` — Eaton Fire Closure Area, Angeles NF (Forest Order 05-01-26-04, through Dec 31, 2027)
- `sp-angeles-district` — Angeles District (Order 915-22-004, eff. July 1, 2022)
- `sp-orange-coast-district` — Orange Coast District (Order 925-23-32, posted 05/19/2023)
- `sp-san-diego-coast-district` — San Diego Coast District, 5 per-unit orders (2024–2026)
- `sp-oceano-dunes-district` — Oceano Dunes District (seasonal: prohibited Mar 1–Sep 30; Pismo Dunes Natural Preserve year-round)
- `sp-colorado-desert-district` — Colorado Desert District (Order 940-15-002, eff. June 1, 2021; overflight also Prohibited, 500 ft airspace)
- `sp-tehachapi-district` — Tehachapi District (Order 900-17-001, eff. Jan 20, 2017; overflight also Prohibited, 500 ft airspace)
- `sp-inland-empire-district` — Inland Empire District (Order 950-26-002, Jan 22, 2026)
- `county-los-angeles-parks` — LA County parks (DPR FAQ; two designated drone locations: Santa Fe Dam, Whittier Narrows)
- `county-los-angeles-beaches` — LA County beaches (FilmLA; Venice Beach pilot program ended July 31, 2026)
- `county-san-diego-parks` — San Diego County parks (County Code § 41.130(d))
- `county-riverside-parks` — Riverside County Regional Parks (Policy 7.15)
- `county-ventura-parks` — Ventura County parks (Parks Ordinance 4600, Ch. 3, Art. 7; lessee-operated parks excepted)
- `county-santa-barbara-parks` — Santa Barbara County recreation areas (County Code § 26-22)

**Permit needed — 3**
- `blm-carrizo-plain` — Carrizo Plain NM (2010 RMP: permits for aerial sports / "hobby aircraft"; drones not named)
- `county-san-bernardino-parks` — San Bernardino County regional parks (County Code § 28.0307(u); "radio or remote controlled airplane"; drones not named)
- `mrca` — MRCA parks (Park Ordinance § 3.17(c); permit from the Executive Officer; overflight also Permit needed)

**Permitted — 2**
- `usfs-socal` — National Forest System lands in SoCal outside designated Wilderness (recreational UAS per FS Recreational Drone Tips)
- `nps-samo-paramount-ranch` — Paramount Ranch North Racetrack Loop, designated UAS area (spot row; lat 34.1155, lon -118.75614, radius 300 m approx.; electric/non-motorized UAS only)

**Not verified — 7**
- `blm-socal` — BLM California Desert District (supplementary rules checked; no aircraft/UAS language)
- `sp-channel-coast` — Channel Coast District (no drone/UAS order listed)
- `sp-san-luis-obispo-coast-district` — San Luis Obispo Coast District (no drone/UAS order found)
- `county-orange-parks` — Orange County parks (see decision note below)
- `county-san-luis-obispo-parks` — SLO County parks (no drone provision found in County Code Title 11, Ch. 11.04)
- `county-kern-parks` — Kern County parks (no county-parks drone rule found)
- `county-imperial-parks` — Imperial County parks (no drone rule found; Land Use Ord. Title 9, Div. 29 not located online)

## Decisions and caveats

- **Orange County row — Not verified (decided this session).** OC County Code § 2-5-42 ("Radio-controlled models") text was verified only on a code mirror, which is not a citable source, and the Municode page for the county code's Parks/Beaches/Recreational Areas division returned HTTP 403 when opened 2026-12-04. OC Parks official rules pages opened (Tri-City, Upper Newport Bay, Carbon Canyon) list only "Use of motorized vehicles and equipment is prohibited" — drones are not named. A search-indexed OC Parks page lists "Radio-controlled models are prohibited" for another park, but that text did not appear on the park page when opened and is not cited. Per the hard rules, anything uncitable stays Not verified.
- **Quote re-verification this session:** the Joshua Tree CUA page and the Colorado Desert District order PDF were re-opened and their quotes re-confirmed verbatim. All other quotes were verified against their cited pages on 2026-12-04.
- **Ocotillo Wells SVRA** is NOT in the Colorado Desert District order's unit list (flagged on that row).
- **Inland Empire 2026 order** has no glider exception; the 2021 order's Chino Hills Glider Point exception is gone (flagged).
- **San Diego County § 41.130** quote is from the Aug 3, 2022 clean version; amlegal lists the code as current through Ord. 11008, eff. 7-24-26, so a later amendment could affect the text (flagged).
- **San Diego Coast District** has no district-wide order; the row cites the Cardiff SB 2026 order as representative of five verified per-unit orders with identical operative text.

## Blocked / unreadable pages

- **Municode — Orange County code**, Parks, Beaches and Recreational Areas division (nodeId `TIT2PUFA_DIV5PABEREAR`): HTTP 403 access denied when opened 2026-12-04.
- **NPS compendium pages rendering as stubs** (no UAS text): Joshua Tree (`nps.gov/jotr/.../superintendents-compendium.htm`) — worked around with the park's 2026 CUA Special Park Conditions (cond. 35); Cabrillo §1.5 (`nps.gov/cabr/.../compendium.htm`) — worked around with the park's permit-conditions page.
- **Angeles NF alerts page** (`fs.usda.gov/alerts/angeles/alerts-notices/?aid=72376`): crawl stale (2026-01-31) and incomplete; Eaton order number corroborated via the Forest Service map PDF title.

## Unconfirmed CPAD names

- **Castle Mountains National Monument** — did not appear in the CPAD query for San Bernardino County (only Mojave NP, Joshua Tree NP, Death Valley NP and Kelso Peak & Old Dad Mountains Wildlife Area returned). Row kept, flagged.
- **Picacho State Recreation Area** — did not appear in the CPAD query output for the relevant counties. Listed in the Colorado Desert order's unit list; row kept, flagged.
- **San Onofre State Beach** — named in the Orange Coast District order but CPAD lists it under the U.S. Department of Defense, not DPR. Row kept, flagged.
- **Imperial Sand Dunes Recreation Area** — absent from the Imperial County BLM query (only a generic BLM row and Ocotillo Wells SVRA returned). No separate row; flagged on `blm-socal`.

CPAD-confirmed in this wave (ArcGIS queries, 2026-12-04/2026-12-05): NPS units (Mojave NP, Joshua Tree NP, Channel Islands NP, Cabrillo NM, Santa Monica Mountains NRA, Paramount Ranch); USFS (Angeles, San Bernardino, Cleveland, Los Padres NFs); BLM (Carrizo Plain NM, Santa Rosa and San Jacinto Mountains NM); DPR units for all district rows (including Point Mugu SP, Fort Tejon SHP, Lake Perris SRA, Mount San Jacinto SP, Silverwood Lake SRA, Providence Mountains SRA, Cuyamaca Rancho SP, Palomar Mountain SP, Indio Hills Palms, Border Field SP, Torrey Pines SB/SNR, Cardiff SB, Pismo SB, Oceano Dunes SVRA, California Citrus SHP); MRCA and Santa Monica Mountains Conservancy; county agencies "Los Angeles, County of", "Orange, County of", "San Diego, County of", "Riverside County Regional Park and Open Space District", "San Bernardino, County of", "Ventura, County of", "Santa Barbara, County of", "San Luis Obispo, County of", "Kern, County of", "Imperial, County of".

## Target 10 — military installations (summary only, no JSONL rows)

No NSUFR rows were written. Public drone/UAS policy found for each installation:

- **Edwards AFB** (edwards.af.mil, R-2515 page): "Unless prior permission has been obtained from the airspace management office, overflight of Edwards AFB and Plant 42 by personally owned drones is prohibited, and private aviation overflight of Plant 42 is only authorized when the airfield is not active. Unauthorized drones may be disabled, damaged, destroyed, seized, or confiscated, and unauthorized operators may be subject to criminal prosecution, fines, and loss of operator privileges." A designated Personal Small UAS Area exists on base for residents (2017 report).
- **NAWS China Lake** (2018 Navy news release, as reposted): "In order to accommodate authorized base patrons, NAWS China Lake allows the use of personal drones at Satellite Lake on the Installation, with Satellite Lake being the only authorized area for use aboard the Installation." (NAWS China Lake Instruction 3715.1.) No current public drone page found on the official CNRSW site. R-2505/R-2506 restricted airspace around Ridgecrest.
- **MCAGCC Twentynine Palms** (29palms.marines.mil, 2019): asked "Is there a no-fly on drones?" — "We've always had a no-fly on drones," a base spokesperson said.
- **Fort Irwin NTC**: no Fort Irwin-specific public drone policy found (searched 2026-12-04); operates in R-2502 restricted airspace. JRTC/Fort Johnson Policy 19 is a different installation (Louisiana) and was not used.
- **MCB Camp Pendleton**: base homepage lists a "Prohibited Drone Activities" video (D.R.O.N.E. reporting guidance); Dec 9–15, 2024, six UAS incursions were treated as unauthorized entries. No clean public text policy quote located.
- **Vandenberg SFB** (AFOSI warning, afgsc.af.mil): "Flying a drone near or over a military installation is often prohibited, and operators are responsible for knowing applicable FAA rules before takeoff." DOJ case: a private individual was arrested for flying a drone over Vandenberg SFB on Nov 30, 2024, charged with violation of national defense airspace.
- **NBVC Point Mugu** (navy.mil): "Point Mugu is a no drone zone," said a petty officer assigned to NBVC. "It is difficult to obtain authorization to operate drones in this controlled airspace, even for military units."
- **MCAS Miramar** (miramar.marines.mil, "Registering Your Drone"): "To fly your drone on base you are required to register at the Visitor Registration Center, Bldg 6200." / "Failure to have proof of registration while operating a drone aboard MCAS Miramar will result in law enforcement actions." On-base personnel only (military ID required).
- **Naval Base Coronado / NAS North Island**: no public drone policy page located; 9-installation consortium; Class B + national defense airspace apply.
- **March ARB**: no public drone policy found (searched 2026-12-04); only sUAS training activity references.

## Verification performed

- All 32 rows parsed as valid JSON; every row has a `source_url`; every `verified_on` is 2026-12-04.
- No id overlaps with the NorCal wave 1–5 JSONL files; all ids are unique kebab-case SoCal ids.
- Two quotes re-verified by re-opening the cited pages this session (Joshua Tree CUA, Colorado Desert order 940-15-002).
- No emails, forms, or calls were made; no one was contacted; no sign-ins; no spend.

Source: Minny (Muse) Sheet rows 1107-1110, 23:51 PT 4 Dec 2026, relayed by Fleet Ops.
