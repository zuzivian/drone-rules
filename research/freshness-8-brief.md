# Research brief: freshness wave 8 — re-read rows earlier waves could not load

For: the research runner (Pinny, browser required). Read only; public agencies only; contact no one.

**Why.** Earlier waves marked these rows `unreadable` because Cloudflare, a login wall or a scan blocked the reader. This wave re-reads them with a full browser.

**Inputs.**
- Part 8a: `research/launch/freshness-8a-input.jsonl`, the 22 `unreadable` rows from `freshness_7_checks.jsonl`.
- Part 8b: `research/launch/freshness-8b-input.jsonl`, 18 rows. These are the 14 `unreadable` rows from `freshness_4_checks.jsonl` and the 6 from `freshness_4b_checks.jsonl`, minus 2 ids (san-leandro-parks, martinez-parks) that are already in 8a.

**Method, output fields and hard rules:** exactly as in `freshness-7-brief.md`, including its wave 7 additions. In short:
- Use agency sources only.
- Quotes are verbatim, and official names stay verbatim (places named after people are fine). Scrub only the names of private individuals.
- `none` needs a search of the current code, not a landing page.
- No replacement rows and no CPAD keys.
- If a host blocks you as well, record the row as `unreadable` and note the blocker. Use no workarounds: no proxies, cached copies standing in for agency text, sign-ins or portals.

**Output.**
- `research/launch/freshness_8_checks.jsonl`: one line per input id across both parts, each id exactly once. Part 8b appends to 8a's lines.
- `research/launch/freshness_8a-summary.md` and `freshness_8b-summary.md`: counts, then one line per `found`.
- When both parts are in, `freshness_8-summary.md` combines them.

**Part 8c (Binny, browser task, Sinny 11 Dec ~09:13 PT).**
- **Input:** `research/launch/freshness-8c-input.jsonl`, the 39 rows still `unreadable` after 8a and 8b. county-riverside-filming stays Not verified: a film-permit form is not a recreational land rule.
- **Method:** same method, fields and hard rules as above, read in an ordinary browser.
- **Blocked pages:** if a page shows a challenge Binny can't pass as an ordinary visitor, record the row as `unreadable`. No bypass tools, no proxies, and no retries beyond one normal reload.
- **Output:** `research/launch/freshness_8c_checks.jsonl` (each input id exactly once) and `freshness_8c-summary.md`.
