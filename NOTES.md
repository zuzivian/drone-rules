# NOTES (handoff between accounts)

## Status
- Done (2026-10-29): verification pass on 28 places, CSV dataset, static prototype, interview script and outreach drafts, one-page summary and risks.
- In progress: nothing.
- Next:
  1. Nat opens the 403-blocked code pages in a browser (PAMC 22.04.200, MVCC 38.18, Sunnyvale, LAH, SCC B14, SMC 3.68, SF Park Code 3.09) and pastes the text. Then update the CSV.
  2. Nat approves the outreach drafts, then interviews (target 8 to 10).
  3. Swap point+radius for real park polygons. Add an error-report link. Phone-test "Use my location" on the live site.

## Gotchas / decisions
- Municode, amlegal, ecode360, mountainview.gov and sunnyvale.ca.gov return 403 to automated fetches. Don't try to bypass that; read them manually.
- SUAVE = Stanford Flight Club (renamed, per Stanford UFV FAQ Feb 2026).
- No Peninsula park has a verified legal drone spot. Nearest verified: Fort Funston, Seacliff SB.
- Coordinates are hand-entered centroids and approximate.

## Deploy
- Live: https://launch.natwong.dev (Vercel project `drone-rules`, team zuzivian, linked to GitHub zuzivian/drone-rules, private). Push to `main` redeploys.
- Vercel API token lives in `~/code/.env.local` (VERCEL_TOKEN, shared across projects, chmod 600). Never print or commit it.
- Site is noindex + robots Disallow while rules are unverified.

## Run / test
- `python3 scripts/build.py` then open `app/index.html` (or serve `app/` with `python3 -m http.server`).
- No Node on this machine. Logic was tested with `osascript -l JavaScript` and a stub DOM.
