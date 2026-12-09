# Research brief: freshness wave 4 — rows the automatic checker can't read

For: the research runner (browser required). Read only; public agencies only; contact no one.

**Why.** The weekly checker fetches each rule's source and looks for its recorded quote. For the rows
in `research/launch/freshness-4-input.jsonl` it can't: the site blocks automated fetches (`blocked`),
the quote wasn't found (`missing-quote`), or the fetch errored (`error`). A person-like browser read
settles whether each rule still stands.

**For each input row**, open `quote_url` (fall back to `source_url`) in the browser and record one
JSON object:
- `id` (copied verbatim), `checked_on` (America/Los_Angeles date), `final_url`;
- `result`: `match` (the recorded `quote` appears verbatim), `changed` (the rule is still there but
  the wording differs), `gone` (the provision is no longer on the page or in the cited code section),
  or `unreadable` (viewer page, scan, login wall);
- `quote_found`: the verbatim current text when `changed`; quote it exactly. Never alter a quote:
  official park, agency and facility names stay verbatim, including places named after people; scrub
  only private individuals' names;
- `version_seen`: any code version, ordinance number or "current through" date shown;
- `note`: one or two sentences, facts only.

**Hard rules.**
- No inference: if you can't find the text, say `gone` or `unreadable`. Never say `match` on a
  paraphrase.
- Do not write replacement rows. Copy no CPAD keys; the reviewer handles `changed` and `gone`.
- Third-party copies (code aggregators other than the city's official host, blogs) go in `note` only.

**Output.**
- `research/launch/freshness_4_checks.jsonl`: one line per input row.
- `research/launch/freshness_4-summary.md`: counts by result, then each `changed` or `gone` id with a
  one-line reason.
