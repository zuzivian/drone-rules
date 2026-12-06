// Measured outdoor legibility of the verdict card (run with the app served on :8765): NODE_PATH=$(npm root -g) node scripts/sun_contrast.js
// Ambient contrast of the verdict card's text pairs, from the rendered page's computed colours.
// Model (ISO 9241-303 style ambient contrast ratio): Lon/Loff = display luminance of fg/bg (white = 800 cd/m2, sRGB -> linear),
// plus reflected luminance R*E/pi added to both. Cases: shade 10 klx (R 4.5% -> 143 cd/m2), direct sun 100 klx (1430 cd/m2).
const { chromium } = require("playwright");
const PTS = { yes:[36.9680, -121.9090], no:[37.8950, -122.2450], unk:[40.5920, -122.3940], cond:[37.152688, -121.8337125] };
const lin = c => { c /= 255; return c <= .04045 ? c / 12.92 : ((c + .055) / 1.055) ** 2.4; };
const Y = rgb => .2126 * lin(rgb[0]) + .7152 * lin(rgb[1]) + .0722 * lin(rgb[2]);
const parse = s => (s.match(/[\d.]+/g) || []).slice(0, 3).map(Number);
const acr = (fg, bg, refl) => { const a = Y(fg) * 800 + refl, b = Y(bg) * 800 + refl; return +(Math.max(a, b) / Math.min(a, b)).toFixed(2); };
(async () => {
  const b = await chromium.launch(); const rows = [];
  for (const sun of [false, true]) {
    const p = await b.newPage({ viewport:{ width:390, height:844 } });
    await p.route(/tile\.openstreetmap\.org|open-meteo|nominatim/, r => r.abort());
    for (const [k, [lat, lon]] of Object.entries(PTS)) {
      await p.goto(`http://localhost:8765/?lat=${lat}&long=${lon}`, { waitUntil:"networkidle" });
      if (sun) await p.evaluate(() => document.documentElement.setAttribute("data-sun", ""));
      await p.waitForSelector(".vcard"); await p.waitForTimeout(900);
      const pairs = await p.evaluate(() => {
        const cs = (sel, prop) => { const e = document.querySelector(sel); return e ? getComputedStyle(e)[prop] : null; };
        const card = cs(".vcard", "backgroundColor"), strip = cs(".v-src", "backgroundColor");
        return { "headline": [cs(".vcard .verdict b", "color"), card], "sentence": [cs(".vcard .verdict span", "color"), card],
          "state word": [cs(".vcard .word", "color"), card], "place name": [cs(".vcard h2", "color"), card], "owner line": [cs(".vcard .own", "color"), card],
          "strip label": [cs(".v-src dt", "color"), strip], "strip value": [cs(".v-src dd", "color"), strip],
          "glyph on plate": ["rgb(255, 255, 255)", cs(".plate", "backgroundColor")], "card border vs sheet": [cs(".vcard", "borderTopColor"), cs(".sheet", "backgroundColor")] };
      });
      for (const [name, [fg, bg]] of Object.entries(pairs)) if (fg && bg) rows.push({ sun, card:k, name, shade:acr(parse(fg), parse(bg), 143), direct:acr(parse(fg), parse(bg), 1430), indoor:acr(parse(fg), parse(bg), 0) });
    }
    await p.close();
  }
  const agg = {};
  for (const r of rows) { const key = `${r.sun ? "sun " : "norm"} | ${r.name}`; (agg[key] = agg[key] || []).push(r); }
  for (const [key, rs] of Object.entries(agg)) console.log(key.padEnd(34), "indoor", Math.min(...rs.map(r => r.indoor)).toFixed(2), "shade", Math.min(...rs.map(r => r.shade)).toFixed(2), "direct", Math.min(...rs.map(r => r.direct)).toFixed(2), "(min over 4 cards)");
  await b.close();
})();
