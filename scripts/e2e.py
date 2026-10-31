"""End-to-end check in real Chrome with phone emulation.

Usage (server running via scripts/serve.py):
  uv run --with playwright python -I scripts/e2e.py [base_url] [shots_dir]
Uses the installed Google Chrome (channel="chrome"), so no browser download.
"""
import os
import sys
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8765/"
SHOTS = sys.argv[2] if len(sys.argv) > 2 else "/tmp/drtest/shots"
fails = []


def ok(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        fails.append(msg)


def verdict(page):
    return page.locator(".verdict b").inner_text()


with sync_playwright() as p:
    # Locally use the installed Chrome; in CI set E2E_CHANNEL="" to use Playwright's bundled Chromium.
    channel = os.environ.get("E2E_CHANNEL", "chrome") or None
    browser = p.chromium.launch(channel=channel, headless=True)
    phone = p.devices["iPhone 13"]
    ctx = browser.new_context(**phone, geolocation={"latitude": 37.44420, "longitude": -122.14130, "accuracy": 12},
                              permissions=["geolocation"], service_workers="allow")
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: m.type == "error" and "Failed to load resource" not in m.text and errors.append(m.text))
    page.on("response", lambda r: r.status >= 400 and "/_vercel/" not in r.url and errors.append(f"{r.status} {r.url}"))
    page.goto(BASE, wait_until="networkidle")
    page.screenshot(path=f"{SHOTS}/e2e-home.png")
    ok(page.locator("#intro-spots li").count() >= 2, "home lists places you can fly")

    # GPS at Rinconada Park (Palo Alto city park, rule not verified)
    page.click("#btn-locate")
    page.wait_for_selector(".verdict")
    ok("Rinconada" in page.locator("#sheet h2").inner_text(), "GPS lands in Rinconada Park")
    ok(verdict(page).startswith("Unknown"), "Rinconada verdict is Unknown, not allowed")
    page.screenshot(path=f"{SHOTS}/e2e-gps-rinconada.png")

    # Deep links: prohibited, club site with 0 ft conflict, club site in uncontrolled airspace
    cases = [("Foothills", "?lat=37.35270&long=-122.17300", "No."),
             ("Lake Lagunita (Stanford land, club sites not published)", "?lat=37.42296&long=-122.17370", "No."),
             ("Coyote Hill (Stanford land)", "?lat=37.39990&long=-122.15470", "No."),
             ("Bedwell", "?lat=37.49350&long=-122.17350", "No."),
             ("Downtown street", "?lat=37.44400&long=-122.16100", "Unknown")]
    for name, q, want in cases:
        page.goto(BASE + q, wait_until="networkidle")
        v = verdict(page)
        ok(v.startswith(want), f"{name}: '{v}'")
    page.goto(BASE + "?lat=37.39990&long=-122.15470", wait_until="networkidle")
    ok("Stanford Stadium game-day TFR" in page.locator(".checks").inner_text(), "stadium game-day TFR listed within 3 nm")
    ok("none active nearby" in page.locator("#sheet").inner_text(), "live TFR status shown")
    page.screenshot(path=f"{SHOTS}/e2e-coyote.png")
    m = page.evaluate("() => { const c = MAP.cautions.find(c => c.outer && c.name.includes('Moffett')); const r = c.outer[0]; return r.reduce((s,p)=>[s[0]+p[0]/r.length,s[1]+p[1]/r.length],[0,0]); }")
    more = [("Moffett national security area", f"?lat={m[1]:.5f}&long={m[0]:.5f}", "No. Federal flight restriction"),
            ("Holbrook-Palmer Park", None, "No."), ("Don Edwards refuge", None, "No.")]
    for name, q, want in more:
        if q is None:
            pt = page.evaluate("n => { const a = MAP.areas.find(a => a.name.startsWith(n.split(' ')[0]) && (n.startsWith('Don') ? a.rule === 'usfws-don-edwards' : a.rule === 'atherton-holbrook')); const r = a.outer[0]; return r[Math.floor(r.length/3)]; }", name)
            # nudge toward the centroid so the point is inside, not on the edge
            c = page.evaluate("n => { const a = MAP.areas.find(a => n.startsWith('Don') ? a.rule === 'usfws-don-edwards' : a.rule === 'atherton-holbrook'); const r = a.outer[0]; return r.reduce((s,p)=>[s[0]+p[0]/r.length,s[1]+p[1]/r.length],[0,0]); }", name)
            q = f"?lat={c[1]:.5f}&long={c[0]:.5f}"
        page.goto(BASE + q, wait_until="networkidle")
        v = verdict(page)
        ok(v.startswith(want), f"{name}: '{v}'")

    # Pilot toggle changes the 0 ft airspace advice (Main Quad is in a 0 ft PAO cell)
    page.goto(BASE + "?lat=37.42750&long=-122.16970", wait_until="networkidle")
    rec = page.locator(".check:has-text('Airspace')").inner_text()
    page.click(".seg button[data-pilot='107']")
    p107 = page.locator(".check:has-text('Airspace')").inner_text()
    ok("fixed site" in rec and "DroneZone" in p107, "pilot toggle switches 0 ft advice")
    page.screenshot(path=f"{SHOTS}/e2e-lagunita-107.png")

    # Boundary warning just outside Burgess Park edge
    page.goto(BASE + "?lat=37.45234&long=-122.17770", wait_until="networkidle")
    page.evaluate("""() => { const a = MAP.areas.find(a => a.name === 'Burgess Park'); const p = a.outer[0][0];
        return check(p[1] + 0.00008, p[0] + 0.00008, 'tap'); }""")
    ok(page.locator(".warn").count() >= 1, "boundary warning near Burgess edge")

    # Search: local name, then tap result
    page.goto(BASE, wait_until="networkidle")
    page.fill("#q", "mitch")
    page.wait_for_selector("#results li")
    page.click("#results li >> nth=0")
    ok("Mitchell" in page.locator("#sheet h2").inner_text(), "search 'mitch' opens Mitchell Park")
    page.screenshot(path=f"{SHOTS}/e2e-search.png")

    # Report goes to /api/report
    page.click("#btn-report")
    page.check("input[value='I was stopped or told no']")
    page.fill("textarea[name=details]", "Ranger said no drones")
    page.click("#report-send")
    page.wait_for_selector("#report-status:has-text('Thanks')", timeout=8000)
    ok(True, "report sent to /api/report")
    page.keyboard.press("Escape")

    # Flight plan + card at Foothills (prohibited): checklist, weather row, card opens
    page.goto(BASE + "?lat=37.35270&long=-122.17300", wait_until="networkidle")
    page.click("#btn-plan")
    page.wait_for_selector("#plan-body .check", timeout=15000)
    plan_text = page.locator("#plan-body").inner_text()
    ok("Don't fly" in plan_text and "Daylight" in plan_text or "Night" in plan_text or "Twilight" in plan_text, "plan shows overall + daylight")
    ok("Weather" in plan_text, "plan includes a weather row")
    page.screenshot(path=f"{SHOTS}/e2e-plan.png")
    page.click("#plan-card")
    page.wait_for_selector("#card-body .card-head", timeout=10000)
    ok("flight card" in page.locator("#card-body").inner_text().lower(), "flight card opens")
    page.screenshot(path=f"{SHOTS}/e2e-card.png")
    page.keyboard.press("Escape")

    # Game day: plan at Rinconada (inside 3 nm of the stadium) during the next home game, if the schedule has one
    g = page.evaluate("() => (MAP.games || []).find(g => !g.tbd && new Date(g.kickoff) > new Date(Date.now() - 864e5 * 400))")
    if g:
        page.goto(BASE + "?lat=37.44420&long=-122.14130", wait_until="networkidle")
        page.click("#btn-plan")
        page.wait_for_selector("#plan-body .check", timeout=15000)
        page.evaluate("k => { const t = new Date(new Date(k).getTime() + 30*60000); const p = n => String(n).padStart(2,'0'); const el = document.querySelector('#plan-when'); el.value = `${t.getFullYear()}-${p(t.getMonth()+1)}-${p(t.getDate())}T${p(t.getHours())}:${p(t.getMinutes())}`; el.dispatchEvent(new Event('change')); }", g["kickoff"])
        page.wait_for_selector("#plan-body :text('Game day')", timeout=15000)
        ok(True, f"game-day restriction shown for {g['name']}")
        page.keyboard.press("Escape")

    # Usage events reach /api/event (flushed when the page is hidden)
    page.evaluate("() => document.dispatchEvent(new Event('visibilitychange'))")
    page.evaluate("() => { Object.defineProperty(document, 'visibilityState', { value:'hidden', configurable:true }); document.dispatchEvent(new Event('visibilitychange')); }")
    if "localhost" in BASE:
        posts = page.evaluate("async () => (await (await fetch('/api/_posts')).json())")
        evs = [e for p in posts if p["path"].startswith("/api/event") for e in p["body"].get("events", [])]
        ok(any(e["event"] == "check" for e in evs) and all(e.get("lat") is None or round(e["lat"], 2) == e["lat"] for e in evs), f"usage events posted, location rounded ({len(evs)} events)")
        ok(any(p["path"].startswith("/api/report") for p in posts), "report payload received")

    # 1. Time-aware: a game happening now near the stadium makes it a hard no; daylight + wind rows appear
    page.goto(BASE + "?lat=37.44400&long=-122.16100", wait_until="networkidle")
    page.wait_for_selector("#wind-now:has-text('mph'), #wind-now:has-text('couldn')", timeout=15000)
    t = page.locator(".checks").inner_text()
    ok(("Daylight until" in t or "Dark now" in t) and "Wind now" in t, "daylight and wind-now rows shown")
    page.evaluate("() => { MAP.games = [{ name:'TEST game', kickoff:new Date().toISOString(), tbd:false }]; return check(37.444, -122.161, 'tap'); }")
    ok(verdict(page).startswith("No. Restriction in effect right now"), f"live game makes it a no: '{verdict(page)}'")
    page.evaluate("() => { MAP.games = []; }")

    # 2. Overflight: just outside Stanford land, Stanford shows up as don't-fly-over; Menlo Park parks are not restricted
    pt = page.evaluate("""() => { const a = MAP.areas.find(a => a.id === 'stanford-lands'); const st = a.outer.flat();
        for (const p of st) for (const [dx, dy] of [[.0015,0],[-.0015,0],[0,.0012],[0,-.0012]]) { const q = [p[0]+dx, p[1]+dy];
          if (!MAP.areas.some(b => b.rule === 'stanford' && inArea(q, b))) return q; } return null; }""")
    page.evaluate("q => check(q[1], q[0], 'tap')", pt)
    ok("Stanford" in page.locator(".over-list").inner_text(), "near Stanford: listed as don't fly over")
    page.goto(BASE + "?lat=37.45234&long=-122.17770", wait_until="networkidle")
    ok("not restricted by the local rule" in page.locator(".checks").inner_text(), "Burgess Park: fly-over not restricted (Menlo Park)")
    page.click("#btn-over")
    ok(page.locator("#btn-over.on").count() == 1, "fly-over layer toggles on")
    page.click("#btn-over")

    # 3. Permission mode on an unknown spot, reset when you move
    page.goto(BASE + "?lat=37.44400&long=-122.16100", wait_until="networkidle")
    page.check("#perm")
    page.wait_for_selector(".verdict b:has-text('ermission')", timeout=5000)
    ok("permission" in verdict(page).lower(), f"permission mode: '{verdict(page)}'")
    page.evaluate("() => check(37.4445, -122.1605, 'tap')")
    ok(not page.locator("#perm").is_checked() and verdict(page).startswith("Unknown"), "permission resets at a new spot")

    # 4. Ask the landowner: block + request, and contact parsing
    ok(page.locator("h3:has-text('Ask the landowner')").count() == 1 and page.locator("#btn-copy-ask").count() == 1, "ask-the-landowner block on unknown spots")
    links = page.evaluate("() => contactLinks({ contact:'Town 650-941-7222; parks@example.gov; sccmas.org' }, 'Test Park', 37.4, -122.1).links.join(' ')")
    ok("tel:6509417222" in links and "mailto:parks@example.gov" in links and "https://sccmas.org" in links, "contact parsing: phone, email, site")

    # 5. Finder with filters
    page.click("#btn-finder")
    page.wait_for_selector("#sheet h2:has-text('Where can I fly?')")
    n_all = page.locator("#sheet .spots li").count()
    page.click("[data-filter='open']")
    badges = page.locator("#sheet .spots li .badge").all_inner_texts()
    ok(n_all >= 8 and badges and all(b == "Open" for b in badges), f"finder lists {n_all} places; open filter shows only open ({len(badges)})")
    page.screenshot(path=f"{SHOTS}/e2e-finder.png")

    # Bay Area coverage: one check per region, points taken from the search index
    idx = page.evaluate("async () => (await (await fetch('search.json')).json())")
    def pt_of(name, rule=None):
        for n, la, lo, rid, place in idx:
            if n == name and (rule is None or rid == rule):
                return la, lo
        raise AssertionError(f"{name} not in search index")
    bay = [("Tilden Regional Park", None, "No."), ("Mount Tamalpais State Park", "sp-mt-tam", "No."), ("Point Reyes National Seashore", None, "No."),
           ("Golden Gate Park", "sf-ggp", "Only with permission"), ("Mount Diablo State Park", None, "No."),
           ("Trione-Annadel State Park", None, "No.")]
    for name, rule, want in bay:
        la, lo = pt_of(name, rule)
        page.goto(BASE + f"?lat={la}&long={lo}", wait_until="networkidle")
        ok(verdict(page).startswith(want), f"{name}: '{verdict(page)}'")
    page.goto(BASE + "?lat=37.71400&long=-122.50200", wait_until="networkidle")
    ok(not verdict(page).startswith("No. The landowner") and "Fort Funston" in page.locator("#sheet h2").inner_text(), f"Fort Funston designated area wins over GGNRA: '{verdict(page)}'")
    sj = next((la, lo, rid) for n, la, lo, rid, place in idx if rid.startswith("auto-") and "city-of" in rid)
    page.goto(BASE + f"?lat={sj[0]}&long={sj[1]}", wait_until="networkidle")
    owner = page.evaluate("rid => MAP.rules[rid].landowner", sj[2])
    ok(verdict(page).startswith("Unknown") and owner in page.locator("#sheet .muted").first.inner_text(), f"unresearched city park ({owner}): Unknown, owner shown")
    page.goto(BASE + "?lat=38.58000&long=-121.49000", wait_until="networkidle")
    ok("Outside the Bay Area" in page.locator("#sheet h2").inner_text(), "outside the nine counties says so")

    # Offline: service worker should serve the app after one visit
    page.goto(BASE, wait_until="networkidle")
    page.wait_for_function("navigator.serviceWorker && navigator.serviceWorker.controller !== null", timeout=10000)
    ctx.set_offline(True)
    page.goto(BASE + "?lat=37.35270&long=-122.17300", wait_until="domcontentloaded")
    page.wait_for_selector(".verdict", timeout=8000)
    ok(verdict(page).startswith("No."), "works offline after first visit")
    page.screenshot(path=f"{SHOTS}/e2e-offline.png")
    ctx.set_offline(False)

    # Live TFR over Lagunita, served by the fixture server on the next port
    tfr_base = BASE.replace(":8765", ":8766")
    if "localhost" not in BASE:
        print("SKIP active TFR fixture (local only)")
    else:
      page.goto(tfr_base + "?lat=37.42296&long=-122.17370", wait_until="networkidle")
      page.wait_for_selector(".verdict b:has-text('Federal flight restriction')", timeout=8000)
      ok("TEST VIP" in page.locator("#sheet").inner_text(), "active TFR fixture turns Lagunita into a No")
      page.screenshot(path=f"{SHOTS}/e2e-tfr.png")

    real = [e for e in errors if "_vercel/insights" not in e and "tile.openstreetmap.org" not in e]
    ok(not real, f"no console/page errors {real[:3]}")
    browser.close()

print("ALL PASS" if not fails else f"{len(fails)} FAILED")
sys.exit(1 if fails else 0)
