# Research brief: freshness wave 4b — find the cited provision itself

For: the research runner (browser required). Read only; public agencies only; contact no one.

**Why.** Wave 4 found 10 rows `gone` or `changed`, but mostly by reading a landing page (a parks
directory, a trail page, an AMA listing). A rule can disappear from a landing page and still be in
the municipal code. Before anything on the map changes, we need the provision itself.

**Input:** `research/launch/freshness-4b-input.jsonl`, one row each, with the recorded `quote`,
`section_cite`, the original `source_url` and `quote_url`, and wave 4's result and URL.

**For each row:**
1. If `section_cite` names a code section or ordinance, open the agency's official code host (the
   city's or county's own site, or the publisher it links to: Municode, Code Publishing, eCode360,
   American Legal, Quality Code) and read that section.
2. If it names a field's operating rules (AMA club rows), look for the operating agency's (park
   district, city) own posted rule for that field. AMA and club pages are not agency sources; note
   what they say in `note` only.
3. If the section has been renumbered, search the same code for the drone, UAS or model-aircraft
   provision and report where it is now.

Record one JSON object:
- `id` (verbatim), `checked_on` (America/Los_Angeles date), `final_url`;
- `result`: `in-force` (the recorded quote is in the cited or renumbered section, verbatim),
  `amended` (a provision is in force with different text), `repealed` (the code shows it repealed or
  absent, with the code's "current through" date), or `unreadable`;
- `quote_found`: the verbatim current text for `in-force` or `amended`. Never alter a quote: official
  names stay verbatim, including places named after people; scrub only private individuals' names;
- `section_now`: the section number where it is now;
- `current_through`: the code's currency date, if shown;
- `note`: facts only, one or two sentences.

**Hard rules.**
- `repealed` needs positive evidence from the code (a "Repealed by Ord. …" line, or a full read of the
  current chapter with its date). A landing page that doesn't mention drones is not evidence; mark that
  case `unreadable` and say why.
- No replacement rows and no CPAD keys. The reviewer decides.

**Output.**
- `research/launch/freshness_4b_checks.jsonl`: 10 lines.
- `research/launch/freshness_4b-summary.md`: counts and one line per row.
