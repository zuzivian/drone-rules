"""End-to-end check in real Chrome with phone emulation.

Usage (server running via scripts/serve.py):
  uv run --with playwright python -I scripts/e2e.py [base_url] [shots_dir]
Uses the installed Google Chrome (channel="chrome"), so no browser download.

Where only Node Playwright is installed (no Python Playwright), scripts/pwbridge/ is a minimal stand-in for
playwright.sync_api that drives Node Playwright, covering exactly the API used here:
  E2E_CHANNEL="" NODE_PATH=$(npm root -g) PYTHONPATH=scripts/pwbridge python3 scripts/e2e.py [base_url] [shots_dir]
(not -I, which ignores PYTHONPATH; also start scripts/serve.py 8766 with the TFR fixture, as in weekly.yml).
"""
import contextlib
import os
import re
import sys
import traceback
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8765/"
SHOTS = sys.argv[2] if len(sys.argv) > 2 else "/tmp/drtest/shots"
fails = []


def ok(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        fails.append(msg)


# Keep going after an exception: each section below runs inside section(), which records an exception as a FAIL and
# moves on, so one run lists every failure. On by default (the exit code is still 1 on any FAIL); E2E_KEEP_GOING=0
# restores stop-at-first-exception for debugging with a full traceback.
KEEP_GOING = os.environ.get("E2E_KEEP_GOING", "1") != "0"


@contextlib.contextmanager
def section(title):
    try:
        yield
    except Exception as e:  # noqa: BLE001 - recorded as a FAIL, the suite continues
        if not KEEP_GOING:
            raise
        tb = traceback.extract_tb(e.__traceback__)
        line = next((f.lineno for f in reversed(tb) if f.filename == __file__), "?")
        ok(False, f"[{title}] {type(e).__name__} at e2e.py:{line}: {str(e).splitlines()[0] if str(e) else ''}")


def verdict(page):
    return page.locator(".verdict b").inner_text()


def sign_ok(page, where):
    """Redesign slice 2: the verdict is a sign card whose agency strip (.v-src) is visible at peek and carries a date."""
    ok(page.locator(".verdict").first.locator("b").count() == 1 and page.locator(".verdict").first.locator(":scope > span").count() == 1,
       f"{where}: .verdict has exactly one <b> and one <span>")
    src = page.locator(".v-src").first
    box = src.bounding_box()
    vh = page.viewport_size["height"]
    # Every strip row (date first, then source) ends on screen at peek, not just the strip's top edge (2026-12-08).
    rows = [d.bounding_box() for d in src.locator("dd").all()]
    ok(box is not None and box["height"] > 0 and len(rows) >= 2 and all(r and r["y"] + r["height"] <= vh for r in rows)
       and re.search(r"\b20\d\d\b", src.locator("dd").first.inner_text()) is not None,
       f"{where}: agency strip visible with a date")


# ---- route mode helpers (docs/route-spec.json, e2e notes) ----
def rverdict(pg):
    return pg.locator("#sheet .verdict b").inner_text()


def wait_fresh(pg, cond="true", timeout=20000):
    """Wait until route.js says its result matches the current route, pilot, permission and TFR data."""
    pg.wait_for_function(f"() => window.Route && Route.active && Route.state().fresh && ({cond})", timeout=timeout)


def rows_text(pg, rid):
    return pg.evaluate("id => { const r = Route.state().res; return r ? r.rows.filter(x => x.id === id).map(x => x.title + ' ' + x.body).join(' | ') : ''; }", rid)


def open_route(pg, base, frag, timeout=20000):
    pg.goto("about:blank")
    pg.goto(base + "#route=" + frag, wait_until="domcontentloaded")
    wait_fresh(pg, timeout=timeout)


def expand(pg):
    if pg.locator("#sheet.collapsed").count():
        pg.click("#sheet .grab")


def collapse(pg):
    if not pg.locator("#sheet.collapsed").count():
        pg.click("#sheet .grab")


def page_xy(pg, lat, lon):
    return pg.evaluate("([a, b]) => { const p = map.latLngToContainerPoint([a, b]), r = document.getElementById('map').getBoundingClientRect(); return [p.x + r.left, p.y + r.top]; }", [lat, lon])


def fit_route(pg):
    """Fit the map to the route above the collapsed sheet, so pins can be clicked."""
    pg.evaluate("""() => { const r = Route.state().route, pts = [r.launch, ...r.wps.map(w => [w.lat, w.lon]), ...(r.land ? [r.land] : [])];
        const h = document.getElementById('sheet').getBoundingClientRect().height;
        map.fitBounds(L.latLngBounds(pts), { paddingTopLeft:[60, 200], paddingBottomRight:[60, h + 60], maxZoom:17, animate:false }); }""")
    pg.wait_for_timeout(200)


with sync_playwright() as p:
    # Locally use the installed Chrome; in CI set E2E_CHANNEL="" to use Playwright's bundled Chromium.
    channel = os.environ.get("E2E_CHANNEL", "chrome") or None
    browser = p.chromium.launch(channel=channel, headless=True)
    phone = p.devices["iPhone 13"]
    ctx = browser.new_context(**phone, geolocation={"latitude": 37.44420, "longitude": -122.14130, "accuracy": 12},
                              permissions=["geolocation"], service_workers="allow")
    # Basemap tiles are not under test: serve a 1x1 PNG so "networkidle" doesn't wait on tile.openstreetmap.org (the
    # 2026-12-01 weekly run timed out there) and the suite doesn't load OSM's servers. NorCal tiles are bigger, so
    # navigation gets 60 s.
    PNG = bytes.fromhex("89504e470d0a1a0a0000000d4948445200000001000000010806000000"
                        "1f15c4890000000d49444154789c6360000002000154a24f5d0000000049454e44ae426082")
    ctx.route("https://tile.openstreetmap.org/**", lambda route: route.fulfill(status=200, content_type="image/png", body=PNG))
    ctx.set_default_navigation_timeout(60000)
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: m.type == "error" and "Failed to load resource" not in m.text and errors.append(m.text))
    page.on("response", lambda r: r.status >= 400 and "/_vercel/" not in r.url and errors.append(f"{r.status} {r.url}"))
    page.goto(BASE, wait_until="networkidle")
    page.screenshot(path=f"{SHOTS}/e2e-home.png")
    ok(page.locator("#intro-spots li").count() >= 2, "home lists places you can fly")

    with section("GPS at Rinconada Park (Palo Alto city park, permit needed)"):
        # GPS at Rinconada Park: Palo Alto city parks are Permit needed since freshness wave 5 (PAMC 22.04.200(a), designated
        # areas only), so the sign says "Only with permission", never a plain yes.
        page.click("#btn-locate")
        page.wait_for_selector(".verdict")
        ok("Rinconada" in page.locator("#sheet h2").inner_text(), "GPS lands in Rinconada Park")
        ok(verdict(page).startswith("Only with permission"), "Rinconada verdict is permit needed, not a plain yes")
        ok(page.locator(".celebrate").count() == 0, "no celebration on permit needed")
        ok(page.locator(".verdict.v-cond").count() == 1, "Rinconada sign is conditional (v-cond)")
        sign_ok(page, "Rinconada")
        page.screenshot(path=f"{SHOTS}/e2e-gps-rinconada.png")

    with section("Not verified sign (Lincoln Park, Los Altos: no verified rule)"):
        # The Not verified sign, at a city park whose rule is still Not verified (los-altos-parks).
        page.goto(BASE + "?lat=37.37775&long=-122.11888", wait_until="networkidle")
        page.wait_for_selector(".verdict")
        ok("Lincoln Park" in page.locator("#sheet h2").inner_text(), "deep link lands in Lincoln Park (Los Altos)")
        # Change history ships in rules-detail.json (_history), not the index; the answer still shows it.
        ok(page.evaluate("() => !!(MAP.history && MAP.history['los-altos-parks']) && document.querySelector('#sheet').textContent.includes('History')"),
           "rule history loads from rules-detail.json and shows in the answer")
        ok(verdict(page).startswith("Not verified"), "Lincoln Park verdict is Not verified, not allowed")
        ok(page.locator(".celebrate").count() == 0, "no celebration on Not verified")
        card = page.locator("section.vcard")
        ctext = card.inner_text()
        ok("Not verified never means allowed." in ctext and "TREAT AS NO" in ctext, "Not verified sign: safety line and TREAT AS NO tag")
        ok(card.locator(".v-yes").count() == 0 and "\u2713" not in ctext, "Not verified sign: nothing green, no check mark")
        sign_ok(page, "Lincoln Park")
        page.screenshot(path=f"{SHOTS}/e2e-not-verified.png")

    with section("Near me (location on tap, local index only, nothing stored)"):
        # The context grants geolocation at Rinconada (Palo Alto). Nearest named areas with every answer, Not verified included.
        page.goto(BASE, wait_until="networkidle")
        n0 = page.evaluate("() => performance.getEntriesByType('resource').length")
        page.click("#btn-near")
        page.wait_for_selector("#sheet ul.spots li")
        ok("Near me" in page.locator("#sheet h2").inner_text(), "Near me view opens")
        n = page.locator("#sheet ul.spots li").count()
        ok(1 <= n <= 10, f"Near me lists 1-10 named areas ({n})")
        rows = page.evaluate("() => [...document.querySelectorAll('#sheet ul.spots li')].map(li => [li.querySelector('.badge').textContent, li.querySelector('.req').textContent])")
        ok(all(b in ("No", "Permit needed", "Allowed", "Not verified", "Varies") for b, _ in rows), f"Near me badges are the four answers or Varies: {sorted({b for b, _ in rows})}")
        ok(all("Don't launch yet" in r for b, r in rows if b == "Not verified"), "every Not verified row says Don't launch yet")
        ok(any(b == "Not verified" for b, _ in rows) or n < 10, "Not verified areas are listed, not hidden")
        stext = page.locator("#sheet").inner_text()
        ok("Not verified never means allowed." in stext and "not saved or sent" in stext, "Near me: safety line and the location-privacy line")
        # No third-party calls from this view: every fetch/XHR it made is same-origin (map tiles are images, not counted).
        calls = page.evaluate("n0 => performance.getEntriesByType('resource').slice(n0).filter(e => ['fetch','xmlhttprequest','beacon'].includes(e.initiatorType)).map(e => e.name)", n0)
        ok(all(c.startswith(BASE.rstrip('/')) or c.startswith('/') for c in calls), f"Near me makes only same-origin fetches: {[c for c in calls if not c.startswith(BASE.rstrip('/'))][:3]}")
        ok(page.evaluate("() => !/37\\.44|-122\\.14/.test(JSON.stringify(localStorage))"), "the location is not written to localStorage")
        page.screenshot(path=f"{SHOTS}/e2e-near-me.png")
        page.locator("#sheet ul.spots li a[data-land]").first.click()
        page.wait_for_selector(".verdict")
        sign_ok(page, "Near me > Check spot")

    with section("Deep links"):
        # Deep links: prohibited, club site with 0 ft conflict, club site in uncontrolled airspace
        cases = [("Foothills", "?lat=37.35270&long=-122.17300", "No."),
                 ("Lake Lagunita (Stanford land, club sites not published)", "?lat=37.42296&long=-122.17370", "No."),
                 ("Coyote Hill (Stanford land)", "?lat=37.39990&long=-122.15470", "No."),
                 ("Bedwell", "?lat=37.49350&long=-122.17350", "No."),
                 ("Downtown street", "?lat=37.44400&long=-122.16100", "Not verified")]
        for name, q, want in cases:
            page.goto(BASE + q, wait_until="networkidle")
            v = verdict(page)
            ok(v.startswith(want), f"{name}: '{v}'")
            sign_ok(page, name)
            ok(page.locator(".celebrate").count() == 0, f"{name}: no celebration unless it's a verified yes")
        page.goto(BASE + "?lat=37.39990&long=-122.15470", wait_until="networkidle")
        ok("Stanford Stadium game-day TFR" in page.locator(".checks").inner_text(), "stadium game-day TFR listed within 3 nm")
        tfr_txt = page.locator("#sheet").inner_text()
        ok("Live TFRs (checked" in tfr_txt and ("none here" in tfr_txt or "covers this spot" in tfr_txt), "live TFR status shown for this spot")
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

    with section("Next to a non-towered airport (no FAA grid)"):
        # Next to a non-towered airport (no FAA grid): an advisory, not a ✓ and not a no
        page.goto(BASE + "?lat=37.50000&long=-122.49500", wait_until="networkidle")
        air = page.locator(".check:has-text('Airspace')").inner_text()
        ok("Uncontrolled airspace" in air and "Half Moon Bay Airport" in air and "give way" in air, "Half Moon Bay: uncontrolled-airport advisory")

    with section("0 ft FAA cell outranks an unverified landowner (SFO airport…"):
        # 0 ft FAA cell outranks an unverified landowner (SFO airport land), and airport property is a no
        page.goto(BASE + "?lat=37.62130&long=-122.37900", wait_until="networkidle")
        ok(verdict(page).startswith("No. Class B airspace at 0 ft"), f"SFO: '{verdict(page)}'")
        page.goto(BASE + "?lat=37.51360&long=-122.50110", wait_until="networkidle")
        ok(verdict(page).startswith("No. This is airport property"), f"Half Moon Bay runway: '{verdict(page)}'")

    with section("Pilot toggle changes the 0 ft airspace advice (Main Quad is…"):
        # Pilot toggle changes the 0 ft airspace advice (Main Quad is in a 0 ft PAO cell)
        page.goto(BASE + "?lat=37.42750&long=-122.16970", wait_until="networkidle")
        rec = page.locator(".check:has-text('Airspace')").inner_text()
        page.click(".seg button[data-pilot='107']")
        p107 = page.locator(".check:has-text('Airspace')").inner_text()
        ok("fixed site" in rec and "DroneZone" in p107, "pilot toggle switches 0 ft advice")
        page.screenshot(path=f"{SHOTS}/e2e-lagunita-107.png")

    with section("Boundary warning just outside Burgess Park edge"):
        # Boundary warning just outside Burgess Park edge
        page.goto(BASE + "?lat=37.45234&long=-122.17770", wait_until="networkidle")
        page.evaluate("""() => { const a = MAP.areas.find(a => a.name === 'Burgess Park'); const p = a.outer[0][0];
            return check(p[1] + 0.00008, p[0] + 0.00008, 'tap'); }""")
        ok(page.locator(".warn").count() >= 1, "boundary warning near Burgess edge")

    with section("Search"):
        # Search: local name, then tap result
        page.goto(BASE, wait_until="networkidle")
        page.fill("#q", "mitch")
        page.wait_for_selector("#results li")
        page.click("#results li >> nth=0")
        ok("Mitchell" in page.locator("#sheet h2").inner_text(), "search 'mitch' opens Mitchell Park")
        page.screenshot(path=f"{SHOTS}/e2e-search.png")

    with section("Report goes to /api/report"):
        # Report goes to /api/report
        page.click("#btn-report")
        page.check("input[value='I was stopped or told no']")
        page.fill("textarea[name=details]", "Ranger said no drones")
        page.click("#report-send")
        page.wait_for_selector("#report-status:has-text('Thanks')", timeout=8000)
        ok(True, "report sent to /api/report")
        page.keyboard.press("Escape")

    with section("Flight plan + card at Foothills (prohibited)"):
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

    with section("Game day"):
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

    with section("Usage events reach /api/event (flushed when the page is…"):
        # Usage events reach /api/event (flushed when the page is hidden)
        page.evaluate("() => document.dispatchEvent(new Event('visibilitychange'))")
        page.evaluate("() => { Object.defineProperty(document, 'visibilityState', { value:'hidden', configurable:true }); document.dispatchEvent(new Event('visibilitychange')); }")
        if "localhost" in BASE:
            # sendBeacon is asynchronous: wait (up to 5 s) for the flushed batch to reach the local server instead of
            # reading /api/_posts once, which raced the beacon (0 events in one local run, 2026-12-08).
            page.wait_for_function("""async () => (await (await fetch('/api/_posts')).json())
                .some(p => p.path.startsWith('/api/event') && (p.body.events || []).some(e => e.event === 'check'))""", timeout=5000)
            posts = page.evaluate("async () => (await (await fetch('/api/_posts')).json())")
            evs = [e for p in posts if p["path"].startswith("/api/event") for e in p["body"].get("events", [])]
            ok(any(e["event"] == "check" for e in evs) and all(e.get("lat") is None or round(e["lat"], 2) == e["lat"] for e in evs), f"usage events posted, location rounded ({len(evs)} events)")
            ok(any(p["path"].startswith("/api/report") for p in posts), "report payload received")

    with section("1. Time-aware"):
        # 1. Time-aware: a game happening now near the stadium makes it a hard no; daylight + wind rows appear
        page.goto(BASE + "?lat=37.44400&long=-122.16100", wait_until="networkidle")
        page.wait_for_selector("#wind-now:has-text('mph'), #wind-now:has-text('couldn')", timeout=15000)
        t = page.locator(".checks").inner_text()
        ok(("Daylight until" in t or "Dark now" in t) and "Wind now" in t, "daylight and wind-now rows shown")
        page.evaluate("() => { MAP.games = [{ name:'TEST game', kickoff:new Date().toISOString(), tbd:false }]; return check(37.444, -122.161, 'tap'); }")
        ok(verdict(page).startswith("No. Restriction in effect right now"), f"live game makes it a no: '{verdict(page)}'")
        page.evaluate("() => { MAP.games = []; }")

    with section("2. Overflight"):
        # 2. Overflight: just outside Stanford land, Stanford shows up as don't-fly-over; Menlo Park parks: fly-over not verified
        pt = page.evaluate("""() => { const a = MAP.areas.find(a => a.id === 'stanford-lands'); const st = a.outer.flat();
            for (const p of st) for (const [dx, dy] of [[.0015,0],[-.0015,0],[0,.0012],[0,-.0012]]) { const q = [p[0]+dx, p[1]+dy];
              if (!MAP.areas.some(b => b.rule === 'stanford' && inArea(q, b))) return q; } return null; }""")
        page.evaluate("q => check(q[1], q[0], 'tap')", pt)
        ok("Stanford" in page.locator(".over-list").inner_text(), "near Stanford: listed as don't fly over")
        page.goto(BASE + "?lat=37.45234&long=-122.17770", wait_until="networkidle")
        # Freshness wave 2 (#51): Menlo Park's re-enacted Ch. 8.28 (mp-city-parks-v2) doesn't address overflight, so the city's
        # fly-over answer is Not verified (was "Not restricted"). Not verified is never a yes.
        ok("Fly over: not verified" in page.locator(".checks").inner_text(), "Burgess Park: fly-over not verified (Menlo Park)")
        page.click("#btn-over")
        ok(page.locator("#btn-over.on").count() == 1, "fly-over layer toggles on")
        page.click("#btn-over")

    with section("3. Permission mode on an unknown spot, reset when you move"):
        # 3. Permission mode on an unknown spot, reset when you move
        page.goto(BASE + "?lat=37.44400&long=-122.16100", wait_until="networkidle")
        page.check("#perm")
        page.wait_for_selector(".verdict b:has-text('ermission')", timeout=5000)
        ok("permission" in verdict(page).lower(), f"permission mode: '{verdict(page)}'")
        ok(page.locator(".celebrate").count() == 0, "permission mode never celebrates")
        page.evaluate("() => check(37.4445, -122.1605, 'tap')")
        ok(not page.locator("#perm").is_checked() and verdict(page).startswith("Not verified"), "permission resets at a new spot")

    with section("4. Ask the landowner"):
        # 4. Ask the landowner: block + request, and contact parsing
        ok(page.locator("h3:has-text('Ask the landowner')").count() == 1 and page.locator("#btn-copy-ask").count() == 1, "ask-the-landowner block on unknown spots")
        links = page.evaluate("() => contactLinks({ contact:'Town 650-941-7222; parks@example.gov; sccmas.org' }, 'Test Park', 37.4, -122.1).links.join(' ')")
        ok("tel:6509417222" in links and "mailto:parks@example.gov" in links and "https://sccmas.org" in links, "contact parsing: phone, email, site")

    with section("5. Finder with filters"):
        # 5. Finder with filters
        page.click("#btn-finder")
        page.wait_for_selector("#sheet h2:has-text('Where can I fly?')")
        # The finder's own list is the first ul.spots; "Public land nearby" (#finder-land) renders a second one below it, with
        # Permit-needed cards of its own. Badges are uppercase on screen (CSS), so compare case-insensitively.
        # Expected counts come from the app's own spot list, not hard-coded numbers (spots get added by research waves).
        want_all, want_open = page.evaluate("() => [SPOTS.length, SPOTS.filter(s => s.st === 'Permitted').length]")
        n_all = page.locator("#sheet .spots").first.locator("li").count()
        page.click("[data-filter='open']")
        badges = page.locator("#sheet .spots").first.locator("li .badge").all_inner_texts()
        ok(want_all >= 8 and n_all == want_all and len(badges) == want_open and all(b.strip().lower() == "open" for b in badges),
           f"finder lists {n_all}/{want_all} places; open filter shows only open ({len(badges)}/{want_open})")
        page.screenshot(path=f"{SHOTS}/e2e-finder.png")

    with section("Bay Area coverage"):
        # Bay Area coverage: one check per region, points taken from the search index
        idx = page.evaluate("async () => (await Promise.all((MAP.meta.search || ['search.json']).map(async f => (await fetch(f)).json()))).flat()")
        def pt_of(name, rule=None):
            for row in idx:  # [name, lat, lon, rule, place, ...]: newer index rows carry extra fields
                n, la, lo, rid = row[:4]
                if n == name and (rule is None or rid == rule):
                    return la, lo
            raise AssertionError(f"{name} not in search index")
        bay = [("Tilden Regional Park", None, "No."), ("Mount Tamalpais State Park", "sp-mt-tam", "No."), ("Point Reyes National Seashore", None, "No."),
               ("Golden Gate Park", "sf-ggp-v2", "Only with permission"), ("Mount Diablo State Park", None, "No."),
               ("Trione-Annadel State Park", None, "No.")]
        for name, rule, want in bay:
            la, lo = pt_of(name, rule)
            page.goto(BASE + f"?lat={la}&long={lo}", wait_until="networkidle")
            ok(verdict(page).startswith(want), f"{name}: '{verdict(page)}'")
            ok(page.locator(".celebrate").count() == 0, f"{name}: no celebration")
        page.goto(BASE + "?lat=37.71400&long=-122.50200", wait_until="networkidle")
        ok(not verdict(page).startswith("No.") and "Fort Funston" in page.locator("#sheet h2").inner_text(), f"Fort Funston designated area wins over GGNRA: '{verdict(page)}'")
        # A verified yes celebrates, but after dark the yes is conditional (anti-collision lights) and never celebrates: the
        # weekly run can land at night, so the expectation follows the card the app actually shows.
        if "dark now" in page.locator("#sheet .verdict > span").first.inner_text().lower():
            ok(page.locator(".vcard.v-cond").count() == 1 and page.locator(".vcard.celebrate").count() == 0, "Fort Funston after dark: conditional yes, no celebration")
        else:
            ok(page.locator(".vcard.celebrate").count() == 1, "Fort Funston (verified yes) celebrates")
        sj = next((row[1], row[2], row[3]) for row in idx if row[3].startswith("auto-") and "city-of" in row[3])
        page.goto(BASE + f"?lat={sj[0]}&long={sj[1]}", wait_until="networkidle")
        owner = page.evaluate("rid => MAP.rules[rid].landowner", sj[2])
        ok(verdict(page).startswith("Not verified") and owner in page.locator("#sheet .muted").first.inner_text(), f"unresearched city park ({owner}): Not verified, owner shown")
        page.goto(BASE + "?lat=39.52960&long=-119.81380", wait_until="networkidle")  # Reno, Nevada: outside every region (all of CA is covered)
        ok(page.locator("#sheet h2").inner_text().startswith("Outside the "), "outside the covered counties says so")

    with section("Offline"):
        # Offline: service worker should serve the app after one visit
        page.goto(BASE, wait_until="networkidle")
        page.wait_for_function("navigator.serviceWorker && navigator.serviceWorker.controller !== null", timeout=10000)
        # R15 (part 1): visit a route link near Foothills once while online, so route-core.js, route.js and its tiles are cached
        foothills_link = "1~37.35270,-122.17300~37.35370,-122.17200,100~R"
        page.goto("about:blank")
        page.goto(BASE + "#route=" + foothills_link, wait_until="networkidle")
        wait_fresh(page, timeout=30000)
        ctx.set_offline(True)
        page.goto(BASE + "?lat=37.35270&long=-122.17300", wait_until="domcontentloaded")
        page.wait_for_selector(".verdict", timeout=8000)
        ok(verdict(page).startswith("No."), "works offline after first visit")
        page.screenshot(path=f"{SHOTS}/e2e-offline.png")
        # R15 (part 2): offline route checks
        page.goto("about:blank")
        page.goto(BASE + "#route=" + foothills_link, wait_until="domcontentloaded")
        wait_fresh(page, timeout=20000)
        ok(page.locator("#sheet .verdict b").count() == 1 and "No forecast" in rows_text(page, "weather"),
           f"R15 offline route link renders a verdict, weather says no forecast ('{rows_text(page, 'weather')[:60]}')")
        page.goto("about:blank")
        page.goto(BASE + "#route=1~38.30000,-122.70000~38.30500,-122.69500,100~R", wait_until="domcontentloaded")
        wait_fresh(page, timeout=20000)
        st = page.locator("#sheet").inner_text()
        ok("didn't load" in st and page.locator("path.leg-yes").count() == 0 and rverdict(page) != "Looks good",
           f"R15 offline unvisited Sonoma route: data didn't load, no green legs, not 'Looks good' ('{rverdict(page)}')")
        page.screenshot(path=f"{SHOTS}/e2e-route-offline.png")
        ctx.set_offline(False)

    with section("Live TFR over Lagunita, served by the fixture server on the…"):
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

    with section("Route mode (docs/route-spec.json, R1-R20)"):
        # ================= Route mode (docs/route-spec.json, R1-R20) =================
        import datetime
        import json
        import re
        import urllib.parse
        import zoneinfo

    with section("Elevation stub"):
        # Elevation stub: flat ground by default (so altitudes above takeoff equal height above ground and only R13 sees a slope);
        # R13 switches it to "slope" (launch 60 m, every other point 2 m) and then "fail" (HTTP 500).
        elev_mode = ["flat"]

        def stub_open_meteo(c):
            def elev(route):
                if elev_mode[0] == "fail":
                    return route.fulfill(status=500, body="stub error", headers={"Access-Control-Allow-Origin": "*"})
                q = urllib.parse.parse_qs(urllib.parse.urlparse(route.request.url).query)
                n = len(q["latitude"][0].split(","))
                route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"},
                              body=json.dumps({"elevation": [60.0] + [2.0] * (n - 1) if elev_mode[0] == "slope" else [20.0] * n}))

            def forecast(route):
                now = datetime.datetime.now(zoneinfo.ZoneInfo("America/Los_Angeles")).replace(minute=0, second=0, microsecond=0)
                times = [(now + datetime.timedelta(hours=h)).strftime("%Y-%m-%dT%H:00") for h in range(-1, 72)]
                route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"},
                              body=json.dumps({"hourly": {"time": times, "wind_speed_10m": [5] * len(times), "wind_gusts_10m": [8] * len(times),
                                                          "precipitation_probability": [0] * len(times)}}))
            c.route("**/v1/elevation**", elev)
            c.route("**/v1/forecast**", forecast)
            c.route("https://tile.openstreetmap.org/**", lambda route: route.fulfill(status=200, content_type="image/png", body=PNG))
            c.set_default_navigation_timeout(60000)

        no_share = "delete navigator.share; delete navigator.canShare; delete Navigator.prototype.share; delete Navigator.prototype.canShare;"
        geo = {"latitude": 37.44420, "longitude": -122.14130, "accuracy": 12}
        rctx = browser.new_context(**phone, timezone_id="America/Los_Angeles", service_workers="block", geolocation=geo, permissions=["geolocation"])
        rctx.add_init_script(no_share)
        stub_open_meteo(rctx)
        rp = rctx.new_page()
        rerrors = []
        rp.on("pageerror", lambda e: rerrors.append(str(e)))
        rp.on("console", lambda m: m.type == "error" and "Failed to load resource" not in m.text and rerrors.append(m.text))
        rp.on("response", lambda r: r.status >= 400 and "/_vercel/" not in r.url and "/v1/elevation" not in r.url and rerrors.append(f"{r.status} {r.url}"))
        n_wps = lambda: rp.evaluate("Route.state().route.wps.length")

    with section("R1 enter and exit from home"):
        # R1 enter and exit from home
        rp.goto(BASE, wait_until="networkidle")
        rp.click("[data-route]")
        rp.wait_for_function("() => window.Route && Route.active")
        ok(rp.evaluate("document.body.classList.contains('route-mode')") and rp.locator("#route-bar").is_visible()
           and rp.locator("#sheet.collapsed").count() == 1 and "Tap the map" in rp.inner_text("#rt-status"),
           f"R1 home 'Plan a route' enters route mode ('{rp.inner_text('#rt-status')}')")
        rp.evaluate("void map.setView([37.44420, -122.14130], 16, { animate:false })")
        rp.wait_for_timeout(300)
        x0, y0 = page_xy(rp, 37.44420, -122.14130)
        rp.touchscreen.tap(x0, y0)
        rp.wait_for_function("() => !!Route.state().route.launch")
        ok("Rinconada" not in rp.inner_text("#sheet h2"), "R1 first tap sets the launch, no point check")
        rp.touchscreen.tap(x0 + 80, y0)
        rp.wait_for_function("() => Route.state().route.wps.length === 1", timeout=10000)
        rp.wait_for_timeout(500)
        rp.mouse.dblclick(x0 + 80, y0)
        rp.wait_for_timeout(800)
        ok(n_wps() == 1, f"R1 double tap on the same spot adds nothing ({n_wps()} waypoint)")
        rp.click("#rt-done")
        rp.wait_for_timeout(300)
        ok(not rp.evaluate("document.body.classList.contains('route-mode')"), "R1 Done leaves route mode")
        x0, y0 = page_xy(rp, 37.44420, -122.14130)
        rp.touchscreen.tap(x0, y0)
        rp.wait_for_selector("#sheet h2:has-text('Rinconada')", timeout=10000)
        ok(True, "R1 after Done a map tap is a point check again (Rinconada)")

    with section("R2 enter from a point check; R18 one verdict on point-check…"):
        # R2 enter from a point check; R18 one verdict on point-check screens
        rp.goto(BASE + "?lat=37.44400&long=-122.16100", wait_until="networkidle")
        ok(rp.locator(".verdict b").count() == 1, "R18 point check shows one verdict")
        ys = [rp.locator(s).bounding_box()["y"] for s in ("#btn-plan", "#btn-route", "#btn-share")]
        ok(max(ys) - min(ys) < 1, f"R2 Plan a flight / Plan a route / Share on one line {ys}")
        rp.click("#btn-route")
        rp.wait_for_function("() => window.Route && Route.active")
        ok(rp.evaluate("Route.state().route.launch") == [37.444, -122.161], f"R2 point check becomes the launch {rp.evaluate('Route.state().route.launch')}")
        rp.click("#rt-done")

    with section("R3 hash link plus ceiling fix"):
        # R3 hash link plus ceiling fix
        open_route(rp, BASE, "1~37.44400,-122.16100~37.44600,-122.16300,350~R")
        ok(rverdict(rp) == "Don't fly" and rp.locator("path.leg-no").count() >= 1 and "300 ft" in rows_text(rp, "ceiling"),
           f"R3 350 ft in a 300 ft cell: Don't fly, red legs, ceiling says 300 ft ('{rverdict(rp)}')")
        rp.screenshot(path=f"{SHOTS}/e2e-route-350.png")
        expand(rp)
        rp.locator("[data-fix]:has-text('300 ft') >> nth=0").click()
        wait_fresh(rp, "Route.state().route.wps[0].alt === 300")
        rp.wait_for_function("() => location.hash.includes(',300~')", timeout=5000)
        ok(rverdict(rp) == "Not confirmed" and "?lat" not in rp.evaluate("location.search"),
           f"R3 fix lowers WP1 to 300 ft: '{rverdict(rp)}', hash {rp.evaluate('location.hash')}")

    with section("R11 exports (the R3 route after the fix)"):
        # R11 exports (the R3 route after the fix)
        ok(rp.evaluate("Route.state().res.level") != "no", "R11 route after the fix is exportable")
        n = n_wps()
        expand(rp)
        with rp.expect_download() as d:
            rp.click("[data-export=gpx]")
        gdl = d.value
        gpx = open(gdl.path(), encoding="utf-8").read()
        ok(re.fullmatch(r"route-\d{4}-\d{2}-\d{2}\.gpx", gdl.suggested_filename) and gpx.count("<rtept") == n + 2 and "<ele" not in gpx
           and "not a permit" in gpx, f"R11 GPX {gdl.suggested_filename}: {gpx.count('<rtept')} rtept, no ele, says not a permit")
        with rp.expect_download() as d:
            rp.click("[data-export=litchi]")
        csv = open(d.value.path(), encoding="utf-8").read()
        lines = csv.rstrip("\n").split("\n")
        head = rp.evaluate("RouteCore.LITCHI_HEADER")
        cols = head.split(",")
        data_rows = [l.split(",") for l in lines[1:]]
        ok(lines[0] == head and len(data_rows) == n + 1 and data_rows[0][cols.index("altitude(m)")] == "91.4"
           and all(r[cols.index("altitudemode")] == "0" for r in data_rows) and all(len(r) == 46 for r in data_rows),
           f"R11 Litchi CSV: header, {len(data_rows)} rows, 300 ft = {data_rows[0][2] if data_rows else '?'} m, altitudemode 0")
        with rp.expect_download() as d:
            rp.click("[data-export=kml]")
        kml = open(d.value.path(), encoding="utf-8").read()
        ls = re.search(r"<LineString>.*?<coordinates>(.*?)</coordinates>", kml, re.S)
        ok("<altitudeMode>" in kml and ls and len(ls.group(1).split()) == n + 4, f"R11 KML: altitudeMode, {len(ls.group(1).split()) if ls else 0} path coordinates")

    with section("R12 route card, and a &card=1 link opens it after the check"):
        # R12 route card, and a &card=1 link opens it after the check
        rp.click("#rt-card")
        rp.wait_for_selector("#card[open] #card-body .card-head", timeout=10000)
        cb = rp.text_content("#card-body")  # text_content: the card header is uppercased by CSS
        ok("Route check (not a permit)" in cb and "Not legal advice" in cb and rp.locator("#card-body svg.route-svg circle.pin").count() >= 2,
           "R12 route card: header, not legal advice, sketch with pins")
        rp.screenshot(path=f"{SHOTS}/e2e-route-card.png")
        rp.keyboard.press("Escape")
        open_route(rp, BASE, "1~37.44400,-122.16100~37.44600,-122.16300,300~R&card=1")
        rp.wait_for_selector("#card[open] #card-body .card-head", timeout=10000)
        ok("Route check (not a permit)" in rp.text_content("#card-body"), "R12 &card=1 link opens the route card after the check")
        rp.keyboard.press("Escape")

    with section("R4 fly-over Stanford pieces (points as in U11)"):
        # R4 fly-over Stanford pieces (points as in U11)
        rp.goto(BASE + "?lat=37.42750&long=-122.16970", wait_until="networkidle")
        # Load every tile under stanford-lands first. Unlike U11, skip 0 ft FAA cells at either end: under a 0 ft cell every piece is red,
        # so the gray street piece this test looks for can't show.
        pts = rp.evaluate("""async () => { const G = RouteCore.geom, r5 = x => Math.round(x * 1e5) / 1e5;
            let st = MAP.areas.find(a => a.id === 'stanford-lands'), fl = st.outer.flat();
            await ensureTiles(tilesIn(Math.min(...fl.map(p => p[0])) - .01, Math.min(...fl.map(p => p[1])) - .01, Math.max(...fl.map(p => p[0])) + .01, Math.max(...fl.map(p => p[1])) + .01));
            st = MAP.areas.find(a => a.id === 'stanford-lands');
            const stan = MAP.areas.filter(a => a.rule === 'stanford'), flat = st.outer.flat(), low = q => { const c = G.cellAt(q, MAP.faa); return c && c.ceil < 100; };
            const cen = flat.reduce((s, p) => [s[0] + p[0] / flat.length, s[1] + p[1] / flat.length], [0, 0]);
            for (const p of flat) for (const [dx, dy] of [[.0015,0],[-.0015,0],[0,.0012],[0,-.0012]]) {
              const q = [r5(p[0] + dx), r5(p[1] + dy)];
              if (stan.some(b => G.inArea(q, b))) continue;
              const P = G.proj(q[1], q[0]), [x, y] = P.xy(cen), k = 300 / Math.hypot(x, y);
              const w = [r5(q[0] + x * k / P.kx), r5(q[1] + y * k / P.ky)];
              if (!G.inArea(w, st) || low(q) || low(w)) continue;
              const cand = { launch:[q[1], q[0]], wps:[{ lat:w[1], lon:w[0], alt:100 }], land:null };
              if (RouteCore.validate(cand, { counties:MAP.counties, bbox:MAP.meta.bbox })) continue;
              return [[q[1], q[0]], [w[1], w[0]]];
            } return null; }""")
        ok(pts is not None, f"R4 found a launch just outside Stanford and a point 300 m inside {pts}")
        if pts:
            rp.evaluate("() => { localStorage.removeItem('route-draft'); Route.enter(null); }")
            rp.evaluate("p => Route.add(p[0], p[1])", pts[0])
            rp.evaluate("p => Route.add(p[0], p[1])", pts[1])
            wait_fresh(rp, "Route.state().route.wps.length === 1")
            ok(rp.locator("path.leg-no").count() >= 1 and "Stanford" in rows_text(rp, "overflight") and rp.locator("path.leg-unk").count() >= 1,
               f"R4 Stanford fly-over: red pieces over Stanford, gray over the street ('{rows_text(rp, 'overflight')[:80]}')")
            rp.screenshot(path=f"{SHOTS}/e2e-route-stanford.png")
            rp.click("#rt-done")

    with section("R5 federal (Moffett)"):
        # R5 federal (Moffett)
        m = rp.evaluate("() => { const c = MAP.cautions.find(c => c.outer && c.name.includes('Moffett')); const r = c.outer[0]; return r.reduce((s,p)=>[s[0]+p[0]/r.length,s[1]+p[1]/r.length],[0,0]); }")
        open_route(rp, BASE, f"1~37.41300,-122.06800~{m[1]:.5f},{m[0]:.5f},100~R")
        reason = rp.inner_text("#sheet .verdict > span")
        ns_src = rp.evaluate("() => (Route.state().res.rows.find(r => r.id === 'ns' && r.level === 'no') || { src:{} }).src.label || ''")
        ok(rverdict(rp) == "Don't fly" and "Moffett" in reason and "National Security" in ns_src,
           f"R5 Moffett route: Don't fly, reason names the restriction ('{reason[:70]}', source '{ns_src}')")
        ok(rp.locator("[data-export]").count() == 3 and rp.evaluate("[...document.querySelectorAll('[data-export]')].every(b => b.disabled)"), "R5 all exports disabled")
        if rp.locator("[data-rt-perm=launch]").count():
            expand(rp)
            rp.check("[data-rt-perm=launch]")
            wait_fresh(rp, "Route.state().perm.launch !== ''")
        ok(rverdict(rp) == "Don't fly", "R5 permission doesn't lift a federal no")

    with section("R6 separate landing at Bedwell, then 'Land where you took…"):
        # R6 separate landing at Bedwell, then 'Land where you took off'
        open_route(rp, BASE, "1~37.48700,-122.17600~37.49000,-122.17500,100~L37.49350,-122.17350")
        ok("prohibit" in rows_text(rp, "landing").lower() and rverdict(rp) == "Don't fly", f"R6 landing in Bedwell is Prohibited: '{rverdict(rp)}'")
        expand(rp)
        rp.locator("[data-fix]:has-text('Land where you took off') >> nth=0").click()
        wait_fresh(rp, "!Route.state().route.land")
        rp.wait_for_function("() => /~R(&|$)/.test(location.hash)", timeout=5000)
        ok(rows_text(rp, "landing") == "", f"R6 fix returns to launch: no landing row, hash {rp.evaluate('location.hash')}")

    with section("R7 drag WP1"):
        # R7 drag WP1
        collapse(rp)
        fit_route(rp)
        before = rp.evaluate("[Route.state().route.wps[0].lat, location.hash, Route.state().key]")
        b = rp.locator(".rt-pt >> nth=1").bounding_box()
        cx, cy = b["x"] + b["width"] / 2, b["y"] + b["height"] / 2
        rp.mouse.move(cx, cy)
        rp.mouse.down()
        for k in range(1, 7):
            rp.mouse.move(cx, cy - 10 * k)
            rp.wait_for_timeout(30)
        rp.mouse.up()
        wait_fresh(rp, f"Route.state().route.wps[0].lat !== {before[0]}")
        rp.wait_for_function(f"() => location.hash !== {json.dumps(before[1])}", timeout=5000)
        after = rp.evaluate("[Route.state().route.wps[0].lat, location.hash, Route.state().key]")
        ok(after[0] != before[0] and rp.locator("path.leg-drag").count() == 0 and after[2] != before[2] and rp.locator("#sheet .verdict b").count() == 1,
           f"R7 drag moves WP1 {before[0]} -> {after[0]}, link updates, legs re-checked")

    with section("R8 edit ops"):
        # R8 edit ops
        rp.goto(BASE, wait_until="networkidle")
        rp.evaluate("() => { localStorage.removeItem('route-draft'); Route.enter(null); }")
        for i, ll in enumerate(([37.44400, -122.16100], [37.44500, -122.16200], [37.44600, -122.16100], [37.44500, -122.16000])):
            rp.evaluate("p => Route.add(p[0], p[1])", ll)
            rp.wait_for_function(f"() => Route.state().route.wps.length === {i}", timeout=10000)
        wait_fresh(rp, "Route.state().route.wps.length === 3")
        collapse(rp)
        fit_route(rp)
        rp.locator(".rt-pt >> nth=2").click()
        ok(rp.is_enabled("#rt-del") and "WP2" in rp.inner_text("#rt-alt"), f"R8 tapping WP2 selects it ('{rp.inner_text('#rt-alt')}')")
        rp.click("#rt-del")
        ok(n_wps() == 2, "R8 Delete removes WP2")
        rp.click("#rt-undo")
        ok(n_wps() == 3, "R8 undo brings it back")
        rp.click("#rt-undo")
        ok(n_wps() == 2, "R8 second undo goes back before the third add")
        rp.evaluate("Route.setAlt(0, 400)")
        ok(rp.is_disabled("#rt-alt-plus") and not rp.is_disabled("#rt-alt-minus"), "R8 + disabled at 400 ft")
        rp.evaluate("Route.setAlt(0, 10)")
        ok(rp.is_disabled("#rt-alt-minus") and not rp.is_disabled("#rt-alt-plus"), "R8 - disabled at 10 ft")

    with section("R9 mode isolation"):
        # R9 mode isolation: TFR reload, pilot toggle, search
        wait_fresh(rp)
        k = n_wps()
        rp.evaluate("loadTfrs()")
        rp.wait_for_timeout(1500)
        ok(rp.inner_text("#sheet-body h2").startswith("Route"), "R9 a TFR reload keeps the route sheet")
        open_route(rp, BASE, "1~37.42750,-122.16970~37.42800,-122.16800,100~R")
        k = n_wps()
        rp.click(".seg [data-pilot='107']")
        wait_fresh(rp, "pilot === '107'")
        ok(rp.evaluate("Route.active") and n_wps() == k and "DroneZone" in rows_text(rp, "ceiling"), "R9 Part 107 in route mode: 0 ft cell says DroneZone")
        rp.click(".seg [data-pilot='rec']")
        wait_fresh(rp, "pilot === 'rec'")
        ok("fixed site" in rows_text(rp, "ceiling"), "R9 back to recreational: fixed site")
        rp.fill("#q", "mitch")
        rp.wait_for_selector("#results li")
        rp.click("#results li >> nth=0")
        rp.wait_for_timeout(800)
        ok(rp.evaluate("Route.active") and n_wps() == k and "Mitchell" not in rp.inner_text("#sheet h2"), "R9 search in route mode only pans")

    with section("R10 save and reload"):
        # R10 save and reload
        wait_fresh(rp)
        expand(rp)
        rp.fill("#rt-name", "Test roof")
        rp.click("#rt-save")
        saved = rp.evaluate("store.get('routes', [])")
        rp.reload(wait_until="domcontentloaded")
        wait_fresh(rp)
        ok(n_wps() == k, f"R10 reload resumes the route ({n_wps()} waypoints)")
        expand(rp)
        rp.click("#rt-my")
        ok("Test roof" in rp.inner_text("#sheet-body"), "R10 My routes lists 'Test roof'")
        rp.locator("[data-saved-open] >> nth=0").click()
        wait_fresh(rp)
        enc = rp.evaluate("RouteCore.encode(Route.state().route, { w:Route.state().w })")
        ok(len(saved) == 1 and enc == saved[0]["enc"] and len(rp.evaluate("store.get('routes', [])")) == 1, f"R10 opened saved route matches ({enc})")

    with section("R13 terrain stub at Fort Funston"):
        # R13 terrain stub at Fort Funston
        elev_mode[0] = "slope"
        open_route(rp, BASE, "1~37.71400,-122.50200~37.71400,-122.50900,380~R")
        agl = rows_text(rp, "agl")
        nums = [int(x.replace(",", "")) for x in re.findall(r"\d[\d,]*", agl)]
        ok("above the ground" in agl and any(560 <= v <= 580 for v in nums) and rverdict(rp) == "Don't fly",
           f"R13 380 ft over a 58 m drop: '{agl[:60]}', '{rverdict(rp)}'")
        # Elevation is cached by point positions (altitude changes don't refetch), so move the waypoint to force a new lookup.
        elev_mode[0] = "fail"
        open_route(rp, BASE, "1~37.71400,-122.50200~37.71400,-122.50950,300~R")
        wait_fresh(rp, "Route.state().route.wps[0].alt === 300")
        ok("Ground height not checked" in rows_text(rp, "agl"), f"R13 elevation error: '{rows_text(rp, 'agl')[:40]}'")
        elev_mode[0] = "flat"

    with section("R18 parity and Burgess"):
        # R18 parity and Burgess
        ok(rp.evaluate("Object.values(MAP.rules).every(r => statusOf(r) === RouteCore.statusOf(r))"), "R18 RouteCore.statusOf matches app.js for every rule")
        rp.goto(BASE + "?lat=37.45234&long=-122.17770", wait_until="networkidle")
        ok("Fly over: not verified" in rp.locator(".checks").inner_text() and rp.locator(".verdict b").count() == 1,
           "R18 Burgess point check: fly-over not verified (mp-city-parks-v2, #51)")

    with section("R19 performance"):
        # R19 performance: 25-waypoint zigzag across stanford-lands
        ms = rp.evaluate("""async () => {
            const launch = [37.42750, -122.16970], wps = [];
            for (let i = 0; i < 25; i++) wps.push({ lat:+(37.4100 + 0.0008 * i).toFixed(5), lon:+(-122.1800 + (i % 2 ? 0.03 : 0)).toFixed(5), alt:100 });
            const route = { launch, wps, land:null };
            const v = RouteCore.validate(route, { counties:MAP.counties, bbox:MAP.meta.bbox });
            if (v) return { err:v.msg };
            await ensureTiles(RouteCore.requiredTiles(route, MAP.meta));
            const data = { rules:MAP.rules, areas:MAP.areas, faa:MAP.faa, cautions:MAP.cautions || [], tfrs:liveTfrs,
              tfr:{ ok:true, fetchedAt:new Date(), area:tfrArea }, games:MAP.games || [], counties:MAP.counties || [], meta:MAP.meta,
              faaEffective:(MAP.meta.faa_effective || [])[0], missingTiles:[] };
            const t = new Date(), opts = { t, windowMin:30, now:t, pilot:'rec', permission:{ launch:false, land:false }, weather:null, terrain:null,
              sun:sunTimes(t, launch[0], launch[1]) };
            RouteCore.analyze(route, data, opts);
            const times = [];
            for (let i = 0; i < 5; i++) { const t0 = performance.now(); RouteCore.analyze(route, data, opts); times.push(performance.now() - t0); }
            times.sort((a, b) => a - b);
            return { ms:times[2] };
        }""")
        ok("ms" in ms and ms["ms"] < 150, f"R19 analyze 25-waypoint zigzag: {ms}")

    with section("R14 live TFR fixture on the next port"):
        # R14 live TFR fixture on the next port
        if "localhost" not in BASE:
            print("SKIP R14 route TFR fixture (local only)")
        else:
            open_route(rp, tfr_base, "1~37.39800,-122.15300~37.40300,-122.14700,100~R")
            rp.wait_for_function("() => liveTfrs.length > 0 && Route.state().fresh", timeout=15000)
            ok(rverdict(rp) == "Don't fly" and "TEST VIP" in rp.inner_text("#sheet"), f"R14 active TFR fixture: '{rverdict(rp)}'")

    with section("R16 route usage events (local)"):
        # R16 route usage events (local)
        if "localhost" in BASE:
            open_route(rp, BASE, "1~37.44400,-122.16100~37.44600,-122.16300,300~R")
            rp.evaluate("() => { Object.defineProperty(document, 'visibilityState', { value:'hidden', configurable:true }); document.dispatchEvent(new Event('visibilitychange')); }")
            rp.wait_for_timeout(500)
            posts = rp.evaluate("async () => (await (await fetch('/api/_posts')).json())")
            evs = [e for p in posts if p["path"].startswith("/api/event") for e in p["body"].get("events", [])]
            rev = [e for e in evs if e.get("event") == "route"]
            hows = {e.get("how") for e in rev}
            gpx_ev = [e for e in rev if e.get("how") == "gpx"]
            ok("enter" in hows and "gpx" in hows and all(e.get("lat") is None or round(e["lat"], 2) == e["lat"] for e in rev)
               and gpx_ev and gpx_ev[0].get("st") == "1",
               f"R16 route events posted ({sorted(h for h in hows if h)}), lat rounded, st = waypoint count")
            ok(not any("~" in json.dumps(p["body"]) or "route=1" in json.dumps(p["body"]) for p in posts), "R16 no posted body contains the route")
            ok("'route'" in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "api", "event.js")).read()
               or '"route"' in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "api", "event.js")).read(), "R16 api/event.js accepts 'route'")

    with section("R20 no errors in the route context"):
        # R20 no errors in the route context
        rreal = [e for e in rerrors if "_vercel/insights" not in e and "tile.openstreetmap.org" not in e]
        ok(not rreal, f"R20 no console/page errors in route mode {rreal[:3]}")
        rctx.close()

    with section("R17 layout at 375x667"):
        # R17 layout at 375x667
        sctx = browser.new_context(**p.devices["iPhone 8"], timezone_id="America/Los_Angeles", service_workers="block")
        sctx.add_init_script(no_share)
        stub_open_meteo(sctx)
        sp = sctx.new_page()
        open_route(sp, BASE, "1~37.44400,-122.16100~37.44500,-122.16200,100~37.44600,-122.16100,100~37.44500,-122.16000,100~R")
        collapse(sp)
        sp.wait_for_timeout(300)
        bar, status, sheet = (sp.locator(s).bounding_box() for s in ("#route-bar", "#rt-status", "#sheet"))
        inside = lambda b: b["y"] >= sheet["y"] - 0.5 and b["y"] + b["height"] <= sheet["y"] + sheet["height"] + 0.5
        fab = sp.locator(".fab button:visible").last.bounding_box()
        ok(bar["height"] < 60 and inside(bar) and inside(status) and fab["y"] + fab["height"] < sheet["y"],
           f"R17 375x667: bar {bar['height']:.0f} px tall inside the collapsed sheet, FABs above it")
        sp.screenshot(path=f"{SHOTS}/e2e-route-375.png")
        sctx.close()
        browser.close()

print("ALL PASS" if not fails else f"{len(fails)} FAILED")
sys.exit(1 if fails else 0)
