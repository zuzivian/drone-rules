# One-page summary: verification pass, Oct 29, 2026

Sheet: `data/rules.csv` (28 rows: 17 Peninsula, 11 wider Bay Area). "Verified" means the primary text was read on 2026-10-29, either the ordinance/policy itself or the agency's own rules page. Anything resting on search snippets or forum posts is marked **Not verified**.

## Headline
**No public park on the Peninsula has a verified legal drone launch spot.** Every agency we could read either prohibits drones or requires a permit. The nearest verified legal launch spots are Fort Funston (NPS designated area, SF) and Seacliff State Beach's drone field (Santa Cruz County). The best local leads are all unverified: the AMA-listed Bayside RC Club field at Sunnyvale Baylands, Open Space Authority permits, and Stanford Flight Club's pre-approved campus locations. So the hard and valuable part of the product is "where CAN I fly," and the answer mostly lives in club fields, permits and private land, not in park codes.

## Verified (primary text read)
| Place | Status | Cite | Note |
|---|---|---|---|
| Stanford | Prohibited for third parties; approval needed for affiliates | RPH 7.10, current version Jan 28, 2026 | Covers "within or above." FAQ (Feb 6, 2026): **SUAVE is now Stanford Flight Club.** |
| Menlo Park city parks + Bedwell Bayfront | Prohibited | MPMC 8.28.130(5), Ord. 1017, adopted Aug 30, 2016 | **Brief said UNVERIFIED; now confirmed.** City Attorney on record: takeoff/landing only, overflight is FAA's. |
| Palo Alto open space (Foothills, Arastradero, Baylands) | Prohibited | City Rules & Regulations page: "Remote-controlled devices are not permitted." | Web guidance only, no code section cited. |
| Midpen (all lands incl. Rancho San Antonio, Windy Hill) | Prohibited, incl. overflight | Regs §409.4, Ord. 24-02 (Jul 24, 2024) | Rancho model field: airplanes only, "Drones are prohibited" (2016 rules, still linked). Windy Hill: unpowered RC gliders by permit. |
| Open Space Authority | Permit needed (land and its airspace) | Access and Use Regs §11.01.02, Reso 18-10 (Feb 22, 2018) | Only clear permit path found in the South Bay. |
| San Mateo County Parks | Prohibited | Rules page, Rule 16 | Ordinance section (Ch. 3.68) not confirmed. Medium confidence. |
| EBRPD (Tilden, Mission Peak, all parks) | Prohibited, incl. flying "closer than 500 feet above" | Ord. 38 §409.3 (rev. Apr 19, 2016; ord. amended Sep 5, 2023) | **$300 fine is from a Dec 2015 release; current fine unknown.** The 500 ft rule conflicts with the FAA's 400 ft ceiling. |
| SF Rec & Park | Permit needed (film permit, $2M insurance, ranger) | Dept. film/photo page | **Dept. page covers "on, from, within or over," which conflicts with the forum claim that §3.09 is takeoff/landing only.** §3.09 text not loaded. |
| GGNRA / Point Reyes (NPS) | Prohibited except designated areas or written approval | 2025 compendia under 36 CFR 1.5 | GGNRA designated areas: Fort Funston, and Tick Point (closed Feb 1 to Jul 31). |
| State Parks | Allowed by default unless a posted order | parks.ca.gov page 29229 | Mt Tam prohibited (Order 22-660-002, order text not read). |

## Could not verify (code hosts returned HTTP 403 to automated fetches)
- **Palo Alto PAMC 22.04.200**: heading exists, and the penalty schedule (Reso 9639) lists "Unauthorized models and kites in parks, $100." Subsection (a) text and any drone wording are unknown. Neighborhood parks are marked Not verified.
- **Mountain View Shoreline**: search summaries cite MVCC §38.18(j) prohibiting drones. The text was not read. I found no evidence of a current RC field.
- **Sunnyvale, Los Altos, Los Altos Hills (Byrne Preserve), Cupertino, Santa Clara County Parks (Div. B14), Marin County Parks, SF Park Code §3.09, Bay Area State Parks district order.**
- Stanford library and legal databases: this session has no Stanford-authenticated access, so nothing came from them.
- **To finish these, Nat can:** open the Municode / amlegal / ecode360 links in the CSV `source_url` column in a browser (about 30 minutes total), or ask the city clerks for the text. I did not contact anyone.

## Risks: what would change the recommendation
1. **Wrong answers create liability and kill trust.** One "Permitted" that gets someone cited is worse than ten "Not verified." Mitigations already built in: three states; low-confidence and seasonal entries are never shown as allowed; every entry has a cite and date; a "not legal advice" banner. Still needed: [terms of use reviewed by a lawyer], a report-an-error path, and re-verification every [90] days.
2. **Incumbents close the gap.** Aloft (Versaterm) already has a government-verified Geo Portal. If cities start publishing park rules through it, Air Aware shows them for free and our lookup wedge shrinks. Airspace Link could do the same from the city side. Watch: whether Air Aware shows more local advisories than the SF one by [date]. If they do, pivot to the "where can I fly" layer (club fields, permits, designated areas), which neither of them focuses on.
3. **Supply is thinner than demand.** If the honest answer near most users is "nothing within 25 miles," the tool may disappoint. That is also the opportunity: being the place clubs, permit offices and private landowners list legal spots.
4. **Users may not care about landowner rules.** If interviews show pilots check only airspace and fly anyway, the job is awareness, not lookup. That points to distribution through clubs and DJI-app-adjacent channels rather than a standalone tool.
5. **Data upkeep cost.** Code hosts block scraping, so updates are manual. That is a moat if usage justifies it, and a grind if it doesn't.
6. **Accuracy of place matching.** The prototype uses a point plus radius per place, not real park boundaries. It can say "you're at Burgess Park" from a block away. Next step: real boundary polygons from county GIS [source to confirm].

Recommendation stands for now: Peninsula-first lookup with citations. Run the interviews before adding more data, and specifically test whether "nearest legal spot" (not "is this banned") is the pull.
