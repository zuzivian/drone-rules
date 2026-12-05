# NorCal rules, wave 5 — summary (verified 2026-12-04)

17 rows for 13 of the 14 targets. BLM Northwest California RMP and City of Fresno parks are summary-only (below).
Rows saved to research/launch/norcal_wave5.jsonl (part 1 of 2: 9 rows; part 2 of 2: 8 rows + SUMMARY). No id overlap with waves 1-4 (checked by Fleet Ops).

## Rows by status

**Prohibited — takeoff/landing (6)**
- `sp-sonoma-mendocino-coast-district-v4` — 18 units (v3 14 + Caspar Headlands SB, Westport-Union Landing SB, Greenwood SB, Schooner Gulch SB); Order 651-24-002.
- `sp-diablo-range-district-v3` — 4 units (v2 3 + Fremont Peak SP); Order 004-25-680-680.
- `sp-monterey-district-v4` — 12 units (v3 11 + Monterey SB); Order 720-26-004.
- `sp-santa-cruz-district-v2` — 23 units (v1 22 + Thornton SB); Special Event Guidelines 2026 (Order 715-001-17 text still not located).
- `sp-bay-area-district` — Sonoma SHP only; unit-page "No Drone Usage" notice. Overflight also Prohibited ("on or over park property").
- `san-joaquin-river-conservancy` — Spano River Ranch, Sycamore Island, Van Buren Unit; § 25016.11. Overflight also Prohibited ("on or over any unit or facility").

**Permit needed (3)**
- `sp-north-coast-redwoods-district-v4` — 19 units (v3 17 + Reynolds Wayside Campgrounds, Admiral William Standley SRA); permit + approved permit required.
- `cal-poly-swanton-pacific-ranch` — UAS Committee review + FRR + FAA approval (Policy 361.10).
- `city-modesto-parks` — model airplanes only in designated areas or with prior written permission of the Director (MMC Title 12 Ch. 5 (a)(6)); code does not name drones/UAS.

**Not verified (8)**
- `sp-capital-district-v2` — v1 8 units + California Indian Heritage Center; no district drone order found.
- `hoopa-valley-tribe` — full index of 80 tribal titles read; no drone/UAS title.
- `fall-river-rcd` — McArthur Swamp / Hat Creek Gun Club; permit hunting rules only, no drone provision.
- `kaweah-delta-wcd` — Mitigation Preserve; no public-access rules or drone provision on the district site.
- `city-roseville-parks` — parks hub page read; no drone provision; parks code chapter text not located.
- `srcsd-bufferlands` — Bufferlands; tours/events access only, no drone provision.
- `smud-rancho-seco` — current SMUD page + concessionaire rules PDF read in full; no drone provision.
- `city-santa-cruz-parks-v2` — Municipal Code ch. 13.08 read in full; no drone/model aircraft provision.

## Summary-only targets (no row)

- **BLM Northwest California Integrated RMP.** No UAS/drone/aircraft decision found. ROD/Approved RMP text lives only on BLM ePlanning (project 2012803, a JavaScript app whose document text could not be read); the Federal Register notice (89 FR 89656, Nov 13, 2024), BLM press release, and targeted searches surfaced no drone decision. Correction to the brief: the Dec 12, 2024 FR correction (89 FR 100521) states the ROD was signed **November 6, 2024**, not September 18, 2024. Unchecked lead: CEQAnet (search the RMP title; id ending 060976) lists Proposed RMP/FEIS attachments — proposed plan, not the Approved RMP/ROD. `blm-norcal` stays the fallback.
- **City of Fresno parks.** Fresno Municipal Code Ch. 5 Art. 5 (Parks and Playground Regulations, formerly Ch. 8 Art. 4) text could not be located: gocodebook carries only the 2007 reorganization ordinance, and Municode searches returned only Ch. 14 Art. 16 (traffic regulations in parks, §§ 14-1601–14-1605). No drone/model aircraft provision found in the sources checked.

## Blocked / unread pages

- Code Publishing (Santa Cruz ch. 13.08) returned 403 in wave 4; readable 2026-12-04 via the stateslaws.com outlink, chapter read in full.
- Hoopa Valley Tribe Title 15 (Conservation) PDF could not be fetched (network error) and was not read in full; the titles index was read instead.
- BLM ePlanning project 2012803 is a JavaScript app; no plan document text readable (see above).
- SMUD's old Rancho Seco URL (`/en/about/Pages/recreation-rancho.aspx`) now 404s; the current page was read instead.

## Unconfirmed CPAD names

- `srcsd-bufferlands`: UNIT_NAME "Bufferlands" not found under Sacramento Regional County Sanitation District (only statewide match is San Jose's "RWF Bufferlands"). Agency name confirmed.
- "North Fall River Lake" (brief) has no CPAD unit entry under Fall River Resource Conservation District; row covers the two confirmed units only.
- Duplicates noted (confirmed under the row's agency): "Monterey State Beach" also appears under "Monterey, City of"; "California Indian Heritage Center" also appears under "West Sacramento, City of".

## CPAD confirmations (all other new names confirmed via the CPAD service, 2026-12-04)

Agencies: Hoopa Valley Tribe; Fall River Resource Conservation District; Kaweah Delta Water Conservation District; Sacramento Regional County Sanitation District; Roseville, City of; Modesto, City of; Santa Cruz, City of; San Joaquin River Conservancy; California State University; Sacramento Municipal Utility District.
Units: Caspar Headlands State Beach; Westport-Union Landing State Beach; Greenwood State Beach; Schooner Gulch State Beach; Reynolds Wayside Campgrounds (note plural); Admiral William Standley State Recreation Area; Fremont Peak State Park; Monterey State Beach; Thornton State Beach; California Indian Heritage Center; Sonoma State Historic Park; Hupa Mountain; McArthur Swamp; Hat Creek Gun Club; Mitigation Preserve (Kaweah Delta WCD); Swanton Pacific Ranch; Spano River Ranch; Sycamore Island; Van Buren Unit; Rancho Seco Recreational Area.

## Corrections found this wave

- Diablo Range Order 004-25-680-680 names **13** units, not 14 as the brief and the v2 flags said (re-counted from the order text 2026-12-04). v3 covers 4 of the 13.
- CPAD name is "Reynolds Wayside **Campgrounds**" (plural), not "Reynolds Wayside Campground".
- The pdffiller "Unmanned Aircraft Permit Application" found in search is a **City of Minneapolis** form, not Roseville CA's; no Roseville CA drone permit exists in the sources checked.
- BLM ROD signed November 6, 2024 per the FR correction, not September 18, 2024.

Relay note: one 10-digit CEQAnet id shortened (id ending kept); Minny's local file paths dropped.

Source: Minny (Muse) Sheet rows 1096-1097, 17:30 PT 4 Dec 2026, relayed by Fleet Ops.
