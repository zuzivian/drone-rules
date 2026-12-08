# Research brief: freshness re-check, wave 3

For: the research runner (web access required). Same process and output as freshness waves 1 and 2
([`freshness_2-summary.md`](freshness_2-summary.md), [`freshness_2_checks.jsonl`](freshness_2_checks.jsonl)). Written
2026-12-08 from the weekly check in #59 (`data/weekly/2026-12-08.md`), whose automated check could not confirm these
rows' quotes. About 16 rows, plus up to 7 optional ones.

## Hard rules
- Primary sources only: the agency's own site, its code host (Municode, amlegal, codepublishing, gocodebook, eCFR), the
  Federal Register, or the agency's posted order or brochure. No aggregators, forums or search snippets.
- Quotes are verbatim, copied from the page or document as read. Use `...` between fragments; never paraphrase inside a
  quote, and never put brackets or editorial insertions in one.
- `verified_on` is the date you read the source. Never infer a permission. If a rule is unclear, it's "Not verified".
- No private names anywhere: no staff, no officers and no people a place is named after. Leave them out of quotes too, by
  splitting the quote with `...`.
- Contact no one: no email, no forms, no calls. Public agencies' published material only.
- Don't work around a blocked page, a timeout or a sign-in. Record the row as `blocked` and say so in the note.
- -vN rows copy agency_match, unit_match and scope verbatim from the row they replace (CPAD keys, not prose); change them only when the rule's coverage itself changed, and say so in flags.
- A -vN row's id is the old id plus the next free `-vN` suffix (for example `sf-ggp-v2` becomes `sf-ggp-v3`). Its
  `flags` names the row it replaces. Merge never overwrites, so the reviewer retires the old row by hand.
- A spot row (`spot: yes`) keeps its `lat`, `lon` and `radius_m` unless the source itself moves the field.
- A field on Corps (USACE) land can be a Permit needed spot at most, never Permitted, and only with both a current Corps
  lease or outgrant and an adopted Corps document naming the field. A draft master plan doesn't count.

## Output
1. `research/freshness_3_checks.jsonl`: one line per target, with `{"id", "result", "checked_on", "final_url",
   "quote_found", "version_seen", "replacement_id", "note"}`. `result` is one of:
   - `unchanged`: the quote was found verbatim;
   - `changed`: the rule or its wording changed;
   - `gone`: no current source says it;
   - `blocked`.
2. `data/research/freshness_3.jsonl`: a -vN row for every `changed` or `gone` target, and for an `unchanged` target
   only when the quote needs fixing (see each target). A `gone` row becomes Not verified, with what you checked in
   `flags`.
3. `research/freshness_3-summary.md`, in the same sections as wave 2: unchanged, changed, gone, blocked, newer documents
   found, and rows whose evidence got weaker.

## Why these rows
The weekly check couldn't find the quote, or saw the page change after the rule was verified. Most cases are the checker
failing to read a document viewer, not the rule changing, but a permissive answer (Permitted, Permit needed, or fly-over
Not restricted) must not rest on a quote nobody can confirm. Where the quote sits behind a viewer (Laserfiche
`DocView.aspx`, Granicus, AgendaCenter), read the underlying document. If that has a direct PDF or text link on the same
host, give it as `final_url` so the weekly check can read it next time.

## Targets, in priority order

