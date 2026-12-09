# Freshness check, wave 5 — combined summary (checked 2026-12-08)

Wave 5 asked whether any of 56 "Not verified" agencies (research/launch/freshness-5-input.jsonl) now has a drone or model-aircraft rule on agency land (brief: research/launch/freshness-5-brief.md). Minny ran it in four parts of 14 rows (5a lines 1-14, 5b 15-28, 5c 29-42, 5d 43-56). All 56 checks are in research/launch/freshness_5_checks.jsonl (56 lines, every input id exactly once).

## Counts

| Part | Input lines | Found | None | Unreadable | Total |
|---|---|---|---|---|---|
| 5a | 1-14 | 10 | 4 | 0 | 14 |
| 5b | 15-28 | 5 | 8 | 1 | 14 |
| 5c | 29-42 | 6 | 7 | 1 | 14 |
| 5d | 43-56 | 4 | 9 | 1 | 14 |
| **Wave 5** | 1-56 | **25** | **28** | **3** | **56** |

Counts summed by Fleet Ops from the four part summaries and re-tallied from the 56 result fields in freshness_5_checks.jsonl (they agree). The 5d runner text says "wave total is 14 found of 56"; that figure does not match the part files and is not used here.

## Per-part findings

Lines below are copied verbatim from each part summary (research/launch/freshness_5a-summary.md ... freshness_5d-summary.md), found and unreadable rows only; "none" rows are in the part files and the checks file.

### 5a (input lines 1-14) — found 10, none 4, unreadable 0 (14 total).

- pa-city-parks (found): PAMC § 22.04.200(a) — no motor-driven or radio-controlled model aircraft in any park or open space lands except director-designated areas (spot-verified verbatim).
- sv-baylands (found): Santa Clara County Parks rule — drones only with a Parks Department director permit; Baylands is county-owned, so the county rule governs (spot-verified verbatim).
- scc-parks (found): same county rule, Ord. Code § B14-45.3, across all Santa Clara County parks (spot-verified verbatim).
- marin-osd (found): MCOSD Code § 02.02.080(D) — "No model airplanes, drones, or any self-propelled crafts are allowed on District lands."
- mv-city-parks (found): MVCC § 38.9(d) — motor-driven airplanes prohibited in any park or recreational facility except designated areas; council second reading on clarifying amendments set Dec. 8, 2026.
- lah-parks (found): LAH powered-model-vehicle ban, but only at two named locations (Purissima Park Riding Arena, Westwind Community Barn), not all town parks; "powered model vehicle" is defined to include drones.
- atherton-parks (found): AMC § 9.06.060 — Model UAS banned in Holbrook-Palmer Park; Civil (commercial) UAS allowed only with a $190/day permit; quote is the town's own fees page summarizing the ordinance.
- pv-parks (found): Town Facility Use Rules (2014) — radio-controlled airborne devices prohibited at all Town facilities except under the Policy for Radio-Controlled Flying at Town Center (text of that policy not located).
- redwood-city-parks (found): RCMC § 25.2.02(G)-(H) — powered model airplanes prohibited except in areas provided for such purposes; (H) bars bringing/landing any apparatus used for aviation purposes in any City park or facility (no explicit 'drone' term).
- sp-olompali (found): Bay Area District Park Superintendent Order — powered unmanned aircraft, drones, or other remotely controlled aerial devices prohibited within park boundaries in Bay Area District Parks; text stated on the Samuel P. Taylor State Park page (same district); the Olompali page itself states no drone rule and the order number is not stated.

### 5b (input lines 15-28) — found 5, none 8, unreadable 1 (14 total).

- sp-pacheco (found): 14 CCR § 4304 — no aircraft shall land, taxi or take off from any portion of a State Park unit unless Department-approved and the unit is designated for aircraft landing (spot-verified verbatim).
- blm-general (found): BLM drone fact sheet / 43 CFR 8340 — drones must launch and land on designated routes only; no general BLM UAS ban outside wilderness (spot-verified verbatim).
- livermore-raymond-road-model-aircraft-facility (found): City of Livermore staff report Jan 13, 2025 — City-owned Raymond Road Model Aircraft Facility leased to Livermore Flying Electrons RC Club to fly radio-controlled model aircraft; designated flying site (spot-verified verbatim).
- hayward-city (found): HARD Ordinance No. 001-03 § 9(e) — no drone/motorized remote aircraft on any District property without FAA + District permits; § 9(d) bans drones outright at five named parks (spot-verified verbatim).
- antioch-parks (found): Antioch Municipal Code § 10-2.08(H) — no person shall operate any motor-driven airplane, rocket or other flying model in a park (spot-verified verbatim).
- el-cerrito-parks (unreadable): the City's own Drone Operations page failed to load and no El Cerrito parks code chapter could be located or read (Municode 403).

### 5c (input lines 29-42) — found 6, none 7, unreadable 1 (14 total).

