"""End-to-end check in real Chrome with phone emulation.

Usage (server running via scripts/serve.py):
  uv run --with playwright python -I scripts/e2e.py [base_url] [shots_dir]
Uses the installed Google Chrome (channel="chrome"), so no browser download.
"""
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
    browser = p.chromium.launch(channel="chrome", headless=True)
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
             ("Lagunita club site", "?lat=37.42296&long=-122.17370", "Only with permission, then up to 400 ft"),
             ("Coyote Hill club site", "?lat=37.39990&long=-122.15470", "Only with permission, then up to 400 ft"),
             ("Bedwell", "?lat=37.49350&long=-122.17350", "No."),
             ("Downtown street", "?lat=37.44400&long=-122.16100", "Unknown")]
    for name, q, want in cases:
        page.goto(BASE + q, wait_until="networkidle")
        v = verdict(page)
        ok(v.startswith(want), f"{name}: '{v}'")
    page.goto(BASE + "?lat=37.39990&long=-122.15470", wait_until="networkidle")
    ok("football" in page.locator(".verdict").inner_text(), "Coyote Hill verdict notes the stadium game-day TFR")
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
    rec = page.locator(".check").nth(1).inner_text()
    page.click(".seg button[data-pilot='107']")
    p107 = page.locator(".check").nth(1).inner_text()
    ok("fixed site" in rec and "DroneZone" in p107, "pilot toggle switches 0 ft advice")
    page.screenshot(path=f"{SHOTS}/e2e-lagunita-107.png")

    # Boundary warning just outside Burgess Park edge
    page.goto(BASE + "?lat=37.45234&long=-122.17770", wait_until="networkidle")
    page.evaluate("""() => { const a = MAP.areas.find(a => a.name === 'Burgess Park'); const p = a.outer[0][0];
        check(p[1] + 0.00008, p[0] + 0.00008, 'tap'); }""")
    ok(page.locator(".warn").count() >= 1, "boundary warning near Burgess edge")

    # Search: local name, then tap result
    page.goto(BASE, wait_until="networkidle")
    page.fill("#q", "mitch")
    page.wait_for_selector("#results li")
    page.click("#results li >> nth=0")
    ok("Mitchell" in page.locator("#sheet h2").inner_text(), "search 'mitch' opens Mitchell Park")
    page.screenshot(path=f"{SHOTS}/e2e-search.png")

    # Report dialog builds a mailto
    page.click("#btn-report")
    page.check("input[value='I was stopped or told no']")
    page.fill("textarea[name=details]", "Ranger said no drones")
    page.click("#report-copy")
    ok(page.locator("#report-copy").inner_text() in ("Copied", "Copy text"), "report copy button responds")
    page.keyboard.press("Escape")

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
      page.wait_for_function("document.querySelector('.verdict b') && document.querySelector('.verdict b').innerText.startsWith('No.')", timeout=8000)
      ok("TEST VIP" in page.locator("#sheet").inner_text(), "active TFR fixture turns Lagunita into a No")
      page.screenshot(path=f"{SHOTS}/e2e-tfr.png")

    real = [e for e in errors if "_vercel/insights" not in e]
    ok(not real, f"no console/page errors {real[:3]}")
    browser.close()

print("ALL PASS" if not fails else f"{len(fails)} FAILED")
sys.exit(1 if fails else 0)
