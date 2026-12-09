// Unit tests for app/route-core.js (node:test, no npm deps). Real data comes from app/map-data.js and app/tiles.
// Run: npm test   (or: TZ=America/Los_Angeles node --test tests/route-core.test.js)
"use strict";
process.env.TZ = "America/Los_Angeles";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("fs"), path = require("path"), vm = require("vm");

const ROOT = path.join(__dirname, "..");
const RC = require(path.join(ROOT, "app", "route-core.js"));
const G = RC.geom;

// ---------- helpers ----------
function loadIndex() {
  const ctx = { window:{} };
  vm.runInNewContext(fs.readFileSync(path.join(ROOT, "app", "map-data.js"), "utf8"), ctx);
  // As the app does once tiles load: merge the rule display text (rules-detail.json) into the index rules.
  const D = JSON.parse(fs.readFileSync(path.join(ROOT, "app", "rules-detail.json"), "utf8"));
  for (const k in D) if (ctx.window.MAP.rules[k]) Object.assign(ctx.window.MAP.rules[k], D[k]);
  return ctx.window.MAP;
}
const MAP = loadIndex();
const tileCache = new Map();
function loadTiles(keys) {
  const areas = [], faa = [], seen = new Set();
  for (const k of keys) {
    if (!tileCache.has(k)) tileCache.set(k, RC.decodeTile(JSON.parse(fs.readFileSync(path.join(ROOT, "app", "tiles", `${k}.json`), "utf8"))));
    const t = tileCache.get(k);
    // Big areas live once in tiles/s/<id>.json and are listed by id in every tile they touch (as the app loads them).
    const shapes = (t.shapes || []).flatMap(id => RC.decodeTile(JSON.parse(fs.readFileSync(path.join(ROOT, "app", "tiles", "s", `${id}.json`), "utf8"))).areas);
    for (const a of [...shapes, ...t.areas]) if (!seen.has(a.id)) { seen.add(a.id); areas.push(a); }
    faa.push(...t.faa);
  }
  return { areas, faa };
}
const NOW = new Date("2026-10-31T19:00:00Z");
function dataFor(route, extra = {}) {
  const { areas, faa } = loadTiles(RC.requiredTiles(route, MAP.meta));
  return { rules:MAP.rules, areas, faa, cautions:MAP.cautions, tfrs:[], tfr:{ ok:true, fetchedAt:NOW, area:[-123.95, 36.58, -120.9, 39.17] },
           games:[], counties:MAP.counties, meta:MAP.meta, missingTiles:[], ...extra };
}
function opts(extra = {}) {
  return { now:NOW, t:NOW, windowMin:30, pilot:"rec", permission:{ launch:false, land:false }, weather:{ wind:5, gust:8, rain:0 },
           sun:{ rise:new Date(+NOW - 4 * 3600e3), set:new Date(+NOW + 4 * 3600e3) }, terrain:null, ...extra };
}
const R = (launch, wps, land = null) => ({ launch, wps:wps.map(([lat, lon, alt]) => ({ lat, lon, alt })), land });
const r5 = x => Math.round(x * 1e5) / 1e5;
const rowsOf = (res, id) => res.rows.filter(r => r.id === id);
const rowOf = (res, id) => rowsOf(res, id)[0];
const centroid = ring => ring.reduce((s, p) => [s[0] + p[0] / ring.length, s[1] + p[1] / ring.length], [0, 0]);
function rng(seed) { // mulberry32
  return () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
}
// Every tile area (for lookups by rule/name).
let ALL = null;
const allAreas = () => ALL || (ALL = loadTiles(Object.keys(MAP.meta.tiles)).areas);

// Synthetic world around 37.44,-122.16 (metres -> degrees).
const LAT0 = 37.44, LON0 = -122.16, P0 = G.proj(LAT0, LON0);
const at = (xm, ym) => [LON0 + xm / P0.kx, LAT0 + ym / P0.ky]; // [lon, lat]
const ll = (xm, ym) => { const [lon, lat] = at(xm, ym); return [lat, lon]; }; // [lat, lon]
const square = (cx, cy, half) => [at(cx - half, cy - half), at(cx + half, cy - half), at(cx + half, cy + half), at(cx - half, cy + half), at(cx - half, cy - half)];
const BIG_COUNTY = { name:"Test", outer:[[[-123, 37], [-121.5, 37], [-121.5, 38], [-123, 38], [-123, 37]]] };
function synthData(extra = {}) {
  return { rules:{}, areas:[], faa:[], cautions:[], tfrs:[], tfr:{ ok:true, fetchedAt:NOW, area:[-123.95, 36.58, -120.9, 39.17] }, games:[],
           counties:[BIG_COUNTY], meta:{ bbox:[-123.65, 36.88, -121.2, 38.87], tile:0.2, faa_effective:["10/29/2026"] }, missingTiles:[], ...extra };
}
const nsPoly = (ring, name = "Test NS") => ({ id:"ns-" + name, name:`FAA national security restriction: ${name}`, severity:"no", detail:"Test restriction.",
  source_url:"https://www.faa.gov/uas/getting_started/where_can_i_fly/airspace_restrictions", outer:[ring], inner:[] });
const legOf = (a, b, h0 = 100, h1 = 100) => { const [x0, y0] = P0.xy(a), [x1, y1] = P0.xy(b); return { i:0, a, b, h0, h1, lenM:Math.hypot(x1 - x0, y1 - y0), ret:false }; };

// ---------- U1 ----------
test("U1 segCross and clipRect", () => {
  assert.deepEqual(G.segCross([0, 0], [1, 1], [0, 1], [1, 0]), [0.5]);
  assert.deepEqual(G.segCross([0, 0], [1, 0], [0, 1], [1, 1]), []);
  const col = G.segCross([0, 0], [2, 0], [1, 0], [3, 0]);
  assert.equal(col.length, 2);
  assert.deepEqual([...col].sort(), [0.5, 1]);
  assert.deepEqual(G.clipRect([0, 0], [2, 2], [1, 1, 3, 3]), [0.5, 1]);
  assert.equal(G.clipRect([0, 0], [1, 0], [2, 2, 3, 3]), null);
  assert.deepEqual(G.clipRect([1.5, 1.5], [2, 2], [1, 1, 3, 3]), [0, 1]);
});

// ---------- U2 ----------
test("U2 polygon with a hole: exact split, distance, vertex", () => {
  const area = { id:"sq", name:"Square", rule:"x", kind:"park", outer:[square(0, 0, 500)], inner:[square(0, 0, 100)] };
  const feats = { areas:[area], fed:[], cells:[], counties:[BIG_COUNTY], circle:null };
  const pcs = G.splitLeg(legOf(at(-700, 0), at(700, 0)), feats, P0);
  const leg = legOf(at(-700, 0), at(700, 0));
  const inside = pcs.filter(p => p.areasIn.includes(area));
  assert.equal(inside.length, 2);
  inside.forEach(p => assert.ok(Math.abs((p.t1 - p.t0) * leg.lenM - 400) <= 1, `piece ${(p.t1 - p.t0) * leg.lenM}`));
  const tot = inside.reduce((s, p) => s + (p.t1 - p.t0) * leg.lenM, 0);
  assert.ok(Math.abs(tot - 800) <= 2, `total ${tot}`);
  // Parallel to the north edge, 30 m outside.
  const par = legOf(at(-300, 530), at(300, 530));
  assert.equal(G.splitLeg(par, feats, P0).filter(p => p.areasIn.length).length, 0);
  const d = G.segRingDistM(par.a, par.b, area.outer[0], P0);
  assert.ok(Math.abs(d - 30) <= 0.5, `dist ${d}`);
  // Through the south-west corner vertex, diagonally into the square.
  const corner = area.outer[0][0], dd = [corner[0] - at(-700, -700)[0], corner[1] - at(-700, -700)[1]];
  const vleg = legOf([corner[0] - dd[0], corner[1] - dd[1]], [corner[0] + dd[0], corner[1] + dd[1]]);
  const vp = G.splitLeg(vleg, feats, P0);
  vp.forEach(p => assert.ok((p.t1 - p.t0) * vleg.lenM >= 0.05, "no zero-length piece"));
  assert.equal(vp.filter(p => p.areasIn.length).length, 1);
  assert.ok(Math.abs(vp.find(p => p.areasIn.length).t0 - 0.5) < 1e-6);
});

// ---------- U3 / U4 ----------
const NS30 = nsPoly(square(1000, 1000, 15), "Box30");
function cornerRoute() {
  // The line x + y = 1970 + c cuts the box's SW corner (985, 985); c = 5/sqrt(2) gives a 5 m chord.
  const c = 5 / Math.SQRT2, mid = [985 + c / 2, 985 + c / 2], dir = [Math.SQRT1_2, -Math.SQRT1_2];
  const A = [mid[0] - 112 * dir[0], mid[1] - 112 * dir[1]], B = [mid[0] + 88 * dir[0], mid[1] + 88 * dir[1]];
  const Lnd = [mid[0] + 150 * dir[0], mid[1] + 150 * dir[1]]; // separate landing further along, so only leg 0 cuts the corner
  return R(ll(...A), [[...ll(...B), 100]], ll(...Lnd));
}
test("U3 exact beats sampling (5 m corner cut)", () => {
  const route = cornerRoute();
  const res = RC.analyze(route, synthData({ cautions:[NS30] }), opts());
  const ns = rowsOf(res, "ns");
  assert.equal(ns.length, 1);
  assert.equal(ns[0].level, "no");
  const len = res.pieces.filter(p => p.leg === 0 && p.why.some(w => w.includes("Box30"))).reduce((s, p) => s + p.lenM, 0);
  assert.ok(len >= 4 && len <= 6, `span ${len}`);
  const m = /for (\d+) m/.exec(ns[0].title);
  assert.ok(m && +m[1] >= 4 && +m[1] <= 6, ns[0].title);
  // A 25 m sampler along leg 0 misses it.
  const lg = RC.legsOf(route)[0];
  let hit = false;
  for (let d = 0; d <= lg.lenM; d += 25) { const t = d / lg.lenM; if (G.inArea([lg.a[0] + t * (lg.b[0] - lg.a[0]), lg.a[1] + t * (lg.b[1] - lg.a[1])], NS30)) hit = true; }
  assert.equal(hit, false, "sampler should miss the corner");
});
test("U4 federal buffers: 10 m no, 60 m cond, 150 m none", () => {
  const near = off => { // line parallel to the box's west edge (x = 985), off metres outside
    const x = 985 - off;
    return R(ll(x, 900), [[...ll(x, 1100), 100]]);
  };
  const d = synthData({ cautions:[NS30] });
  let ns = rowsOf(RC.analyze(near(10), d, opts()), "ns");
  assert.equal(ns.length, 1); assert.equal(ns[0].level, "no"); assert.match(ns[0].title, /within/);
  ns = rowsOf(RC.analyze(near(60), d, opts()), "ns");
  assert.equal(ns.length, 1); assert.equal(ns[0].level, "cond");
  assert.equal(rowsOf(RC.analyze(near(150), d, opts()), "ns").length, 0);
});

