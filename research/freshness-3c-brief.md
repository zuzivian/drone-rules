# Research brief: freshness wave 3c — Santa Cruz District unit pages

For: the research runner (web access required). Read only; public agencies only; contact no one.

**Why.** Row `sp-santa-cruz-district-v4` (California State Parks, Santa Cruz District Superintendent's
Order No. 715-001-17) marks 14 district units as drone-prohibited. Its only readable evidence is the
Henry Cowell Redwoods State Park page (parks.ca.gov/?page_id=546), which now names only that park. The
order's PDF is a scan with no extractable text. We need direct page evidence for the other 13 units.

**Units** (exact CPAD names; copy them verbatim, never rewrite):
take the `unit_match` field of `sp-santa-cruz-district-v4` in zuzivian/drone-rules data/rules.csv,
split on " | ", and drop Henry Cowell Redwoods State Park.

**For each unit**, open its official parks.ca.gov page (and any linked park brochure or rules page on
parks.ca.gov), then record:
- `unit`: the exact CPAD name from the list;
- `final_url`, `checked_on` (America/Los_Angeles date);
- `result`: `prohibits` (the page has drone/UAS/model-aircraft wording), `silent` (no such wording
  found), or `unreadable` (viewer page or scan);
- `quote`: the verbatim sentence(s), if any. Never alter a quote: official park, agency and facility
  names stay verbatim, including places named after people; scrub only private individuals' names;
- `cites_order`: true if the page names Order No. 715-001-17 or another order number (quote it);
- `exceptions`: any designated flying field or permit path the page mentions (quote it).

**Hard rules.**
- No inference: `silent` is not `prohibits`, and silence is never read as allowed.
- Third-party sites (AMA, map apps, blogs) go in `notes` only, never as evidence.
- One JSON object per unit.

**Output.**
- `research/launch/freshness_3c_checks.jsonl` (13 lines).
- `research/launch/freshness_3c-summary.md`: counts by result, plus any unit with an exception.
