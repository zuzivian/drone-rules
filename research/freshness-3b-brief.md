# Research brief: freshness re-check, wave 3b (one row)

For: the research runner (web access required). This is a follow-up to [`freshness-3-brief.md`](freshness-3-brief.md), with
the same hard rules and output format. Written 2026-12-08.

## Why
Wave 3 re-verified the quote of the retired row `sp-santa-cruz-district-v2` ("Use of drones or model aircraft is not
permitted", Santa Cruz District Special Event Guidelines 2026). The live row is **`sp-santa-cruz-district-v3`**, and its
own quote was not re-checked. The repo does have a v3 row; it is the current one.

## Hard rules
- Primary sources only: the agency's own site, its code host, the Federal Register, or the agency's posted order or
  brochure. No aggregators, forums or search snippets.
- Quotes are verbatim, copied from the page or document as read. Use `...` between fragments; never paraphrase inside a
  quote, and never put brackets or editorial insertions in one.
- `verified_on` is the date you read the source. Never infer a permission. If a rule is unclear, it's "Not verified".
- No private names anywhere: no staff, no officers and no people a place is named after.
- Contact no one: no email, no forms, no calls. Public agencies' published material only.
- Don't work around a blocked page, a timeout or a sign-in. Record the row as `blocked` and say so in the note.
- -vN rows copy agency_match, unit_match and scope verbatim from the row they replace (CPAD keys, not prose); change them only when the rule's coverage itself changed, and say so in flags.
- A -vN row's id is the old id plus the next free `-vN` suffix (here `sp-santa-cruz-district-v4`). Its `flags` names the
  row it replaces.

## Target (1 row)
| field | value as recorded |
|---|---|
| id | `sp-santa-cruz-district-v3` |
| answer | takeoff/landing Prohibited (high); fly-over Not verified |
| source_url | `https://www.parks.ca.gov/?page_id=546` |
| section_cite | Santa Cruz District Superintendent's Order No. 715-001-17 (2017) |
| quote | "DRONES are not allowed in the park. To protect wildlife and cultural resources, and for the safety and welfare of visitors and staff, the park is closed to the use of Model Aircraft, Unmanned Aircraft Systems (UAS), and Gliders in flight." |
| agency_match | `*` |
| unit_match | `Henry Cowell Redwoods State Park \| Wilder Ranch State Park \| Natural Bridges State Beach \| Lighthouse Field State Beach \| Twin Lakes State Beach \| New Brighton State Beach \| The Forest of Nisene Marks State Park \| Manresa State Beach \| Rancho San Andrés Castro Adobe \| Santa Cruz Mission State Historic Park \| Seacliff State Beach \| Bean Hollow State Beach \| Gray Whale Cove State Beach \| Pigeon Point Light Station State Historic Park` |
| scope | (empty) |

What to confirm:
1. That the quote above appears verbatim on `parks.ca.gov/?page_id=546` (or, if that page moved, on the park's current
   page on parks.ca.gov). Give the URL you read as `final_url`.
2. Whether any posted text still ties it to Order No. 715-001-17. If the order itself can be read, say so. If not, say
   that too, as in wave 3.
3. Don't re-check the unit list unit by unit. Only flag it if the page or the order now names a different set of park
   units.

## Output
- `research/freshness_3b_checks.jsonl`: one line, with `{"id", "result", "checked_on", "final_url", "quote_found",
  "version_seen", "replacement_id", "note"}`. `result` is one of `unchanged`, `changed`, `gone` or `blocked`.
- `data/research/freshness_3b.jsonl`: a `sp-santa-cruz-district-v4` row only if the result is `changed` or `gone`.
- No summary file is needed. Put any newer documents you found in the note.