// ---------- U5 ----------
test("U5 return leg only", () => {
  const A = [37.50, -122.30], B = [37.50, -122.29], C = [37.509, -122.29];
  const P = G.proj(A[0], A[1]);
  const midLL = [(C[1] + A[1]) / 2, (C[0] + A[0]) / 2];
  const [mx, my] = P.xy(midLL);
  const sq = [[mx - 15, my - 15], [mx + 15, my - 15], [mx + 15, my + 15], [mx - 15, my + 15], [mx - 15, my - 15]].map(([x, y]) => [A[1] + x / P.kx, A[0] + y / P.ky]);
  const d = synthData({ cautions:[nsPoly(sq, "Ret")] });
  const res = RC.analyze(R(A, [[...B, 100], [...C, 100]]), d, opts());
  const ns = rowsOf(res, "ns");
  assert.equal(ns.length, 1); assert.equal(ns[0].level, "no"); assert.deepEqual(ns[0].legs, [2]);
  const res2 = RC.analyze(R(A, [[...B, 100], [...C, 100]], [37.509, -122.30]), d, opts());
  assert.ok(!rowsOf(res2, "ns").some(r => r.level === "no"));
});

// ---------- U6 ----------
test("U6 linear altitude in cells", () => {
  const a = at(0, 0), b = at(1000, 0);
  const A = [...at(-100, -50), ...at(500, 50), 200, "TST", "D"], B = [...at(500, -50), ...at(1100, 50), 100, "TST", "D"];
  const viol = (h0, h1) => RC.geom.legCellSpans(legOf(a, b, h0, h1), [A, B], 10, P0).filter(s => s.cell[4] === 0 || s.hmax > s.cell[4]).map(s => s.cell[4]);
  assert.deepEqual(viol(50, 150), [100]);
  assert.deepEqual(viol(50, 100), []);
  assert.deepEqual(viol(150, 50), [100]);
  const sB = RC.geom.legCellSpans(legOf(a, b, 150, 50), [B], 10, P0)[0];
  assert.ok(Math.abs(sB.t0 - 0.49) < 0.001 && Math.abs(sB.hmax - 101) < 0.2, JSON.stringify(sB));
});

// ---------- U7 ----------
const U7 = R([37.44400, -122.16100], [[37.44600, -122.16300, 350]]);
test("U7 PAO 300 ft cell: ceiling no, fix, re-check", () => {
  const res = RC.analyze(U7, dataFor(U7), opts());
  const c = rowOf(res, "ceiling");
  assert.equal(c.level, "no"); assert.match(c.title, /300 ft/);
  assert.equal(c.fix.kind, "lower"); assert.deepEqual(c.fix.wps, [0]); assert.equal(c.fix.alt, 300);
  const fixed = RC.applyFix(U7, c.fix);
  assert.equal(U7.wps[0].alt, 350, "applyFix returns a new object");
  const res2 = RC.analyze(fixed, dataFor(fixed), opts());
  const c2 = rowOf(res2, "ceiling");
  assert.equal(c2.level, "cond"); assert.match(c2.title, /request up to 300 ft/);
  assert.equal(rowOf(res2, "launch").level, "unk");
  assert.equal(res2.level, "unk");
});

// ---------- U8 ----------
test("U8 0 ft cell at Main Quad", () => {
  const route = R([37.42750, -122.16970], [[37.42800, -122.16800, 100]]);
  const res = RC.analyze(route, dataFor(route), opts());
  const c = rowOf(res, "ceiling");
  assert.equal(c.level, "no"); assert.match(c.body, /fixed site/); assert.equal(c.fix, undefined);
  assert.match(rowOf(RC.analyze(route, dataFor(route), opts({ pilot:"107" })), "ceiling").body, /DroneZone/);
  assert.equal(rowOf(res, "launch").level, "no");
  assert.equal(res.level, "no");
});

// ---------- U9 ----------
const MOFFETT = MAP.cautions.find(c => c.outer && c.name.includes("Moffett"));
const mc = centroid(MOFFETT.outer[0]);
const U9 = R([37.41300, -122.06800], [[r5(mc[1]), r5(mc[0]), 100]]);
test("U9 national security: Moffett", () => {
  assert.ok(G.inArea([U9.wps[0].lon, U9.wps[0].lat], MOFFETT));
  const res = RC.analyze(U9, dataFor(U9), opts());
  assert.equal(rowOf(res, "ns").level, "no");
  assert.equal(res.level, "no"); assert.equal(res.headline, rowOf(res, "ns").title);
  const res2 = RC.analyze(U9, dataFor(U9), opts({ permission:{ launch:true, land:false } }));
  assert.equal(res2.level, "no"); assert.equal(res2.exportable, false);
});

// ---------- U10 ----------
test("U10 missing data fails closed", () => {
  const res = RC.analyze(U7, dataFor(U7, { missingTiles:RC.requiredTiles(U7, MAP.meta) }), opts());
  for (const id of ["launch", "overflight", "ceiling"]) assert.equal(rowOf(res, id).level, "unk", id);
  assert.equal(rowOf(res, "data").level, "unk");
  assert.equal(res.level, "unk");
  const keys = RC.requiredTiles(U9, MAP.meta);
  const res9 = RC.analyze(U9, { ...dataFor(U9), areas:[], faa:[], missingTiles:keys }, opts());
  assert.equal(res9.level, "no");
  const bad = RC.analyze(U7, { ...dataFor(U7), faa:null }, opts());
  assert.equal(bad.level, "unk"); assert.equal(bad.headline, "Couldn't check this route."); assert.equal(bad.exportable, false);
  assert.equal(bad.rows.length, 1); assert.deepEqual(bad.pieces, []);
});

// ---------- U11 ----------
test("U11 Stanford fly-over", () => {
  const st = allAreas().find(a => a.id === "stanford-lands"), stan = allAreas().filter(a => a.rule === "stanford");
  const cen = centroid(st.outer.flat());
  let route = null;
  for (const p of st.outer.flat()) {
    for (const [dx, dy] of [[.0015, 0], [-.0015, 0], [0, .0012], [0, -.0012]]) {
      const q = [r5(p[0] + dx), r5(p[1] + dy)];
      if (stan.some(b => G.inArea(q, b))) continue;
      const P = G.proj(q[1], q[0]), [x, y] = P.xy(cen), k = 300 / Math.hypot(x, y);
      const w = [r5(q[0] + x * k / P.kx), r5(q[1] + y * k / P.ky)];
      if (!G.inArea(w, st)) continue;
      const cand = R([q[1], q[0]], [[w[1], w[0], 100]]);
      if (RC.validate(cand, { counties:MAP.counties, bbox:MAP.meta.bbox })) continue;
      route = cand; break;
    }
    if (route) break;
  }
  assert.ok(route, "found a launch just outside Stanford");
  const res = RC.analyze(route, dataFor(route), opts());
  const ov = rowsOf(res, "overflight").find(r => r.level === "no");
  assert.ok(ov, "overflight no row"); assert.match(ov.title, /Stanford/); assert.deepEqual(ov.legs, [0, 1]);
  assert.equal(res.level, "no");
  assert.ok(!res.launch.top || res.launch.top.rule !== "stanford");
});

// ---------- U12 ----------
function burgessRoute() {
  const b = allAreas().find(a => a.name === "Burgess Park"), c = centroid(b.outer[0]);
  const wp = [r5(c[0]), r5(c[1])];
  assert.ok(G.inArea(wp, b), "centroid inside Burgess");
  for (let dx = 0.0005; dx < 0.01; dx += 0.0001) {
    const q = [r5(c[0] + dx), r5(c[1])];
    if (G.inArea(q, b) || allAreas().some(a => G.inArea(q, a))) continue;
    return R([q[1], q[0]], [[wp[1], wp[0], 100]]);
  }
  throw new Error("no launch east of Burgess");
}
test("U12 Burgess Park fly-over not verified; permission is per point", () => {
  const route = burgessRoute();
  const res = RC.analyze(route, dataFor(route), opts());
  const bov = rowsOf(res, "overflight").find(r => r.title.includes("Burgess"));
  // Freshness wave 2: Menlo Park's re-enacted Ch. 8.28 (mp-city-parks-v2) doesn't address overflight, so the city's
  // fly-over answer is Not verified (was "Not restricted" on a City Attorney statement). Not verified is never a yes.
  assert.equal(MAP.rules["mp-city-parks-v2"].overflight, "Not verified");
  assert.equal(bov.level, "cond");
  assert.equal(rowOf(res, "launch").level, "unk");
  // Spec deviation: Burgess Park sits in a PAO 0 ft cell in the current FAA grid (effective 10/29/2026), so the ceiling
  // row is a no and the overall can't become cond. Permission lifts the launch row only; everything else stays at most cond.
  const res2 = RC.analyze(route, dataFor(route), opts({ permission:{ launch:true, land:false } }));
  assert.equal(rowOf(res2, "launch").level, "yes");
  assert.equal(rowOf(res2, "ceiling").level, "no"); assert.match(rowOf(res2, "ceiling").title, /0 ft/);
  assert.equal(RC.worst(res2.rows.filter(r => r.id !== "ceiling").map(r => r.level)), "cond");
  assert.equal(res2.level, "no");
  assert.equal(res.level, "no");
  // Permission belongs to the exact point: the UI drops it when the launch moves, and the launch row is unk again.
  const moved = { ...route, launch:[route.launch[0], r5(route.launch[1] + 0.0002)] };
  assert.equal(rowOf(RC.analyze(moved, dataFor(moved), opts()), "launch").level, "unk");
});

// ---------- U13 ----------
test("U13 fly-over gated by confidence and expiry", () => {
  // A low-confidence "Not restricted" is still shown as Not verified (blm-general was this case until its downgrade).
  assert.equal(RC.overStatusOf({ ...MAP.rules["blm-general"], overflight:"Not restricted", confidence:"low" }, NOW, NOW), "Not verified");
  // blm-general: no quote, status once inferred from the absence of a prohibition -> Not verified in the data itself.
  assert.equal(MAP.rules["blm-general"].takeoff_landing, "Not verified");
  assert.equal(MAP.rules["blm-general"].overflight, "Not verified");
  assert.equal(RC.overStatusOf(MAP.rules["concord-hillcrest-model-airplane-area"], NOW, NOW), "Not verified");
  const mp = MAP.rules["sunnyvale-parks"];  // a confident "Not restricted" fly-over answer (mp-city-parks was, before freshness wave 2)
  assert.equal(RC.overStatusOf(mp, NOW, NOW), "Not restricted");
  // Expiry counts from the last check (verified_on, or auto_checked_on when the quote still matched).
  const last = [mp.verified_on, mp.auto_status === "match" ? mp.auto_checked_on : ""].filter(Boolean).sort().pop();
  const later = new Date(+new Date(last + "T12:00:00") + 181 * 864e5);
  assert.equal(RC.overStatusOf(mp, later, later), "Not verified");
  assert.equal(RC.overStatusOf(mp, NOW, later), "Not verified", "expiry measured at max(now, t)");
});

// ---------- U14 ----------
test("U14 separate landing at Bedwell", () => {
  const route = R([37.48700, -122.17600], [[37.49000, -122.17500, 100]], [37.49350, -122.17350]);
  const res = RC.analyze(route, dataFor(route), opts());
  const l = rowOf(res, "landing");
  assert.equal(l.level, "no"); assert.equal(l.fix.kind, "land-home");
  assert.equal(res.level, "no");
  const fixed = RC.applyFix(route, l.fix);
  assert.equal(fixed.land, null);
  assert.equal(rowsOf(RC.analyze(fixed, dataFor(fixed), opts()), "landing").length, 0);
});

