// Region spot checks + screenshots (1440 desktop, 390 phone) with Node Playwright, for environments where the Python
// e2e (scripts/e2e.py) can't run. Each check opens a point link and reads the verdict; "expect" is a verdict prefix.
// Usage: node scripts/region_checks.js http://localhost:8765/ OUT_DIR [--region-only]
"use strict";
const { chromium } = require("playwright");
const fs = require("fs"), path = require("path");

const BASE = process.argv[2] || "http://localhost:8765/";
const OUT = process.argv[3] || "shots";
// New-region checks first (Northern California); the Bay controls must keep their answers.
const CHECKS = [
  { id:"tahoe", name:"Lake Tahoe, Desolation Wilderness edge (El Dorado)", lat:38.9530, lon:-120.1650, region:"norcal", expectRegion:"No." },
  { id:"redding", name:"Redding, Sacramento River Trail (Shasta)", lat:40.5920, lon:-122.3940, region:"norcal" },
  { id:"bigsur", name:"Big Sur, Pfeiffer Big Sur State Park (Monterey)", lat:36.2510, lon:-121.7860, region:"norcal", expectRegion:"No." },
  { id:"yosemite", name:"Yosemite edge, just inside at Big Oak Flat (Tuolumne)", lat:37.7980, lon:-119.8730, region:"norcal", expectRegion:"No." },
  { id:"stanislaus", name:"Stanislaus National Forest just outside Yosemite (outside Wilderness)", lat:37.8000, lon:-119.8740, region:"norcal" },
  { id:"trinity-alps", name:"Trinity Alps Wilderness (far north, Trinity)", lat:40.96026, lon:-123.02554, region:"norcal", expectRegion:"No." },
  { id:"redwood", name:"Redwood National Park (far north, Del Norte)", lat:41.75358, lon:-124.10532, region:"norcal", expectRegion:"No." },
  { id:"tilden", name:"Tilden Regional Park (Bay control)", lat:37.8950, lon:-122.2450, expect:"No." },
  { id:"cedar-roughs", name:"Cedar Roughs Wilderness (Bay, Wilderness overlay)", lat:38.5720, lon:-122.2625, expect:"No." },
  { id:"kern", name:"Bakersfield (outside every region)", lat:35.3730, lon:-119.0190, expectH2:"Outside the " },
];

(async () => {
  fs.mkdirSync(OUT, { recursive:true });
  const browser = await chromium.launch();
  const results = [];
  for (const vp of [{ w:1440, h:900, tag:"1440" }, { w:390, h:844, tag:"390", mobile:true }]) {
    const ctx = await browser.newContext({ viewport:{ width:vp.w, height:vp.h }, isMobile:!!vp.mobile, hasTouch:!!vp.mobile, deviceScaleFactor:2,
      geolocation:{ latitude:37.43, longitude:-122.17 }, permissions:["geolocation"] });
    // No basemap requests in tests (and no load on tile.openstreetmap.org).
    await ctx.route(/tile\.openstreetmap\.org|api\.open-meteo\.com|nominatim/, r => r.abort());
    const page = await ctx.newPage();
    const errors = [];
    page.on("pageerror", e => errors.push(String(e)));
    for (const c of CHECKS) {
      await page.goto(`${BASE}?lat=${c.lat}&long=${c.lon}`, { waitUntil:"networkidle" });
      await page.waitForSelector("#sheet h2");
      await page.waitForFunction(() => !/Checking this spot/.test(document.querySelector("#sheet h2").textContent), null, { timeout:20000 });
      const h2 = await page.locator("#sheet h2").innerText();
      const v = await page.locator(".verdict b").count() ? await page.locator(".verdict b").first().innerText() : "";
      const region = await page.evaluate(() => MAP.meta.region && MAP.meta.region.id);
      let ok = true;
      if (c.expect) ok = v.startsWith(c.expect);
      if (c.expectH2) ok = h2.startsWith(c.expectH2);
      // In the region: covered (not "Outside"), and where research gives an answer, that answer; elsewhere any non-"Outside".
      if (c.region && region === c.region) ok = !h2.startsWith("Outside") && (!c.expectRegion || v.startsWith(c.expectRegion));
      results.push({ vp:vp.tag, id:c.id, name:c.name, region, h2, verdict:v, ok });
      await page.screenshot({ path:path.join(OUT, `${c.id}-${vp.tag}.png`) });
    }
    if (errors.length) results.push({ vp:vp.tag, id:"page-errors", ok:false, errors });
    await ctx.close();
  }
  await browser.close();
  for (const r of results) console.log(`${r.ok ? "PASS" : "FAIL"} [${r.vp}] ${r.id}: ${r.h2 || ""} | ${r.verdict || ""}${r.errors ? " " + r.errors.join("; ") : ""}`);
  fs.writeFileSync(path.join(OUT, "results.json"), JSON.stringify(results, null, 1));
  process.exit(results.every(r => r.ok) ? 0 : 1);
})();
