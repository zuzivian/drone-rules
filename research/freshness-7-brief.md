# Research brief: freshness wave 7 — second-pass code search on remaining "Not verified" agencies

For: the research runner (browser required). Read only; public agencies only; contact no one.

**Why.** Wave 5 re-searched 56 such rows and found a current drone or model-aircraft provision in 25 that earlier waves had missed (often because the earlier wave read a landing page, not the code). This wave does the same for the remaining rows, most verified in early December.

**Original wave-5 rationale.** The rows in `research/launch/freshness-7-input.jsonl` are public agencies (cities, towns,
counties, special districts, state and federal land) where, as of October or earlier, no drone
provision was found, so the map shows them as Not verified. Wave 4 found that Fremont has since adopted
one (FMC 12.20.060(y)). Others may have too.

**For each row**, search the agency's official municipal code or regulations (its own site, or the
code publisher it links to: Municode, Code Publishing, eCode360, American Legal, Quality Code; for
state and federal land, the agency's posted rules, compendium or CFR) for drone, unmanned aircraft,
UAS, model aircraft, remote-controlled aircraft, or aircraft takeoff/landing in parks or on agency
land. Also check the agency's own parks or open-space rules page.

Record one JSON object:
- `id` (verbatim), `checked_on` (America/Los_Angeles date), `final_url`;
- `result`: `found` (a provision addressing drones or model aircraft on agency land is in force),
  `none` (a full search of the current code found nothing; give the code's currency date), or
  `unreadable` (Cloudflare, login wall or scan);
- `quote`: the verbatim provision text for `found`. Never alter a quote: official names stay
  verbatim, including places named after people; scrub only private individuals' names;
- `section_cite`: the section number and code name for `found`;
- `current_through`: the code's currency date, if shown;
- `scope_note`: what the text covers (takeoff/landing, operation, overflight; all parks or named
  sites), quoted where you can;
- `permit_path`: any permit or designated-area exception, quoted;
- `note`: facts only.

**Hard rules.**
- Agency sources only. News, AMA, club, app and blog pages go in `note` only.
- `none` needs a search of the current code, not a landing page.
- No replacement rows and no CPAD keys. The reviewer decides.
- If the batch is long, return it in labelled parts; every input id must appear exactly once.

**Output.**
- `research/launch/freshness_7_checks.jsonl`: one line per input row.
- `research/launch/freshness_7-summary.md`: counts, then one line per `found`.

**Wave 7 additions.** Read the actual code chapter (parks / public property / aircraft), not a search snippet. Quote the term the code uses for the device exactly (e.g. "model aircraft", "remote controlled aircraft", "unmanned aircraft"); the reviewer applies the drone-coverage test. FAA safety tips on an agency page are never a provision.