// ---------- U15 ----------
test("U15 Fort Funston designated area", () => {
  const near = R([37.71400, -122.50200], [[37.71265, -122.50200, 100]]);
  const res = RC.analyze(near, dataFor(near), opts());
  assert.equal(rowOf(res, "launch").level, "yes");
  const ov = rowsOf(res, "overflight");
  assert.ok(ov.some(r => r.level === "cond" && r.title.includes("Stay inside the designated area")));
  assert.ok(!ov.some(r => r.level === "no"));
  // Spec deviation: 600 m south leaves both the designated circle and the GGNRA outline (unmapped land), so this goes
  // 600 m north instead, where GGNRA continues past the circle.
  const far = R([37.71400, -122.50200], [[37.71940, -122.50200, 100]]);
  const res2 = RC.analyze(far, dataFor(far), opts());
  const no = rowsOf(res2, "overflight").find(r => r.level === "no");
  assert.ok(no); assert.match(no.title, /Golden Gate National Recreation Area/);
  const p0 = res2.pieces.filter(p => p.leg === 0), k = p0.findIndex(p => p.ic === "no");
  assert.ok(k > 0);
  const lenM = RC.legsOf(far)[0].lenM;
  assert.ok(p0[k].t0 * lenM >= 300 && p0[k].t0 * lenM <= 500, `no piece starts at ${p0[k].t0 * lenM}`);
  p0.slice(0, k).forEach(p => assert.equal(p.ic, "cond", JSON.stringify(p.why)));
});

// ---------- U16 ----------
test("U16 seasonal closure on the planned date", () => {
  const r = Object.values(MAP.rules).find(x => x.closed_dates && x.lat && x.lon && x.takeoff_landing === "Permitted");
  assert.ok(r, "a rule with closed_dates");
  const lat = r5(+r.lat), lon = r5(+r.lon), route = R([lat, lon], [[r5(lat + 0.0009), lon, 100]]);
  const [a] = r.closed_dates.split("/");
  const yr = NOW.getFullYear() + (a < "10-31" ? 1 : 0);
  const inside = new Date(`${yr}-${a}T12:00:00`), outside = NOW;
  const data = dataFor(route);
  const resIn = RC.analyze(route, data, opts({ t:inside }));
  assert.equal(resIn.launch.r && resIn.launch.r.id, r.id, "launch decided by that rule");
  assert.equal(rowOf(resIn, "launch").level, "no");
  assert.equal(RC.statusOf(r, inside, NOW), "Prohibited");
  const resOut = RC.analyze(route, data, opts({ t:outside }));
  assert.notEqual(rowOf(resOut, "launch").level, "no");
  assert.equal(resOut.launch.st, RC.statusOf(r, outside, NOW));
});

// ---------- U17 ----------
test("U17 stadium window", () => {
  const route = R([37.44420, -122.14130], [[37.44500, -122.14000, 100]]);
  const data = dataFor(route), t = NOW;
  const ev = games => rowOf(RC.analyze(route, { ...data, games }, opts()), "event");
  assert.equal(ev([{ name:"G1", kickoff:new Date(+t + 30 * 60e3).toISOString(), tbd:false }]).level, "no");
  const y = ev([{ name:"G2", kickoff:new Date(+t + (30 + 61) * 60e3).toISOString(), tbd:false }]);
  assert.equal(y.level, "yes"); assert.equal(y.title, "No Stanford home game during your flight");
  const tbdDay = new Date(t); tbdDay.setHours(0, 0, 0, 0);
  assert.equal(ev([{ name:"G3", kickoff:new Date(+tbdDay + 3 * 3600e3).toISOString(), tbd:true }]).level, "no");
  // circleSpan around the stadium circle (5,556 m + 100 m buffer).
  const S = MAP.cautions.find(c => c.id === "stanford-stadium-tfr"), C = [S.lon, S.lat], P = G.proj(S.lat, S.lon);
  const seg = dM => [[S.lon - 300 / P.kx, S.lat + dM / P.ky], [S.lon + 300 / P.kx, S.lat + dM / P.ky]];
  const rr = S.radius_m + RC.BUF.STADIUM_M;
  assert.ok(G.circleSpan(...seg(5600), C, rr, P).span);
  assert.equal(G.circleSpan(...seg(5700), C, rr, P).span, null);
  assert.ok(Math.abs(G.circleSpan(...seg(5600), C, rr, P).dmin - 5600) < 0.01);
  const far = R([S.lat + 5700 / 111320, S.lon], [[S.lat + 5700 / 111320, S.lon + 300 / P.kx, 100]]);
  assert.equal(rowsOf(RC.analyze(far, dataFor(far, { games:[{ name:"G1", kickoff:NOW.toISOString(), tbd:false }] }), opts()), "event").length, 0);
});

// ---------- U18 ----------
test("U18 TFR feed status, coverage and polygons", () => {
  assert.equal(rowOf(RC.analyze(U7, dataFor(U7, { tfr:{ ok:false, fetchedAt:null, area:null } }), opts()), "tfrfeed").level, "unk");
  const napa = R([38.29700, -122.28600], [[38.29800, -122.28600, 100]]);
  assert.equal(rowOf(RC.analyze(napa, dataFor(napa, { tfr:{ ok:true, fetchedAt:NOW, area:[-122.6, 37.1, -121.7, 37.8] } }), opts()), "tfrfeed").level, "unk");
  assert.equal(rowOf(RC.analyze(U7, dataFor(U7), opts({ t:new Date(+NOW + 2 * 864e5) })), "tfrfeed").level, "cond");
  assert.equal(rowOf(RC.analyze(U7, dataFor(U7, { tfr:{ ok:true, fetchedAt:new Date(+NOW - 31 * 60e3), area:[-123.95, 36.58, -120.9, 39.17] } }), opts()), "tfrfeed").level, "unk");
  const rect = [[-122.20, 37.40], [-122.15, 37.40], [-122.15, 37.44], [-122.20, 37.44], [-122.20, 37.40]];
  const tfr = { id:"fx", name:"Active TFR: Fixture", severity:"no", detail:"Fixture (FAA NOTAM 6/0001).", source_url:"https://tfr.faa.gov/", outer:[rect], inner:[] };
  const route = R([37.39800, -122.15300], [[37.40300, -122.14700, 100]]);
  assert.ok(!G.inArea([route.launch[1], route.launch[0]], tfr) && !G.inArea([route.wps[0].lon, route.wps[0].lat], tfr));
  const res = RC.analyze(route, dataFor(route, { tfrs:[tfr] }), opts());
  assert.equal(rowOf(res, "tfr").level, "no");
  assert.equal(res.level, "no");
});

// ---------- U19 ----------
test("U19 terrain and 400 ft above ground", () => {
  const route = R([37.71400, -122.50200], [[37.71400, -122.50900, 380]]);
  const n = RC.samplePoints(route).length;
  const data = dataFor(route);
  const agl = elev => rowOf(RC.analyze(route, data, opts({ terrain:elev && { elev } })), "agl");
  const hi = agl([60, ...Array(n - 1).fill(2)]);
  assert.equal(hi.level, "no");
  const ft = +/About (\d+) ft/.exec(hi.title)[1];
  assert.ok(Math.abs(ft - 570) <= 5, hi.title);
  assert.equal(hi.fix.kind, "lower");
  assert.equal(agl(Array(n).fill(60)).level, "yes");
  const none = agl(null);
  assert.equal(none.level, "cond"); assert.match(none.title, /Ground height not checked/);
  const smp = RC.samplePoints(route), P = G.proj(route.launch[0], route.launch[1]);
  const wp = [route.wps[0].lon, route.wps[0].lat];
  const rising = smp.map(s => { const [x, y] = P.xy([s.lon, s.lat]), [wx, wy] = P.xy(wp); return Math.hypot(x - wx, y - wy) < 80 ? 200 : 60; });
  const r = agl(rising);
  assert.equal(r.level, "cond"); assert.match(r.title, /Ground rises/);
});

// ---------- U20 ----------
test("U20 permission cannot lift Prohibited", () => {
  const route = R([37.35270, -122.17300], [[r5(37.35270 + 100 / 111320), -122.17300, 100]]);
  const res = RC.analyze(route, dataFor(route), opts({ permission:{ launch:true, land:false } }));
  assert.equal(res.launch.st, "Prohibited");
  assert.equal(rowOf(res, "launch").level, "no");
  assert.equal(res.level, "no");
});

// ---------- U21 ----------
test("U21 vlos and flight time", () => {
  const route = R([37.44400, -122.16100], [[37.44400, -122.14740, 100]]);
  const res = RC.analyze(route, dataFor(route), opts());
  const v = rowOf(res, "vlos");
  assert.equal(v.level, "cond"); assert.match(v.body, /visual observer/);
  assert.ok(res.stats.estMin >= 9 && res.stats.estMin <= 11, `estMin ${res.stats.estMin}`);
  const P = G.proj(37.444, -122.161), wps = [];
  for (let i = 0; i < 25; i++) { const x = i % 2 ? 2900 : 0, y = 100 + i * 10; wps.push([r5(37.444 + y / P.ky), r5(-122.161 + x / P.kx), 100]); }
  const zz = R([37.44400, -122.16100], wps);
  const res2 = RC.analyze(zz, synthData(), opts());
  assert.equal(rowOf(res2, "time").level, "cond");
});

// ---------- U22 ----------
function looksGoodWorld() {
  const site = { id:"site", name:"Test field", rule:"ok-field", kind:"launch_site", owner:"Test", outer:[square(0, 0, 600)], inner:[] };
  const rules = { "ok-field":{ id:"ok-field", takeoff_landing:"Permitted", overflight:"Not restricted", confidence:"high", verified_on:"2026-10-30",
    source_url:"https://example.gov/rule", section_cite:"Test Code 1.1", quote:"Model aircraft allowed." } };
  return synthData({ rules, areas:[site] });
}
test("U22 precedence and invariants", () => {
  // ns no outranks an unk launch; launch unk outranks a cond ceiling.
  const r9 = RC.analyze(U9, dataFor(U9), opts());
  assert.equal(rowOf(r9, "launch").level, "unk"); assert.equal(r9.level, "no"); assert.equal(r9.headline, rowOf(r9, "ns").title);
  // Launch unk + ceiling cond (U7 lowered to the 300 ft ceiling; Burgess is in a 0 ft cell, see U12).
  const u7f = RC.applyFix(U7, { kind:"lower", wps:[0], alt:300 }), rb = RC.analyze(u7f, dataFor(u7f), opts());
  assert.equal(rowOf(rb, "ceiling").level, "cond"); assert.equal(rb.level, "unk"); assert.equal(rb.headline, rowOf(rb, "launch").title);
  // Only info rows non-yes: Looks good.
  const route = R(ll(0, 0), [[...ll(150, 100), 120], [...ll(-100, 200), 120]]);
  const n = RC.samplePoints(route).length;
  const good = RC.analyze(route, looksGoodWorld(), opts({ terrain:{ elev:Array(n).fill(20) } }));
  assert.ok(good.rows.filter(r => r.level !== "yes").every(r => r.level === "info"), JSON.stringify(good.rows.filter(r => r.level !== "yes" && r.level !== "info")));
  assert.equal(good.level, "yes"); assert.equal(good.label, "Looks good"); assert.equal(good.exportable, true);
  // Property test near Palo Alto.
  const rand = rng(42), pool = dataFor(R([37.43, -122.15], [[37.45, -122.12, 100]]));
  for (let k = 0; k < 200; k++) {
    const lat0 = 37.41 + rand() * 0.05, lon0 = -122.19 + rand() * 0.08, P = G.proj(lat0, lon0), nw = 1 + Math.floor(rand() * 3), wps = [];
    for (let i = 0; i < nw; i++) wps.push([r5(lat0 + (rand() - 0.5) * 800 / P.ky), r5(lon0 + (rand() - 0.5) * 800 / P.kx), 10 * (1 + Math.floor(rand() * 40))]);
    const route2 = R([r5(lat0), r5(lon0)], wps);
    const a = RC.analyze(route2, pool, opts()), b = RC.analyze(route2, pool, opts({ permission:{ launch:true, land:true } }));
    for (const res of [a, b]) if (res.level === "yes") assert.ok(res.rows.every(r => r.level === "yes" || r.level === "info"));
    const strip = res => res.rows.filter(r => r.id !== "launch" && r.id !== "landing");
    assert.deepEqual(strip(b), strip(a), `permission changed a non-end row (route ${k})`);
    if (rowOf(a, "launch").level === "no") assert.equal(rowOf(b, "launch").level, "no");
  }
});

