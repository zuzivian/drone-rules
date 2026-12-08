// Region spot checks + screenshots (1440 desktop, 390 phone) with Node Playwright, for environments where the Python
// e2e (scripts/e2e.py) can't run. Each check opens a point link and reads the verdict; "expect" is a verdict prefix.
// Usage: node scripts/region_checks.js http://localhost:8765/ OUT_DIR [--region-only]
"use strict";
const { chromium } = require("playwright");
const fs = require("fs"), path = require("path");

const BASE = process.argv[2] || "http://localhost:8765/";
const OUT = process.argv[3] || "shots";
// Region checks: SoCal (statewide activation) first, then Northern California; the Bay controls must keep their answers.
// "region" checks only apply when that region (or the statewide "ca" that contains it) is the active one.
const CHECKS = [
  { id:"joshua-tree", name:"Joshua Tree National Park (Riverside)", lat:33.9813, lon:-116.42982, region:"ca", expectRegion:"No." },
  { id:"paramount", name:"Paramount Ranch street address (no circle until the designated loop is located)", lat:34.1155, lon:-118.75614, region:"ca", expectRegion:"No." },
  // Safety review 2026-12-05 repro points: the stricter answer the data supports.
  { id:"coyote-valley-sj", name:"Northern Coyote Valley (City of San Jose) inside the old OSA 2 km circle", lat:37.21339, lon:-121.74654, region:"ca", expectRegion:"No." },
  { id:"brushy-peak", name:"Brushy Peak (EBRPD) next to the EBRC club field", lat:37.72340, lon:-121.70555, region:"ca", expectRegion:"No." },
  { id:"seacliff-field", name:"Seacliff State Beach designated field", lat:36.9680, lon:-121.9090, region:"ca", expectRegion:"Yes" },
  { id:"seacliff-beach", name:"Seacliff State Beach, 170 m from the field", lat:36.96854, lon:-121.90720, region:"ca", expectRegion:"No." },
  { id:"domeland-blm", name:"Domeland Wilderness, BLM-managed part", lat:35.90011, lon:-118.06691, region:"ca", expectRegion:"No." },
  { id:"crissy-field", name:"Crissy Field (GGNRA piece with its own CPAD name)", lat:37.80498, lon:-122.45589, region:"ca", expectRegion:"No." },
  { id:"long-ridge-sc", name:"Long Ridge OSP, Santa Cruz County side (Midpen)", lat:37.26374, lon:-122.14579, region:"ca", expectRegion:"No." },
  { id:"santa-fe-dam", name:"Santa Fe Dam (USACE, LA District)", lat:34.13025, lon:-117.94716, region:"ca", expectRegion:"No." },
  { id:"sbnf", name:"San Bernardino National Forest, outside Wilderness", lat:34.175048, lon:-117.556544, region:"ca", expectRegion:"Yes", expectText:"forest closure orders" },
  { id:"san-gorgonio", name:"San Gorgonio Wilderness (Wilderness overlay)", lat:34.116382, lon:-116.867706, region:"ca", expectRegion:"No." },
  { id:"omelveny", name:"O'Melveny Park (City of Los Angeles)", lat:34.30966, lon:-118.52501, region:"ca", expectRegion:"No." },
  { id:"catalina", name:"Santa Catalina Island Conservancy land", lat:33.454425, lon:-118.561296, region:"ca", expectRegion:"Only with permission" },
  { id:"vessel", name:"Border Field shoreline (military-vessel caution, 12 nm band)", lat:32.55, lon:-117.12, region:"ca", expectText:"Military vessels" },
  { id:"tahoe", name:"Lake Tahoe, Desolation Wilderness edge (El Dorado)", lat:38.9530, lon:-120.1650, region:"norcal", expectRegion:"No." },
  { id:"redding", name:"Redding, Sacramento River Trail (Shasta)", lat:40.5920, lon:-122.3940, region:"norcal", expectText:"Not verified never means allowed." },
  { id:"bigsur", name:"Big Sur, Pfeiffer Big Sur State Park (Monterey)", lat:36.2510, lon:-121.7860, region:"norcal", expectRegion:"No." },
  { id:"yosemite", name:"Yosemite edge, just inside at Big Oak Flat (Tuolumne)", lat:37.7980, lon:-119.8730, region:"norcal", expectRegion:"No." },
  { id:"stanislaus", name:"Stanislaus National Forest just outside Yosemite (outside Wilderness)", lat:37.8000, lon:-119.8740, region:"norcal" },
  { id:"trinity-alps", name:"Trinity Alps Wilderness (far north, Trinity)", lat:40.96026, lon:-123.02554, region:"norcal", expectRegion:"No." },
  { id:"redwood", name:"Redwood National Park (far north, Del Norte)", lat:41.75358, lon:-124.10532, region:"norcal", expectRegion:"No." },
  { id:"tilden", name:"Tilden Regional Park (Bay control)", lat:37.8950, lon:-122.2450, expect:"No." },
  { id:"cedar-roughs", name:"Cedar Roughs Wilderness (Bay, Wilderness overlay)", lat:38.5720, lon:-122.2625, expect:"No." },
  { id:"kern", name:"Bakersfield (SoCal; outside the NorCal-only beta)", lat:35.3730, lon:-119.0190, region:"ca" },
  { id:"reno", name:"Reno, Nevada (outside every region)", lat:39.5296, lon:-119.8138, expectH2:"Outside the " },
];

(async () => {
  fs.mkdirSync(OUT, { recursive:true });
  const browser = await chromium.launch();
  const results = [];
  // 390x664 is e2e.py's iPhone 13 viewport: the source strip (with its date) must be on screen there too (2026-12-08).
  for (const vp of [{ w:1440, h:900, tag:"1440" }, { w:390, h:844, tag:"390", mobile:true }, { w:390, h:664, tag:"390x664", mobile:true }]) {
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
      const inRegion = c.region && (region === c.region || (region === "ca" && ["norcal", "socal"].includes(c.region)));
      if (inRegion) ok = !h2.startsWith("Outside") && (!c.expectRegion || v.startsWith(c.expectRegion));
      // Text that must appear in the sheet (a condition, or a caution such as the military-vessel band); region checks only.
      if (c.expectText && inRegion) ok = ok && (await page.locator("#sheet").innerText()).includes(c.expectText);
      // The sign's agency strip is always visible (non-zero height, on screen) and carries a date (redesign slice 2).
      // Every row of it (date first, then source) ends inside the viewport at peek: the facts are visible without scrolling.
      if (!h2.startsWith("Outside")) ok = ok && await page.evaluate(() => { const s = document.querySelector(".v-src"); if (!s) return false;
        const r = s.getBoundingClientRect(), dd = [...s.querySelectorAll("dd")];
        return r.height > 0 && dd.length >= 2 && dd.every(d => d.getBoundingClientRect().bottom <= innerHeight) && /\b20\d\d\b/.test(dd[0].textContent); });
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
