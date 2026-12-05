/* RouteCore: pure route checks, link codec and exports for route mode.
   No DOM, Leaflet, fetch, storage or clock: `now` is always passed in (opts.now).
   Browser: window.RouteCore. Node: module.exports. Contract: docs/route-spec.json (core_api, checks, verdict_precedence).
   Coordinates: routes use [lat, lon]; data, legs and geometry use [lon, lat] (like app.js and the tile JSON). */
(function (root) {
  "use strict";

  // ---------- constants ----------
  const VERSION = 1;
  const LIMITS = { MAX_WPS:25, MAX_FROM_LAUNCH_M:3000, MIN_SEP_M:2, ALT_MIN:10, ALT_MAX:400, ALT_STEP:10, URL_MAX:900 };
  const BUF = { EDGE_M:40, FED_HARD_M:15, FED_NEAR_M:100, CELL_M:10, STADIUM_M:100, TILE_M:100, VLOS_WARN_M:400, VLOS_FAR_M:800,
                LONG_MIN:20, TFR_SOON_H:6, TFR_FRESH_MIN:30, TERRAIN_LOW_FT:50,
                APT_ADV_M:3000 }; // APT_ADV_M: advisory distance from a non-towered airport (traffic pattern), not a legal limit
  const EXPIRE_DAYS = 180;
  const RANK = { "Prohibited":0, "Not verified":1, "Permit needed":2, "Permitted":3 };
  const OVRANK = { "Prohibited":0, "Not verified":1, "Permit needed":2, "Not restricted":3 };
  const CONFIDENT = new Set(["high", "medium"]);
  const LABEL = { no:"Don't fly", unk:"Not confirmed", cond:"Go only if you meet the conditions", yes:"Looks good" };
  const CLS = { no:"v-no", unk:"v-unk", cond:"v-cond", yes:"v-yes" };
  // 'error' (structural problems with the route itself) is not in the spec's list; it sits just before 'data'.
  const HEADLINE_ORDER = ["ns", "tfr", "event", "agl", "ceiling", "launch", "landing", "overflight", "error", "data", "coverage",
                          "tfrfeed", "weather", "faacycle", "daylight", "nearmiss", "vlos", "time"];
  const INFO_ORDER = ["rth", "reminders"];
  const LITCHI_HEADER = ["latitude", "longitude", "altitude(m)", "heading(deg)", "curvesize(m)", "rotationdir", "gimbalmode", "gimbalpitchangle",
    ...Array.from({ length:15 }, (_, i) => [`actiontype${i + 1}`, `actionparam${i + 1}`]).flat(),
    "altitudemode", "speed(m/s)", "poi_latitude", "poi_longitude", "poi_altitude(m)", "poi_altitudemode", "photo_timeinterval", "photo_distinterval"].join(",");

  const LEVELS = ["no", "unk", "cond", "yes"];
  const M_DEG = 111320, FT_M = 0.3048, M_FT = 3.28084;
  const STADIUM_ID = "stanford-stadium-tfr";
  const WINDOWS = [15, 30, 60, 120];
  const SRC = {
    faaMap:{ label:"FAA UAS Facility Map", url:"https://www.faa.gov/uas/commercial_operators/uas_facility_maps" },
    b4ufly:{ label:"B4UFLY", url:"https://www.faa.gov/uas/getting_started/b4ufly" },
    tfr:{ label:"tfr.faa.gov", url:"https://tfr.faa.gov/" },
    meteo:{ label:"Open-Meteo forecast", url:"https://open-meteo.com/" },
    elev:{ label:"Open-Meteo elevation (Copernicus DEM ~90 m)", url:"https://open-meteo.com/en/docs/elevation-api" },
    sports:{ label:"FAA sports TFR handout; schedule from gostanford.com", url:"https://www.faa.gov/sites/faa.gov/files/uas/resources/policy_library/Sports_TFR-UAS_Handout.pdf" },
    alt:{ label:"49 U.S.C. 44809; 14 CFR 107.51", url:"https://www.faa.gov/uas/recreational_flyers" },
    vlos:{ label:"49 U.S.C. 44809(a)(3); 14 CFR 107.31", url:"https://www.faa.gov/uas/recreational_flyers" },
    night:{ label:"14 CFR 107.29; FAA recreational night rules", url:"https://www.faa.gov/uas/recreational_flyers" },
    civ:{ label:"Cal. Civ. Code 1708.8", url:"https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml?lawCode=CIV&sectionNum=1708.8" },
    cpad:{ label:"CPAD 2026a (GreenInfo Network): no mapped area here", url:"https://www.calands.org/" },
    counties:{ label:"Census TIGERweb county outlines", url:"https://tigerweb.geo.census.gov/" },
    rec:{ label:"FAA: recreational flyers", url:"https://www.faa.gov/uas/recreational_flyers" },
    p107:{ label:"FAA: Part 107", url:"https://www.faa.gov/uas/commercial_operators" },
    est:{ label:"Estimate: 5 m/s cruise, 3 m/s climb, 1 min takeoff and landing", url:"" },
  };

  // ---------- small helpers ----------
  const toDate = d => d instanceof Date ? d : new Date(d);
  const clamp01 = x => x < 0 ? 0 : x > 1 ? 1 : x;
  const r5 = x => Math.round(x * 1e5) / 1e5;
  const firstSentence = s => { const m = String(s || "").match(/^.*?[.;](\s|$)/); return (m ? m[0] : s || "").trim(); };
  const fmtTime = d => toDate(d).toLocaleTimeString([], { hour:"numeric", minute:"2-digit" });
  const lenText = m => m < 1000 ? `${Math.round(m)} m` : `${(m / 1000).toFixed(1)} km`;
  const plural = (k, one, many) => k === 1 ? one : many;
  const stripPeriod = s => String(s || "").replace(/[.\s]+$/, "");
  function legsText(legs, cap) {
    const ls = [...new Set(legs)].sort((a, b) => a - b).map(i => i + 1);
    const w = ls.length === 1 ? `leg ${ls[0]}` : `legs ${ranges(ls)}`;
    return cap ? w[0].toUpperCase() + w.slice(1) : w;
  }
  function ranges(nums, prefix = "") { // [1,2,3,5] -> "1–3, 5"
    const out = [];
    for (let i = 0; i < nums.length; i++) {
      let j = i;
      while (j + 1 < nums.length && nums[j + 1] === nums[j] + 1) j++;
      out.push(j > i ? `${prefix}${nums[i]}–${prefix}${nums[j]}` : `${prefix}${nums[i]}`);
      i = j;
    }
    return out.join(", ");
  }
  const wpsLabel = wps => ranges([...new Set(wps)].sort((a, b) => a - b).map(i => i + 1), "WP");
  const km = (a, b) => { // same haversine as app.js; a, b = {lat, lon}
    const R = 6371, r = x => x * Math.PI / 180, dLat = r(b.lat - a.lat), dLon = r(b.lon - a.lon);
    const h = Math.sin(dLat / 2) ** 2 + Math.cos(r(a.lat)) * Math.cos(r(b.lat)) * Math.sin(dLon / 2) ** 2;
    return 2 * R * Math.asin(Math.sqrt(h));
  };
  const LL = p => ({ lat:p[0], lon:p[1] });

  function worst(levels) {
    const ls = (levels || []).filter(l => l !== "info");
    return LEVELS.find(k => ls.includes(k)) || "yes";
  }

  // ---------- rule logic (app.js parity, plus a date) ----------
  const daysSinceAt = (d, ref) => d ? Math.floor((ref - new Date(d + "T00:00:00")) / 864e5) : Infinity;
  function seasonallyClosed(r, d) {
    if (!r.closed_dates) return false;
    const [a, b] = r.closed_dates.split("/");
    const md = String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
    return a <= b ? md >= a && md <= b : md >= a || md <= b;
  }
  const lastChecked = r => [r.verified_on, r.auto_status === "match" ? r.auto_checked_on : ""].filter(Boolean).sort().pop() || "";
  const refDate = (t, now) => new Date(Math.max(+toDate(now), +toDate(t)));
  // A check date counts only as a full ISO date (YYYY-MM-DD; "2026-12" would parse as Dec 1) that isn't in the future by the
  // device clock (a mistyped future date would otherwise stay "fresh" for years).
  const ISO_DAY = /^\d{4}-\d{2}-\d{2}$/;
  const isoPast = d => ISO_DAY.test(d) && !isNaN(new Date(d + "T00:00:00")) && +new Date(d + "T00:00:00") <= Date.now() + 864e5;
  const datesOk = r => isoPast(r.verified_on || "") && (r.auto_status !== "match" || !r.auto_checked_on || isoPast(r.auto_checked_on));
  function statusOf(r, t = new Date(), now = new Date()) {
    if (!r) return "Not verified";
    const s = r.takeoff_landing;
    if (s === "Prohibited" || s === "Not verified") return s;
    if (!Object.prototype.hasOwnProperty.call(RANK, s)) return "Not verified";  // empty or misspelt status is never a yes
    // Only a confident (high/medium), dated, current rule can say yes or permit; a blank confidence or a malformed date
    // (NaN age) is treated as unverified, never as "never expires".
    const age = daysSinceAt(lastChecked(r), refDate(t, now));
    if (!CONFIDENT.has(r.confidence) || !datesOk(r) || !Number.isFinite(age) || age > EXPIRE_DAYS) return "Not verified";
    if (seasonallyClosed(r, toDate(t))) return "Prohibited";
    return s;
  }
  function overStatusOf(r, t = new Date(), now = new Date()) {
    if (!r) return "Not verified";
    const s = r.overflight;
    if (!Object.prototype.hasOwnProperty.call(OVRANK, s)) return "Not verified";
    if (s === "Not restricted") { const age = daysSinceAt(lastChecked(r), refDate(t, now)); if (!CONFIDENT.has(r.confidence) || !datesOk(r) || !Number.isFinite(age) || age > EXPIRE_DAYS) return "Not verified"; }
    return s;
  }

  // ---------- geometry ----------
  const ringArea = r => Math.abs(r.reduce((s, [x1, y1], i) => { const [x2, y2] = r[(i + 1) % r.length]; return s + x1 * y2 - x2 * y1; }, 0)) / 2;
  const ringBoxes = new WeakMap(), polyBoxes = new WeakMap(), polySizes = new WeakMap();
  function ringBox(ring) {
    let b = ringBoxes.get(ring);
    if (!b) {
      b = [Infinity, Infinity, -Infinity, -Infinity];
      for (const [x, y] of ring) { if (x < b[0]) b[0] = x; if (y < b[1]) b[1] = y; if (x > b[2]) b[2] = x; if (y > b[3]) b[3] = y; }
      ringBoxes.set(ring, b);
    }
    return b;
  }
  function polyBox(a) {
    if (a.bbox) return a.bbox;
    let b = polyBoxes.get(a);
    if (!b) {
      b = [Infinity, Infinity, -Infinity, -Infinity];
      for (const r of a.outer) { const q = ringBox(r); b = [Math.min(b[0], q[0]), Math.min(b[1], q[1]), Math.max(b[2], q[2]), Math.max(b[3], q[3])]; }
      polyBoxes.set(a, b);
    }
    return b;
  }
  function sizeOf(a) {
    if (typeof a.size === "number") return a.size;
    let s = polySizes.get(a);
    if (s === undefined) { s = a.outer.reduce((t, r) => t + ringArea(r), 0); polySizes.set(a, s); }
    return s;
  }
  const boxHit = (a, b) => a[0] <= b[2] && a[2] >= b[0] && a[1] <= b[3] && a[3] >= b[1];
  const inBox = ([x, y], b) => x >= b[0] && x <= b[2] && y >= b[1] && y <= b[3];
  const padBox = (b, m, P) => [b[0] - m / P.kx, b[1] - m / P.ky, b[2] + m / P.kx, b[3] + m / P.ky];
  const segBox = (p, q) => [Math.min(p[0], q[0]), Math.min(p[1], q[1]), Math.max(p[0], q[0]), Math.max(p[1], q[1])];

  function proj(lat0, lon0) {
    const ky = M_DEG, kx = M_DEG * Math.cos(lat0 * Math.PI / 180);
    return { kx, ky, lat0, lon0, xy:([lon, lat]) => [(lon - lon0) * kx, (lat - lat0) * ky] };
  }
  function inRing([x, y], ring) {
    let c = false;
    for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
      const [xi, yi] = ring[i], [xj, yj] = ring[j];
      if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) c = !c;
    }
    return c;
  }
  const inArea = (pt, a) => a.outer.some(r => inRing(pt, r)) && !(a.inner || []).some(r => inRing(pt, r));
  // Same answer as inArea, with a per-ring bbox test first (rings are cached in a WeakMap).
  // Big rings (the territorial-waters polygon has 6,000+ vertices) get a cached index of edges by latitude band;
  // the crossing test is the same as inRing, just over the edges whose latitude range can contain y.
  const ringIdx = new WeakMap();
  function bandIndex(ring) {
    const bb = ringBox(ring), n = Math.min(1024, Math.ceil(ring.length / 4)), h = (bb[3] - bb[1]) / n || 1, bands = Array.from({ length:n }, () => []);
    const band = y => Math.max(0, Math.min(n - 1, Math.floor((y - bb[1]) / h)));
    for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
      const y0 = Math.min(ring[i][1], ring[j][1]), y1 = Math.max(ring[i][1], ring[j][1]);
      for (let k = band(y0); k <= band(y1); k++) bands[k].push(i);
    }
    const ix = { y0:bb[1], h, n, bands, band };
    ringIdx.set(ring, ix);
    return ix;
  }
  function inRingFast(pt, ring) {
    if (ring.length < 128) return inRing(pt, ring);
    const ix = ringIdx.get(ring) || bandIndex(ring), [x, y] = pt;
    let c = false;
    for (const i of ix.bands[ix.band(y)]) {
      const j = i === 0 ? ring.length - 1 : i - 1, [xi, yi] = ring[i], [xj, yj] = ring[j];
      if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) c = !c;
    }
    return c;
  }
  const inRingB = (pt, r) => inBox(pt, ringBox(r)) && inRingFast(pt, r);
  const inAreaB = (pt, a) => inBox(pt, polyBox(a)) && a.outer.some(r => inRingB(pt, r)) && !(a.inner || []).some(r => inRingB(pt, r));
  const cross = (ax, ay, bx, by) => ax * by - ay * bx;

  // t values along PQ where it meets segment AB (0, 1 or 2 values).
  function segCross(p, q, a, b) {
    const rx = q[0] - p[0], ry = q[1] - p[1], sx = b[0] - a[0], sy = b[1] - a[1];
    const apx = a[0] - p[0], apy = a[1] - p[1];
    const rl = Math.hypot(rx, ry), sl = Math.hypot(sx, sy), d = cross(rx, ry, sx, sy);
    if (rl === 0) return [];
    if (Math.abs(d) <= 1e-12 * rl * sl) {
      if (Math.abs(cross(apx, apy, rx, ry)) > 1e-12 * rl * rl) return []; // parallel, not collinear
      const r2 = rl * rl, ta = (apx * rx + apy * ry) / r2, tb = ((b[0] - p[0]) * rx + (b[1] - p[1]) * ry) / r2;
      if (Math.max(ta, tb) < 0 || Math.min(ta, tb) > 1) return []; // collinear but no overlap
      return [clamp01(ta), clamp01(tb)];
    }
    const t = cross(apx, apy, sx, sy) / d, u = cross(apx, apy, rx, ry) / d;
    return t >= -1e-9 && t <= 1 + 1e-9 && u >= -1e-9 && u <= 1 + 1e-9 ? [clamp01(t)] : [];
  }
  // Liang–Barsky clip of PQ against [x1, y1, x2, y2].
  function clipRect(p, q, rect) {
    const [x1, y1, x2, y2] = rect, dx = q[0] - p[0], dy = q[1] - p[1];
    const pk = [-dx, dx, -dy, dy], qk = [p[0] - x1, x2 - p[0], p[1] - y1, y2 - p[1]];
    let t0 = 0, t1 = 1;
    for (let k = 0; k < 4; k++) {
      if (pk[k] === 0) { if (qk[k] < 0) return null; continue; }
      const r = qk[k] / pk[k];
      if (pk[k] < 0) { if (r > t0) t0 = r; } else if (r < t1) t1 = r;
    }
    return t0 <= t1 ? [t0, t1] : null;
  }
  function ptSegXY(px, py, ax, ay, bx, by) {
    const dx = bx - ax, dy = by - ay, L2 = dx * dx + dy * dy;
    const t = L2 ? Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / L2)) : 0;
    return Math.hypot(ax + t * dx - px, ay + t * dy - py);
  }
  function ptSegDistM(pt, a, b, P) {
    const kx = P.kx, ky = P.ky;
    return ptSegXY(pt[0] * kx, pt[1] * ky, a[0] * kx, a[1] * ky, b[0] * kx, b[1] * ky);
  }
  function segSegDistM(p, q, a, b, P) {
    if (segCross(p, q, a, b).length) return 0;
    if (p[0] === q[0] && p[1] === q[1]) return ptSegDistM(p, a, b, P);
    return Math.min(ptSegDistM(p, a, b, P), ptSegDistM(q, a, b, P), ptSegDistM(a, p, q, P), ptSegDistM(b, p, q, P));
  }
  // Minimum distance in metres from segment PQ to a ring. With a cutoff, edges (and rings) farther than it are skipped,
  // and Infinity means "farther than the cutoff".
  function segRingDistM(p, q, ring, P, cutoff = Infinity) {
    let best = Infinity;
    const sb = segBox(p, q), padded = Number.isFinite(cutoff) ? padBox(sb, cutoff, P) : null;
    if (padded && !boxHit(ringBox(ring), padded)) return Infinity;
    for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
      const A = ring[j], B = ring[i];
      if (padded && (Math.max(A[0], B[0]) < padded[0] || Math.min(A[0], B[0]) > padded[2] || Math.max(A[1], B[1]) < padded[1] || Math.min(A[1], B[1]) > padded[3])) continue;
      const d = segSegDistM(p, q, A, B, P);
      if (d < best) best = d;
      if (best === 0) break;
    }
    return best;
  }
  const segPolyDistM = (p, q, a, P, cutoff) => Math.min(...[...a.outer, ...(a.inner || [])].map(r => segRingDistM(p, q, r, P, cutoff)));
  function circleSpan(p, q, c, rM, P) {
    const [px, py] = P.xy(p), [qx, qy] = P.xy(q), [cx, cy] = P.xy(c);
    const dx = qx - px, dy = qy - py, fx = px - cx, fy = py - cy;
    const dmin = ptSegXY(cx, cy, px, py, qx, qy);
    const A = dx * dx + dy * dy, B = 2 * (fx * dx + fy * dy), C = fx * fx + fy * fy - rM * rM;
    if (A === 0) return { span: C <= 0 ? [0, 1] : null, dmin };
    const disc = B * B - 4 * A * C;
    if (disc < 0) return { span:null, dmin };
    const s = Math.sqrt(disc), t0 = (-B - s) / (2 * A), t1 = (-B + s) / (2 * A);
    if (t1 < 0 || t0 > 1) return { span:null, dmin };
    return { span:[Math.max(0, t0), Math.min(1, t1)], dmin };
  }
  // Pieces of a leg with constant membership. feats = { areas, fed, cells, counties, circle:{c:[lon,lat], r}|null, bbox }.
  function splitLeg(leg, feats, P) {
    const p = leg.a, q = leg.b, sb = segBox(p, q), ts = [0, 1];
    const addRing = ring => {
      const rb = ringBox(ring);
      if (!boxHit(rb, sb)) return;
      for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
        const A = ring[j], B = ring[i];
        if (Math.max(A[0], B[0]) < sb[0] || Math.min(A[0], B[0]) > sb[2] || Math.max(A[1], B[1]) < sb[1] || Math.min(A[1], B[1]) > sb[3]) continue;
        for (const t of segCross(p, q, A, B)) ts.push(t);
      }
    };
    const polys = [...(feats.areas || []), ...(feats.fed || [])];
    for (const a of polys) for (const r of [...a.outer, ...(a.inner || [])]) addRing(r);
    for (const c of feats.counties || []) for (const r of c.outer) addRing(r);
    for (const c of feats.cells || []) { const s = clipRect(p, q, c); if (s) ts.push(s[0], s[1]); }
    if (feats.circle) { const s = circleSpan(p, q, feats.circle.c, feats.circle.r, P).span; if (s) ts.push(s[0], s[1]); }
    ts.sort((a, b) => a - b);
    // Merge breakpoints closer than 1e-9 and pieces shorter than 0.05 m (into their neighbour, so there are no gaps).
    const minT = leg.lenM > 0 ? 0.05 / leg.lenM : 1;
    const bp = [0];
    for (const t of ts.map(clamp01)) if (t - bp[bp.length - 1] > 1e-9 && t - bp[bp.length - 1] >= minT) bp.push(t);
    if (bp[bp.length - 1] !== 1) { if (bp.length > 1) bp[bp.length - 1] = 1; else bp.push(1); }
    const out = [];
    for (let i = 0; i + 1 < bp.length; i++) {
      const t0 = bp[i], t1 = bp[i + 1], tm = (t0 + t1) / 2;
      const mid = [p[0] + tm * (q[0] - p[0]), p[1] + tm * (q[1] - p[1])];
      const areasIn = (feats.areas || []).filter(a => inAreaB(mid, a));
      const fedIn = (feats.fed || []).filter(a => inAreaB(mid, a));
      let cell = null;
      for (const c of feats.cells || []) if (inBox(mid, c) && (!cell || c[4] < cell[4])) cell = c;
      const inBay = (!feats.bbox || inBox(mid, feats.bbox)) && (feats.counties || []).some(c => inBox(mid, polyBox(c)) && c.outer.some(r => inRingB(mid, r)));
      const inStadium = !!feats.circle && Math.hypot(...(() => { const [x, y] = P.xy(mid), [cx, cy] = P.xy(feats.circle.c); return [x - cx, y - cy]; })()) <= feats.circle.r;
      out.push({ t0, t1, mid, areasIn, fedIn, cell, inBay, inStadium });
    }
    return out;
  }
  const hAt = (leg, t) => leg.h0 + (leg.h1 - leg.h0) * t;
  // Cells a leg enters (each grown by bufM), with the highest planned altitude inside each.
  function legCellSpans(leg, cells, bufM, P) {
    const out = [], gx = bufM / P.kx, gy = bufM / P.ky;
    for (const c of cells || []) {
      const s = clipRect(leg.a, leg.b, [c[0] - gx, c[1] - gy, c[2] + gx, c[3] + gy]);
      if (s) out.push({ cell:c, t0:s[0], t1:s[1], hmax:Math.max(hAt(leg, s[0]), hAt(leg, s[1])) });
    }
    return out;
  }
  // Lowest-ceiling cell containing a point (overlapping or shared-edge cells: the lowest wins). pt = [lon, lat].
  function cellAt(pt, cells) {
    let best = null;
    for (const c of cells || []) if (inBox(pt, c) && (!best || c[4] < best[4])) best = c;
    return best && { ceil:best[4], apts:best[5], cls:best[6] };
  }

  // Default altitude for WP1 (decision 6): min(200, the launch cell's ceiling), 100 in a 0 ft cell, 200 outside the grid.
  function defaultAlt(launch, cells) {
    const c = cellAt([launch[1], launch[0]], cells);
    return !c ? 200 : c.ceil === 0 ? 100 : Math.max(LIMITS.ALT_MIN, Math.min(200, Math.floor(c.ceil / 10) * 10));
  }

  // ---------- route model ----------
  const allPts = route => [route.launch, ...route.wps.map(w => [w.lat, w.lon]), ...(route.land ? [route.land] : [])];
  const lonlat = p => [p[1], p[0]];
  function legsOf(route) {
    const W = route.wps, n = W.length, P = proj(route.launch[0], route.launch[1]);
    const pts = [route.launch, ...W.map(w => [w.lat, w.lon]), route.land || route.launch];
    const out = [];
    for (let i = 0; i <= n; i++) {
      const a = lonlat(pts[i]), b = lonlat(pts[i + 1]);
      const h0 = i === 0 ? W[0].alt : W[i - 1].alt, h1 = i === 0 ? W[0].alt : i === n ? W[n - 1].alt : W[i].alt;
      const [x0, y0] = P.xy(a), [x1, y1] = P.xy(b);
      out.push({ i, a, b, h0, h1, lenM:Math.hypot(x1 - x0, y1 - y0), ret:i === n && !route.land });
    }
    return out;
  }
  // Waypoint indexes (0-based) at the ends of leg i.
  const legWps = (i, n) => i === 0 ? [0] : i === n ? [n - 1] : [i - 1, i];

  function requiredTiles(route, meta) {
    const pts = allPts(route).map(lonlat), P = proj(route.launch[0], route.launch[1]);
    const b = padBox([Math.min(...pts.map(p => p[0])), Math.min(...pts.map(p => p[1])), Math.max(...pts.map(p => p[0])), Math.max(...pts.map(p => p[1]))], BUF.TILE_M, P);
    const T = meta.tile, out = [];
    for (let tx = Math.floor((b[0] + 180) / T); tx <= Math.floor((b[2] + 180) / T); tx++)
      for (let ty = Math.floor((b[1] + 90) / T); ty <= Math.floor((b[3] + 90) / T); ty++) { const k = `${tx}_${ty}`; if (!meta.tiles || meta.tiles[k]) out.push(k); }
    return out;
  }
  const tileOf = (pt, meta) => `${Math.floor((pt[0] + 180) / meta.tile)}_${Math.floor((pt[1] + 90) / meta.tile)}`;

  function samplePoints(route, max = 100) {
    const legs = legsOf(route), total = legs.reduce((s, g) => s + g.lenM, 0);
    let step = Math.max(30, total / 90);
    for (let guard = 0; ; guard++) {
      const out = [{ lat:route.launch[0], lon:route.launch[1], leg:0, t:0 }];
      for (const g of legs) {
        for (let j = 1; g.lenM > 0 && j * step < g.lenM - 1e-6; j++) {
          const t = j * step / g.lenM;
          out.push({ lat:r5(g.a[1] + t * (g.b[1] - g.a[1])), lon:r5(g.a[0] + t * (g.b[0] - g.a[0])), leg:g.i, t });
        }
        out.push({ lat:g.b[1], lon:g.b[0], leg:g.i, t:1 });
      }
      if (out.length <= max || guard > 60) return out.slice(0, max);
      step *= 1.2;
    }
  }

  function inBayPt(pt, counties, bbox) { // pt = [lon, lat]
    return (!bbox || inBox(pt, bbox)) && (counties || []).some(c => inBox(pt, polyBox(c)) && c.outer.some(r => inRingB(pt, r)));
  }
  function validate(route, { counties, bbox, region } = {}) {
    const where = (region && region.long) || "the nine Bay Area counties";
    const n = route.wps.length;
    if (n > LIMITS.MAX_WPS) return { code:"too-many", i:LIMITS.MAX_WPS, msg:`At most ${LIMITS.MAX_WPS} waypoints.` };
    for (let i = 0; i < n; i++) {
      const a = route.wps[i].alt;
      if (!Number.isInteger(a) || a < LIMITS.ALT_MIN || a > LIMITS.ALT_MAX) return { code:"alt", i, msg:`WP${i + 1}: altitude must be ${LIMITS.ALT_MIN}–${LIMITS.ALT_MAX} ft above takeoff.` };
    }
    // i: -1 = launch, 0..n-1 = waypoint, n = landing.
    const pts = [[-1, route.launch], ...route.wps.map((w, i) => [i, [w.lat, w.lon]]), ...(route.land ? [[n, route.land]] : [])];
    const name = i => i < 0 ? "Launch" : i === n ? "Landing" : `WP${i + 1}`;
    if (counties || bbox) for (const [i, p] of pts) if (!inBayPt(lonlat(p), counties, bbox)) return { code:"outside", i, msg:`${name(i)} is outside ${where}.` };
    for (const [i, p] of pts.slice(1)) if (km(LL(route.launch), LL(p)) * 1000 > LIMITS.MAX_FROM_LAUNCH_M) return { code:"too-far", i, msg:`${name(i)} is more than 3 km from the launch.` };
    for (let k = 1; k < pts.length; k++) if (km(LL(pts[k - 1][1]), LL(pts[k][1])) * 1000 < LIMITS.MIN_SEP_M) return { code:"too-close", i:pts[k][0], msg:`${name(pts[k][0])} is less than 2 m from the previous point.` };
    return null;
  }

  // ---------- decide / games ----------
  // Which area decides: the most restrictive one you're in. A designated launch site is an exception only inside its own
  // landowner's land: it wins when its own rule currently says Permitted or Permit needed AND every other area here has
  // the same owner (e.g. Fort Funston inside GGNRA). A circle never overrides another owner's land (a City park, a
  // Wilderness, a park district), and an expired / unverified spot never hides the stricter area underneath.
  function decide(hits, rules, t = new Date(), now = new Date()) {
    const st = h => statusOf(rules[h.rule], t, now);
    const site = hits.find(h => h.kind === "launch_site" && (st(h) === "Permitted" || st(h) === "Permit needed") && h.owner
      && hits.every(o => o === h || o.kind === "launch_site" || o.owner === h.owner));
    return site || [...hits].sort((a, b) => RANK[st(a)] - RANK[st(b)] || sizeOf(a) - sizeOf(b))[0];
  }
  function gamesOverlapping(games, from, to) {
    from = toDate(from); to = toDate(to);
    const out = [];
    for (const g of games || []) {
      const k = new Date(g.kickoff);
      if (g.tbd) { if (k.toDateString() === from.toDateString() || k.toDateString() === to.toDateString()) out.push({ g, from:null, to:null }); continue; }
      const a = new Date(+k - 3600e3), b = new Date(+k + 4.5 * 3600e3);
      if (a <= to && b >= from) out.push({ g, from:a, to:b });
    }
    return out;
  }

  // ---------- codec ----------
  const PT = /^(-?\d{1,3}\.\d{5}),(-?\d{1,3}\.\d{5})$/;
  const WP = /^(-?\d{1,3}\.\d{5}),(-?\d{1,3}\.\d{5}),(\d{2,3})$/;
  const f5 = x => (+x).toFixed(5);
  const ptTok = p => `${f5(p[0])},${f5(p[1])}`;
  function encode(route, { t = null, w, card } = {}) {
    let s = `route=${VERSION}~${ptTok(route.launch)}~${route.wps.map(x => `${ptTok([x.lat, x.lon])},${x.alt}`).join("~")}~${route.land ? "L" + ptTok(route.land) : "R"}`;
    if (t) s += `&t=${toDate(t).toISOString()}`;
    if (w) s += `&w=${w}`;
    if (card) s += `&card=1`;
    return s;
  }
  function decode(str, { bbox } = {}) {
    try {
      if (typeof str !== "string") return null;
      str = str.replace(/^#/, "");
      if (!str || str.length > LIMITS.URL_MAX) return null;
      const q = new URLSearchParams(str), body = q.get("route");
      if (!body) return null;
      const tok = body.split("~");
      if (tok[0] !== String(VERSION) || tok.length < 4 || tok.length - 3 > LIMITS.MAX_WPS) return null;
      const okPt = (lat, lon) => Math.abs(lat) <= 90 && Math.abs(lon) <= 180 && (!bbox || (lon >= bbox[0] && lon <= bbox[2] && lat >= bbox[1] && lat <= bbox[3]));
      const pt = s => { const m = PT.exec(s); if (!m) return null; const p = [+m[1], +m[2]]; return okPt(p[0], p[1]) ? p : null; };
      const launch = pt(tok[1]);
      if (!launch) return null;
      const wps = [];
      for (const s of tok.slice(2, -1)) {
        const m = WP.exec(s);
        if (!m) return null;
        const w = { lat:+m[1], lon:+m[2], alt:+m[3] };
        if (!okPt(w.lat, w.lon) || w.alt < LIMITS.ALT_MIN || w.alt > LIMITS.ALT_MAX) return null;
        wps.push(w);
      }
      const end = tok[tok.length - 1];
      let land = null;
      if (end !== "R") { if (end[0] !== "L") return null; land = pt(end.slice(1)); if (!land) return null; }
      let t = null;
      if (q.has("t")) { t = new Date(q.get("t")); if (isNaN(t)) return null; }
      let w = 30;
      if (q.has("w")) { w = Number(q.get("w")); if (!WINDOWS.includes(w) || q.get("w") !== String(w)) return null; }
      return { route:{ launch, wps, land }, t, w, card:q.get("card") === "1" };
    } catch (e) { return null; }
  }
  function keyOf(route, opts = {}) {
    const t = toDate(opts.t || opts.now || 0), p = opts.permission || {}, f = opts.tfrFetchedAt;
    return [encode(route), Math.floor(+t / 60000), opts.windowMin || 30, opts.pilot || "rec", p.launch ? 1 : 0, p.land ? 1 : 0,
            f ? +toDate(f) : "", opts.terrain ? 1 : 0, opts.weather ? 1 : 0].join("|");
  }

  // ---------- analyze ----------
  const row = (id, level, title, body, extra = {}) => ({ id, level, ic:level === "info" ? "cond" : level, title, body, ...extra });
  const ruleSrc = r => r && r.source_url ? { label:r.section_cite || r.unit_name || "Source", url:r.source_url, ...(r.verified_on ? { date:r.verified_on } : {}) } : SRC.cpad;
  const fedName = c => String(c.name || "").replace(/^FAA national security restriction: /, "FAA no-fly: ");

  function pointAnalysis(lon, lat, data, t, now, acc, P) {
    const pt = [lon, lat], rules = data.rules;
    const near = data.areas.filter(a => { const b = polyBox(a); return lon >= b[0] - .002 && lon <= b[2] + .002 && lat >= b[1] - .002 && lat <= b[3] + .002; });
    const hits = near.filter(a => inAreaB(pt, a)).sort((a, b) => sizeOf(a) - sizeOf(b));
    const top = decide(hits, rules, t, now) || null, r = top ? rules[top.rule] || null : null, st = statusOf(r, t, now);
    const thr = Math.max(BUF.EDGE_M, acc || 0);
    const e = near.map(a => ({ a, d:segPolyDistM(pt, pt, a, P, thr + 1), st:statusOf(rules[a.rule], t, now) }))
      .filter(x => x.d <= thr && (x.a !== top ? x.st !== st : true)).sort((x, y) => x.d - y.d)[0];
    return { pt:[lat, lon], top, r, st, edge:e ? { name:e.a.name, d:Math.round(e.d), st:e.st } : null };
  }

  function endRow(id, end, permitted, prefix, opts) {
    const { top, r, st } = end, name = top ? top.name : "";
    let level, title, body;
    if (st === "Prohibited") {
      level = "no"; title = `${prefix}: prohibited at ${name}`;
      const seasonal = r && r.takeoff_landing !== "Prohibited";
      body = seasonal ? `${name} is closed to drones on your date (seasonal closure ${r.closed_dates}).`
                      : `The landowner prohibits takeoff and landing at ${name}.${r && r.quote ? ` "${r.quote}"` : ""}`;
    } else if (permitted) {
      level = "yes"; title = `${prefix}: permission stated by you${name ? ` (${name})` : ""}`;
      body = "Permission stated by you; carry it in writing. We haven't verified it.";
    } else if (st === "Permit needed") {
      level = "cond"; title = `${prefix}: permit needed at ${name}`; body = firstSentence(r.permit_path) || "Get the landowner's permit first.";
    } else if (st === "Permitted") {
      // A Permitted rule's condition (e.g. electric drones only, check closure orders) makes it conditional, as in point mode.
      level = r.condition ? "cond" : "yes"; title = `${prefix}: permitted at ${name}${r.condition ? " (with a condition)" : ""}`;
      body = (r.condition ? `${r.condition} ` : "") + (r.quote ? `"${r.quote}"` : (r.section_cite || ""));
    } else if (top && top.kind === "airport") {
      level = "no"; title = `${prefix}: airport property (${name})`;
      body = "Don't take off or land here without the airport manager's written permission. Planes and helicopters use it at low altitude.";
    } else if (top) {
      level = "unk"; title = `${prefix}: not verified at ${name}`; body = (r && r.flags) || "No verified rule yet.";
    } else {
      level = "unk"; title = `${prefix}: no park or campus mapped here`; body = "Probably private property, a street or other public land. You need the owner's permission.";
    }
    if (end.edge) body += ` You're about ${end.edge.d} m from the edge of ${end.edge.name} (${end.edge.st}). Outlines can be off, so check posted signs.`;
    const out = row(id, level, title, body, { src:ruleSrc(r) });
    if (id === "landing" && st === "Prohibited") out.fix = { kind:"land-home", label:"Land where you took off" };
    return out;
  }

  function failed(msg) {
    const title = "Couldn't check this route.";
    return { level:"unk", label:LABEL.unk, cls:CLS.unk, headline:title, sub:{ ends:"", over:"" },
             rows:[row("error", "unk", title, msg || "Something went wrong while checking. Try again, or check each spot on its own.")],
             pieces:[], legs:[], launch:null, landing:null,
             stats:{ lengthM:0, estMin:0, maxAltFt:0, maxFromLaunchM:0, minCeil:null, requestFt:null, rthFt:0 }, exportable:false };
  }

  function analyze(route, data, opts) {
    opts = opts || {};
    const now = toDate(opts.now || new Date());
    let t = toDate(opts.t || now);
    const win0 = WINDOWS.includes(opts.windowMin) ? opts.windowMin : 30;
    // A planned window that has already ended is checked for now instead (a past time can't hide a live game or a stale TFR feed).
    const pastAdjusted = +t + win0 * 60e3 < +now;
    if (pastAdjusted) t = now;
    const o = { ...opts, t, now, windowMin:WINDOWS.includes(opts.windowMin) ? opts.windowMin : 30, pilot:opts.pilot === "107" ? "107" : "rec",
                permission:{ launch:!!(opts.permission && opts.permission.launch), land:!!(opts.permission && opts.permission.land) },
                weather:opts.weather || null, terrain:opts.terrain || null, sun:opts.sun || null,
                tfrFetchedAt:(data && data.tfr && data.tfr.fetchedAt) || null, pastAdjusted };
    let res;
    try { res = run(route, data, o); } catch (e) { res = failed(e && e.userMsg); }
    res.opts = o;
    try { res.key = keyOf(route, o); } catch (e) { res.key = ""; }
    return res;
  }

  function run(route, data, o) {
    const bad = m => { const e = new Error(m); e.userMsg = m; return e; };
    if (!route || !Array.isArray(route.launch) || !Array.isArray(route.wps)) throw bad();
    if (!route.wps.length) throw bad("Add at least one waypoint.");
    for (const p of allPts(route)) if (!Number.isFinite(p[0]) || !Number.isFinite(p[1])) throw bad();
    if (!data || !Array.isArray(data.faa) || !Array.isArray(data.areas) || !data.rules || !data.meta) throw bad();
    const { t, now, windowMin, pilot } = o, rules = data.rules, meta = data.meta, bbox = meta.bbox;
    const tEnd = new Date(+t + windowMin * 60e3);
    const n = route.wps.length, legs = legsOf(route), P = proj(route.launch[0], route.launch[1]);
    const missing = new Set(data.missingTiles || []), incomplete = missing.size > 0;
    const counties = data.counties || [], cells = data.faa, areas = data.areas;
    const cautions = data.cautions || [];
    const fedNs = cautions.filter(c => c.outer && c.severity === "no");
    const fedTfr = (data.tfrs || []).filter(c => c.outer);
    const fedAll = [...fedNs, ...fedTfr];
    const circles = cautions.filter(c => !c.outer && Number.isFinite(+c.lat) && Number.isFinite(+c.lon) && +c.radius_m > 0);
    const stadium = circles.find(c => c.id === STADIUM_ID);
    const games = gamesOverlapping(data.games || [], t, tEnd);
    const verts = allPts(route).map(lonlat);
    const vb = [Math.min(...verts.map(p => p[0])), Math.min(...verts.map(p => p[1])), Math.max(...verts.map(p => p[0])), Math.max(...verts.map(p => p[1]))];
    const rows = [];
    if (o.pastAdjusted) rows.push(row("time", "cond", "Your planned time has passed", "Checked for right now instead. Set a new time to plan ahead.", { src:SRC.est }));
    const ov = a => overStatusOf(rules[a.rule], t, now);
    // Height used against FAA grid ceilings (which are above ground level): the larger of height above takeoff and,
    // when terrain is known, height above the ground at samples on/bracketing the span. Conservative either way.
    const smpT = samplePoints(route), elT = o.terrain && Array.isArray(o.terrain.elev) ? o.terrain.elev : null;
    const terrainKnown = !!elT && elT.length === smpT.length && elT.every(Number.isFinite);
    const legByI = new Map(legs.map(g => [g.i, g]));
    function spanAgl(legIdx, t0, t1) {
      const g = legByI.get(legIdx);
      let h = Math.max(hAt(g, t0), hAt(g, t1));
      if (!terrainKnown) return h;
      const on = smpT.map((p, i) => [p, i]).filter(([p]) => p.leg === legIdx);
      const before = on.filter(([p]) => p.t <= t0).pop(), after = on.find(([p]) => p.t >= t1);
      for (const [p, i] of on.filter(([p]) => p.t >= t0 && p.t <= t1).concat(before ? [before] : [], after ? [after] : []))
        h = Math.max(h, hAt(g, Math.min(Math.max(p.t, t0), t1)) + (elT[0] - elT[i]) * M_FT);
      return h;
    }

    // Structural checks (the editor and decode prevent these; the core still reports them).
    const v = validate(route, {});
    if (v && v.code !== "alt") rows.push(row("error", "unk", "This route breaks a route limit", v.msg));
    const altBad = route.wps.map((w, i) => [w.alt, i]).filter(([a]) => !Number.isFinite(a) || a < LIMITS.ALT_MIN);
    if (altBad.length) rows.push(row("error", "unk", "This route breaks a route limit", `WP${altBad[0][1] + 1}: altitude must be ${LIMITS.ALT_MIN}–${LIMITS.ALT_MAX} ft above takeoff.`));

    // ----- split every leg -----
    const raw = [], legCells = [];
    for (const g of legs) {
      const lb = segBox(g.a, g.b), cand = { cells:cells.filter(c => boxHit(c, padBox(lb, BUF.CELL_M, P))) };
      legCells.push(legCellSpans(g, cand.cells, BUF.CELL_M, P));
      if (g.lenM < 0.5) continue;
      const pb = padBox(lb, BUF.EDGE_M, P);
      const feats = { areas:areas.filter(a => boxHit(polyBox(a), pb)), fed:fedAll.filter(a => boxHit(polyBox(a), pb)),
                      cells:cand.cells, counties:counties.filter(c => boxHit(polyBox(c), pb)), bbox,
                      circle:stadium ? { c:[+stadium.lon, +stadium.lat], r:+stadium.radius_m + BUF.STADIUM_M } : null };
      g._areas = feats.areas;
      for (const pc of splitLeg(g, feats, P)) raw.push({ ...pc, leg:g.i, g, lenM:(pc.t1 - pc.t0) * g.lenM });
    }

    // Fly-over classification of a piece.
    function overOf(H) {
      if (!H.length) return { kind:"unmapped", level:"cond", ic:"unk" };
      const ls = H.find(a => a.kind === "launch_site");
      if (ls) {
        const other = H.filter(a => a !== ls && ["Prohibited", "Permit needed"].includes(ov(a))).sort((a, b) => OVRANK[ov(a)] - OVRANK[ov(b)] || sizeOf(a) - sizeOf(b))[0];
        if (other) return { kind:"inside-site", area:ls, other, level:"cond", ic:"cond" };
        return { kind:ov(ls), area:ls, ...OVLEVEL[ov(ls)] };
      }
      const top = [...H].sort((a, b) => OVRANK[ov(a)] - OVRANK[ov(b)] || sizeOf(a) - sizeOf(b))[0];
      return { kind:ov(top), area:top, ...OVLEVEL[ov(top)] };
    }
    const gameOn = games.length > 0;
    for (const pc of raw) {
      pc.over = overOf(pc.areasIn);
      const why = [], ics = [];
      for (const f of pc.fedIn) { ics.push("no"); why.push(fedName(f)); }
      if (pc.inStadium && gameOn) { ics.push("no"); why.push("Stadium game-day TFR"); }
      const hmax = spanAgl(pc.leg, pc.t0, pc.t1);
      if (pc.cell && (pc.cell[4] === 0 || hmax > pc.cell[4])) { ics.push("no"); why.push(`Above the ${pc.cell[4]} ft FAA ceiling`); }
      ics.push(pc.over.ic);
      why.push(pc.over.kind === "unmapped" ? "Fly-over: no local rule mapped" : pc.over.kind === "inside-site" ? `Fly-over: stay inside ${pc.over.area.name}`
               : `Fly-over: ${pc.over.kind} (${pc.over.area.name})`);
      if (missing.has(tileOf(pc.mid, meta))) { ics.push("unk"); why.push("Map data missing"); }
      if (!pc.inBay) { ics.push("unk"); why.push("Outside the covered counties"); }
      if (pc.cell && pc.cell[4] > 0 && hmax <= pc.cell[4]) { ics.push("cond"); why.push(`LAANC up to ${pc.cell[4]} ft`); }
      pc.ic = worst(ics); pc.why = why;
    }
    // Merged pieces for display.
    const pieces = [];
    for (const pc of raw) {
      const prev = pieces[pieces.length - 1], wk = pc.why.join("|");
      if (prev && prev.leg === pc.leg && prev.ic === pc.ic && prev._wk === wk && Math.abs(prev.t1 - pc.t0) < 1e-12) { prev.t1 = pc.t1; prev.lenM += pc.lenM; prev.b = [r5(pc.g.a[1] + pc.t1 * (pc.g.b[1] - pc.g.a[1])), r5(pc.g.a[0] + pc.t1 * (pc.g.b[0] - pc.g.a[0]))]; continue; }
      const at = tt => [r5(pc.g.a[1] + tt * (pc.g.b[1] - pc.g.a[1])), r5(pc.g.a[0] + tt * (pc.g.b[0] - pc.g.a[0]))];
      pieces.push({ leg:pc.leg, t0:pc.t0, t1:pc.t1, lenM:pc.lenM, ic:pc.ic, why:pc.why, a:at(pc.t0), b:at(pc.t1), _wk:wk });
    }
    pieces.forEach(p => { delete p._wk; });

    // ----- data -----
    const MISSING_TXT = "Map data for part of this route didn't load; reconnect and check again.";
    if (incomplete) rows.push(row("data", "unk", "Map data for part of this route didn't load", "Reconnect and check again. We never answer from partial map data."));

    // ----- coverage -----
    const outLegs = new Set();
    raw.forEach(pc => { if (!pc.inBay) outLegs.add(pc.leg); });
    verts.forEach((p, k) => { if (!inBayPt(p, counties, bbox)) { const leg = k === 0 ? 0 : Math.min(k - 1, n); outLegs.add(leg); if (k === 0) outLegs.add(n); } });
    if (outLegs.size) rows.push(row("coverage", "unk", `Part of ${legsText([...outLegs])} leaves ${(meta.region && meta.region.long) || "the nine Bay Area counties"}`,
      "We have no park or airspace data there.", { legs:[...outLegs].sort((a, b) => a - b), src:SRC.counties }));

    // ----- ns + tfr (federal polygons) -----
    const rbFar = padBox(vb, BUF.FED_NEAR_M + 50, P);
    function fedRows(list, id) {
      for (const c of list) {
        const spans = raw.filter(pc => pc.fedIn.includes(c));
        const vIn = verts.some(p => inAreaB(p, c));
        const src = { label:id === "ns" ? "FAA National Security UAS Flight Restrictions (14 CFR 99.7)" : "FAA TFR feed", url:c.source_url || SRC.tfr.url };
        const nm = id === "ns" ? fedName(c) : (/^Active TFR/.test(c.name || "") ? c.name : `Active TFR: ${c.name || "unnamed"}`);
        const tail = id === "tfr" ? " Check whether it covers your time at tfr.faa.gov." : "";
        if (spans.length || vIn) {
          const ls = [...new Set(spans.map(s => s.leg))], len = spans.reduce((s, x) => s + x.lenM, 0);
          rows.push(row(id, "no", id === "ns" ? `Crosses ${nm} for ${lenText(len)}${ls.length ? " on " + legsText(ls) : ""}` : `${nm} on ${ls.length ? legsText(ls) : "the route"}`,
            `${c.detail || ""}${tail}`.trim(), { legs:ls.length ? ls : [0], src }));
          continue;
        }
        if (!boxHit(polyBox(c), rbFar)) continue;
        let d = Infinity, dl = [];
        for (const g of legs) { const x = segPolyDistM(g.a, g.b, c, P, BUF.FED_NEAR_M + 1); if (x < d - 1e-9) { d = x; dl = [g.i]; } else if (Math.abs(x - d) <= 1e-9) dl.push(g.i); }
        if (d <= BUF.FED_HARD_M) rows.push(row(id, "no", `${id === "ns" ? nm : nm} within ${Math.round(d)} m of ${legsText(dl)} (outlines are simplified)`, `${c.detail || ""}${tail}`.trim(), { legs:dl, src }));
        else if (d <= BUF.FED_NEAR_M) rows.push(row(id, "cond", `Passes ${Math.round(d)} m from ${nm}`, `On ${legsText(dl)}. Outlines are simplified; keep well clear.${tail}`, { legs:dl, src }));
      }
    }
    fedRows(fedNs, "ns");
    fedRows(fedTfr, "tfr");

    // ----- tfrfeed -----
    {
      const tf = data.tfr || {}, soon = Math.abs(+t - +now) < BUF.TFR_SOON_H * 3600e3;
      const fresh = !!tf.ok && !!tf.fetchedAt && +now - +toDate(tf.fetchedAt) <= BUF.TFR_FRESH_MIN * 60e3 && +now - +toDate(tf.fetchedAt) >= -60e3;
      const cb = padBox(vb, 1000, P), A = tf.area;
      const covered = Array.isArray(A) && A[0] <= cb[0] && A[1] <= cb[1] && A[2] >= cb[2] && A[3] >= cb[3];
      if (!soon) rows.push(row("tfrfeed", "cond", "TFRs can appear at short notice", "Check tfr.faa.gov or a B4UFLY app on the day.", { src:SRC.tfr }));
      else if (fresh && covered) {
        const none = !rows.some(r => r.id === "tfr");
        rows.push(row("tfrfeed", "yes", `Live TFRs checked ${fmtTime(tf.fetchedAt)}${none ? ": none on this route" : ""}`, "Check tfr.faa.gov again right before you fly.", { src:SRC.tfr }));
      } else rows.push(row("tfrfeed", "unk", "Couldn't check live TFRs for this route", "Check tfr.faa.gov before you fly.", { src:SRC.tfr }));
    }

    // ----- event (stadium and other event circles) -----
    for (const c of circles) {
      const C = [+c.lon, +c.lat];
      const dmin = Math.min(...legs.map(g => ptSegDistM(C, g.a, g.b, P)));
      if (dmin > +c.radius_m + BUF.STADIUM_M) continue;
      const src = { label:c.id === STADIUM_ID ? SRC.sports.label : (c.name || "Event restriction"), url:c.source_url || SRC.sports.url };
      if (c.id === STADIUM_ID) {
        const hit = games[0];
        if (hit) rows.push(row("event", "no", `Stadium TFR: ${hit.g.name}`, hit.from
          ? `About ${fmtTime(hit.from)} to ${fmtTime(hit.to)} (1 hr before kickoff to 1 hr after; end time estimated). Drones are prohibited within 3 nm of Stanford Stadium.`
          : "Kickoff time not set: the whole day is restricted within 3 nm of Stanford Stadium.", { src }));
        else rows.push(row("event", "yes", "No Stanford home game during your flight", "Within 3 nm of Stanford Stadium, game days are restricted. None during your window per the schedule.", { src }));
      } else rows.push(row("event", "cond", `${c.name}: not during ${c.when || "the event"}`, c.detail || "", { src }));
    }

    // ----- agl (terrain, 400 ft) -----
    {
      const over = route.wps.map((w, i) => [w.alt, i]).filter(([a]) => a > LIMITS.ALT_MAX);
      const smp = samplePoints(route), el = o.terrain && Array.isArray(o.terrain.elev) ? o.terrain.elev : null;
      const terrainOk = el && el.length === smp.length && el.every(Number.isFinite);
      if (over.length) {
        const wps = over.map(x => x[1]), alt = LIMITS.ALT_MAX;
        rows.push(row("agl", "no", `Planned at ${Math.max(...over.map(x => x[0]))} ft above takeoff (limit 400 ft)`,
          "49 U.S.C. 44809 and 14 CFR 107.51 cap you at 400 ft above the ground. The Part 107 structure exception isn't supported here.",
          { src:SRC.alt, legs:[...new Set(wps.flatMap(i => [i, i + 1]))], fix:{ kind:"lower", wps, alt, label:`Lower ${wpsLabel(wps)} to ${alt} ft` } }));
      } else if (!terrainOk) {
        rows.push(row("agl", "cond", "Ground height not checked", "Ground height not checked: altitudes are above takeoff. Over a slope or cliff you can exceed 400 ft above the ground.", { src:SRC.alt }));
      } else {
        const legBy = new Map(legs.map(g => [g.i, g]));
        const agl = smp.map((s, i) => hAt(legBy.get(s.leg), s.t) + (el[0] - el[i]) * M_FT);
        const rest = agl.slice(1), mx = Math.max(...agl), mn = Math.min(...rest);
        if (mx > LIMITS.ALT_MAX) {
          const bad = smp.map((s, i) => [s, agl[i]]).filter(([, a]) => a > LIMITS.ALT_MAX);
          const bl = [...new Set(bad.map(([s]) => s.leg))].sort((a, b) => a - b), wps = [...new Set(bl.flatMap(i => legWps(i, n)))].sort((a, b) => a - b);
          const excess = Math.ceil((mx - LIMITS.ALT_MAX) / 10) * 10, alt = Math.max(...wps.map(i => route.wps[i].alt)) - excess;
          rows.push(row("agl", "no", `About ${Math.round(mx / 10) * 10} ft above the ground on ${legsText(bl)}`,
            "The limit is 400 ft above the ground (49 U.S.C. 44809, 14 CFR 107.51). The Part 107 structure exception isn't supported here. Terrain model ~90 m.",
            { src:SRC.elev, legs:bl, ...(alt >= LIMITS.ALT_MIN ? { fix:{ kind:"lower", wps, alt, label:`Lower ${wpsLabel(wps)} to ${alt} ft` } } : {}) }));
        } else if (mn < BUF.TERRAIN_LOW_FT) {
          const k = rest.indexOf(mn) + 1, lg = smp[k].leg;
          rows.push(row("agl", "cond", `Ground rises to about ${Math.max(0, Math.round(mn))} ft below the drone near ${legsText([lg])}`,
            "Raise the waypoints. Terrain model ~90 m; trees and buildings not included.", { src:SRC.elev, legs:[lg] }));
        } else rows.push(row("agl", "yes", `Stays ${Math.round(mn)}–${Math.round(mx)} ft above the ground`, "Terrain model ~90 m; trees and buildings not included.", { src:SRC.elev }));
      }
    }

    // ----- ceiling (FAA facility map, LAANC) -----
    legCells.forEach((sp, i) => sp.forEach(x => { x.hmax = spanAgl(i, x.t0, x.t1); }));
    const allSpans = legCells.flat();
    const minCeil = allSpans.length ? Math.min(...allSpans.map(s => s.cell[4])) : null;
    const requestFt = allSpans.length ? Math.max(...allSpans.map(s => s.hmax)) : null;
    const faaSrc = { ...SRC.faaMap, ...((meta.faa_effective || [])[0] ? { date:`effective ${meta.faa_effective[0]}` } : {}) };
    if (incomplete) rows.push(row("ceiling", "unk", "FAA grid: map data didn't load", MISSING_TXT, { src:faaSrc }));
    else {
      const zero = legCells.flatMap((sp, i) => sp.filter(s => s.cell[4] === 0).map(s => ({ ...s, i })));
      const high = legCells.flatMap((sp, i) => sp.filter(s => s.cell[4] > 0 && s.hmax > s.cell[4]).map(s => ({ ...s, i })));
      const where = c => `${String(c[5] || "?").replace(/\//g, ", ")}, Class ${c[6] || "?"}`;
      if (zero.length) {
        const ls = [...new Set(zero.map(s => s.i))];
        rows.push(row("ceiling", "no", `0 ft on the FAA grid on ${legsText(ls)} (${where(zero[0].cell)})`,
          (pilot === "rec" ? "LAANC can't approve here. Recreational flyers need an FAA-approved fixed site or other FAA authorization."
                           : "LAANC can't approve. Request further coordination in FAA DroneZone (often weeks).") + " Move the route out of the highlighted area.",
          { legs:ls, src:faaSrc }));
      } else if (high.length) {
        const ls = [...new Set(high.map(s => s.i))].sort((a, b) => a - b), low = Math.min(...high.map(s => s.cell[4]));
        const s0 = high.find(s => s.cell[4] === low), wps = [...new Set(ls.flatMap(i => legWps(i, n)))].sort((a, b) => a - b);
        const alt = Math.floor(low / 10) * 10, apt = String(s0.cell[5] || "").split("/")[0] || "FAA";
        rows.push(row("ceiling", "no", `${legsText([s0.i], true)} is planned at ${Math.round(s0.hmax)} ft where the ${apt} ceiling is ${low} ft`,
          `LAANC can only approve up to the grid ceiling (${where(s0.cell)}).${pilot === "107" ? " Higher needs DroneZone." : ""}`,
          { legs:ls, src:faaSrc, ...(alt >= LIMITS.ALT_MIN ? { fix:{ kind:"lower", wps, alt, label:`Lower ${wpsLabel(wps)} to ${alt} ft` } } : {}) }));
      } else if (allSpans.length) {
        const c = allSpans.find(s => s.cell[4] === minCeil).cell;
        rows.push(row("ceiling", "cond", `LAANC required: request up to ${Math.round(requestFt)} ft`,
          `Ceiling ${minCeil} ft; ${where(c)}. Get LAANC approval in an FAA-approved app before flying.${pilot === "107" ? " Higher needs DroneZone." : ""}` +
          (terrainKnown ? " Heights include ground that drops below takeoff." : " Ground height not checked: FAA ceilings are above the ground, so a downhill route can be higher than planned."),
          { legs:[...new Set(legCells.flatMap((sp, i) => sp.length ? [i] : []))], src:faaSrc }));
      } else {
        // Non-towered airports are uncontrolled airspace (no grid), so nearness is an advisory, not a "no".
        let apt = null;
        for (const a of data.uncontrolledAirports || []) {
          const poly = { outer:a.outer, inner:[] };
          let d = inArea(lonlat(route.launch), poly) ? 0 : Infinity, dl = [];
          for (const g of legs) { const x = segPolyDistM(g.a, g.b, poly, P, BUF.APT_ADV_M + 1); if (x < d) { d = x; dl = [g.i]; } }
          if (d <= BUF.APT_ADV_M && (!apt || d < apt.d)) apt = { a, d, legs:dl };
        }
        if (apt) rows.push(row("ceiling", "cond", `Uncontrolled airspace, ${apt.d < 1 ? "over" : `${(apt.d / 1609.34).toFixed(1)} mi from`} ${apt.a.name}${apt.a.code ? ` (${apt.a.code})` : ""}`,
          "No tower, so no LAANC needed (up to 400 ft). Planes fly low here with no controller: keep the route out of the runway approach and departure paths, give way to every crewed aircraft, and stay low. Confirm in B4UFLY.",
          { src:SRC.b4ufly, legs:apt.legs }));
        else rows.push(row("ceiling", "yes", "No FAA grid under the route", "Usually uncontrolled up to 400 ft, no LAANC. Confirm in B4UFLY.", { src:faaSrc }));
      }
    }

    // ----- faacycle -----
    {
      const effS = data.faaEffective || (meta.faa_effective || [])[0], eff = Date.parse(effS);
      if (!Number.isFinite(eff)) rows.push(row("faacycle", "cond", "FAA grid cycle date unknown", "Check B4UFLY or your LAANC app.", { src:SRC.faaMap }));
      else if (+refDate(t, now) >= eff + 56 * 864e5) rows.push(row("faacycle", "cond", `Our FAA grid is from the cycle effective ${effS}`, "Check B4UFLY or your LAANC app.", { src:SRC.faaMap }));
    }

    // ----- launch / landing -----
    const endTile = p => missing.has(tileOf(lonlat(p), meta));
    const mkEnd = (p, acc, perm) => {
      const e = pointAnalysis(p[1], p[0], data, t, now, acc, P);
      if (endTile(p)) { e.top = null; e.r = null; e.st = "Not verified"; e.edge = null; }
      e.permission = !!perm && (e.st === "Not verified" || e.st === "Permit needed");
      return e;
    };
    const launch = mkEnd(route.launch, o.acc, o.permission.launch);
    const landing = route.land ? mkEnd(route.land, 0, o.permission.land) : null;
    const lPrefix = route.land ? "Take off" : "Take off & land";
    if (incomplete) {
      rows.push(row("launch", "unk", `${lPrefix}: map data didn't load`, MISSING_TXT));
      if (landing) rows.push(row("landing", "unk", "Land: map data didn't load", MISSING_TXT));
    } else {
      rows.push(endRow("launch", launch, launch.permission, lPrefix, o));
      if (landing) rows.push(endRow("landing", landing, landing.permission, "Land", o));
    }

    // ----- overflight -----
    const groups = new Map();
    if (incomplete) rows.push(row("overflight", "unk", "Fly over: map data didn't load", MISSING_TXT));
    else {
      for (const pc of raw) {
        const ov0 = pc.over, k = ov0.kind === "unmapped" ? "unmapped" : `${ov0.kind}|${ov0.area.rule}|${ov0.area.name}|${ov0.other ? ov0.other.rule + ov0.other.name : ""}`;
        const gr = groups.get(k) || { ...ov0, legs:new Set(), lenM:0 };
        gr.legs.add(pc.leg); gr.lenM += pc.lenM; groups.set(k, gr);
      }
      const ORD = { "Prohibited":0, "inside-site":1, "Permit needed":2, "Not verified":3, "unmapped":4, "Not restricted":5 };
      for (const gr of [...groups.values()].sort((a, b) => ORD[a.kind] - ORD[b.kind])) {
        const ls = [...gr.legs].sort((a, b) => a - b), a = gr.area, r = a ? rules[a.rule] : null, len = lenText(gr.lenM);
        const crosses = `${legsText(ls, true)} ${ls.length === 1 ? "crosses" : "cross"} ${a ? a.name : ""} for ${len}`;
        const owner = (r && r.landowner) || (a && a.owner) || (a && a.name) || "";
        if (gr.kind === "Prohibited") rows.push(row("overflight", "no", `${crosses}: ${owner} prohibits flying over it.`, (r && r.overflight_note) || "", { legs:ls, src:ruleSrc(r) }));
        else if (gr.kind === "inside-site") {
          const orl = rules[gr.other.rule];
          rows.push(row("overflight", "cond", `Stay inside the designated area at ${a.name}`,
            `Our outline is approximate and ${gr.other.name} ${ov(gr.other) === "Prohibited" ? "prohibits" : "needs a permit for"} flying over the land around it.`, { legs:ls, src:ruleSrc(orl) }));
        } else if (gr.kind === "Permit needed") rows.push(row("overflight", "cond", `${crosses}: fly over only with the permit`, firstSentence(r && r.permit_path) || (r && r.overflight_note) || "", { legs:ls, src:ruleSrc(r) }));
        else if (gr.kind === "Not verified") rows.push(row("overflight", "cond", `Fly-over rule not verified for ${a.name}`,
          `Don't count on it being allowed. ${crosses}.`, { ic:"unk", legs:ls, src:ruleSrc(r) }));
        else if (gr.kind === "unmapped") rows.push(row("overflight", "cond", "No local fly-over rule mapped (streets, homes, water)",
          `${len} on ${legsText(ls)}. Don't fly over people or private property without permission (Cal. Civ. Code 1708.8).`, { ic:"unk", legs:ls, src:SRC.civ }));
        else rows.push(row("overflight", "yes", `Fly over ${a.name}: not restricted by the local rule`, (r && r.overflight_note) || "", { legs:ls, src:ruleSrc(r) }));
      }
    }

    // ----- nearmiss -----
    if (incomplete) rows.push(row("nearmiss", "unk", "Near misses: map data didn't load", MISSING_TXT));
    else {
      const entered = new Set(raw.flatMap(pc => pc.areasIn.map(a => a.rule + "|" + a.name)));
      const near = new Map();
      for (const g of legs) for (const a of g._areas || areas.filter(x => boxHit(polyBox(x), padBox(segBox(g.a, g.b), BUF.EDGE_M, P)))) {
        const k = a.rule + "|" + a.name;
        if (entered.has(k) || !["Prohibited", "Permit needed"].includes(ov(a))) continue;
        const d = segPolyDistM(g.a, g.b, a, P, BUF.EDGE_M + 1);
        if (d > BUF.EDGE_M) continue;
        const cur = near.get(k) || { a, d:Infinity, legs:new Set() };
        cur.d = Math.min(cur.d, d); cur.legs.add(g.i); near.set(k, cur);
      }
      for (const x of [...near.values()].sort((p, q) => p.d - q.d)) {
        const ls = [...x.legs].sort((a, b) => a - b);
        rows.push(row("nearmiss", "cond", `${legsText(ls, true)} ${ls.length === 1 ? "passes" : "pass"} ${Math.round(x.d)} m from ${x.a.name} (no fly-over)`,
          "Outlines can be off.", { legs:ls, src:ruleSrc(rules[x.a.rule]) }));
      }
    }

    // ----- rth (info) -----
    const rthCells = cells.filter(c => boxHit(c, vb));
    const rthFt = Math.min(LIMITS.ALT_MAX, ...rthCells.map(c => c[4]));
    rows.push(row("rth", "info", rthFt === 0 ? "A straight return home can cross a 0 ft cell" : `Set return-to-home altitude at or below ${rthFt} ft`,
      rthFt === 0 ? "Set RTH to the lowest altitude or take manual control." : "DJI defaults are often 100–120 m. A straight return can cross anywhere in the route's box.", { src:faaSrc }));

    // ----- daylight -----
    if (o.sun && o.sun.rise && o.sun.set) {
      const rise = toDate(o.sun.rise), set = toDate(o.sun.set);
      const cr = new Date(+rise - 30 * 60e3), cs = new Date(+set + 30 * 60e3), sr = `Sunrise ${fmtTime(rise)}, sunset ${fmtTime(set)}.`;
      if (t >= rise && tEnd <= set) rows.push(row("daylight", "yes", "Daylight", sr, { src:SRC.night }));
      else {
        const tw = t >= cr && tEnd <= cs;
        rows.push(row("daylight", "cond", tw ? "Twilight" : "Night", `${sr} At night or twilight your drone needs anti-collision lighting visible for 3 statute miles.` +
          (pilot === "107" ? " Part 107 night flight also needs current training (14 CFR 107.29)." : ""), { src:SRC.night }));
      }
    }

    // ----- weather -----
    {
      const wx = o.weather;
      if (!wx) rows.push(row("weather", "unk", "Weather", "No forecast for that time (more than 16 days out, or offline).", { src:SRC.meteo }));
      else {
        const lv = !Number.isFinite(wx.gust) ? "unk" : wx.gust >= 25 ? "no" : wx.gust >= 15 || wx.rain >= 50 ? "cond" : "yes";
        rows.push(row("weather", lv, "Weather (forecast)", `Wind ${Math.round(wx.wind)} mph, gusts ${Math.round(wx.gust)} mph, ${wx.rain ?? "?"}% chance of rain.` +
          (wx.gust >= 25 ? " Too gusty for most small drones." : wx.gust >= 15 ? " Gusty: check your drone's wind limit." : ""), { src:SRC.meteo }));
      }
    }

    // ----- vlos -----
    const dists = allPts(route).slice(1).map(p => km(LL(route.launch), LL(p)) * 1000);
    const maxFromLaunchM = Math.max(0, ...dists);
    {
      const landD = route.land ? km(LL(route.launch), LL(route.land)) * 1000 : 0, msgs = [];
      let lv = "yes";
      if (maxFromLaunchM > BUF.VLOS_FAR_M) { lv = "cond"; msgs.push("Likely beyond visual line of sight: not allowed for recreational flyers; Part 107 needs a waiver (14 CFR 107.31). Shorten the route, or use a visual observer who can keep it in sight."); }
      else if (maxFromLaunchM > BUF.VLOS_WARN_M) { lv = "cond"; msgs.push("Small drones are hard to see past ~400 m; use a visual observer or shorten."); }
      if (landD > BUF.VLOS_WARN_M) { lv = "cond"; msgs.push("You'll need to move with the drone or use a visual observer."); }
      rows.push(row("vlos", lv, lv === "yes" ? "Stays within 400 m (1,300 ft); keep it in sight" : `Goes up to about ${lenText(maxFromLaunchM)} from the launch`,
        (msgs.join(" ") || "Estimate from the launch point.") + (lv === "yes" ? "" : " (Estimate from the launch point.)"), { src:SRC.vlos }));
    }

    // ----- time -----
    const lengthM = legs.reduce((s, g) => s + g.lenM, 0);
    const W = route.wps, vert = W[0].alt + W.slice(1).reduce((s, w, i) => s + Math.abs(w.alt - W[i].alt), 0) + W[n - 1].alt;
    const estMin = lengthM / 5 / 60 + (vert * FT_M / 3) / 60 + 1;
    {
      const msgs = [];
      if (estMin > BUF.LONG_MIN) msgs.push("More than one battery for many drones; plan a landing to swap.");
      if (estMin > windowMin) msgs.push("Longer than your planned window.");
      rows.push(row("time", msgs.length ? "cond" : "yes", `About ${Math.round(estMin)} min of flying`,
        msgs.length ? msgs.join(" ") : `≈ ${Math.round(estMin)} min at 11 mph (estimate).`, { src:SRC.est }));
    }

    // ----- reminders (info) -----
    rows.push(row("reminders", "info", pilot === "107" ? "Part 107 paperwork" : "Recreational paperwork",
      (pilot === "107" ? "Carry your remote pilot certificate. Drone registered under Part 107, marked, Remote ID on."
                       : "Carry your TRUST certificate. Drone over 250 g registered and marked, Remote ID on. Follow a community-based safety organization's guidelines.") +
      " Not checked: people, roads, wildlife, obstacles, heliports, posted signs, temporary closures. Follow posted signs and officers' instructions.",
      { src:pilot === "107" ? SRC.p107 : SRC.rec }));

    // ----- order, verdict -----
    const ordIdx = r => { const i = HEADLINE_ORDER.indexOf(r.id); return i >= 0 ? i : HEADLINE_ORDER.length + INFO_ORDER.indexOf(r.id) + 1; };
    const sorted = rows.map((r, i) => [r, i]).sort((a, b) => (a[0].level === "info") - (b[0].level === "info") || ordIdx(a[0]) - ordIdx(b[0]) || a[1] - b[1]).map(x => x[0]);
    const level = worst(sorted.map(r => r.level));
    const head = sorted.find(r => r.level === level && r.level !== "info") || sorted[0];

    // Sub-lines.
    const endTxt = e => e.permission ? "permission stated by you" : `${e.st}${e.top ? " at " + e.top.name : " (no mapped area)"}`;
    const ends = incomplete ? "Take off & land: map data didn't load"
      : route.land ? `Take off: ${endTxt(launch)} · Land: ${endTxt(landing)}` : `Take off & land: ${endTxt(launch)} · land where you took off`;
    let over;
    if (incomplete) over = "Fly over: map data didn't load";
    else {
      const gs = [...groups.values()], cnt = k => gs.filter(g => g.kind === k).length, parts = [];
      const np = cnt("Prohibited"), nn = cnt("Permit needed"), nv = cnt("Not verified"), nr = cnt("Not restricted"), ns = cnt("inside-site");
      const um = gs.filter(g => g.kind === "unmapped").reduce((s, g) => s + g.lenM, 0);
      if (np) parts.push(`${np} ${plural(np, "area prohibits", "areas prohibit")} it`);
      if (ns) parts.push("stay inside the designated area");
      if (nn) parts.push(`${nn} ${plural(nn, "needs", "need")} a permit`);
      if (nv) parts.push(`${nv} not verified`);
      if (um >= 1) parts.push(`${lenText(um)} over unmapped land`);
      if (nr) parts.push(`${nr} not restricted`);
      over = `Fly over: ${parts.join(" · ") || "nothing mapped"}`;
    }

    const legsOut = legs.map(g => {
      const ps = pieces.filter(p => p.leg === g.i), sp = legCells[g.i];
      const out = { i:g.i, a:g.a, b:g.b, h0:g.h0, h1:g.h1, lenM:g.lenM, ret:g.ret };
      out.level = ps.length ? worst(ps.map(p => p.ic)) : "yes";
      out.minCeil = sp.length ? Math.min(...sp.map(s => s.cell[4])) : null;
      return out;
    });
    const stripEnd = e => e && { pt:e.pt, top:e.top, r:e.r, st:e.st, permission:e.permission, edge:e.edge };
    legs.forEach(g => { delete g._areas; });
    return {
      level, label:LABEL[level], cls:CLS[level], headline:head ? head.title : "", sub:{ ends, over }, rows:sorted,
      pieces, legs:legsOut, launch:stripEnd(launch), landing:stripEnd(landing),
      stats:{ lengthM, estMin, maxAltFt:Math.max(...W.map(w => w.alt)), maxFromLaunchM, minCeil, requestFt, rthFt },
      exportable:level !== "no",
    };
  }
  const OVLEVEL = { "Prohibited":{ level:"no", ic:"no" }, "Permit needed":{ level:"cond", ic:"cond" }, "Not verified":{ level:"cond", ic:"unk" }, "Not restricted":{ level:"yes", ic:"yes" } };

  // ---------- fixes ----------
  function applyFix(route, fix) {
    const r = { launch:[...route.launch], wps:route.wps.map(w => ({ ...w })), land:route.land ? [...route.land] : null };
    if (!fix) return r;
    if (fix.kind === "lower") for (const i of fix.wps || []) { if (r.wps[i]) r.wps[i].alt = Math.min(r.wps[i].alt, fix.alt); }
    else if (fix.kind === "land-home") r.land = null;
    return r;
  }

  // ---------- exports ----------
  const xml = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&apos;" }[c]));
  const altM = ft => (ft * FT_M).toFixed(1);
  const reasonOf = res => res ? `${res.label}: ${stripPeriod(res.headline)}${(() => { const f = (res.rows || []).find(r => r.fix); return f ? ` (${f.fix.label})` : ""; })()}` : "Not checked";
  const checkedAt = (res, now) => toDate((res && res.opts && res.opts.now) || now || new Date()).toISOString();
  const defName = route => `Route from ${f5(route.launch[0])}, ${f5(route.launch[1])}`;
  function routePts(route) {
    const out = [{ name:"Launch", lat:route.launch[0], lon:route.launch[1], alt:0 }];
    route.wps.forEach((w, i) => out.push({ name:`WP${i + 1}`, lat:w.lat, lon:w.lon, alt:w.alt }));
    out.push(route.land ? { name:"Land", lat:route.land[0], lon:route.land[1], alt:0 } : { name:"Launch (return)", lat:route.launch[0], lon:route.launch[1], alt:0 });
    return out;
  }
  function toGpx(route, res, { name, link, now } = {}) {
    const nm = name || defName(route), when = toDate(now || (res && res.opts && res.opts.now) || new Date()).toISOString();
    const desc = `${stripPeriod(reasonOf(res))}. Checked ${checkedAt(res, now)}. Altitudes are feet above takeoff (cil:alt_ft); ele omitted on purpose. Not legal advice and not a permit.`;
    const pts = routePts(route);
    const wpt = p => `  <wpt lat="${f5(p.lat)}" lon="${f5(p.lon)}"><name>${xml(p.name)}</name></wpt>`;
    const rtept = p => `    <rtept lat="${f5(p.lat)}" lon="${f5(p.lon)}"><name>${xml(p.name)}</name><desc>${p.alt} ft above takeoff</desc><extensions><cil:alt_ft>${p.alt}</cil:alt_ft></extensions></rtept>`;
    return [
      `<?xml version="1.0" encoding="UTF-8"?>`,
      `<gpx version="1.1" creator="launch.natwong.dev" xmlns="http://www.topografix.com/GPX/1/1" xmlns:cil="https://launch.natwong.dev/xmlns/route/1">`,
      `  <metadata><name>${xml(nm)}</name><desc>${xml(desc)}</desc>${link ? `<link href="${xml(link)}"><text>Route check</text></link>` : ""}<time>${when}</time></metadata>`,
      wpt(pts[0]), ...(route.land ? [wpt(pts[pts.length - 1])] : []),
      `  <rte><name>${xml(nm)}</name>`, ...pts.map(rtept), `  </rte>`,
      `</gpx>`, ""].join("\n");
  }
  function toKml(route, res, { name, link, now, terrain } = {}) {
    const nm = name || defName(route), W = route.wps, n = W.length;
    const smp = samplePoints(route), el = terrain && Array.isArray(terrain.elev) && terrain.elev.length === smp.length && terrain.elev.every(Number.isFinite) ? terrain.elev : null;
    const abs = !!el, endIdx = smp.length - 1, g0 = el ? el[0] : 0, gEnd = el ? el[endIdx] : 0;
    const z = ft => abs ? (g0 + ft * FT_M).toFixed(1) : altM(ft);
    const c = (p, zz) => `${f5(p[1])},${f5(p[0])},${zz}`;
    const end = route.land || route.launch;
    const coords = [c(route.launch, abs ? g0.toFixed(1) : "0"), c(route.launch, z(W[0].alt)), ...W.map(w => c([w.lat, w.lon], z(w.alt))),
                    c(end, z(W[n - 1].alt)), c(end, abs ? gEnd.toFixed(1) : "0")];
    const style = res ? `leg-${res.level}` : "leg-unk";
    const note = abs ? "Heights are metres above sea level (takeoff ground from Open-Meteo elevation + feet above takeoff)."
                     : "Heights are above takeoff, shown relative to ground.";
    const desc = `${stripPeriod(reasonOf(res))}. Checked ${checkedAt(res, now)}. ${note}${link ? ` ${link}` : ""} Not legal advice and not a permit.`;
    const pm = (label, p) => `    <Placemark><name>${xml(label)}</name><Point><coordinates>${f5(p[1])},${f5(p[0])},0</coordinates></Point></Placemark>`;
    const st = (id, col) => `    <Style id="${id}"><LineStyle><color>${col}</color><width>4</width></LineStyle></Style>`;
    return [
      `<?xml version="1.0" encoding="UTF-8"?>`,
      `<kml xmlns="http://www.opengis.net/kml/2.2">`,
      `  <Document>`,
      `    <name>${xml(nm)}</name>`,
      `    <description>${xml(desc)}</description>`,
      st("leg-no", "ff202dd9"), st("leg-cond", "ff0990f7"), st("leg-unk", "ff857066"), st("leg-yes", "ff6ab712"),
      `    <Placemark><name>Flight path</name><styleUrl>#${style}</styleUrl><LineString><altitudeMode>${abs ? "absolute" : "relativeToGround"}</altitudeMode><coordinates>${coords.join(" ")}</coordinates></LineString></Placemark>`,
      pm("Launch", route.launch), ...W.map((w, i) => pm(`WP${i + 1} · ${w.alt} ft`, [w.lat, w.lon])), ...(route.land ? [pm("Land", route.land)] : []),
      `  </Document>`,
      `</kml>`, ""].join("\n");
  }
  function bearingDeg(a, b) { // true initial bearing a -> b, a/b = [lat, lon]
    const r = x => x * Math.PI / 180, f1 = r(a[0]), f2 = r(b[0]), dl = r(b[1] - a[1]);
    const y = Math.sin(dl) * Math.cos(f2), x = Math.cos(f1) * Math.sin(f2) - Math.sin(f1) * Math.cos(f2) * Math.cos(dl);
    return ((Math.atan2(y, x) * 180 / Math.PI) + 360) % 360;
  }
  function toLitchiCsv(route) {
    const W = route.wps, end = route.land || route.launch;
    const pts = [...W.map(w => ({ lat:w.lat, lon:w.lon, alt:w.alt })), { lat:end[0], lon:end[1], alt:W[W.length - 1].alt }];
    const heads = pts.map((p, i) => i + 1 < pts.length ? Math.round(bearingDeg([p.lat, p.lon], [pts[i + 1].lat, pts[i + 1].lon])) % 360 : null);
    for (let i = heads.length - 1; i >= 0; i--) if (heads[i] === null) heads[i] = i > 0 ? heads[i - 1] : 0;
    const actions = Array.from({ length:15 }, () => "-1,0").join(",");
    const lines = pts.map((p, i) => [p.lat.toFixed(6), p.lon.toFixed(6), altM(p.alt), heads[i], 0, 0, 0, 0, actions, 0, 0, 0, 0, 0, 0, -1, -1].join(","));
    return [LITCHI_HEADER, ...lines].join("\n") + "\n";
  }

  // Why a landowner answer is "Unknown" (Not verified), in plain words. agencyRules = MAP.meta.agency_rules:
  // {agency: [[rule id, where it applies]]}. Never says or implies that flying is allowed.
  function whyUnknown(r, top, agencyRules = {}) {
    if (!r) return "We haven't verified the landowner's rule.";
    const owner = (top && top.owner) || r.landowner || "this landowner";
    if (r.auto === "yes") {
      const elsewhere = (agencyRules[owner] || []).filter(([id]) => id !== r.id);
      if (elsewhere.length) return `We researched ${owner}'s drone rule for ${elsewhere.map(e => e[1]).join(" and ")}, but not for this county yet.`;
      return `We haven't researched ${owner}'s drone rule yet.`;
    }
    if (r.takeoff_landing === "Permitted" || r.takeoff_landing === "Permit needed") {
      if (r.confidence === "low") return "The rule we found may allow it, but our evidence is weak (low confidence), so we don't show it as allowed.";
      return `This rule was last verified ${r.verified_on || "a while ago"} and is due for a re-check, so we don't show it as allowed.`;
    }
    if (r.source_url) return `We read ${r.section_cite || "the landowner's rules"}${r.verified_on ? ` (${r.verified_on})` : ""}, and it doesn't settle whether drones can take off here.`;
    return "We haven't verified the landowner's rule.";
  }

  // Map tiles (scripts/build_map.py encode_tile): v2 is a string table plus one positional array per area, so repeated
  // owner/rule/city strings and key names aren't sent thousands of times. v1 tiles ({areas:[{...}]}) pass through unchanged.
  // Area row: [id, name, rule, kind, owner, access, city, county, src, outer, inner, pt]; strings are indexes into t.s,
  // src null = "CPAD holding <n> (GreenInfo Network)" for cpad-<n> ids.
  function decodeTile(t) {
    if (!t || t.v !== 2) return t;
    const S = t.s, str = i => i == null || i < 0 ? "" : S[i];
    const areas = t.a.map(r => {
      const id = r[0], src = r[8] == null ? (id.startsWith("cpad-") ? `CPAD holding ${id.slice(5)} (GreenInfo Network)` : "") : str(r[8]);
      const a = { id, name:str(r[1]), rule:str(r[2]), kind:str(r[3]), owner:str(r[4]), access:str(r[5]), city:str(r[6]),
                  outer:r[9], inner:r[10] || [], geom_source:src, pt:r[11] };
      const county = str(r[7]);
      if (county) a.county = county;
      return a;
    });
    const out = { areas, faa:t.faa || [] };
    if (t.shapes) out.shapes = t.shapes;
    return out;
  }

  const API = {
    VERSION, LIMITS, decodeTile, whyUnknown, BUF, EXPIRE_DAYS, RANK, OVRANK, LABEL, CLS, LITCHI_HEADER, HEADLINE_ORDER,
    worst, statusOf, overStatusOf, decide, gamesOverlapping, CONFIDENT,
    legsOf, requiredTiles, samplePoints, validate, keyOf, analyze, defaultAlt,
    encode, decode,
    toGpx, toKml, toLitchiCsv, applyFix,
    geom:{ proj, inRing, inArea, segCross, clipRect, segSegDistM, segRingDistM, circleSpan, ptSegDistM, splitLeg, legCellSpans, cellAt },
  };
  if (typeof module === "object" && module.exports) module.exports = API; else root.RouteCore = API;
})(typeof globalThis !== "undefined" ? globalThis : this);