// ---------- U23 ----------
test("U23 codec round-trip and rejection", () => {
  const bbox = MAP.meta.bbox;
  const mk = (n, land) => { const wps = []; for (let i = 0; i < n; i++) wps.push([r5(37.44 + i * 0.0003), r5(-122.16 - (i % 2) * 0.0004), 10 + (i * 17) % 391]); return R([37.44400, -122.16100], wps, land); };
  for (const n of [1, 3, 25]) for (const land of [null, [37.44123, -122.16456]]) for (const extra of [{}, { t:new Date("2026-11-02T20:00:00.000Z"), w:60 }]) {
    const route = mk(n, land), s = RC.encode(route, extra);
    assert.ok(s.length <= 900, `length ${s.length}`);
    const d = RC.decode(s, { bbox });
    assert.deepEqual(d.route, route);
    assert.deepEqual(d.t, extra.t || null);
    assert.equal(d.w, extra.w || 30);
    assert.equal(d.card, false);
    assert.equal(RC.decode("#" + s).route.wps.length, n);
  }
  assert.equal(RC.decode(RC.encode(mk(1, null), { card:true })).card, true);
  const base = RC.encode(mk(3, null));
  const bad = [
    base.replace(/,(\d+)~R$/, ",401~R"), base.replace(/,(\d+)~R$/, ",5~R"), base.replace("37.44400,-122.16100", "37.444000,-122.161000"),
    RC.encode(mk(25, null)).replace("~R", "~37.45000,-122.16000,100~R"), base + "~", base.replace("~R", "~L37.4,-122.1"),
    base.replace("route=1~", "route=2~"), "", "route=garbage", base + "&t=notadate", base + "&w=45",
  ];
  bad.forEach((s, i) => assert.equal(RC.decode(s), null, `bad[${i}]: ${s.slice(0, 80)}`));
  assert.equal(RC.decode(RC.encode(R([33.45, -112.07], [[33.451, -112.07, 100]])), { bbox }), null); // Phoenix: outside every region
  assert.ok(RC.decode(RC.encode(R([33.45, -112.07], [[33.451, -112.07, 100]]))), "bbox only applies when given");
  const r3 = R([37.44400, -122.16100], [[37.44600, -122.16300, 150], [37.44700, -122.16000, 200]]);
  const strip = x => { const { key, opts:_o, ...rest } = x; return rest; };
  assert.deepEqual(strip(RC.analyze(RC.decode(RC.encode(r3)).route, dataFor(r3), opts())), strip(RC.analyze(r3, dataFor(r3), opts())));
});

// ---------- U24 ----------
test("U24 exports: GPX, KML, Litchi CSV", () => {
  const route = R([37.44400, -122.16100], [[37.44600, -122.16300, 100], [37.44700, -122.16000, 200]]), n = 2;
  const res = RC.analyze(route, dataFor(route), opts());
  const name = `Tom's <route> & "co"`;
  const gpx = RC.toGpx(route, res, { name, link:"https://launch.natwong.dev/#route=x&w=30", now:NOW });
  assert.equal((gpx.match(/<rtept /g) || []).length, n + 2);
  assert.ok(!gpx.includes("<ele"));
  assert.deepEqual([...gpx.matchAll(/<cil:alt_ft>(\d+)<\/cil:alt_ft>/g)].map(m => +m[1]), [0, 100, 200, 0]);
  assert.match(/<desc>([^<]*)<\/desc>/.exec(gpx)[1], /not a permit/);
  assert.ok(gpx.includes("Tom&apos;s &lt;route&gt; &amp; &quot;co&quot;") && !gpx.includes("<route>"));
  assert.ok(gpx.includes("&amp;w=30"));
  const kml = RC.toKml(route, res, { name, link:"https://x", now:NOW, terrain:null });
  const coords = /<LineString>.*?<coordinates>([^<]*)<\/coordinates>/s.exec(kml)[1].trim().split(/\s+/);
  assert.equal(coords.length, n + 4);
  assert.equal(coords[0], "-122.16100,37.44400,0"); assert.equal(coords[1], "-122.16100,37.44400,30.5");
  assert.ok(coords[coords.length - 1].endsWith(",0"));
  assert.match(kml, /<altitudeMode>relativeToGround<\/altitudeMode>/);
  assert.ok(kml.includes("Tom&apos;s &lt;route&gt; &amp; &quot;co&quot;"));
  const m = RC.samplePoints(route).length;
  assert.match(RC.toKml(route, res, { name, now:NOW, terrain:{ elev:Array(m).fill(10) } }), /<altitudeMode>absolute<\/altitudeMode>/);
  const csv = RC.toLitchiCsv(route), lines = csv.split("\n");
  assert.ok(csv.endsWith("\n"));
  assert.equal(lines[0], RC.LITCHI_HEADER); assert.equal(lines[0].split(",").length, 46);
  const data = lines.slice(1).filter(Boolean);
  assert.equal(data.length, n + 1);
  data.forEach(l => assert.equal(l.split(",").length, 46));
  const H = RC.LITCHI_HEADER.split(","), col = (l, k) => l.split(",")[H.indexOf(k)];
  assert.equal(col(data[0], "altitude(m)"), "30.5"); assert.equal(col(data[1], "altitude(m)"), "61.0");
  data.forEach(l => { assert.equal(col(l, "altitudemode"), "0"); assert.equal(col(l, "speed(m/s)"), "0"); });
  const pts = [[37.446, -122.163], [37.447, -122.160], [37.444, -122.161]];
  const brg = (a, b) => { const r = x => x * Math.PI / 180, y = Math.sin(r(b[1] - a[1])) * Math.cos(r(b[0])), x = Math.cos(r(a[0])) * Math.sin(r(b[0])) - Math.sin(r(a[0])) * Math.cos(r(b[0])) * Math.cos(r(b[1] - a[1])); return (Math.atan2(y, x) * 180 / Math.PI + 360) % 360; };
  for (let i = 0; i < 2; i++) { const d = Math.abs(+col(data[i], "heading(deg)") - brg(pts[i], pts[i + 1])); assert.ok(Math.min(d, 360 - d) <= 1, `heading row ${i}`); }
  assert.equal(col(data[2], "heading(deg)"), col(data[1], "heading(deg)"));
  assert.equal(col(data[2], "latitude"), "37.444000");
});

// ---------- U25 ----------
test("U25 fuzz: exact spans match a 0.5 m sampler", () => {
  const rsa = allAreas().filter(a => a.rule === "midpen-rsa").sort((a, b) => b.outer[0].length - a.outer[0].length)[0];
  const rand = rng(7);
  for (const [poly, isFed] of [[MOFFETT, true], [rsa, false]]) {
    const c = centroid(poly.outer[0]), P = G.proj(c[1], c[0]);
    for (let k = 0; k < 150; k++) {
      const x0 = (rand() - 0.5) * 3000, y0 = (rand() - 0.5) * 3000, ang = rand() * 2 * Math.PI, L = 20 + rand() * 380;
      const a = [c[0] + x0 / P.kx, c[1] + y0 / P.ky], b = [a[0] + Math.cos(ang) * L / P.kx, a[1] + Math.sin(ang) * L / P.ky];
      const [ax, ay] = P.xy(a), [bx, by] = P.xy(b), leg = { i:0, a, b, h0:100, h1:100, lenM:Math.hypot(bx - ax, by - ay), ret:false };
      const pcs = G.splitLeg(leg, isFed ? { fed:[poly] } : { areas:[poly] }, P);
      const inP = p => (isFed ? p.fedIn : p.areasIn).includes(poly);
      for (const p of pcs.filter(inP)) assert.ok(G.inArea(p.mid, poly), "span midpoint inside");
      const steps = Math.ceil(leg.lenM / 0.5);
      for (let s = 0; s <= steps; s++) {
        const t = s / steps, pt = [a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])];
        if (!G.inArea(pt, poly)) continue;
        const cov = pcs.some(p => inP(p) && t >= p.t0 - 1e-6 && t <= p.t1 + 1e-6);
        const onEdge = pcs.some(p => Math.abs(p.t0 - t) * leg.lenM < 0.06 || Math.abs(p.t1 - t) * leg.lenM < 0.06);
        assert.ok(cov || onEdge, `missed inside point on leg ${k} at t=${t}`);
      }
    }
  }
});

// ---------- U26 ----------
test("U26 performance: 25-waypoint zigzag under 150 ms", () => {
  const P = G.proj(37.44, -122.165), wps = [];
  for (let i = 0; i < 25; i++) { const x = (i % 2 ? 1 : -1) * 1300, y = -1200 + i * 100; wps.push([r5(37.44 + y / P.ky), r5(-122.165 + x / P.kx), 100]); }
  const route = R([37.44000, -122.16500], wps);
  assert.equal(RC.validate(route, { counties:MAP.counties, bbox:MAP.meta.bbox }), null);
  const data = dataFor(route);
  RC.analyze(route, data, opts()); // warm up
  const times = [];
  for (let i = 0; i < 5; i++) { const t0 = process.hrtime.bigint(); RC.analyze(route, data, opts()); times.push(Number(process.hrtime.bigint() - t0) / 1e6); }
  times.sort((a, b) => a - b);
  assert.ok(times[2] < 150, `median ${times[2].toFixed(1)} ms`);
});

