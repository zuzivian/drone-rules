# Can I launch here? (Peninsula beta)

Free, mobile, no-login lookup: "can I take off or land here, and where is the nearest legal spot?" Every answer has a citation and a last-verified date.

- `data/rules.csv`: the dataset (the sheet). Edit this.
- `scripts/build.py`: validates the CSV and writes `app/data.js`. It refuses any status other than "Not verified" unless the row has a source and a verified date.
- `app/index.html`: the whole app, a single static page.
- `docs/summary.md`: what was verified and what wasn't, plus risks.
- `docs/interviews.md`: pilot interview script and outreach drafts.

## Run
```
python3 scripts/build.py
cd app && python3 -m http.server 8000   # open http://localhost:8000, or ?lat=37.4275&long=-122.1697
```
Geolocation needs https or localhost.

## Deploy
Vercel project imported from this repo; `vercel.json` serves `app/` with no build step. Live at https://launch.natwong.dev (noindex while in beta). Every push to `main` redeploys. `geolocation=(self)` in the Permissions-Policy header is required for "Use my location"; don't copy the `geolocation=()` value from the other natwong.dev projects.

## Rules the app enforces
- Three states: Prohibited / Permitted or Permit needed / Not verified.
- Takeoff/landing is shown separately from overflight.
- Low-confidence or seasonally closed "Permitted" entries are shown as not allowed.
- No rule found for your spot means "Not verified," never safe.
