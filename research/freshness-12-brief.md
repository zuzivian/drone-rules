# Research brief: freshness wave 12 — first code search on 24 more public agencies, plus 7 follow-ups

For: the research runner (browser required). Read only; public agencies only; contact no one.

**Why.** These 24 public agencies have no researched rule at all: the map shows their land as Not verified with the owner's name (an `auto-` row). Usage data is too thin to rank by traffic (14 sessions to date), so they are ranked by exposure statewide: mapped areas × √(county population). Agencies already searched in waves 9 to 11 are left out, as are Caltrans right-of-way and private land, land trusts, HOAs and nonprofits (out of scope). Unmatched California State Parks units need a district-order brief of their own and are not in this wave.

**Input.** `research/launch/freshness-12-input.jsonl`, one agency per line. `id` is the map's placeholder row id. `cpad_agency` is the agency's name exactly as CPAD lists it. `example_units` are two of its mapped parks or open spaces. CPAD spellings are kept verbatim (e.g. "Consumnes").

**Follow-up rows (7).** The last seven lines carry a `followup` field: do exactly what it says and record the same JSON fields.
- `auto-brea-city-of`: the current codified Brea City Code § 12.05000, not the 2007 ordinance.
- Six wave-11 unreadables (Needles, Culver City, Dana Point, Bell Gardens, San Luis Obispo, Hawthorne): a retry by a different publisher view or URL path named in each row. If it still won't load, record `unreadable` again; don't quote search snippets.

**For each row**, search the agency's official municipal code or regulations for drone, unmanned aircraft, UAS, model aircraft, remote-controlled aircraft, or aircraft takeoff/landing in parks or on agency land. Use the agency's own site, or the code publisher it links to: Municode, Code Publishing, eCode360, American Legal or Quality Code. For water and school districts, use their board-adopted rules or posted property rules. Also check the agency's own parks or open-space rules page.

Record one JSON object:
- `id` (verbatim), `checked_on` (America/Los_Angeles date), `final_url`;
- `result`: `found` (a provision addressing drones or model aircraft on agency land is in force), `none` (a full search of the current code found nothing; give the code's currency date), or `unreadable` (Cloudflare, login wall or scan);
- `quote`: the verbatim provision text for `found`. Never alter a quote: official names stay verbatim, including places named after people; scrub only private individuals' names;
- `section_cite`: the section number and code name for `found`;
- `current_through`: the code's currency date, if shown;
- `scope_note`: what the text covers (takeoff/landing, operation, overflight; all parks or named sites), quoted where you can;
- `permit_path`: any permit or designated-area exception, quoted;
- `note`: facts only.

**Hard rules.**
- Agency sources only. News, AMA, club, app and blog pages go in `note` only. Code text quoted by a third-party site (cityrulelookup, gocodebook and the like) is noted as secondary.
- Read the actual code chapter (parks / public property / aircraft), not a search snippet. Quote the term the code uses for the device exactly. The reviewer applies the drone-coverage test.
- FAA safety tips on an agency page, and film-permit or facility-rental rules, are never a land rule. Record them in `note`.
- `none` needs a search of the current code, not a landing page.
- No replacement rows and no CPAD keys. The reviewer decides.
- If the batch is long, return it in labelled parts; every input id must appear exactly once.

**Output.**
- `research/launch/freshness_12_checks.jsonl`: one line per input row.
- `research/launch/freshness_12-summary.md`: counts, then one line per `found`.