// ---------- big-ring index ----------
test("splitLeg classification matches inArea on a 6,000-vertex ring", () => {
  // A synthetic jagged ring (the data's biggest caution, the vessel-waters band, is simplified now that it is advisory).
  const ring = [];
  for (let i = 0; i < 6000; i++) {
    const t = 2 * Math.PI * i / 6000, r = 0.6 + 0.25 * Math.sin(37 * t) + 0.05 * Math.sin(911 * t);
    ring.push([-122.9 + r * Math.cos(t) * 1.25, 37.85 + r * Math.sin(t)]);
  }
  ring.push(ring[0]);
  const big = { id:"synthetic", severity:"no", outer:[ring], inner:[] };
  assert.ok(big.outer[0].length > 1000);
  const rand = rng(99), P = G.proj(37.7, -122.5);
  let ins = 0;
  for (let k = 0; k < 500; k++) {
    const lon = -123.6 + rand() * 1.4, lat = 36.9 + rand() * 1.9, a = [lon, lat], b = [lon + 1e-5, lat];
    const [x0, y0] = P.xy(a), [x1, y1] = P.xy(b);
    const pcs = G.splitLeg({ i:0, a, b, h0:100, h1:100, lenM:Math.hypot(x1 - x0, y1 - y0), ret:false }, { fed:[big] }, P);
    for (const p of pcs) { const exp = G.inArea(p.mid, big); assert.equal(p.fedIn.includes(big), exp); if (exp) ins++; }
  }
  assert.ok(ins > 0, "some samples inside");
});

// ---------- browser global, cellAt, defaultAlt ----------
test("loads as a browser global without module; cellAt takes the lowest ceiling; defaultAlt", () => {
  const ctx = { window:{} };
  vm.runInNewContext(fs.readFileSync(path.join(ROOT, "app", "route-core.js"), "utf8"), ctx);
  assert.equal(typeof ctx.RouteCore.analyze, "function");
  const A = [0, 0, 1, 1, 300, "X", "D"], B = [1, 0, 2, 1, 100, "X", "D"], Z = [5, 5, 6, 6, 0, "X", "D"];
  assert.equal(G.cellAt([1, 0.5], [A, B]).ceil, 100, "shared edge: lowest wins");
  assert.equal(G.cellAt([0.5, 0.5], [A, B]).ceil, 300);
  assert.equal(G.cellAt([9, 9], [A, B]), null);
  assert.equal(RC.defaultAlt([0.5, 0.5], [A]), 200);
  assert.equal(RC.defaultAlt([0.5, 1.5], [B]), 100);
  assert.equal(RC.defaultAlt([5.5, 5.5], [Z]), 100);
  assert.equal(RC.defaultAlt([9, 9], [A]), 200);
});

// ---------- extra contract checks ----------
test("worst, legsOf, samplePoints, validate, keyOf, statusOf parity", () => {
  assert.equal(RC.worst([]), "yes"); assert.equal(RC.worst(["info", "cond", "yes"]), "cond"); assert.equal(RC.worst(["unk", "no"]), "no");
  const route = R([37.444, -122.161], [[37.446, -122.163, 100], [37.447, -122.16, 200]]);
  const legs = RC.legsOf(route);
  assert.deepEqual(legs.map(l => [l.h0, l.h1, l.ret]), [[100, 100, false], [100, 200, false], [200, 200, true]]);
  const smp = RC.samplePoints(route);
  assert.ok(smp.length <= 100); assert.deepEqual([smp[0].lat, smp[0].lon], route.launch);
  assert.ok(RC.samplePoints(R([37.444, -122.161], [[37.47, -122.161, 100]])).length <= 100);
  const ctx = { counties:MAP.counties, bbox:MAP.meta.bbox };
  assert.equal(RC.validate(route, ctx), null);
  assert.equal(RC.validate(R([37.444, -122.161], [[37.48, -122.161, 100]]), ctx).code, "too-far");
  assert.equal(RC.validate(R([37.444, -122.161], [[37.444, -122.161, 100]]), ctx).code, "too-close");
  assert.equal(RC.validate(R([37.444, -122.161], [[37.446, -122.163, 5]]), ctx).code, "alt");
  assert.equal(RC.validate(R([39.53, -119.81], [[39.531, -119.81, 100]]), ctx).code, "outside"); // Reno: in the NorCal box, not in California
  assert.equal(RC.validate({ ...route, wps:Array(26).fill(route.wps[0]) }, ctx).code, "too-many");
  const k1 = RC.keyOf(route, opts()), k2 = RC.keyOf(route, opts({ permission:{ launch:true, land:false } }));
  assert.notEqual(k1, k2);
  const res = RC.analyze(route, dataFor(route), opts());
  assert.equal(res.key, RC.keyOf(route, res.opts));
  // statusOf mirrors app.js at t = now for every rule (app.js uses the real clock, so compare with now = today).
  const today = new Date();
  const daysSince = d => d ? Math.floor((Date.now() - new Date(d + "T00:00:00")) / 864e5) : Infinity;
  const lastChecked = r => [r.verified_on, r.auto_status === "match" ? r.auto_checked_on : ""].filter(Boolean).sort().pop() || "";
  const closed = (r, d) => { if (!r.closed_dates) return false; const [a, b] = r.closed_dates.split("/"); const md = String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0"); return a <= b ? md >= a && md <= b : md >= a || md <= b; };
  const appStatus = r => { const s = r.takeoff_landing; if (s === "Prohibited" || s === "Not verified") return s; if (r.confidence === "low" || daysSince(lastChecked(r)) > 180) return "Not verified"; if (closed(r, today)) return "Prohibited"; return s; };
  for (const r of Object.values(MAP.rules)) assert.equal(RC.statusOf(r, today, today), appStatus(r), r.id);
});

// ---------- review fixes ----------
test("U27 FAA ceilings are compared above the ground when terrain is known", () => {
  const route = R(ll(0, 0), [[...ll(600, 0), 150]]);
  const cell = [...at(-200, -200), ...at(800, 200), 200, "TST", "D"];
  const n = RC.samplePoints(route).length;
  const flat = RC.analyze(route, synthData({ faa:[cell] }), opts({ terrain:{ elev:Array(n).fill(30) } }));
  assert.equal(rowOf(flat, "ceiling").level, "cond", rowOf(flat, "ceiling").title);
  // Launch on a 100 m hill, ground 30 m below: 150 ft above takeoff is ~380 ft above the ground, over the 200 ft ceiling.
  const downhill = RC.analyze(route, synthData({ faa:[cell] }), opts({ terrain:{ elev:[100, ...Array(n - 1).fill(30)] } }));
  assert.equal(rowOf(downhill, "ceiling").level, "no", rowOf(downhill, "ceiling").title);
  assert.equal(downhill.level, "no");
  assert.ok(downhill.pieces.some(p => p.ic === "no"), "map pieces turn red too");
  // Without terrain the check can't see the slope: still only cond, and the row says ground height wasn't checked.
  const unknown = RC.analyze(route, synthData({ faa:[cell] }), opts());
  assert.equal(rowOf(unknown, "ceiling").level, "cond");
  assert.match(rowOf(unknown, "ceiling").body, /Ground height not checked/);
});

test("U28 a planned time in the past is checked for now", () => {
  const route = R(ll(0, 0), [[...ll(300, 0), 100]]);
  const res = RC.analyze(route, synthData(), opts({ t:new Date(+NOW - 3 * 3600e3) }));
  assert.equal(+res.opts.t, +NOW);
  assert.ok(rowsOf(res, "time").some(r => /planned time has passed/i.test(r.title)));
  assert.equal(rowOf(res, "tfrfeed").level, "yes", "live TFR status counts because the flight is now");
  const future = RC.analyze(route, synthData(), opts({ t:new Date(+NOW + 2 * 3600e3) }));
  assert.ok(!rowsOf(future, "time").some(r => /passed/.test(r.title)));
});

test("U29 weather with a missing gust value is unknown, not calm", () => {
  const route = R(ll(0, 0), [[...ll(300, 0), 100]]);
  const res = RC.analyze(route, synthData(), opts({ weather:{ wind:5, gust:null, rain:0 } }));
  assert.equal(rowOf(res, "weather").level, "unk");
});

test("U33 next to a non-towered airport (Half Moon Bay, no FAA grid): ceiling is an advisory, not a no", () => {
  const route = R([37.500, -122.495], [[37.503, -122.493, 100]]);
  const data = dataFor(route, { uncontrolledAirports:MAP.uncontrolled_airports });
  assert.equal(data.faa.filter(c => G.cellAt([-122.495, 37.5], [c])).length, 0, "no FAA cell at the launch");
  const c = rowOf(RC.analyze(route, data, opts()), "ceiling");
  assert.equal(c.level, "cond");
  assert.match(c.title, /Uncontrolled airspace, [\d.]+ mi from Half Moon Bay Airport \(HAF\)/);
  assert.match(c.body, /no LAANC needed/);
  // Same route without the airport list: the old answer.
  assert.equal(rowOf(RC.analyze(route, dataFor(route), opts()), "ceiling").level, "yes");
});

test("U34 launch on a non-towered airport (HAF runway): launch row is a no unless permission is stated", () => {
  const route = R([37.5136, -122.5011], [[37.5100, -122.4990, 100]]);
  const data = dataFor(route, { uncontrolledAirports:MAP.uncontrolled_airports });
  const res = RC.analyze(route, data, opts());
  assert.equal(rowOf(res, "launch").level, "no");
  assert.match(rowOf(res, "launch").title, /airport property/);
  assert.equal(rowOf(RC.analyze(route, data, opts({ permission:{ launch:true, land:false } })), "launch").level, "yes");
});

test("U35 compact auto rules in map-data.js expand to full Not verified rules (never safe)", () => {
  const autos = Object.values(MAP.rules).filter(r => r.auto === "yes" && r.id !== "airport-property");
  assert.ok(autos.length > 50);
  for (const r of autos) {
    assert.equal(r.takeoff_landing, "Not verified", r.id);
    assert.equal(r.overflight, "Not verified", r.id);
    assert.equal(RC.statusOf(r, NOW, NOW), "Not verified", r.id);
    assert.ok(r.landowner, r.id);
  }
  assert.equal(MAP.rules.wilderness.takeoff_landing, "Prohibited");
  assert.ok(MAP.rules.wilderness.source_url && MAP.rules.wilderness.verified_on);
});

test("U36 shared big shapes load with their tiles; a launch in designated Wilderness is a no", () => {
  const wildTile = Object.keys(MAP.meta.tiles).find(k => RC.decodeTile(JSON.parse(fs.readFileSync(path.join(ROOT, "app", "tiles", `${k}.json`), "utf8")))
    .areas.some(a => a.kind === "wilderness"));
  assert.ok(wildTile, "a tile with a Wilderness overlay");
  const w = RC.decodeTile(JSON.parse(fs.readFileSync(path.join(ROOT, "app", "tiles", `${wildTile}.json`), "utf8"))).areas.find(a => a.kind === "wilderness");
  const [lon, lat] = w.pt, route = R([lat, lon], [[lat + 0.0005, lon, 100]]);
  const res = RC.analyze(route, dataFor(route), opts());
  assert.equal(rowOf(res, "launch").level, "no");
  const withShapes = Object.keys(MAP.meta.tiles).filter(k => (JSON.parse(fs.readFileSync(path.join(ROOT, "app", "tiles", `${k}.json`), "utf8")).shapes || []).length);
  for (const k of withShapes) {
    const { areas } = loadTiles([k]);
    for (const id of tileCache.get(k).shapes) assert.ok(areas.some(a => a.id === id), `${k} brings in shape ${id}`);
  }
});

// ---------- wave-1 agency rules (real rows from data/rules.csv on synthetic land) ----------
function sheetRules() {
  const text = fs.readFileSync(path.join(ROOT, "data", "rules.csv"), "utf8"), rows = [];
  let row = [], cur = "", q = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (q) { if (c === '"' && text[i + 1] === '"') { cur += '"'; i++; } else if (c === '"') q = false; else cur += c; }
    else if (c === '"') q = true;
    else if (c === ",") { row.push(cur); cur = ""; }
    else if (c === "\n" || c === "\r") { if (c === "\r" && text[i + 1] === "\n") i++; row.push(cur); rows.push(row); row = []; cur = ""; }
    else cur += c;
  }
  if (cur || row.length) { row.push(cur); rows.push(row); }
  const [head, ...body] = rows.filter(r => r.length > 1);
  return Object.fromEntries(body.map(r => { const o = Object.fromEntries(head.map((h, i) => [h, r[i] ?? ""])); return [o.id, o]; }));
}
const SHEET = sheetRules();
const landArea = (id, rule, ring, kind = "park") => ({ id, name:id, rule, kind, owner:"", outer:[ring], inner:[], pt:centroid(ring) });
const RECENT = new Date("2026-12-10T19:00:00Z");