### 1. Permissive rows whose quote the weekly check could not find (8)
| id | answer now | source as recorded | what to confirm |
|---|---|---|---|
| `city-chino-hills-parks` | Permitted (medium) | Chino Hills MC 12.40.110(A), Ord. 351 (Feb 2020), Laserfiche DocView | That the ordinance still lists exactly these park units as permitted, and its current section text. Give a direct document URL. |
| `sacrc-union-city` | Permit needed spot (high) | AMA site listing; SACRC Field Operating Rules (Apr 2023), modelaircraft.org | That the club field is active and multirotors are still allowed ("may be flown from the far north end of the pit"). |
| `ebrc-livermore` | Permit needed spot (medium) | AMA site listing; EBRC Field Rules (Jul 21, 2013), modelaircraft.org | That the field is active and the rotorcraft rule still reads as quoted. Look for newer field rules on the club's own site. |
| `city-la-verne-parks` | Permit needed (medium) | La Verne MC Ch. 8.37, § 8.37.040(B), Ord. 26-1138, AgendaCenter packet | That the ordinance was adopted, not only on an agenda, and the current § 8.37.040(B) text. The recorded quote has "citydesignated", a PDF line-break artifact: re-copy it from a clean source. |
| `scc-parks-rancho-san-antonio-model-airfield-v2` | Permit needed spot (low) | County Parks model-airfield page; B14-45.1(a), B14-45.3, gocodebook | The current page or code wording for non-gas-powered model aircraft at Rancho San Antonio. Say whether drones (multirotors) are covered. |
| `scc-parks-coyote-creek-model-airfield-v2` | Permit needed spot (medium) | Same code; club page sccmas.org/field.php | The County's own page for the Coyote Creek model airfield. A club page alone isn't the County's rule, so say what the County publishes. |
| `sf-ggp-v2` | Permit needed (medium) | SF Park Code 3.09; 7.04(a)(1); sfrecpark.org Film-Video-and-Photo | Park Code 3.09 on the code host (amlegal), verbatim, and the current Rec & Park permit page. |
| `usace-general` | takeoff Prohibited, fly-over Not restricted (medium) | 36 CFR 327.4(a),(b), eCFR | The current 36 CFR 327.4 text on eCFR, and whether anything in Part 327 restricts flying over project lands. The fly-over answer is the permissive part. |

### 2. Other permissive rows the check could not confirm (4)
| id | answer now | why |
|---|---|---|
| `santa-clara-city-parks` | Permit needed; fly-over Not restricted (high) | The Legistar PDF (Ord. 2080) now blocks the weekly check. Confirm SCCC 8.60.030(a)(3) and 8.60.040(b) on the code host. |
| `sp-seacliff` | Permitted spot (high) | The page changed between the 2026-11-24 check and 2026-12-08, so the change may postdate the 2026-12-06 verification. Re-read the Seacliff SB page and Order 715-001-17. |
| `sp-angel-island` | Permit needed (high) | Same: page edited in that window. Re-read the page; the attribution to Order 660-16-038 was already unconfirmed in wave 2. |
| `blm-cedar-roughs-wilderness` | takeoff Prohibited, fly-over Not restricted (high) | Same: page edited. Re-read the BLM page and 43 CFR 6302.20(d),(e). |

### 3. Pages edited after the rule was verified (1)
- `jmlt-harvey-ranch` (Prohibited, high, verified 2026-10-31): the Harvey Ranch rules page changed after verification.
  Re-read it.

### 4. Carried over from wave 2 (blocked then) (3)
- `morgan-hill-parks` (MHMC 12.20.060(U), Ord. 2260 N.S.; IQM2 file timed out)
- `los-gatos-parks` (Parks Rules and Regulations PDF, DocumentCenter; failed twice)
- `lah-byrne` (LAHMC 12-1.04, Ord. 593; AgendaCenter minutes failed)

Use the code host where one exists. If it's still blocked, say so; don't use a mirror.

### 5. Optional, if time allows (Prohibited, high confidence; the quote wasn't found but the answer isn't permissive)
`blm-central-coast-cotoni-coast-dairies` (Federal Register, 2024-08608), `sp-santa-cruz-district-v3`, `sp-henry-coe-v2`,
and the Sonoma-Mendocino Coast District brochure rows `sp-sonoma-coast-v2`, `sp-salt-point-v2`, `sp-austin-creek-v2` and
`sp-fort-ross-v2`. They share one brochure PDF, so one check covers all four.

## Not in scope
- Rows the weekly check marked `changed` with no quote. All 16 are Not verified at low confidence.
- Any new place or agency, or any status change you can't quote.
- Paid or members-only sources; any page that needs a sign-in.