- city-napa-parks (found): NMC Sec. 12.36.130 — no motorized model airplanes/craft on city park land or water except in areas set aside for those activities with director authorization and permit; Sec. 12.36.140 separately bars takeoff/landing of small aircraft, gliders or fixed-wing craft in parks except with director permission (spot-verified verbatim).
- city-santa-rosa-parks (found): SRMC Sec. 13-24.034 — no flying motorized models/airplanes on City park land or water except in areas so designated or by written permit; the city's own Park Rules page lists "Motorized models, including aerial systems" (spot-verified verbatim).
- city-petaluma-parks (found): PMC Sec. 13.28.180 — no model airplane flying in parks except in places set apart for such purposes; Ch. 16.32 UAS rules are airport-scoped only (spot-verified verbatim).
- city-san-rafael-parks (found): SRMC Sec. 19.20.080(L) — no operating any airborne/waterborne/land-borne model or remote-controlled plane, rocket, missile or drone in any park or building except in designated areas or with City Manager written permission; the only row naming drones expressly (spot-verified verbatim).
- city-vallejo-parks (found): GVRD Policy Manual RR3070 — no self-propelled model airplane flying or model crafts usage on District parks/facilities except on facilities set aside for such purpose; Board waiver available on written request (spot-verified verbatim).
- city-fairfield-parks (found): FMC Sec. 12B.6 — no flying model airplanes or operating model craft of any kind on park facilities except in areas set aside for those specific activities (spot-verified verbatim).
- marin-county-parks (unreadable): Municode Marin County Title 10 returned HTTP 403 twice, so Sec. 10.03.060 text could not be read; the agency rules page's drone ban covers Open Space District lands, not Title 10 parks.

### 5d (input lines 43-56) — found 4, none 9, unreadable 1 (14 total).

- san-francisco-city-land (found): SF Port Code Sec. 2.7 (Ord. 92-00) — no launching or landing any airplane, helicopter, parachute, hang glider, hot air balloon or any other machine/apparatus of aviation in any Port park without written permission of the Executive Director; Port Code Sec. 1.1 defines 'park' as Port public-access areas only, not Rec & Park land (spot-verified verbatim from the Board ordinance PDF).
- university-of-california-lands (found): UCOP UAS Safety FAQ 1 — all UAS usage on UC property, for UC business or by UC-owned UAS must be pre-approved and documented by the designated UAS campus point of contact; systemwide, covers UCSF Mount Sutro Open Space Reserve; UC Drone Web App flight request for UC students, staff and faculty (spot-verified verbatim).
- mountain-view-shoreline (found): City Shoreline rules page — "Prohibited: Drones, domesticated animals or barbeques within Shoreline at Mountain View. (Section 38)"; MVCC Ch. 38 Art. I itself has no 'drone' term; city manager may permit otherwise-restricted activities under Sec. 38.18(n) (spot-verified verbatim; same text as wave 4b).
- mountain-view-parks (found): MVCC Sec. 38.9(d) — "Using motor-driven airplanes except in designated areas", applies to any park or recreational facility; chapter has no 'drone'/'unmanned'/'remote-controlled' term, so the motor-driven-airplane provision is the applicable model-aircraft rule (spot-verified verbatim).
- city-benicia-parks (unreadable): Benicia Municipal Code Ch. 12.28 text could not be opened from the official publisher (Code Publishing landing page exposes no chapter links); code current through Ord. 24-08 (Dec 17, 2024).

## Watch items (carried forward for the reviewer)

- San Rafael (city-san-rafael-parks, 5c): the found cites SRMC Sec. 19.20.080(L) from the Aug 2021 agenda report Exhibit A, not a live Municode read; a Jan 2026 bail schedule suggests the subsection may now be Sec. 19.20.070(L). Re-verify numbering against live Municode before the map cites it.
- Marin County Parks (marin-county-parks, 5c, unreadable): Title 10 Sec. 10.03.060 returned Municode HTTP 403 twice; non-agency summaries attribute a self-propelled-model-airplane ban to it. The MCOSD drone ban (Sec. 02.02.080(D), found in 5a) covers Open Space District lands only. Worth a direct Municode re-read, not a re-file.
- Benicia (city-benicia-parks, 5d, unreadable): Ch. 12.28 exists but its text was not reachable from Code Publishing; one retry (direct chapter read or the city's own ordinance PDF).
- El Cerrito (el-cerrito-parks, 5b, unreadable): the City Drone Operations page failed to load and no parks code chapter could be read (Municode 403).
- Mountain View (mv-city-parks 5a; mountain-view-shoreline and mountain-view-parks 5d): Shoreline rules page bans drones by name, while MVCC Sec. 38.9(d) bars only "motor-driven airplanes"; council second reading of Ch. 38 amendments was set for Tue 8 Dec 2026. Re-check MVCC Ch. 38 once the amended text is published.
- BLM (blm-general, 5b): the quote is from a BLM fact sheet issued for Bears Ears (Utah), applied to California via 43 CFR 8340; the reviewer should decide whether it generalizes or re-scope to California field-office guidance.
- Second-hand agency wording (5a): Atherton's quote is the town fees page summarizing AMC Sec. 9.06.060, and Olompali's is the Bay Area District order as stated on the Samuel P. Taylor State Park page; treat as agency summaries, not code/order text.
- Pacheco (sp-pacheco, 5b): the note that Diablo Range Posted Order 004-25-680-680 omits Pacheco was not independently verified.
- Searches, not full chapter reads: Union City, Richmond, Pleasanton (5b); Orinda, Moraga, Marin-other (5c, no currency date); Los Altos (one section unreadable), Tesla Park (district-order lead-in ambiguous), East Palo Alto (no parks-conduct chapter) (5a). Re-check, not re-file.
- Closest non-drone provisions, not to be cited as drone rules (5d): Milpitas V-9-3.03 (gas-fueled model planes) and the Santa Clara County permit rule at Sunnyvale Baylands (county rule, already counted under sv-baylands/scc-parks in 5a).

Relay edits (Fleet Ops): this combined file adds no research. Counts are sums of the part files; per-part lines are verbatim copies; watch items restate the part JUDGEMENT lines. No private individuals' names or emails; official park, place, agency and facility names kept verbatim (rules.md, Sinny 8 Dec).

Source: Minny (Muse) Sheet rows 1233-1234 (5a), 1235-1236 (5b), 1237-1238 (5c), 1240-1241 (5d), 8 Dec 2026, relayed by Fleet Ops.