test("U37 Wilderness overlay always wins over the Forest Service 'Permitted' outside-Wilderness rule", () => {
  const usfs = SHEET["usfs-norcal"], wild = SHEET["wilderness"];
  assert.ok(usfs && wild, "usfs-norcal and wilderness rows exist");
  assert.equal(usfs.takeoff_landing, "Permitted");
  assert.equal(wild.takeoff_landing, "Prohibited");
  const rules = { "usfs-norcal":usfs, wilderness:wild };
  const forest = landArea("nf", "usfs-norcal", square(0, 0, 3000)), wa = landArea("wa", "wilderness", square(500, 0, 400), "wilderness");
  const t = { now:RECENT, t:RECENT };
  // Launch inside the Wilderness (inside the forest too): a no, whichever order the areas come in.
  for (const areas of [[forest, wa], [wa, forest]]) {
    const res = RC.analyze(R(ll(500, 0), [[...ll(520, 0), 100]]), synthData({ rules, areas }), opts(t));
    assert.equal(rowOf(res, "launch").level, "no", "launch in Wilderness");
    assert.notEqual(res.level, "yes");
  }
  // Outside the Wilderness, the forest rule decides (and is not a "no").
  const out = RC.analyze(R(ll(-2000, 0), [[...ll(-1980, 0), 100]]), synthData({ rules, areas:[forest, wa] }), opts(t));
  assert.notEqual(rowOf(out, "launch").level, "no");
  // A route that lands in the Wilderness is a no for the landing.
  const land = RC.analyze(R(ll(-2000, 0), [[...ll(-1500, 0), 100]], ll(500, 0)), synthData({ rules, areas:[forest, wa] }), opts(t));
  assert.equal(rowOf(land, "landing").level, "no");
});

test("U38 nps-norcal: overflight 'Not restricted' never makes a launch on NPS land allowed", () => {
  const nps = SHEET["nps-norcal"];
  assert.ok(nps, "nps-norcal row exists");
  assert.equal(nps.takeoff_landing, "Prohibited");
  const rules = { "nps-norcal":nps }, park = landArea("np", "nps-norcal", square(0, 0, 1000));
  const t = { now:RECENT, t:RECENT };
  const inside = RC.analyze(R(ll(0, 0), [[...ll(50, 0), 100]]), synthData({ rules, areas:[park] }), opts(t));
  assert.equal(rowOf(inside, "launch").level, "no");
  assert.equal(inside.level, "no");
  assert.equal(RC.statusOf(nps, RECENT, RECENT), "Prohibited");
  // Launch outside, fly over the park and come back: no launch/landing "no" from NPS, and the answer is never a plain
  // "yes" for the NPS land itself (only the fly-over display uses the overflight value).
  const over = RC.analyze(R(ll(-1500, 0), [[...ll(1500, 0), 100]]), synthData({ rules, areas:[park] }), opts(t));
  assert.notEqual(rowOf(over, "launch").level, "no");
});

test("U39 FAA airport points expand to a 1 km stand-in on load and still give the uncontrolled-airport advisory", () => {
  const faaApts = (MAP.uncontrolled_airports || []).filter(a => a.pt);
  if (!faaApts.length) return; // Bay-only build: every advisory airport has an OSM outline
  for (const a of faaApts) {
    assert.equal(a.outer[a.outer.length - 1].length, 25, a.name);  // the circle is the last ring (after an OSM outline, if any)
    assert.ok(a.bbox[0] < a.pt[0] && a.pt[0] < a.bbox[2] && a.bbox[1] < a.pt[1] && a.pt[1] < a.bbox[3], a.name);
  }
  // A launch 1.5 km east of an FAA-point airport (outside the 1 km stand-in, inside the 3 km advisory) with no grid cell.
  for (const a of faaApts.slice(0, 40)) {
    const lat = a.pt[1], lon = a.pt[0] + 1500 / (111320 * Math.cos(lat * Math.PI / 180));
    const route = R([lat, lon], [[lat + 0.0005, lon, 100]]);
    const data = dataFor(route, { uncontrolledAirports:MAP.uncontrolled_airports });
    if (data.faa.some(c => G.cellAt([lon, lat], [c]))) continue;
    const c = rowOf(RC.analyze(route, data, opts()), "ceiling");
    assert.equal(c.level, "cond", a.name);
    assert.match(c.title, /Uncontrolled airspace/);
    return;
  }
  assert.fail("no FAA-point airport without a grid cell nearby to test");
});

test("U40 wave 2: one Reclamation row (statewide since activation), still Not verified for takeoff; Gold Fields 'permit' only where verified", () => {
  const v2 = SHEET["usbr-general-v2"];
  assert.ok(v2 && !SHEET["usbr-general"] && !SHEET["usbr-norcal"], "usbr-general-v2 replaces both older rows");
  assert.equal(v2.scope, "ca"); // statewide activation: the only Reclamation row, so all 58 counties
  assert.equal(v2.takeoff_landing, "Not verified");
  assert.equal(RC.statusOf(v2, RECENT, RECENT), "Not verified");
  // (Wave 3 retired sp-gold-fields-district and sp-sierra-district for their -v2 rows: see U43.)
  for (const id of ["county-monterey-parks-v2", "county-shasta-parks", "county-humboldt-parks"]) assert.ok(!SHEET[id], `${id} (no source) not merged`);
});

test("U43 wave 3 (as updated by wave 4): district rows replace the old ones; UC is unit-scoped; Not verified rows never widen to '*'", () => {
  for (const id of ["sp-sierra-district", "sp-gold-fields-district", "sp-sonoma-mendocino-coast-district", "sp-north-coast-redwoods-district", "sp-gold-fields-south-yuba"])
    assert.ok(!SHEET[id], `${id} retired`);
  const units = id => SHEET[id].unit_match.split("|").map(s => s.trim());
  const sierra = SHEET["sp-sierra-district-v3"];
  assert.equal(sierra.takeoff_landing, "Prohibited");
  for (const u of ["Empire Mine State Historic Park", "South Yuba River State Park", "Malakoff Diggins State Historic Park", "Ed Z'Berg Sugar Pine Point State Park", "Plumas-Eureka State Park"])
    assert.ok(units("sp-sierra-district-v3").includes(u), u);
  const gf = SHEET["sp-gold-fields-district-v2"];
  assert.equal(gf.takeoff_landing, "Not verified");
  assert.equal(gf.agency_match, "California Department of Parks and Recreation", "a Not verified unit row must not replace other holders' rules");
  assert.ok(!units("sp-gold-fields-district-v2").includes("Empire Mine State Historic Park"));
  assert.equal(SHEET["slc-mono-lake-tufa"].unit_match.trim(), "Mono Lake Tufa State Reserve");
  assert.match(SHEET["dwr-norcal"].flags, /Delta Stewardship Council/);
  const sm = units("sp-sonoma-mendocino-coast-district-v4");
  assert.ok(!sm.includes("Sonoma Coast State Park") && !sm.includes("Armstrong Redwoods State Natural Reserve") && sm.includes("Point Cabrillo Light Station"));
});

test("U45 wave 4: v3/v2 rows replace v2/v1; UC is still unit-scoped; Forest Service quote re-verified", () => {
  for (const id of ["sp-sonoma-mendocino-coast-district-v2", "sp-north-coast-redwoods-district-v2", "sp-sierra-district-v2", "sp-diablo-range-district", "sp-monterey-district-v2", "uc-nature-reserves-norcal",
                    "sp-sonoma-mendocino-coast-district-v3", "sp-north-coast-redwoods-district-v3", "sp-diablo-range-district-v2", "sp-monterey-district-v3"])
    assert.ok(!SHEET[id], `${id} retired`);
  const units = id => SHEET[id].unit_match.split("|").map(s => s.trim()).filter(Boolean);
  // SoCal wave 1: v3 replaces v2 (same UCOP policy, adds the SoCal NRS units and Eagle Lake); still named units only.
  assert.ok(!SHEET["uc-nature-reserves-norcal-v2"], "uc v2 retired");
  const uc = SHEET["uc-nature-reserves-norcal-v3"];
  assert.equal(uc.takeoff_landing, "Permit needed");
  assert.equal(units("uc-nature-reserves-norcal-v3").length, 28, "the 28 named NRS units, not all UC land");
  for (const u of ["Merced Vernal Pools and Grassland Reserve", "Hastings Natural History Reserve"]) assert.ok(units("uc-nature-reserves-norcal-v3").includes(u), u);
  assert.ok(!units("uc-nature-reserves-norcal-v3").includes("Sierra Foothill Research & Extension Center"));
  assert.ok(units("sp-diablo-range-district-v3").includes("Delta Meadows Park Property"));
  assert.ok(units("sp-monterey-district-v4").includes("Fort Ord Dunes State Park"));
  // NCRD: the district text bans drones "without permission and an approved permit" -> Permit needed (a permit path exists).
  assert.equal(SHEET["sp-north-coast-redwoods-district-v4"].takeoff_landing, "Permit needed");
  assert.equal(SHEET["sp-deer-creek-hills"].agency_match, "*");
  assert.equal(SHEET["sp-deer-creek-hills"].takeoff_landing, "Not verified");
  for (const id of ["sac-city-parks", "city-chico-parks", "city-santa-cruz-parks-v2"]) assert.equal(SHEET[id].takeoff_landing, "Not verified", id);
  const fs = SHEET["usfs-norcal"];
  assert.equal(fs.verified_on, "2026-12-04");
  assert.match(fs.flags, /still cites superseded §336; recreational flying now under 49 U\.S\.C\. 44809/);
  assert.match(fs.quote, /Section 336 of Public Law 112-95/);
  assert.match(SHEET["wilderness"].overflight_note, /Do not fly over congressionally designated wilderness/);
  assert.equal(SHEET["wilderness"].overflight, "Not verified", "the USFS line is guidance, not a rule: overflight answer unchanged");
});

