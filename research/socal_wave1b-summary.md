# SoCal drone take-off rules, wave 1b — summary (targets 11–15)

Research date: 2026-12-05 (America/Los_Angeles). Rows saved to research/launch/socal_wave1b.jsonl (11 rows; part 1 of 2: 6, part 2 of 2: 5 + SUMMARY). All rows verified 2026-12-05, every row with a primary `source_url`. Relay edit: the `ladwp-socal-reservoirs` CEQAnet URL and SCH number (10-digit id) were shortened to "id ending 120093".

## Rows by status (takeoff_landing)

- Prohibited (1): `la-city-parks` — LAMC §63.44(B)(8) bans landing/releasing/taking off/flying aircraft or powered models in city parks except in set-aside areas; no set-aside drone area found in Griffith Park, Hansen Dam or O'Melveny.
- Permit needed (2): `sd-city-parks` — SDMC §63.0201 requires a City permit for radio-controlled model gliders on city parks/beaches/property ($500k insurance, City Manager-approved flight rules); `uc-nature-reserves-norcal-v3` — UCOP UAS policy, all UAS use on UC property must be pre-approved by the campus point of contact.
- Not verified (8): `sd-city-reservoirs`, `la-city-uas`, `ladwp-socal-reservoirs`, `wrcrca`, `cvcc`, `iid-salton-sea`, `vid-lake-henshaw`, `mwd-socal-reserves`.

## Rows by target

- 11 San Diego: `sd-city-parks` (Permit needed, model gliders only — SDMC Div 1 §§63.0101–63.0130 contains no drone/aircraft provision at all; powered UAS citywide governed only by Div 54 conduct rules) and `sd-city-reservoirs` (Not verified — Barrett/El Capitan recreation pages list no drone rule; Barrett is reservation-only escorted access).
- 12 Los Angeles: `la-city-parks` (Prohibited, §63.44(B)(8)), `la-city-uas` (Not verified — §56.31 sets operating conditions only, no takeoff ban), `ladwp-socal-reservoirs` (Not verified — Encino Reservoir property closed to the public; no LADWP public drone rule found).
- 13 Riverside habitat: `wrcrca` (Not verified — public access is passive recreation on existing trails only, no drone provision), `cvcc` (Not verified — no drone provision in the CVMSHCP; conserved-lands ordinance and Ranger Program still in development as of Feb 2026; access varies by conservation area).
- 14 Water districts: `iid-salton-sea` (Not verified — IID lands are not a public recreation area; public shoreline access is via Salton Sea SRA / Sonny Bono NWR), `vid-lake-henshaw` (Not verified — concession agreement lists fishing/boating/hunting/camping, no drone provision), `mwd-socal-reserves` (Not verified — Lake Mathews–Estelle Mountain Reserve is NOT among RCHCA's 3 public-access reserves and the reservoir is fenced/closed; SW Riverside Multi-Species Reserve access is only via Lake Skinner Recreation Area, already covered by county-riverside-parks Prohibited).
- 15 UC NRS: `uc-nature-reserves-norcal-v3` (Permit needed — replaces v2; lists v2's 9 NorCal units + Eagle Lake Field Station + 18 CPAD-confirmed SoCal NRS units; reserve-specific rules at Sweeney Granite Mountains and Landels-Hill Big Creek noted in flags).

## Blocked pages

None. No site returned a 403 or blocked automated reading. Note: the SDMC Division 01 PDF read is an older (7-2006) supplement copy; the Division 02 (gliders) PDF is the 7-2017 version. Both are docs.sandiego.gov official copies.

## CPAD names

All `AGNCY_NAME`/`UNIT_NAME` values confirmed on the CPAD ArcGIS service 2026-12-05, except:

- **Stone Canyon Reservoir** (LADWP, brief target 12): not found in CPAD under LADWP in Los Angeles County — CPAD name unconfirmed. The LADWP row therefore lists only the four CPAD-confirmed reservoir units (Santa Ynez, Lake Hollywood, Encino, Eagle Rock).
- Name variants noted in the UC v3 flags: CPAD `Old Women Mountains` = NRS `Old Woman Mountains Reserve`; CPAD `Carpinteria Salt Marsh Reserve - UC Natural Reserve` = NRS `Carpinteria Salt Marsh Reserve`; CPAD `Eagle Lake Field Station` = NRS `Lassen Field Station`.
- CPAD holds the MWD SoCal reserves under the Riverside County Habitat Conservation Agency, not MWD — the row uses RCHCA as `agency_match` per CPAD.

## Not duplicated

No row duplicates socal wave 1 (32 rows) or the norcal waves (relay check: no id overlap with any research/launch/*.jsonl). The `mwd-delta-islands` row stays Delta-only; `ladwp-owens-valley` (Inyo|Mono) is untouched; `uc-nature-reserves-norcal-v3` is the briefed `-v3` replacement of v2.

## Open points for the reviewer

- San Diego powered drones in parks: the code as read has no park-specific ban — only the glider permit rule and the citywide conduct ordinance. Worth a second look before treating city parks as open.
- CVCC's conserved-lands ordinance was still in development (Feb 2026); re-check when adopted.
- Bay-county NRS reserves (Quail Ridge, Stebbins Cold Canyon, Jepson Prairie, Bodega Marine, Blue Oak Ranch) and NRS reserves whose land CPAD holds under another agency (San Joaquin Marsh, Steele/Burnand Anza-Borrego, Santa Cruz Island, Norris Rancho Marino, Strathearn Ranch, Chickering, Sagehen Creek, White Mountain, Yosemite Field Station, Año Nuevo Island, Point Reyes) are intentionally not in the v3 unit list — see its flags.

Source: Minny (Muse) Sheet rows 1112-1114, 01:21 PT 5 Dec 2026, relayed by Fleet Ops.