test("U46 wave 5: one live version per district row; special-event text is not a rule; neutral tribal wording", () => {
  const ids = Object.keys(SHEET);
  const base = id => id.replace(/-v\d+$/, "");
  const live = {};
  for (const id of ids.filter(i => /^sp-.*-district(-v\d+)?$/.test(i))) (live[base(id)] = live[base(id)] || []).push(id);
  // Versions of one district row may both be live only if they cover different units (e.g. sp-monterey-district: Big Sur units).
  for (const [b, v] of Object.entries(live)) {
    const seen = new Map();
    for (const id of v) for (const u of SHEET[id].unit_match.split("|").map(x => x.trim()).filter(Boolean)) {
      assert.ok(!seen.has(u), `${b}: ${u} in both ${seen.get(u)} and ${id}`);
      seen.set(u, id);
    }
  }
  for (const id of ["sp-santa-cruz-district", "sp-santa-cruz-district-v2", "sp-santa-cruz-district-v3", "sp-capital-district", "city-santa-cruz-parks"]) assert.ok(!SHEET[id], `${id} retired`);
  // Santa Cruz District: the special-event text (v2, Not verified) is replaced by the district order itself (v3), and
  // v3 by v4 (freshness 3b, 2026-12-08: same ban, the page now names the park). The order's PDF is still unreadable.
  const sc = SHEET["sp-santa-cruz-district-v4"];
  assert.equal(sc.takeoff_landing, "Prohibited");
  assert.equal(sc.section_cite, "Santa Cruz District Superintendent's Order No. 715-001-17 (2017)");
  assert.match(sc.source_url, /^https:\/\/www\.parks\.ca\.gov\//);
  assert.match(sc.flags, /^Unit pages checked 2026-12-08: 8 state the ban directly; 5 are silent/);  // freshness 3c evidence split
  assert.match(sc.flags, /Replaces sp-santa-cruz-district-v3/);
  assert.match(sc.flags, /PDF is a scan with no extractable text/);
  assert.ok(!sc.unit_match.includes("Castle Rock State Park") && !sc.unit_match.includes("Sunset State Beach"), "units with their own rows keep them");
  assert.ok(!sc.unit_match.includes("Thornton State Beach"), "not on the district page");
  assert.equal(SHEET["sp-seacliff"].takeoff_landing, "Permitted", "the order's Seacliff field exception stays a spot row");
  assert.equal(SHEET["sp-capital-district-v2"].agency_match, "California Department of Parks and Recreation");
  const h = SHEET["hoopa-valley-tribe"];
  assert.equal(h.takeoff_landing, "Not verified");
  assert.match(h.flags, /^Tribal code not found to address UAS.*Contact the Tribe/);
  assert.equal(h.quote, "");
  assert.match(SHEET["city-modesto-parks"].quote, /model airplanes/);
  assert.equal(SHEET["sp-bay-area-district"].unit_match.trim(), "Sonoma State Historic Park");
});

test("U46 freshness wave 1: a medium-confidence Prohibited row still reads Prohibited (Tomales Bay on the district order)", () => {
  const t = MAP.rules["sp-tomales-bay-v2"];
  assert.ok(t && !MAP.rules["sp-tomales-bay"], "v2 replaces v1");
  assert.equal(t.confidence, "medium");
  assert.ok(RC.CONFIDENT.has("medium"));
  assert.equal(RC.statusOf(t, NOW, NOW), "Prohibited");
  // Overflight downgrades accepted as stricter (Not verified is never a yes): Henry Coe, SF Golden Gate Park.
  for (const id of ["sp-henry-coe-v2", "sf-ggp-v2"]) assert.equal(RC.overStatusOf(MAP.rules[id], NOW, NOW), "Not verified", id);
});

test("U45 overflight is most-restrictive too: an owner's winning rule with no fly-over answer takes the manager's order-based one", () => {
  const O = Object.values(MAP.rules).filter(r => r.over_from);
  assert.ok(O.length > 0);
  for (const r of O) {
    const b = MAP.rules[r.derived_from], m = SHEET[r.over_from];
    assert.ok(b && m, r.id);
    assert.ok(!r.managed_by, `${r.id}: not worded as a managing agency's takeoff rule`);
    // Takeoff, sources and dates are the owner's; only flying over changes, and only from Not verified to stricter.
    for (const k of ["takeoff_landing", "source_url", "quote", "section_cite", "verified_on", "confidence", "landowner"]) assert.equal(r[k], b[k], `${r.id} ${k}`);
    assert.equal(RC.statusOf(r, NOW, NOW), RC.statusOf(b, NOW, NOW), r.id);
    assert.equal(b.overflight, "Not verified", r.id);
    assert.ok(["Prohibited", "Permit needed"].includes(r.overflight), r.id);
    assert.equal(r.overflight, m.overflight, r.id);
    assert.ok(m.source_url && ["high", "medium"].includes(m.confidence), `${r.id}: manager rule cited and confident`);
    assert.ok(!/FAQ|brochure|citing|not (loaded|read|given)|web page/i.test(m.section_cite), `${r.id}: manager rule is order-based`);
    assert.ok(r.flags.startsWith("Flying over:"), r.id);
  }
  // Goleta Slough Ecological Reserve: the city's ban on takeoff, CDFW's permit rule (14 CCR 550(aa)) for flying over.
  const g = MAP.rules["city-santa-barbara-parks-ovr-california-department-of-fish-and-wildlife"];
  assert.ok(g, "Goleta copy shipped");
  assert.equal(RC.statusOf(g, NOW, NOW), "Prohibited");
  assert.equal(RC.overStatusOf(g, NOW, NOW), "Permit needed");
});

test("U44 managing-agency copies expand to the full base rule, are never a yes, and say when the owner's rule is not verified", () => {
  const D = Object.values(MAP.rules).filter(r => r.derived_from && !r.over_from);  // overflight-only copies: U45
  assert.ok(D.length > 0);
  for (const r of D) {
    const b = MAP.rules[r.derived_from];
    assert.ok(b, `${r.id}: base rule shipped`);
    assert.ok(["Prohibited", "Permit needed"].includes(r.takeoff_landing), r.id);
    assert.ok(["Prohibited", "Permit needed", "Not verified"].includes(r.overflight), r.id);
    assert.equal(r.source_url, b.source_url); assert.equal(r.quote, b.quote); assert.equal(r.verified_on, b.verified_on);
    assert.ok(!("flags_pre" in r) && r.flags.endsWith(b.flags || ""), r.id);
    assert.match(r.jurisdiction_type, /Rule of the managing agency \(.+\), applied because it operates this land/);
    if (r.owner_rule && r.owner_status === "Permitted") {
      // Strict most-restrictive (2026-12-06): an operator's order-based ban over an owner's Permitted, naming both sources.
      assert.equal(SHEET[r.owner_rule].takeoff_landing, "Permitted", r.id);
      assert.equal(r.takeoff_landing, "Prohibited", r.id); assert.ok(r.owner_cite, `${r.id}: owner's source named`);
      assert.match(r.jurisdiction_type, /^Owner's own rule: allowed\. /);
      assert.ok(!/FAQ|brochure|citing|not (loaded|read|given)/i.test(b.section_cite), `${r.id}: operator's ban is order-based`);
    } else if (r.owner_rule && r.owner_status === "Permit needed") {
      // SoCal wave 3: over an owner's Permit needed, only the manager's (cited) ban applies: strictly stricter.
      assert.equal(SHEET[r.owner_rule].takeoff_landing, "Permit needed", r.id);
      assert.equal(r.takeoff_landing, "Prohibited", `${r.id}: only a ban overrides an owner's Permit needed`);
      assert.match(r.jurisdiction_type, /^Owner's own rule: permit needed\. /);
    } else if (r.owner_rule) {
      assert.equal(SHEET[r.owner_rule].takeoff_landing, "Not verified", `${r.id}: only over an owner's Not verified`);
      assert.match(r.jurisdiction_type, /^Owner's own rule: not verified\. /);
      assert.ok(!/FAQ|brochure|citing|not (loaded|read|given)/i.test(b.section_cite), `${r.id}: manager rule is order-based`);
      const rank = { "Prohibited":2, "Permit needed":1 };
      assert.ok((rank[r.overflight] || 0) >= (rank[SHEET[r.owner_rule].overflight] || 0), `${r.id}: never weaker than the owner's own overflight answer`);
    }
  }
});

test("U42 whyUnknown gives the specific reason and never implies allowed", () => {
  const ar = MAP.meta.agency_rules || {};
  const auto = Object.values(MAP.rules).find(r => r.auto === "yes" && !ar[r.landowner]);
  assert.match(RC.whyUnknown(auto, { owner:auto.landowner }, ar), /haven't researched .*drone rule yet/);
  // An agency with a Bay-only researched rule, on land outside the Bay (auto rule): says where it was researched.
  const fake = { id:"auto-x", auto:"yes", landowner:"Some Agency" };
  assert.match(RC.whyUnknown(fake, { owner:"Some Agency" }, { "Some Agency":[["x-bay", "the nine Bay Area counties"]] }),
    /researched Some Agency's drone rule for the nine Bay Area counties, but not for this county/);
  assert.match(RC.whyUnknown({ id:"p", takeoff_landing:"Permitted", confidence:"low" }, null, ar), /weak/);
  assert.match(RC.whyUnknown({ id:"q", takeoff_landing:"Permitted", confidence:"high", verified_on:"2025-01-01" }, null, ar), /re-check/);
  assert.match(RC.whyUnknown({ id:"c", takeoff_landing:"Not verified", source_url:"https://x", section_cite:"Code 1.2", verified_on:"2026-12-04" }, null, ar),
    /We read Code 1\.2 \(2026-12-04\), and it doesn't settle/);
  for (const r of Object.values(MAP.rules)) assert.doesNotMatch(RC.whyUnknown(r, null, ar), /\b(is|are) (allowed|permitted|ok|okay|safe)\b|you can (fly|launch)|safe to/i);
});

test("U41 tile v2 decodes to the same areas as the Python decoder; v1 tiles pass through", () => {
  const k = Object.keys(MAP.meta.tiles)[0], raw = JSON.parse(fs.readFileSync(path.join(ROOT, "app", "tiles", `${k}.json`), "utf8"));
  assert.equal(raw.v, 2);
  const t = RC.decodeTile(raw);
  assert.equal(t.areas.length, raw.a.length);
  for (const a of t.areas) {
    assert.ok(a.id && a.rule && a.outer.length && Array.isArray(a.inner), a.id);
    assert.ok(MAP.rules[a.rule], `rule ${a.rule} for ${a.id}`);
    if (a.id.startsWith("cpad-")) assert.ok(a.geom_source.startsWith("CPAD holding ") || a.geom_source.length, a.id);
  }
  const v1 = { areas:[{ id:"x", rule:"r", outer:[[[0, 0], [1, 0], [1, 1], [0, 0]]], inner:[] }], faa:[] };
  assert.equal(RC.decodeTile(v1), v1);
});

// ---------- safety review 2026-12-05 (docs/reviews/safety-2026-12-05.md): one regression per finding, at its repro point ----------
const DEC5 = new Date("2026-12-05T20:00:00Z");
function answerAt(lat, lon, t = DEC5) {
  const { areas } = loadTiles(RC.requiredTiles(R([lat, lon], []), MAP.meta));
  const hits = areas.filter(a => G.inArea([lon, lat], a));
  const top = hits.length ? RC.decide(hits, MAP.rules, t, t) : null;
  return { hits, top, rule:top ? top.rule : "", st:top ? RC.statusOf(MAP.rules[top.rule], t, t) : "Not verified" };
}

test("SR1/SR10 a launch site never overrides another landowner's stricter land (OSA Coyote Valley over City of San Jose)", () => {
  for (const [lat, lon] of [[37.21339, -121.74654], [37.20320, -121.73677]]) {
    const a = answerAt(lat, lon);
    assert.equal(a.st, "Prohibited", `${lat},${lon}: ${a.rule}`);
    assert.ok(!a.hits.some(h => h.kind === "launch_site" && h.rule === "osa-coyote-valley"), "OSA is an agency row, not a 2 km circle");
  }
  // Unit level: a Permit-needed site from owner A plus a Prohibited park from owner B -> the park.
  const rules = { site:{ takeoff_landing:"Permit needed", confidence:"high", verified_on:"2026-12-01" }, park:{ takeoff_landing:"Prohibited", confidence:"high", verified_on:"2026-12-01" } };
  const sq = [[[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]]];
  const site = { id:"s", kind:"launch_site", rule:"site", owner:"A", outer:sq, inner:[] }, park = { id:"p", kind:"park", rule:"park", owner:"B", outer:sq, inner:[] };
  assert.equal(RC.decide([site, park], rules, DEC5, DEC5).id, "p");
  assert.equal(RC.decide([site, { ...park, owner:"A" }], rules, DEC5, DEC5).id, "s", "inside its own landowner's land the site is the exception");
  assert.equal(RC.decide([{ ...site, owner:"" }, { ...park, owner:"" }], rules, DEC5, DEC5).id, "p", "an unstated owner never overrides");
});

test("SR2 an expired spot never hides the stricter area underneath (Fort Funston after 180 days)", () => {
  assert.equal(answerAt(37.71615, -122.50503, DEC5).st, "Permitted", "still the designated exception while current");
  // The spot and the GGNRA ban were re-verified together (freshness wave 1), so age the spot alone: verified 200 days
  // before the ban, at a time when the ban is still current, the expired spot must not hide it.
  const spot = Object.keys(MAP.rules).find(k => /^ggnra-fort-funston/.test(k) && MAP.rules[k].spot === "yes");
  const saved = { ...MAP.rules[spot] };
  try {
    Object.assign(MAP.rules[spot], { verified_on:"2026-05-20", auto_checked_on:"", auto_status:"" });
    const later = answerAt(37.71615, -122.50503, new Date("2026-12-10T20:00:00Z"));
    assert.equal(later.st, "Prohibited", later.rule);
  } finally { MAP.rules[spot] = saved; }
});

test("SR3 route mode: a Permitted rule's condition makes the launch conditional and is shown", () => {
  const route = R([36.25779, -121.79671], [[36.25829, -121.79671, 100]]);
  const res = RC.analyze(route, dataFor(route, { tfr:{ ok:true, fetchedAt:DEC5, area:[-125, 32, -114, 42] } }), opts({ now:DEC5, t:DEC5 }));
  const row = rowOf(res, "launch");
  assert.equal(res.launch.r.id, "usfs-socal");
  assert.equal(row.level, "cond");
  assert.match(row.body, /closure orders/);
});

test("SR5/SR16 statusOf: empty or misspelt status, blank confidence and malformed dates are Not verified", () => {
  const ok = { takeoff_landing:"Permitted", confidence:"high", verified_on:"2026-12-01" };
  assert.equal(RC.statusOf(ok, DEC5, DEC5), "Permitted");
  for (const r of [{ ...ok, takeoff_landing:"" }, { ...ok, takeoff_landing:"Permited" }, { ...ok, takeoff_landing:"permitted" },
                   { ...ok, confidence:"" }, { ...ok, confidence:undefined }, { ...ok, verified_on:"10/29/2020" }, { ...ok, verified_on:"2026-11-5" }])
    assert.equal(RC.statusOf(r, DEC5, DEC5), "Not verified", JSON.stringify(r));
  assert.equal(RC.statusOf({ ...ok, takeoff_landing:"Prohibited", confidence:"" }, DEC5, DEC5), "Prohibited", "a ban never weakens");
  const app = fs.readFileSync(path.join(ROOT, "app", "app.js"), "utf8");
  assert.match(app, /const statusOf = r => RouteCore\.statusOf\(r\);/, "point mode uses the guarded statusOf");
  assert.match(app, /const decide = hits => RouteCore\.decide\(hits, MAP\.rules\);/);
});

test("SR6 BLM-managed parts of shared Wildernesses keep the federal No (Domeland, Santa Rosa, Kiavah, Inyo Mountains)", () => {
  for (const [lat, lon] of [[35.90011, -118.06691], [33.51041, -116.23796], [35.65317, -118.25170], [36.74623, -117.94239]]) {
    const a = answerAt(lat, lon);
    assert.equal(a.st, "Prohibited", `${lat},${lon}: ${a.rule}`);
    assert.ok(a.hits.some(h => h.kind === "wilderness"), `${lat},${lon} has a Wilderness area`);
  }
});

test("SR7 a spot row's unit_match never claims the whole unit (Hillcrest Community Park follows Concord's ban)", () => {
  for (const [lat, lon] of [[37.99713, -122.04547], [37.99819, -122.04804]]) {
    const a = answerAt(lat, lon);
    assert.equal(a.rule, "concord-parks"); assert.equal(a.st, "Prohibited");
  }
});

test("SR8/SR9 NPS pieces in the Bay and Midpen preserves in Santa Cruz County no longer fall to auto Not verified", () => {
  for (const [lat, lon] of [[37.80498, -122.45589], [37.82658, -122.42286], [37.80592, -122.42871], [37.79108, -122.48405], [37.62055, -122.49594]]) {
    const a = answerAt(lat, lon);
    assert.ok(!a.rule.startsWith("auto-"), `${lat},${lon}: ${a.rule}`); assert.equal(a.st, "Prohibited", `${lat},${lon}`);
  }
  for (const [lat, lon] of [[37.26374, -122.14579], [37.16484, -122.01967], [37.08925, -121.85935]]) {
    const a = answerAt(lat, lon);
    assert.ok(/^midpen-/.test(a.rule), `${lat},${lon}: ${a.rule}`); assert.equal(a.st, "Prohibited");
  }
});

test("SR11/SR14/SR15 spot circles stay on their designated field (EBRC vs Brushy Peak, Paramount address, Seacliff)", () => {
  assert.equal(answerAt(37.72340, -121.70555).st, "Prohibited", "Brushy Peak (EBRPD) is not the club's land");
  assert.equal(answerAt(37.72313, -121.704019).rule, "ebrc-livermore", "the field itself still answers");
  for (const [lat, lon] of [[34.1155, -118.75614], [34.11325, -118.75614], [34.1140, -118.75614], [34.1160, -118.7580]])
    assert.equal(answerAt(lat, lon).st, "Prohibited", `Paramount ${lat},${lon}: no circle until the loop is located`);
  assert.equal(answerAt(36.96854, -121.90720).st, "Prohibited", "170 m from the Seacliff field is the park's ban");
  assert.equal(answerAt(36.9680, -121.9090).st, "Permitted", "the Seacliff field itself");
  assert.ok(!MAP.spots.includes("nps-samo-paramount-ranch") && !MAP.spots.includes("osa-coyote-valley"), "only mapped fields are offered as places to fly");
});

test("SR12/SR13 usace-norcal is Prohibited like the Bay row; sd-city-parks (gliders only) is Not verified", () => {
  for (const [lat, lon] of [[34.13025, -117.94716], [34.03243, -118.05849]]) assert.equal(answerAt(lat, lon).st, "Prohibited", `${lat},${lon}`);
  assert.equal(RC.statusOf(MAP.rules["usace-norcal"], DEC5, DEC5), RC.statusOf(MAP.rules["usace-general"], DEC5, DEC5));
  assert.equal(answerAt(32.7842, -117.0483).st, "Not verified");
});

test("SR5b check dates: a partial ISO date or a future date never counts as fresh (verifier follow-up to #38)", () => {
  const today = new Date(), iso = d => d.toISOString().slice(0, 10);
  const ok = { takeoff_landing:"Permitted", confidence:"high", verified_on:iso(new Date(+today - 5 * 864e5)) };
  assert.equal(RC.statusOf(ok, today, today), "Permitted");
  for (const v of ["2026-12", "2026-12-1", "2026/12/01", iso(new Date(+today + 30 * 864e5))])
    assert.equal(RC.statusOf({ ...ok, verified_on:v }, today, today), "Not verified", v);
  assert.equal(RC.statusOf({ ...ok, auto_status:"match", auto_checked_on:iso(new Date(+today + 30 * 864e5)) }, today, today), "Not verified", "future auto check");
  assert.equal(RC.overStatusOf({ overflight:"Not restricted", confidence:"high", verified_on:"2026-12" }, today, today), "Not verified");
});

test("SW3 SoCal wave 3 reviewer cases: usfs-r5 left out, Poway emergency ban not a flat No, Day Canyon disputed -> Not verified", () => {
  // 1. usfs-r5 (agency-wide Permitted statewide) would have loosened the Forest Service holdings still on auto: not merged.
  assert.ok(!MAP.rules["usfs-r5"], "usfs-r5 dropped"); assert.ok(MAP.rules["usfs-socal"] && MAP.rules["usfs-norcal"], "the two forest rows stay");
  assert.equal(answerAt(34.175048, -117.556544).rule, "usfs-socal", "San Bernardino NF unchanged, closure condition kept");
  // 2. Poway: the drone ban applies only in designated quadrants during an emergency response -> Not verified, never a yes.
  const pw = answerAt(32.953945714285716, -117.08066714285714);
  assert.equal(pw.rule, "city-poway-parks"); assert.equal(pw.st, "Not verified");
  assert.match(MAP.rules["city-poway-parks"].flags, /emergency response/);
  // 3. Day Canyon Preserve: ownership disputed, no verified rule either side -> Not verified (no row; automatic answer).
  const dc = answerAt(34.18226, -117.53403800000001);
  assert.equal(dc.st, "Not verified"); assert.ok(!MAP.rules["usfs-day-canyon-preserve"]);
});

test("SW3 a managing agency's cited ban beats the owner's weaker Permit needed (LA County Flood Control land run by County Parks)", () => {
  const a = answerAt(33.962896, -118.4547135);
  assert.match(a.rule, /^mgr-county-los-angeles-parks-los-angeles-county-flood-control-district-pn$/);
  assert.equal(a.st, "Prohibited");
  const r = MAP.rules[a.rule];
  assert.equal(r.owner_status, "Permit needed"); assert.equal(r.owner_rule, "la-county-flood-control");
});

test("SW3 conditional permissions stay on the units their ordinance names (Rancho Simi open space, Chino Hills parks)", () => {
  const rs = answerAt(34.2958675, -118.81441);
  assert.equal(rs.rule, "rancho-simi-rpd"); assert.equal(rs.st, "Permitted"); assert.match(MAP.rules["rancho-simi-rpd"].condition, /open space/);
  for (const u of ["Chino Hills Community Park", "Grand Avenue Park", "Veterans Park", "English Springs Park", "McCoy Equestrian Center", "Chino Hills Open Space"])
    assert.ok(!SHEET["city-chino-hills-parks"].unit_match.split("|").map(s => s.trim()).includes(u), u);
  assert.equal(RC.statusOf(MAP.rules["blm-socal-v2"], DEC5, DEC5), "Not verified"); assert.ok(!MAP.rules["blm-socal"]);
});
