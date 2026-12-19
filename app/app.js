/* Can I launch here? Palo Alto map beta. Plain JS, no build step. */
"use strict";
window.__initialSearch = location.search; // check() rewrites the URL; plan.js needs the original (card links)
const REPORT_TO = "natwong@stanford.edu"; // where "Report a problem" emails go
const STALE_DAYS = 90;    // show "re-check due" after this
const EXPIRE_DAYS = 180;  // after this, "Permitted" is shown as Not verified
const EDGE_M = 40;        // warn when this close to a boundary (or GPS accuracy, if worse)

const $ = s => document.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;" }[c]));
const dash = s => (s || "Not verified").replace(/ /g, "-");
// Colours come from the CSS tokens in app.css (:root), never literals here: tok("--no") etc.
const tok = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const COLOR = { "Prohibited":tok("--no"), "Permit needed":tok("--cond"), "Permitted":tok("--yes"), "Not verified":tok("--unk") };
const store = { get:(k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch (e) { return d; } },
                set:(k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} } };
let pilot = store.get("pilot", "rec");

// ---------- rules ----------
const daysSince = d => d ? Math.floor((Date.now() - new Date(d + "T00:00:00")) / 864e5) : Infinity;
function seasonallyClosed(r, d = new Date()) {
  if (!r.closed_dates) return false;
  const [a, b] = r.closed_dates.split("/");
  const md = String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
  return a <= b ? md >= a && md <= b : md >= a || md <= b;
}
// Last time the rule was confirmed: a human check, or the weekly job finding the quoted text still on the source page.
const lastChecked = r => [r.verified_on, r.auto_status === "match" ? r.auto_checked_on : ""].filter(Boolean).sort().pop() || "";
// Never show something as allowed unless it is cited, confident, current and in season.
// One implementation (route-core.js) for point and route mode: an empty or unknown status, a blank confidence or a
// malformed date are all Not verified there, so they can never fall through to a yes here.
const statusOf = r => RouteCore.statusOf(r);
const firstSentence = s => { const m = String(s || "").match(/^.*?[.;](\s|$)/); return (m ? m[0] : s || "").trim(); };

// ---------- geometry ----------
const M_LAT = 111320, M_LON = 111320 * Math.cos(37.43 * Math.PI / 180);
function inRing([x, y], ring) {
  let c = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, yi] = ring[i], [xj, yj] = ring[j];
    if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) c = !c;
  }
  return c;
}
const inArea = (pt, a) => a.outer.some(r => inRing(pt, r)) && !a.inner.some(r => inRing(pt, r));
function edgeDistM([x, y], a) {
  let best = Infinity;
  for (const ring of [...a.outer, ...a.inner]) for (let i = 1; i < ring.length; i++) {
    const ax = (ring[i - 1][0] - x) * M_LON, ay = (ring[i - 1][1] - y) * M_LAT;
    const bx = (ring[i][0] - x) * M_LON, by = (ring[i][1] - y) * M_LAT;
    const dx = bx - ax, dy = by - ay, L2 = dx * dx + dy * dy;
    const t = L2 ? Math.max(0, Math.min(1, -(ax * dx + ay * dy) / L2)) : 0;
    best = Math.min(best, Math.hypot(ax + t * dx, ay + t * dy));
  }
  return best;
}
const ringArea = r => Math.abs(r.reduce((s, [x1, y1], i) => { const [x2, y2] = r[(i + 1) % r.length]; return s + x1 * y2 - x2 * y1; }, 0)) / 2;
const km = (a, b) => {
  const R = 6371, r = x => x * Math.PI / 180, dLat = r(b.lat - a.lat), dLon = r(b.lon - a.lon);
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(r(a.lat)) * Math.cos(r(b.lat)) * Math.sin(dLon / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(h));
};
const mi = k => k < 0.3 ? Math.round(k * 3280.84 / 10) * 10 + " ft" : (k * 0.621371).toFixed(1) + " mi";

// ---------- map ----------
const [W, S, E, N] = MAP.meta.bbox;
// Inside the covered counties (Census outlines; MAP.meta.region names them), not just the bounding box.
const REGION = MAP.meta.region || { label:"Bay Area", long:"the nine Bay Area counties" };
const inBay = (lat, lon) => lon >= W && lon <= E && lat >= S && lat <= N && (MAP.counties || []).some(c => c.outer.some(r => inRing([lon, lat], r)));
document.querySelectorAll("[data-region]").forEach(el => { el.textContent = REGION.label; });
const map = L.map("map", { zoomControl:false, preferCanvas:true, maxBounds:[[S - .5, W - .6], [N + .5, E + .6]], minZoom:8, tap:true })
  .setView([37.45, -122.17], 11);
const canvas = L.canvas({ padding:0.4, tolerance:0 });

// ---------- textures + High sun (BRIEF §3, §5) ----------
// Each state has a texture as well as a colour (hatch = no, dash band = permit, stipple = not verified, solid = yes), so the
// map still reads in greyscale and glare. Patterns are small canvases drawn in the state colour; High sun raises their alpha.
const sunOn = () => document.documentElement.hasAttribute("data-sun");
try { if (localStorage.getItem("sun") === "1") document.documentElement.setAttribute("data-sun", ""); } catch (e) { /* storage blocked: default look */ }
function makePatterns() {
  const a = sunOn() ? 1 : .85, mk = (draw, n) => { const c = document.createElement("canvas"); c.width = c.height = n; const x = c.getContext("2d");
    x.globalAlpha = a; draw(x, n); return x.createPattern(c, "repeat"); };
  return {
    "Prohibited": mk((x, n) => { x.strokeStyle = COLOR["Prohibited"]; x.lineWidth = 2; x.beginPath();
      for (const o of [-n, 0, n]) { x.moveTo(o, n); x.lineTo(o + n, 0); } x.stroke(); }, 8),
    "Permit needed": mk((x, n) => { x.fillStyle = COLOR["Permit needed"]; x.fillRect(0, 0, n, 3); }, 9),
    "Not verified": mk((x, n) => { x.fillStyle = COLOR["Not verified"]; x.beginPath(); x.arc(2.5, 2.5, 1.3, 0, 7); x.fill(); }, 6),
  };
}
let PAT = makePatterns();
// Leaflet's canvas renderer fills with a colour; let a layer ask for a pattern on top of its (light) tint.
const _fillStroke = L.Canvas.prototype._fillStroke;
L.Canvas.include({ _fillStroke(ctx, layer) {
  _fillStroke.call(this, ctx, layer);
  const p = layer.options.fillPattern;
  if (p) { ctx.globalAlpha = 1; ctx.fillStyle = p; ctx.fill(layer.options.fillRule || "evenodd"); }
} });
const areaStyle = st => st === "Permitted" ? { fillOpacity:.35, fillPattern:null }
  : { fillOpacity: st === "Not verified" ? .05 : .1, fillPattern:PAT[st] || null };
L.control.zoom({ position:"bottomleft" }).addTo(map);
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom:19, className:"basemap",
  attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors · CPAD · FAA UAS Facility Maps' }).addTo(map);

// zeroLayer: FAA 0 ft cells, always shown (they make the answer "No"); airLayer: the other ceilings, behind the ✈︎ button.
const zeroLayer = L.layerGroup().addTo(map), airLayer = L.layerGroup(), airLabels = L.layerGroup(), areaLayer = L.layerGroup().addTo(map), overLayer = L.layerGroup();
const ceilStyle = c => c === 0 ? [tok("--ceil-0"), .30] : c <= 100 ? [tok("--ceil-100"), .22] : c <= 300 ? [tok("--ceil-300"), .18] : [tok("--ceil-400"), .10];
function restrictsOverRule(r) { return r && ["Prohibited", "Permit needed"].includes(r.overflight); }
const toLL = rings => rings.map(r => r.map(([x, y]) => [y, x]));

// Geometry arrives in tiles (0.2 degrees) as you pan; check() loads what it needs first.
MAP.areas = []; MAP.faa = [];
const seenArea = new Set(), loadedTiles = new Map();
const tileKey = (x, y) => `${Math.floor((x + 180) / MAP.meta.tile)}_${Math.floor((y + 90) / MAP.meta.tile)}`;
function tilesIn(w, s, e, n) {
  const out = [], T = MAP.meta.tile;
  for (let tx = Math.floor((w + 180) / T); tx <= Math.floor((e + 180) / T); tx++)
    for (let ty = Math.floor((s + 90) / T); ty <= Math.floor((n + 90) / T); ty++) { const k = `${tx}_${ty}`; if (MAP.meta.tiles[k]) out.push(k); }
  return out;
}
function addTile(t) {
  const fresh = [];
  for (const a of t.areas) {
    if (seenArea.has(a.id)) continue;
    seenArea.add(a.id);
    a.size = a.outer.reduce((s2, r) => s2 + ringArea(r), 0);
    const pts = a.outer.flat();
    a.bbox = [Math.min(...pts.map(p => p[0])), Math.min(...pts.map(p => p[1])), Math.max(...pts.map(p => p[0])), Math.max(...pts.map(p => p[1]))];
    MAP.areas.push(a); fresh.push(a);
  }
  // Big areas first so small ones draw on top.
  fresh.sort((a, b) => b.size - a.size).forEach(a => {
    // Airport property is drawn as a no: the verdict there is "No" without the airport's written permission.
    const st = a.kind === "airport" ? "Prohibited" : statusOf(MAP.rules[a.rule]);
    const poly = L.polygon(toLL([...a.outer, ...a.inner]), { renderer:canvas, interactive:false, color:COLOR[st], weight: st === "Not verified" ? 1 : 1.5,
      dashArray: st === "Not verified" ? "4 4" : null, fillColor:COLOR[st], ...areaStyle(st) });
    poly._st = st; poly.addTo(areaLayer);
    if (restrictsOverRule(MAP.rules[a.rule])) L.polygon(toLL([...a.outer, ...a.inner]), { renderer:canvas, interactive:false,
      color:tok("--nsufr"), weight:2.5, dashArray:"1 6", lineCap:"round", fill:false }).addTo(overLayer);
  });
  for (const c of t.faa) {
    MAP.faa.push(c);
    const [x1, y1, x2, y2, ceil] = c, [col, op] = ceilStyle(ceil);
    if (ceil === 0) L.rectangle([[y1, x1], [y2, x2]], { renderer:canvas, interactive:false, color:tok("--ceil-edge-0"), weight:.6, opacity:.5, fillColor:col, fillOpacity:.2 }).addTo(zeroLayer);
    else L.rectangle([[y1, x1], [y2, x2]], { renderer:canvas, interactive:false, color:tok("--ceil-edge"), weight:.5, opacity:.45, fillColor:col, fillOpacity:op }).addTo(airLayer);
  }
}
// Big areas (national forests, big parks) are stored once in tiles/s/<id>.json; a tile lists the ones it touches.
// A tile only counts as loaded once its shapes are in too, so a check never runs on part of an area.
const loadedShapes = new Map();
const getJson = u => fetch(u).then(r => { if (!r.ok) throw new Error(`${u} ${r.status}`); return r.json(); });
function ensureShapes(ids) {
  return Promise.all(ids.map(id => {
    if (!loadedShapes.has(id)) loadedShapes.set(id, getJson(`tiles/s/${id}.json`).then(t => addTile(RouteCore.decodeTile(t)))
      .catch(e => { loadedShapes.delete(id); throw e; }));
    return loadedShapes.get(id);
  }));
}
// Rule display text (quotes, caveats, permit steps, cites) and change history (_history) live in rules-detail.json, merged into MAP.rules the first
// time any tiles load. Every answer waits for tiles, so the text is always there before it is shown.
let detailLoad = null;
const ensureDetails = () => detailLoad || (detailLoad = getJson("rules-detail.json")
  .then(D => { if (D._history) MAP.history = D._history; for (const k in D) if (MAP.rules[k]) Object.assign(MAP.rules[k], D[k]); })
  .catch(() => { detailLoad = null; }));
function ensureTiles(keys) {
  return Promise.all([ensureDetails(), ...keys.map(k => {
    if (!loadedTiles.has(k)) loadedTiles.set(k, getJson(`tiles/${k}.json`).then(RouteCore.decodeTile).then(t => ensureShapes(t.shapes || []).then(() => addTile(t)))
      .catch(() => { loadedTiles.delete(k); }));
    return loadedTiles.get(k);
  })]);
}
const ensureAround = (lat, lon, m) => ensureTiles(tilesIn(lon - m / M_LON, lat - m / M_LAT, lon + m / M_LON, lat + m / M_LAT));
// Draw what's in view (zoomed out past 11 the map shows places to fly only, to keep phones fast).
const MIN_AREA_ZOOM = 11;
function syncView() {
  const z = map.getZoom(), b = map.getBounds();
  $("#zoom-hint").hidden = z >= MIN_AREA_ZOOM;
  if (z >= MIN_AREA_ZOOM) { areaLayer.addTo(map); zeroLayer.addTo(map); ensureTiles(tilesIn(b.getWest(), b.getSouth(), b.getEast(), b.getNorth()).slice(0, 16)).then(syncLabels); }
  else { areaLayer.remove(); zeroLayer.remove(); }
}
// Ceiling labels only for grid cells on screen at zoom 14+ (thousands of DOM labels would be slow).
function syncLabels() {
  airLabels.clearLayers();
  if (!store.get("air", false) || map.getZoom() < 14) return airLabels.remove();
  const b = map.getBounds();
  MAP.faa.filter(([x1, y1, x2, y2]) => x2 >= b.getWest() && x1 <= b.getEast() && y2 >= b.getSouth() && y1 <= b.getNorth()).slice(0, 400)
    .forEach(([x1, y1, x2, y2, ceil]) => L.marker([(y1 + y2) / 2, (x1 + x2) / 2], { interactive:false, keyboard:false,
      icon:L.divIcon({ className:"ceil", html:String(ceil), iconSize:[30, 12] }) }).addTo(airLabels));
  airLabels.addTo(map);
}
const syncAir = () => { const on = store.get("air", false);
  on ? airLayer.addTo(map) : airLayer.remove();
  syncLabels();
  $("#btn-air").classList.toggle("on", on); };
map.on("moveend", () => { syncView(); syncLabels(); }); syncAir(); syncView();

// Federal cautions: hard no-fly polygons (national security) and event TFR circles (stadium).
(MAP.cautions || []).forEach(c => c.outer
  ? L.polygon(toLL([...c.outer, ...c.inner]), { renderer:canvas, color:tok("--nsufr"), weight:2, fillColor:tok("--nsufr"), fillOpacity:.22, interactive:false }).addTo(map)
  : L.circle([c.lat, c.lon], { renderer:canvas, radius:c.radius_m, color:tok("--event"), weight:1.5, dashArray:"6 4", fill:false, interactive:false }).addTo(map));

const syncOver = () => { const on = store.get("over", false); on ? overLayer.addTo(map) : overLayer.remove(); $("#btn-over").classList.toggle("on", on); };

// Places you can fly (with conditions). Spots outside the map bbox still count for "nearest".
const SPOTS = MAP.spots.map(id => MAP.rules[id]).filter(Boolean).map(r => ({ r, lat:+r.lat, lon:+r.lon, st:statusOf(r) }))
  .filter(s => s.st === "Permitted" || s.st === "Permit needed");
// Launch pins: 30 px circles with a cream ring and a white chevron; pine for open, ochre for permit/membership (never pine).
SPOTS.forEach(s => L.marker([s.lat, s.lon], { title:s.r.unit_name, icon:L.divIcon({ className:"",
  html:`<div class="spot-pin ${s.st === "Permitted" ? "yes" : "cond"}"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3.5 10.5 8 5.5l4.5 5"/></svg></div>`,
  iconSize:[30, 30], iconAnchor:[15, 15] }) })
  .on("click", () => { map.setView([s.lat, s.lon], Math.max(map.getZoom(), 15)); if (routeOn()) return Route.tap(s.lat, s.lon, "spot"); check(s.lat, s.lon, "spot"); }).addTo(map));

// ---------- live TFRs ----------
// /api/tfr proxies the FAA TFR feed (tfr.faa.gov has no CORS). If it fails or we're offline, say so instead of implying "none".
let liveTfrs = [], tfrStatus = "checking", tfrFetchedAt = null, tfrArea = null;
const tfrLayer = L.layerGroup().addTo(map); // cleared on each refresh so repeat loads don't stack outlines
async function loadTfrs() {
  try {
    const res = await fetch("/api/tfr", { cache:"no-store" });
    if (!res.ok) throw new Error(res.status);
    const j = await res.json();
    tfrFetchedAt = new Date(j.fetched); tfrArea = j.area || null;
    liveTfrs = j.tfrs.map(t => ({ ...t, severity:"no", name:`Active TFR: ${t.name}`, detail:`${t.detail} (FAA NOTAM ${t.notam}).`, source_url:`https://tfr.faa.gov/` }));
    tfrLayer.clearLayers();
    liveTfrs.forEach(c => L.polygon([...c.outer, ...c.inner].map(r => r.map(([x, y]) => [y, x])), { color:tok("--tfr"), weight:2, dashArray:"3 3", fillColor:tok("--tfr"), fillOpacity:.15, interactive:false }).addTo(tfrLayer));
    tfrStatus = `checked ${new Date(j.fetched).toLocaleTimeString([], { hour:"numeric", minute:"2-digit" })}`;
  } catch (e) { tfrStatus = "couldn't check live TFRs right now"; }
  refresh();
}

// ---------- airspace + verdict ----------
function cellAt([x, y]) {
  // Overlapping or shared-edge cells: the lowest ceiling wins.
  const c = MAP.faa.filter(([x1, y1, x2, y2]) => x >= x1 && x <= x2 && y >= y1 && y <= y2).sort((a, b) => a[4] - b[4])[0];
  return c && { ceil:c[4], apts:c[5], cls:c[6] };
}
function cautionsAt(lat, lon) {
  const pt = [lon, lat];
  return [...(MAP.cautions || []), ...liveTfrs].filter(c => c.outer ? inArea(pt, c) : km({ lat, lon }, c) * 1000 <= c.radius_m);
}
// Airports without a control tower sit in uncontrolled airspace, so the FAA grid doesn't cover them. Authorization
// depends on airspace class, not distance, so being near one is an advisory (planes fly low there), never a "no".
// APT_ADV_M is a rough traffic-pattern-and-approach distance, not a legal limit.
const APT_ADV_M = RouteCore.BUF.APT_ADV_M;
function uncontrolledAirportNear(pt) {
  const dLat = APT_ADV_M / M_LAT, dLon = APT_ADV_M / M_LON;
  return (MAP.uncontrolled_airports || [])
    .filter(a => pt[0] >= a.bbox[0] - dLon && pt[0] <= a.bbox[2] + dLon && pt[1] >= a.bbox[1] - dLat && pt[1] <= a.bbox[3] + dLat)
    .map(a => ({ a, d:inArea(pt, { outer:a.outer, inner:[] }) ? 0 : edgeDistM(pt, { outer:a.outer, inner:[] }) }))
    .filter(x => x.d <= APT_ADV_M).sort((x, y) => x.d - y.d)[0] || null;
}
const aptLabel = n => `${esc(n.a.name)}${n.a.code ? ` (${esc(n.a.code)})` : ""}`;
function airCheck(cell, pt) {
  const where = cell && `Class ${esc(cell.cls || "?")} airspace (${esc(cell.apts.replace(/\//g, ", "))})`;
  const apt = !cell && pt ? uncontrolledAirportNear(pt) : null;
  if (apt) return { ic:"cond", t:`Uncontrolled airspace, ${apt.d < 1 ? "on" : `${(apt.d / 1609.34).toFixed(1)} mi from`} ${aptLabel(apt)}`,
    d:`No tower here, so no LAANC or FAA authorization is needed (up to 400 ft). But planes take off and land at low altitude with no controller: stay out of the runway approach and departure paths, give way to every crewed aircraft, and stay low. Confirm in <a target="_blank" rel="noopener" href="https://www.faa.gov/uas/getting_started/b4ufly">B4UFLY</a>.`, apt };
  if (!cell) return { ic:"yes", t:"No FAA facility map grid here",
    d:`Usually uncontrolled airspace near the ground: up to 400 ft, no LAANC needed. Confirm in <a target="_blank" rel="noopener" href="https://www.faa.gov/uas/getting_started/b4ufly">B4UFLY</a>.` };
  if (cell.ceil === 0) return { ic:"no", t:`${where}, 0 ft on the FAA grid`,
    d: pilot === "rec" ? "LAANC can't approve flights here. Recreational flyers need an FAA-approved fixed site or other FAA authorization."
                       : "LAANC can't approve. Part 107: request further coordination in FAA DroneZone (often weeks)." };
  return { ic:"cond", t:`${where}: LAANC authorization required`,
    d:`Get LAANC approval in an FAA-approved app before flying, up to <strong>${cell.ceil} ft</strong>.` + (pilot === "107" ? " Higher needs DroneZone." : "") };
}
// ctx: { permission:bool (pilot says they have the landowner's permission or permit), night:bool }
function verdict(st, r, cell, cautions, ctx = {}) {
  const air0 = cell && cell.ceil === 0;
  const hard = cautions.find(c => c.severity === "no");
  if (hard) return ["v-no", hard.now ? "No. Restriction in effect right now." : "No. Federal flight restriction.", esc(hard.detail)];
  cautions = cautions.filter(c => c.when);
  // A 0 ft FAA cell is federal, so it outranks every landowner answer (e.g. SFO airport land is "Not verified" locally,
  // but it's Class B at 0 ft). Same order as route mode: federal no first.
  if (air0) return ["v-no", `No. ${cell.cls ? `Class ${esc(cell.cls)}` : "Controlled"} airspace at 0 ft (${esc(cell.apts.replace(/\//g, ", "))}).`,
    pilot === "rec" ? "Too close to the airport: LAANC can't approve here. Recreational flyers would need an FAA-recognized fixed site or other FAA authorization."
                    : "Too close to the airport: LAANC can't approve here. Part 107 needs a DroneZone airspace authorization (often weeks)."];
  // Managing-agency copies say whose rule it is; if the owner's own researched rule is Not verified, they say that first.
  const ownNv = r && r.owner_rule ? `Owner's own rule: ${{ "Permit needed":"permit needed", "Permitted":"allowed" }[r.owner_status] || "not verified"}; ` : "";
  if (st === "Prohibited") return ["v-no", r && r.managed_by ? `No. ${ownNv}the managing agency (${esc(r.managed_by)}) prohibits takeoff and landing here.`.replace(/^No\. t/, "No. T")
    : "No. Don't take off or land here.",
    // A managing agency's ban: say whose rule it is; when the owner's own rule allows it, name both sources (the stricter one wins).
    r && r.managed_by ? (r.owner_status === "Permitted" ? `The owner's own rule allows it (${esc(r.owner_cite)}), but ${esc(r.managed_by)}, which operates this land, bans it (${esc(r.section_cite)}). The stricter rule applies. The nearest yes is below.`
      : `${esc(r.managed_by)} operates this land and its rule applies. The nearest yes is below.`)
    : `${esc((ctx.top && ctx.top.owner) || (r && r.landowner) || "The landowner")} doesn't allow drone takeoff or landing here. The nearest yes is below.`];
  const perm = ctx.permission && (st === "Not verified" || st === "Permit needed");
  if (st === "Not verified" && !perm) return ["v-unk", "Not verified. Don't launch yet.", `${esc(whyUnknown(r, ctx.top))} That's not permission. Ask the landowner (below) or read the posted signs.`];
  const req = st === "Permit needed" && !perm ? firstSentence(r.permit_path) : "";
  const night = ctx.night ? " It's dark now: you need anti-collision lights visible for 3 miles." : "";
  const airTxt = cell ? `with LAANC up to ${cell.ceil} ft` : "up to 400 ft";
  const ev = cautions.length ? ` Not during ${esc(cautions.map(c => c.when).join("; "))}.` : "";
  if (perm) return [night ? "v-cond" : "v-yes", `Yes with the landowner's permission, ${airTxt}.`, "Based on your permission, not a rule we verified. Carry it in writing." + ev + night];
  const mgrReq = r && r.managed_by ? `${ownNv}the managing agency (${esc(r.managed_by)}) requires permission. `.replace(/^t/, "T") : "";
  if (st === "Permit needed") return ["v-cond", `Only with permission, then ${airTxt}.`, mgrReq + esc(req) + ev + night];
  // A Permitted rule can carry a short caveat (e.g. electric drones only, or check forest closure orders): shown first.
  const cond = r && r.condition ? esc(r.condition) + " " : "";
  return [night || cond ? "v-cond" : "v-yes", `Yes, ${airTxt}.`, cond + "The landowner allows it. Check TFRs on the day." + ev + night];
}
const ICON = { yes:"✓", no:"✕", cond:"!", unk:"?" };
const AUTO_LABEL = { match:"quote still on page", baseline:"first automated check", unchanged:"page unchanged", changed:"page changed, review queued", "missing-quote":"quote not found, review queued", blocked:"site blocks automated checks", error:"check failed", unreadable:"document viewer, text not readable", "page-edited":"page edited since verified, re-check queued" };
const landIc = st => ({ "Prohibited":"no", "Permitted":"yes", "Permit needed":"cond" }[st] || "unk");

// ---------- time-aware conditions (shared with plan.js) ----------
const STADIUM = { lat:37.4345, lon:-122.161108, radius_m:5556 };
const nearStadium = (lat, lon) => km({ lat, lon }, STADIUM) * 1000 <= STADIUM.radius_m;
const fmtTime = d => d.toLocaleTimeString([], { hour:"numeric", minute:"2-digit" });
// Sunrise/sunset (NOAA approximation, good to ~1-2 minutes) for the local day of d.
function sunTimes(d, lat, lon) {
  const rad = Math.PI / 180, day = new Date(d.getFullYear(), d.getMonth(), d.getDate(), 12);
  const n = Math.floor((day - new Date(day.getFullYear(), 0, 0)) / 864e5);
  const g = 2 * Math.PI / 365 * (n - 1);
  const eqt = 229.18 * (0.000075 + 0.001868 * Math.cos(g) - 0.032077 * Math.sin(g) - 0.014615 * Math.cos(2 * g) - 0.040849 * Math.sin(2 * g));
  const decl = 0.006918 - 0.399912 * Math.cos(g) + 0.070257 * Math.sin(g) - 0.006758 * Math.cos(2 * g) + 0.000907 * Math.sin(2 * g) - 0.002697 * Math.cos(3 * g) + 0.00148 * Math.sin(3 * g);
  const ha = Math.acos(Math.cos(90.833 * rad) / (Math.cos(lat * rad) * Math.cos(decl)) - Math.tan(lat * rad) * Math.tan(decl)) / rad;
  const utcMid = Date.UTC(day.getFullYear(), day.getMonth(), day.getDate());
  const at = minutes => new Date(utcMid + minutes * 60000);
  return { rise:at(720 - 4 * (lon + ha) - eqt), set:at(720 - 4 * (lon - ha) - eqt) };
}
// Stanford home games (weekly job, gostanford.com). Restricted 1 hr before kickoff to 1 hr after the end
// (games assumed to run 3.5 hr). Kickoff TBD: the whole day counts as restricted.
function gameAt(t) {
  for (const g of MAP.games || []) {
    const k = new Date(g.kickoff);
    if (g.tbd) { if (k.toDateString() === t.toDateString()) return { g, from:null, to:null }; continue; }
    const from = new Date(k - 3600e3), to = new Date(+k + 4.5 * 3600e3);
    if (t >= from && t <= to) return { g, from, to };
  }
  return null;
}
const wxCache = {};
async function windNow(lat, lon) {
  const k = `${lat.toFixed(2)},${lon.toFixed(2)}`, c = wxCache[k];
  if (c && Date.now() - c.t < 15 * 60e3) return c.v;
  const u = `https://api.open-meteo.com/v1/forecast?latitude=${lat.toFixed(3)}&longitude=${lon.toFixed(3)}&current=wind_speed_10m,wind_gusts_10m,precipitation&wind_speed_unit=mph&timezone=auto`;
  const j = await (await fetch(u)).json();
  const v = { wind:j.current.wind_speed_10m, gust:j.current.wind_gusts_10m, rain:j.current.precipitation };
  wxCache[k] = { t:Date.now(), v };
  return v;
}
function windRow(v) {
  if (!v) return `<span class="ic unk">?</span><div><b>Wind now: couldn't load</b><div>Check a forecast before you fly.</div></div>`;
  const ic = v.gust >= 25 ? "no" : v.gust >= 15 || v.rain > 0 ? "cond" : "yes";
  return `<span class="ic ${ic}">${ICON[ic]}</span><div><b>Wind now: ${Math.round(v.wind)} mph, gusts ${Math.round(v.gust)} mph</b><div>${
    v.gust >= 25 ? "Too gusty for most small drones." : v.gust >= 15 ? "Gusty: check your drone's wind limit." : "Light enough for most drones."}${v.rain > 0 ? " Rain right now." : ""}</div></div>`;
}

// ---------- overflight ----------
// Rules that also limit flying OVER the land (e.g. Midpen "on, over, or into"). VLOS flights reach a few hundred meters,
// so we list restricted areas within OVER_M of where you launch.
const OVER_M = 400;
const overOf = r => (r && r.overflight) || "Not verified";
const restrictsOver = r => ["Prohibited", "Permit needed"].includes(overOf(r));
function overflightNear(pt, exclude) {
  const dLat = OVER_M / M_LAT, dLon = OVER_M / M_LON, seen = new Set(), out = [];
  for (const a of MAP.areas) {
    const r = MAP.rules[a.rule];
    if (!restrictsOver(r) || a === exclude || seen.has(a.rule + a.name)) continue;
    if (pt[0] < a.bbox[0] - dLon || pt[0] > a.bbox[2] + dLon || pt[1] < a.bbox[1] - dLat || pt[1] > a.bbox[3] + dLat) continue;
    const d = inArea(pt, a) ? 0 : edgeDistM(pt, a);
    if (d <= OVER_M) { out.push({ a, r, d }); seen.add(a.rule + a.name); }
  }
  for (const c of MAP.cautions || []) {
    if (!c.outer) continue;
    const d = edgeDistM(pt, c);
    if (d <= OVER_M) {
      const ring = c.outer[0], pt0 = ring.reduce((s2, p) => [s2[0] + p[0] / ring.length, s2[1] + p[1] / ring.length], [0, 0]);
      out.push({ a:{ name:c.name.replace("FAA national security restriction: ", "FAA no-fly: "), pt:pt0 }, r:{ overflight:"Prohibited" }, d, fed:true });
    }
  }
  return out.sort((x, y) => x.d - y.d).slice(0, 4);
}
const bearing = (from, to) => {
  const ang = Math.atan2((to[1] - from[1]) * M_LAT, (to[0] - from[0]) * M_LON) * 180 / Math.PI;
  return ["E", "NE", "N", "NW", "W", "SW", "S", "SE"][Math.round(((ang % 360) + 360) % 360 / 45) % 8];
};

// ---------- ask the landowner ----------
function contactLinks(r, place, lat, lon) {
  const text = [r && r.contact, r && r.permit_path].filter(Boolean).join(" ");
  const phones = [...new Set(text.match(/\(?\b\d{3}\)?[-.\s]\d{3}[-.\s]\d{4}\b/g) || [])];
  const emails = [...new Set(text.match(/[\w.+-]+@[\w-]+(\.[\w-]+)+/g) || [])];
  const sites = [...new Set((text.match(/\b(?:https?:\/\/)?[a-z0-9-]+(\.[a-z0-9-]+)*\.(org|gov|com|edu|net)(\/[\w\-./]*)?/gi) || []).filter(s => !s.includes("@")))];
  const day = new Date(Date.now() + 864e5).toLocaleDateString([], { weekday:"long", month:"short", day:"numeric" });
  const body = `Hi,\n\nI'm a ${pilot === "107" ? "Part 107 certified" : "recreational"} drone pilot. May I take off and land at ${place} (${lat.toFixed(5)}, ${lon.toFixed(5)}) on ${day}? I'd keep it short, stay under 400 ft, and stay away from people and wildlife. If there's a permit or rule I should follow, could you point me to it?\n\nThanks`;
  const links = [
    ...phones.map(p => `<a class="chip" href="tel:${p.replace(/[^\d]/g, "")}" data-ask="call">Call ${esc(p)}</a>`),
    ...emails.map(e => `<a class="chip" href="mailto:${esc(e)}?subject=${encodeURIComponent("Drone takeoff at " + place + "?")}&body=${encodeURIComponent(body)}" data-ask="email">Email ${esc(e)}</a>`),
    ...sites.map(s => `<a class="chip" target="_blank" rel="noopener" href="${esc(/^https?:/.test(s) ? s : "https://" + s)}" data-ask="site">${esc(s.replace(/^https?:\/\//, "").split("/")[0])}</a>`),
    ...(!phones.length && !emails.length && !sites.length && r && r.source_url ? [`<a class="chip" target="_blank" rel="noopener" href="${esc(r.source_url)}" data-ask="site">Agency page</a>`] : []),
  ];
  return { links, body };
}

// A place card: arrow-sign distance with a compass bearing from the reference point, and the source + checked date in mono.
const goHtml = (s, here) => `<span class="go"><span class="dist${s.st === "Permitted" ? "" : " cond"}">${mi(s.d)}</span><span class="brg"><i style="transform:rotate(${{ N:0, NE:45, E:90, SE:135, S:180, SW:225, W:270, NW:315 }[bearing([here.lon, here.lat], [s.lon, s.lat])]}deg)"></i>${bearing([here.lon, here.lat], [s.lon, s.lat])}</span><a href="#" data-spot="${esc(s.r.id)}">Show</a><a target="_blank" rel="noopener" data-dir="${esc(s.r.id)}" href="https://www.google.com/maps/dir/?api=1&destination=${s.lat},${s.lon}">Directions</a></span>`;
const srcLine = r => `<span class="srcln">SOURCE ${esc(r.section_cite || "on file")} · CHECKED ${esc(fmtDay(r.verified_on || ""))}</span>`;
const HILLS = `<svg class="hills" viewBox="0 0 320 56" aria-hidden="true"><path class="h2" d="M0 44 60 22l40 14 50-26 60 30 40-12 70 22v4H0z"/><path class="h1" d="M0 50l50-14 50 10 60-18 70 22 40-8 50 10v4H0z"/><path class="oak" d="M258 46v-9m0 0c-9 0-12-10-4-12 2-7 12-7 14 0 8 2 5 12-4 12"/><path class="poppy" d="M24 52v-6m14 6v-5m12 5v-6"/><circle class="poppy" cx="24" cy="45" r="2"/><circle class="poppy" cx="38" cy="46" r="2"/><circle class="poppy" cx="50" cy="45" r="2"/><path class="chev" d="M150 30l10-8 10 8"/></svg>`;
// A fly-over copy (<rule>-ovr-<manager>): the owner's rule decides takeoff, the managing agency's stricter rule decides
// flying over. Every card subline says so, even when the owner's condition takes the line (build_map.over_rule).
const overBy = r => r && r.over_from ? ` Flying over: ${r.overflight === "Prohibited" ? "prohibited" : "permit needed"} (${r.over_by}).` : "";
function spotsHtml(here, n = 4) {
  const list = SPOTS.map(s => ({ ...s, d:km(here, s) })).sort((a, b) => a.d - b.d).slice(0, n);
  if (!list.length) return `${HILLS}<p class="muted">Nothing mapped here yet. Ask the landowner before you take off.</p>`;
  return `<ul class="spots">${list.map(s => `<li>
    <span class="nm"><span class="badge b-${dash(s.st)}">${s.st === "Permitted" ? "Open" : "Members / permit"}</span> ${esc(s.r.unit_name)}</span>
    <span class="req">${esc((s.st === "Permitted" ? (s.r.condition || s.r.overflight_note || "") : firstSentence(s.r.permit_path)) + overBy(s.r))}</span>
    ${srcLine(s.r)}${goHtml(s, here)}
  </li>`).join("")}</ul><p class="fine">Distances are straight-line from your spot.</p>`;
}

// Which area decides the answer (RouteCore.decide): the most restrictive area you're in (e.g. a city park on Stanford land
// follows Stanford's ban); a designated launch site wins only inside its own landowner's land and only while its rule is current.
const RANK = { "Prohibited":0, "Not verified":1, "Permit needed":2, "Permitted":3 };
const decide = hits => RouteCore.decide(hits, MAP.rules);

// Why a spot is "Unknown" (RouteCore.whyUnknown): which honest reason applies; never implies allowed.
const whyUnknown = (r, top) => RouteCore.whyUnknown(r, top, MAP.meta.agency_rules || {});

// ---------- check a point ----------
let pin = null, accCircle = null, last = null, permKey = "";
const routeOn = () => !!(window.Route && Route.active);
function refresh() { if (routeOn()) Route.refresh(); else if (last) check(last.lat, last.lon, last.how); }
function check(lat, lon, how, acc) {
  if (!inBay(lat, lon)) {
    $("#sheet-body").innerHTML = `<h2>Outside the ${esc(REGION.label)} beta</h2><p class="muted">We cover ${esc(REGION.long)} so far. Here are the nearest places you can fly.</p>${spotsHtml({ lat, lon })}`;
    return Promise.resolve();
  }
  $("#sheet").classList.remove("collapsed");
  if (!loadedTiles.size || tilesIn(lon - .01, lat - .01, lon + .01, lat + .01).some(k => !loadedTiles.has(k)))
    $("#sheet-body").innerHTML = `<h2>Checking this spot…</h2><p class="muted">Loading park rules for this area.</p>`;
  return ensureAround(lat, lon, OVER_M + 100).then(() => checkNow(lat, lon, how, acc));
}
// ---------- the sign (verdict card, docs/redesign-v2/BRIEF.md §6) ----------
// Four cues per state: glyph + texture + word, colour fourth. The .verdict inside keeps exactly one <b> and one direct <span>;
// the source strip (date first) sits between them so the source and date stay above the fold on a 390x664 phone.
const GLYPH = { no:"M20 20 44 44M44 20 20 44", cond:"M32 15v23M32 47.5v.5", unk:"M23.5 25c0-6 4-10 9-10s9 3.6 9 8.5c0 6.5-9 7-9 13v2M32.5 47.5v.5",
                yes:"M18 33.5l9.5 10L46.5 21" };
const fmtDay = d => { const x = new Date(d + "T12:00:00"); return isNaN(x) ? d : x.toLocaleDateString("en-US", { day:"numeric", month:"short", year:"numeric" }); };
let lastCelebrated = "";
// The brand drone (header mark), perched on the card corner; it lifts off only on a verified yes.
const DRONE = `<svg viewBox="0 0 40 20" aria-hidden="true"><path d="M8 6h8m8 0h8M12 6v3m16-3v3M14 9h12l-2 5h-8z"/><circle cx="20" cy="11.5" r="1.4"/></svg>`;
// "today", "1 day ago", "12 days ago" (never "1 days ago"); a future date reads as today.
// A Prohibited rule whose cited order covers units with silent pages (freshness 3c): note it in the strip, verdict unchanged.
const orderOnly = (r, top) => !!(r && top && r.units_order_only && r.units_order_only.split(" | ").includes(top.name));
const daysAgo = d => { const n = Math.max(0, daysSince(d)); return n === 0 ? "today" : `${n} day${n === 1 ? "" : "s"} ago`; };
function signCard({ vc, vt, vs, st, r, top, cell, permission, placeHtml, celebrate, replay }) {
  const k = vc.slice(2), researched = r && top && !r.auto && r.verified_on;
  const word = { no:"Prohibited", cond: st === "Permit needed" && !permission ? "Permit needed" : "Conditions apply", unk:"Not verified", yes:"Permitted" }[k];
  const plate = `<div class="plate" aria-hidden="true">${k === "unk" ? `<span class="off">OFF</span>` : ""}<svg viewBox="0 0 64 64"><path d="${GLYPH[k]}"/></svg></div>`;
  // Agency strip: always rendered, never behind a click. Age in days; "page unchanged" only when the weekly check matched the quote.
  let src;
  if (researched) {
    const age = daysSince(lastChecked(r));
    const cite = r.source_url ? `<a target="_blank" rel="noopener" href="${esc(r.source_url)}">${esc(r.section_cite || r.source_url)} ↗</a>` : esc(r.section_cite || "[no source yet]");
    src = `<dt>CHECKED</dt><dd>${esc(fmtDay(r.verified_on))} · ${daysAgo(r.verified_on)}${r.auto_status === "match" && r.auto_checked_on ? ` · page unchanged ${esc(fmtDay(r.auto_checked_on))}` : ""}${age > STALE_DAYS ? ` <i class="tag recheck">RE-CHECK DUE</i>` : ""}</dd>
      <dt>${permission ? "PERMISSION STATED BY YOU, NOT VERIFIED · " : ""}${st === "Not verified" ? "NO VERIFIED RULE ON FILE · " : ""}SOURCE</dt><dd class="cite">${cite}</dd>${orderOnly(r, top) ? `<dd class="oo">Ban rests on the district order (unit page silent)</dd>` : ""}`;
  } else {
    const owner = top ? (top.owner || (r && r.landowner) || "unknown") : "unknown";
    src = `<dt>MAP DATA</dt><dd>Boundaries CPAD ${esc(MAP.meta.cpad || "")} · FAA grid ${esc([].concat(MAP.meta.faa_effective || [])[0] || "")}</dd>
      <dt>${permission ? "PERMISSION STATED BY YOU, NOT VERIFIED · " : ""}NO VERIFIED RULE ON FILE · OWNER</dt><dd>${esc(owner)}</dd>`;
  }
  const closure = r && top && (r.condition || (r.closed_dates && st !== "Prohibited"))
    ? `<div class="closure">${esc([r.condition, r.closed_dates ? `Seasonal closure: ${r.closed_dates}.` : ""].filter(Boolean).join(" "))}</div>` : "";
  const ceil = cell ? cell.ceil : 400;
  const tape = k === "yes" ? `<div class="tape" aria-label="Altitude limit ${ceil} ft">${[0, 100, 200, 300, 400].map(f => `<span class="${f === ceil ? "stop" : f > ceil ? "over" : ""}">${f}</span>`).join("")}</div>` : "";
  const fx = celebrate ? `<div class="perch" aria-hidden="true">${DRONE}</div><i class="spark s1"></i><i class="spark s2"></i><i class="spark s3"></i><i class="spark s4"></i>` : "";
  return `<section class="vcard v-${k}${celebrate ? (replay ? " celebrate done" : " celebrate") : ""}"><div class="spine" aria-hidden="true"></div>${fx}
    <div class="vhead">${plate}<div class="word">${word}${k === "unk" ? ` <span class="tag treat">TREAT AS NO</span>` : ""}</div>
      <div class="verdict ${vc}"><b>${vt}</b><dl class="v-src">${src}</dl><span>${vs}</span></div></div>
    ${placeHtml}${k === "unk" ? `<p class="safety">Not verified never means allowed.</p>` : ""}${closure}${tape}</section>`;
}

function checkNow(lat, lon, how, acc) {
  const pt = [lon, lat], now = new Date();
  const near = MAP.areas.filter(a => pt[0] >= a.bbox[0] - .002 && pt[0] <= a.bbox[2] + .002 && pt[1] >= a.bbox[1] - .002 && pt[1] <= a.bbox[3] + .002);
  const hits = near.filter(a => inArea(pt, a)).sort((a, b) => a.size - b.size);
  const top = decide(hits), r = top ? MAP.rules[top.rule] : null, st = statusOf(r);
  const cell = cellAt(pt), cautions = cautionsAt(lat, lon);
  // Permission applies only to the exact spot it was given for; tapping elsewhere resets it.
  const key = `${lat.toFixed(5)},${lon.toFixed(5)}`;
  const permission = permKey === key;
  // Right now: an active (or TBD-today) stadium game makes it a hard no; darkness adds a condition.
  const game = nearStadium(lat, lon) ? gameAt(now) : null;
  if (game) cautions.unshift({ severity:"no", now:true, name:`Stadium TFR in effect now: ${game.g.name}`,
    detail: game.from ? `Game-day restriction around Stanford Stadium, about ${fmtTime(game.from)} to ${fmtTime(game.to)} (1 hr before kickoff to 1 hr after the game; end time estimated).`
                      : "Stanford home game today and the kickoff time isn't set, so treat the whole day as restricted within 3 nm of the stadium.",
    source_url:"https://www.faa.gov/sites/faa.gov/files/uas/resources/policy_library/Sports_TFR-UAS_Handout.pdf" });
  const sun = sunTimes(now, lat, lon), night = now < sun.rise || now > sun.set;
  last = { lat, lon, top, r, st, cell, how, cautions, permission, acc };

  if (pin) pin.remove(); if (accCircle) accCircle.remove();
  pin = L.circleMarker([lat, lon], { radius:8, color:tok("--white"), weight:3, fillColor:tok("--ink"), fillOpacity:1 }).addTo(map);
  if (acc) accCircle = L.circle([lat, lon], { radius:acc, color:tok("--ink"), weight:1, fillOpacity:.08, interactive:false }).addTo(map);

  // Near a boundary? Warn if any nearby area with a different answer is within the threshold.
  const thr = Math.max(EDGE_M, acc || 0);
  const edge = near.map(a => ({ a, d:edgeDistM(pt, a), st:statusOf(MAP.rules[a.rule]) }))
    .filter(e => e.d <= thr && (e.a !== top ? e.st !== st : true)).sort((x, y) => x.d - y.d)[0];

  const air = airCheck(cell, pt);
  let [vc, vt, vs] = verdict(st, r, cell, cautions, { permission, night, top });
  // On airport property (towered ones are already a 0 ft "no" above): no without the airport's written permission.
  if (top && top.kind === "airport" && !permission && vc !== "v-no")
    [vc, vt, vs] = ["v-no", "No. This is airport property.", "Don't take off or land here without the airport manager's written permission. Planes and helicopters use it at low altitude."];
  if (air.apt && vc === "v-yes") { vc = "v-cond"; vs += ` Near ${aptLabel(air.apt)}: give way to planes.`; }
  // The "can fly" moment fires only on a real landowner yes: final class v-yes, a current Permitted rule, not permission mode
  // (night, airport and condition downgrades are already v-cond). It plays once per spot, never on a re-render of the same one.
  const celebrate = vc === "v-yes" && !permission && st === "Permitted" && !!(r && top);
  if (celebrate) vs = vs.replace("The landowner allows it. Check TFRs on the day.", "Good spot. The landowner allows it. Have a good flight, and check TFRs on the day.");
  const stale = r && r.verified_on && daysSince(lastChecked(r)) > STALE_DAYS;
  const hist = r ? (MAP.history || {})[r.id] || [] : [];
  const others = hits.filter(h => h !== top && h.rule !== top.rule);
  const over = overflightNear(pt, top);
  const place = top ? top.name : "this spot";
  const placeHtml = top ? `<h2>${esc(top.name)}</h2><p class="muted own">${esc(top.owner || r.landowner)} · ${esc(r.jurisdiction_type)}${top.city ? " · " + esc(top.city) : ""}</p>`
              : `<h2>No park or campus mapped here</h2><p class="muted own">${how === "gps" ? "Your location" : "Dropped pin"} · ${lat.toFixed(4)}, ${lon.toFixed(4)}</p>`;
  const replay = celebrate && lastCelebrated === key;
  if (celebrate) lastCelebrated = key;
  let h = signCard({ vc, vt, vs, st, r, top, cell, permission, placeHtml, celebrate, replay });
  if (st === "Not verified" || st === "Permit needed")
    h += `<label class="perm"><input type="checkbox" id="perm" ${permission ? "checked" : ""}> I have the landowner's permission${st === "Permit needed" ? " or the permit" : ""} for this spot</label>`;
  if (acc && acc > 50) h += `<div class="warn">Your GPS is only accurate to about ${Math.round(acc)} m. Move to open sky or tap your exact spot on the map.</div>`;
  if (edge) h += `<div class="warn">You're about ${Math.round(edge.d)} m from the edge of <b>${esc(edge.a.name)}</b> (${esc(edge.st)}). Outlines can be off, so check posted signs.</div>`;
  const ownOver = top ? RouteCore.overStatusOf(r) : "Not verified"; // low-confidence or expired "Not restricted" is not a ✓
  h += `<div class="checks">
    <div class="check"><span class="ic ${permission ? "yes" : landIc(st)}">${ICON[permission ? "yes" : landIc(st)]}</span><div><b>Take off / land: ${permission ? "you have permission" : esc(st)}</b><div>${
      permission ? "You said you have the landowner's permission. We haven't verified it, so carry it in writing."
      : top ? esc(st === "Permit needed" ? firstSentence(r.permit_path) : st === "Not verified" ? (r.flags || "No verified rule yet.") : (r.quote ? `"${r.quote}"` : r.section_cite))
          : "Nothing mapped here. It's probably private land or a street. Ask the owner before you take off."}</div></div></div>
    <div class="check"><span class="ic ${restrictsOver(r) ? "no" : ownOver === "Not restricted" ? "yes" : "unk"}">${ICON[restrictsOver(r) ? "no" : ownOver === "Not restricted" ? "yes" : "unk"]}</span><div><b>Fly over: ${
      !top ? "no local rule mapped" : restrictsOver(r) ? (ownOver === "Permit needed" ? "permit needed" : "prohibited") : ownOver === "Not restricted" ? "not restricted by the local rule" : "not verified"}</b><div>${
      top ? esc(r.overflight_note || "") : ""}${over.length ? `<div class="over-list">Within ${OVER_M} m, don't fly over: ${over.map(o =>
        `<span class="chip over">${esc(o.a.name)} · ${o.d < 1 ? "here" : Math.round(o.d) + " m " + bearing(pt, o.a.pt || pt)}</span>`).join("")}</div>` : top ? "" : "No fly-over restrictions mapped within 400 m."}</div></div></div>
    <div class="check"><span class="ic ${air.ic}">${ICON[air.ic]}</span><div><b>Airspace: ${air.t}</b><div>${air.d}</div></div></div>
    ${(() => {
      // Say whether a TFR covers THIS spot; others elsewhere in the region are just context.
      const checked = tfrStatus.startsWith("checked"), here = cautions.some(c => /^Active TFR/.test(c.name || ""));
      const elsewhere = liveTfrs.length - (here ? 1 : 0);
      const ic = !checked ? "unk" : here ? "no" : "yes";
      const title = !checked ? `Live TFRs: ${tfrStatus}` : here ? `Live TFRs (${tfrStatus}): one covers this spot`
        : `Live TFRs (${tfrStatus}): none here${elsewhere > 0 ? ` (${elsewhere} elsewhere in the region)` : ""}`;
      return `<div class="check"><span class="ic ${ic}">${ICON[ic]}</span><div><b>${esc(title)}</b><div>Still check <a target="_blank" rel="noopener" href="https://tfr.faa.gov/">tfr.faa.gov</a> right before you fly.</div></div></div>`;
    })()}
    ${cautions.map(c => `<div class="check"><span class="ic ${c.severity === "no" ? "no" : "cond"}">${c.severity === "no" ? "✕" : "!"}</span><div><b>${esc(c.name)}</b><div>${esc(c.detail)} ${c.source_url ? `<a target="_blank" rel="noopener" href="${esc(c.source_url)}">Source</a>` : ""}</div></div></div>`).join("")}
    <div class="check"><span class="ic ${night ? "cond" : "yes"}">${ICON[night ? "cond" : "yes"]}</span><div><b>${night ? `Dark now (sunrise ${fmtTime(sun.rise)})` : `Daylight until ${fmtTime(sun.set)}`}</b><div>${night ? "Night flights need anti-collision lighting visible for 3 statute miles." : "Plan to land before sunset unless your drone has anti-collision lights."}</div></div></div>
    <div class="check" id="wind-now"><span class="ic unk">…</span><div><b>Wind now: checking</b><div></div></div></div>
  </div>`;
  if (!permission && (st === "Not verified" || st === "Permit needed")) {
    const { links, body } = contactLinks(r, place, lat, lon);
    h += `<h3>Ask the landowner</h3><div class="ask">${links.length ? links.join("") : `<span class="muted">${top ? "No contact on file yet." : "Ask the property owner or manager (for businesses, the property manager)."}</span>`}
      <button type="button" class="chip" id="btn-copy-ask">Copy a request</button></div>`;
    last.askBody = body;
  }
  if (top) {
    h += `<details ${st !== "Not verified" ? "open" : ""}><summary>Rule details and source</summary>
      <div class="row"><b>Flying over</b>${esc(r.overflight_note || "[not documented]")}</div>
      ${r.permit_path ? `<div class="row"><b>Permit path</b>${esc(r.permit_path)}</div>` : ""}
      ${r.quote ? `<blockquote>"${esc(r.quote)}"</blockquote>` : ""}
      <div class="row"><b>Source</b>${r.source_url ? `<a target="_blank" rel="noopener" href="${esc(r.source_url)}">${esc(r.section_cite || r.source_url)}</a>` : "[no source yet]"}
        <div class="muted">Verified ${esc(r.verified_on || "[never]")}${r.auto_checked_on ? ` · source auto-checked ${esc(r.auto_checked_on)} (${esc(AUTO_LABEL[r.auto_status] || r.auto_status)})` : ""} · confidence ${esc(r.confidence)} ${stale ? `<span class="chip stale">Re-check due</span>` : ""}</div>
        ${r.pilot_confirmed_on ? `<div class="muted">Last confirmed by a pilot report: ${esc(r.pilot_confirmed_on)}</div>` : ""}</div>
      ${r.flags || top.access ? `<div class="row"><b>Caveats</b><span class="muted">${esc([top.access, r.flags].filter(Boolean).join(" "))}</span></div>` : ""}
      ${others.length ? `<div class="row"><b>Also inside</b>${others.map(o => `<span class="chip">${esc(o.name)}: ${esc(statusOf(MAP.rules[o.rule]))}</span>`).join("")}</div>` : ""}
      <div class="row"><b>Boundary</b><span class="muted">${esc(top.geom_source)}</span></div>
      ${hist.length ? `<div class="row"><b>History</b>${hist.slice(0, 5).map(x => `<div class="muted">${esc(x.date)}: ${esc(x.change)}</div>`).join("")}</div>` : ""}
    </details>`;
  }
  h += `<h3>Places you can fly nearby</h3>${spotsHtml({ lat, lon })}
    <div class="btns"><button type="button" id="btn-plan" class="primary-btn">Plan a flight</button><button type="button" id="btn-route">Plan a route</button><button type="button" id="btn-share">Share</button></div>
    <div class="btns"><button type="button" id="btn-report">Report a problem</button><button type="button" id="btn-offer">Offer a launch spot</button></div>
    <p class="fine">Not legal advice. Always follow posted signs. <a href="about.html">About and sources</a> · <a target="_blank" rel="noopener" href="https://airaware.aloft.ai/?lat=${lat}&long=${lon}">Open in Aloft</a></p>`;
  $("#sheet-body").innerHTML = h; $("#sheet").scrollTop = 0;
  history.replaceState(null, "", `?lat=${lat.toFixed(5)}&long=${lon.toFixed(5)}`);
  last.verdict = vc; window.__last = last;
  windNow(lat, lon).then(v => v, () => null).then(v => { const el = $("#wind-now"); if (el && last && last.lat === lat && last.lon === lon) el.innerHTML = windRow(v); });
  log("check", { area: top ? top.id : "none", rule: r ? r.id : "", st, how, verdict: vc.slice(2), lat, lon });
}


// ---------- where can I fly? ----------
let finderFilter = "all", myPos = null;
const fits = s => (s.st === "Permitted" ? `Open to anyone. ${s.r.condition || s.r.overflight_note || ""}` : firstSentence(s.r.permit_path)) + overBy(s.r);
function openFinder(keepView) {
  const origin = myPos || (last ? { lat:last.lat, lon:last.lon } : { lat:map.getCenter().lat, lon:map.getCenter().lng });
  const all = SPOTS.map(s => ({ ...s, d:km(origin, s) })).sort((a, b) => a.d - b.d);
  const list = all.filter(s => finderFilter === "all" || (finderFilter === "open" ? s.st === "Permitted" : s.st === "Permit needed"));
  const chip = (k, label, n) => `<button type="button" class="chip ${finderFilter === k ? "on" : ""}" data-filter="${k}">${label} (${n})</button>`;
  const ref = myPos ? "your location" : last ? "your spot" : "the map center";
  $("#sheet-body").innerHTML = `${HILLS}<h2>Where can I fly?</h2>
    <p class="muted">Nearest to ${ref} (${origin.lat.toFixed(2)}, ${origin.lon.toFixed(2)}). ${all.length} places checked so far, each with its source.</p>
    <div class="filters">${chip("all", "All", all.length)}${chip("open", "Open to anyone", all.filter(s => s.st === "Permitted").length)}${chip("members", "Membership or permit", all.filter(s => s.st === "Permit needed").length)}</div>
    ${list.length ? `<ul class="spots">${list.map(s => `<li>
      <span class="nm"><span class="badge b-${dash(s.st)}">${s.st === "Permitted" ? "Open" : "Members / permit"}</span> ${esc(s.r.unit_name)}</span>
      <span class="req">${esc(fits(s))}${s.r.closed_dates && seasonallyClosed(s.r) ? " Closed this season." : ""}</span>
      ${srcLine(s.r)}${goHtml(s, origin)}
    </li>`).join("")}</ul><p class="fine">Distances are straight-line from ${ref}.</p>` : `<p class="muted">None in this group yet.</p>`}
    <h3>Public land nearby</h3><div id="finder-land" class="muted">Looking for public land whose rule allows launching…</div>
    <p class="fine">We only list a place once we've read a rule that allows drones there. Own or manage land pilots could use? <a href="#" id="btn-offer">Offer a launch spot</a>.</p>`;
  $("#sheet").scrollTop = 0;
  const gen = ++finderGen;
  Promise.all([publicLandNear(origin), ensureDetails()]).then(([list]) => { if (gen === finderGen) renderLand(list, origin); });
  if (!keepView && list.length) map.fitBounds(L.latLngBounds([[origin.lat, origin.lon], ...list.slice(0, 3).map(s => [s.lat, s.lon])]).pad(0.15), { animate:false });
  log("finder", { how:finderFilter });
}

// Public land near you whose researched rule allows launching (Permitted) or allows it with a permit. Candidates come
// from the search index (one point well inside each named unit); each point is then checked like a tap on the map
// (Wilderness and other overlays, federal no-fly, 0 ft FAA cells, airport land) and dropped unless it still allows it.
let finderGen = 0;
const LAND_MAX_KM = 80, LAND_SHOW = 3, LAND_TRY = 12;
function spotStatus(lat, lon) {
  const pt = [lon, lat], hits = MAP.areas.filter(a => pt[0] >= a.bbox[0] && pt[0] <= a.bbox[2] && pt[1] >= a.bbox[1] && pt[1] <= a.bbox[3] && inArea(pt, a));
  const top = decide(hits), st = top ? statusOf(MAP.rules[top.rule]) : "Not verified", cell = cellAt(pt);
  if (!top || top.kind === "airport" || (cell && cell.ceil === 0) || cautionsAt(lat, lon).some(c => c.severity === "no")) return null;
  return st === "Permitted" || st === "Permit needed" ? { top, st, r:MAP.rules[top.rule], cell } : null;
}
async function publicLandNear(origin) {
  await loadIndex();
  const spotIds = new Set(MAP.spots), seen = new Set();
  const ok = rid => { const r = MAP.rules[rid]; return r && r.auto !== "yes" && !spotIds.has(rid) && !r.managed_by
      && ["Permitted", "Permit needed"].includes(statusOf(r)); };
  // Named units from the index, plus every area already loaded on the map (big units such as a national forest have
  // one index point, which can be far away; their loaded pieces near you are closer).
  const raw = [...ROWS.filter(([, , , rid]) => ok(rid)).map(([name, lat, lon, rid, place]) => ({ name, lat, lon, rid, place })),
               ...MAP.areas.filter(a => a.pt && a.kind !== "launch_site" && ok(a.rule))
                 .map(a => ({ name:a.name, lat:a.pt[1], lon:a.pt[0], rid:a.rule, place:a.county || a.city || "" }))];
  // Allowed first unless it's more than twice as far as a permit-only place.
  const cost = c => c.d * (statusOf(MAP.rules[c.rid]) === "Permitted" ? 1 : 2);
  const cands = raw.map(c => ({ ...c, d:km(origin, c) })).filter(c => c.d <= LAND_MAX_KM).sort((a, b) => cost(a) - cost(b))
    .filter(c => !seen.has(c.name) && seen.add(c.name)).slice(0, LAND_TRY);
  const out = [];
  for (const c of cands) {
    if (out.length >= LAND_SHOW) break;
    await ensureAround(c.lat, c.lon, 200);
    const s = spotStatus(c.lat, c.lon);
    if (s) out.push({ ...c, ...s });
  }
  return out;
}
function renderLand(list, origin) {
  const el = $("#finder-land");
  if (!el) return;
  if (!list.length) { el.innerHTML = `None within ${LAND_MAX_KM} km where we've read a rule that allows launching.`; return; }
  el.classList.remove("muted");
  el.innerHTML = `<ul class="spots">${list.map(c => `<li>
      <span class="nm"><span class="badge b-${dash(c.st)}">${c.st === "Permitted" ? "Allowed" : "Permit needed"}</span> ${esc(c.name)}</span>
      <span class="req">${esc(c.r.landowner)}${c.place ? " · " + esc(c.place) : ""}. ${esc((c.st === "Permitted" ? `Allowed under ${c.r.section_cite || "the landowner's rule"}.` : firstSentence(c.r.permit_path).replace(/([^.!?])\s*$/, "$1.")) + overBy(c.r))}
        Check the exact spot: closures and fire restrictions still apply.</span>
      <span class="go">${mi(c.d)}<a href="#" data-land="${c.lat},${c.lon}">Check spot</a><span class="air">Check airspace (B4UFLY/LAANC) and current TFRs before flying</span><a target="_blank" rel="noopener" href="https://www.google.com/maps/dir/?api=1&destination=${c.lat},${c.lon}">Directions</a></span>
    </li>`).join("")}</ul>`;
}

// ---------- near me ----------
// Every named area near you with its answer (Not verified included), from the local search index only: no third-party
// calls. Your location is asked for only on tap, used once here and never stored or logged.
const NEAR_KM = 25, NEAR_SHOW = 10;
const NEAR_LABEL = { "Prohibited":"No", "Permit needed":"Permit needed", "Permitted":"Allowed", "Not verified":"Not verified" };
function nearList(origin) {
  const seen = new Set(), out = [];
  const rows = ROWS.map(e => ({ e, d:km(origin, { lat:e[1], lon:e[2] }) })).filter(x => x.d <= NEAR_KM).sort((a, b) => a.d - b.d);
  for (const { e, d } of rows) {
    if (out.length >= NEAR_SHOW) break;
    if (seen.has(e[0])) continue;
    seen.add(e[0]);
    const sts = [...new Set([e[3]].concat(e[6] || []).map(id => statusOf(MAP.rules[id])))];
    out.push({ name:e[0], lat:e[1], lon:e[2], d, st:sts.length === 1 ? sts[0] : "Not verified", varies:sts.length > 1,
               sub:[e[5], e[4] && `${e[4]} County`].filter(Boolean).join(" · ") });
  }
  return out;
}
async function renderNear(pos, note) {
  await loadIndex();
  const c = map.getCenter(), origin = pos || { lat:c.lat, lon:c.lng }, list = nearList(origin);
  const ref = pos ? "you" : "the map center";
  $("#sheet-body").innerHTML = `${HILLS}<h2>Near me</h2>
    <p class="muted">${note ? esc(note) + " " : ""}Named parks and open spaces within ${Math.round(NEAR_KM * 0.621371)} mi of ${ref}, nearest first, with each landowner's answer.</p>
    ${list.length ? `<ul class="spots">${list.map(x => `<li>
      <span class="nm"><span class="badge b-${dash(x.st)}">${x.varies ? "Varies" : NEAR_LABEL[x.st] || "Not verified"}</span> ${esc(x.name)}</span>
      <span class="req">${esc(x.sub)}${x.varies ? ". Rules vary by part: check the exact spot." : x.st === "Not verified" ? ". Not verified. Don't launch yet." : "."}</span>
      <span class="go">${mi(x.d)}<a href="#" data-land="${x.lat},${x.lon}">Check spot</a></span>
    </li>`).join("")}</ul>` : `<p class="muted">No named areas within ${Math.round(NEAR_KM * 0.621371)} mi of ${ref}.</p>`}
    <p class="fine">Not verified never means allowed. Straight-line distances. ${pos ? "Your location was used once on this phone and is not saved or sent." : ""}</p>`;
  $("#sheet").scrollTop = 0;
  if (list.length) map.fitBounds(L.latLngBounds([[origin.lat, origin.lon], ...list.slice(0, 3).map(x => [x.lat, x.lon])]).pad(0.15), { animate:false });
  log("near", { how:pos ? "gps" : "center", n:list.length });
}
function openNear() {
  if (!navigator.geolocation) return renderNear(null, "Location isn't available in this browser.");
  $("#sheet-body").innerHTML = `${HILLS}<h2>Near me</h2><p class="muted">Getting your location…</p>`;
  navigator.geolocation.getCurrentPosition(p => renderNear({ lat:p.coords.latitude, lon:p.coords.longitude }),
    err => renderNear(null, err.code === 1 ? "Location is off for this site, so this list is around the map center." : "Couldn't get your location, so this list is around the map center."),
    { enableHighAccuracy:false, timeout:15000, maximumAge:60000 });
}

// ---------- search ----------
// Region-wide name index (search.json, or one file per county group when it gets big: MAP.meta.search) loads on first use.
// Search entry: [name, lat, lon, rid, place, type, other rids?]. A split unit (several owners' rules) never shows
// one owner's status for the whole: if the parts differ it says so, and the tap checks the exact spot.
function searchSub(e) {
  const st = [...new Set([e[3]].concat(e[6] || []).map(id => statusOf(MAP.rules[id])))];
  return [e[5], e[4] && `${e[4]} County`, st.length === 1 ? st[0] : "Rules vary by part"].filter(Boolean).join(" · ");
}
let INDEX = SPOTS.map(s => ({ name:s.r.unit_name, sub:`Place you can fly · ${s.st}`, lat:s.lat, lon:s.lon, zoom:15 }));
let indexLoad = null, ROWS = [];
const loadIndex = () => indexLoad || (indexLoad = Promise.all((MAP.meta.search || ["search.json"]).map(getJson)).then(parts => {
  ROWS = parts.flat();
  INDEX = INDEX.concat(ROWS.map(e => ({ name:e[0], sub:searchSub(e), lat:e[1], lon:e[2], zoom:16 })));
}).catch(() => { indexLoad = null; }));
$("#q").addEventListener("focus", loadIndex);
// Names that start with the query first, then whole-word matches, then anything; ties go to what's nearest the map center.
function rank(q) {
  const c = map.getCenter(), here = { lat:c.lat, lon:c.lng };
  const score = n => n.startsWith(q) ? 0 : new RegExp(`\\b${q.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}`).test(n) ? 1 : 2;
  return INDEX.map(it => ({ it, n:it.name.toLowerCase() })).filter(x => x.n.includes(q))
    .map(x => ({ it:x.it, s:score(x.n), d:km(here, x.it) })).sort((a, b) => a.s - b.s || a.d - b.d).map(x => ({ ...x.it, sub:`${x.it.sub} · ${mi(x.d)}` }));
}
function showResults(items) {
  const ul = $("#results");
  ul.innerHTML = items.map((it, i) => `<li data-i="${i}">${esc(it.name)}<small>${esc(it.sub)}</small></li>`).join("");
  ul.hidden = !items.length; ul._items = items;
}
$("#q").addEventListener("change", () => log("search", {}));
$("#q").addEventListener("input", async e => {
  await loadIndex();
  const q = e.target.value.trim().toLowerCase();
  showResults(q.length < 2 ? [] : rank(q).slice(0, 8));
});
$("#search").addEventListener("submit", async e => {
  e.preventDefault();
  const q = $("#q").value.trim();
  if (!q) return;
  await loadIndex();
  const local = rank(q.toLowerCase());
  if (local.length) return pick(local[0]);
  // Address search: one request per submit (no autocomplete), bounded to the covered region's box.
  try {
    const u = `https://nominatim.openstreetmap.org/search?format=jsonv2&limit=5&bounded=1&viewbox=${W},${N},${E},${S}&q=${encodeURIComponent(q)}`;
    const res = await (await fetch(u, { headers:{ "Accept-Language":"en" } })).json();
    showResults(res.map(x => ({ name:x.display_name.split(",").slice(0, 2).join(","), sub:x.display_name.split(",").slice(2, 4).join(","), lat:+x.lat, lon:+x.lon, zoom:17 })));
    if (!res.length) showResults([{ name:`No match in the ${REGION.label}`, sub:"Try a park name or street address", lat:null }]);
  } catch (err) { showResults([{ name:"Address search unavailable offline", sub:"Try a park name", lat:null }]); }
});
$("#results").addEventListener("click", e => { const li = e.target.closest("li"); if (li) pick($("#results")._items[+li.dataset.i]); });
function pick(it) {
  if (!it || it.lat == null) return;
  $("#results").hidden = true; $("#q").blur();
  map.setView([it.lat, it.lon], it.zoom, { animate:false });
  if (routeOn()) return;
  return check(it.lat, it.lon, "search");
}
map.on("click", e => { $("#results").hidden = true; if (routeOn()) return Route.tap(e.latlng.lat, e.latlng.lng, "tap"); check(e.latlng.lat, e.latlng.lng, "tap"); });

// ---------- controls ----------
function setPilot(p) {
  pilot = p; store.set("pilot", p);
  document.querySelectorAll(".seg button").forEach(b => b.setAttribute("aria-pressed", b.dataset.pilot === p));
  refresh();
}
document.querySelectorAll(".seg button").forEach(b => b.onclick = () => setPilot(b.dataset.pilot));
setPilot(pilot);
$("#btn-air").onclick = () => { store.set("air", !store.get("air", false)); syncAir(); };
$("#btn-over").onclick = () => { store.set("over", !store.get("over", false)); syncOver(); log("finder", { how:"overlayer" }); };
syncOver();
// Tap the handle to collapse the panel and see more map.
document.querySelector("#sheet .grab").addEventListener("click", () => $("#sheet").classList.toggle("collapsed"));
// Legend chip (always on the map) opens the full layers key.
const toggleLayers = () => { const L2 = $("#layers"); L2.hidden = !L2.hidden; $("#legend").setAttribute("aria-expanded", String(!L2.hidden)); };
$("#legend").onclick = toggleLayers; $("#layers").onclick = toggleLayers;
// High sun: white cards and full-strength map textures for glare. A per-viewer convenience kept in localStorage (try/catch).
const syncSun = () => { const on = sunOn(); $("#btn-sun").setAttribute("aria-pressed", String(on)); $("#btn-sun").classList.toggle("on", on); };
$("#btn-sun").onclick = () => {
  const on = !sunOn();
  document.documentElement.toggleAttribute("data-sun", on);
  try { localStorage.setItem("sun", on ? "1" : "0"); } catch (e) { /* storage blocked: still toggles for this visit */ }
  PAT = makePatterns();
  areaLayer.eachLayer(l => l.setStyle(areaStyle(l._st)));
  syncSun();
};
syncSun();
$("#btn-check-me").onclick = () => $("#btn-locate").click();
$("#btn-locate").onclick = () => {
  if (!navigator.geolocation) return alert("Location is not available in this browser. Tap the map instead.");
  $("#btn-locate").classList.add("on");
  navigator.geolocation.getCurrentPosition(p => {
    $("#btn-locate").classList.remove("on");
    const { latitude:lat, longitude:lon, accuracy } = p.coords;
    myPos = { lat, lon };
    map.setView([lat, lon], Math.max(map.getZoom(), 16)); if (routeOn()) return Route.tap(lat, lon, "gps", accuracy); check(lat, lon, "gps", accuracy);
  }, err => {
    $("#btn-locate").classList.remove("on");
    alert(err.code === 1 ? "Location is off for this site. Turn it on in your browser settings, or tap the map." : "Couldn't get your location. Tap the map instead.");
  }, { enableHighAccuracy:true, timeout:15000, maximumAge:30000 });
};
document.addEventListener("change", e => {
  if (e.target.id === "perm" && last) {
    permKey = e.target.checked ? `${last.lat.toFixed(5)},${last.lon.toFixed(5)}` : "";
    log("permission", { st:e.target.checked ? "on" : "off" });
    check(last.lat, last.lon, last.how);
  }
});
document.addEventListener("click", e => {
  const s = e.target.closest("[data-spot]");
  if (s) { e.preventDefault(); const sp = SPOTS.find(x => x.r.id === s.dataset.spot); if (sp) { log("spot", { spot:sp.r.id }); if (routeOn()) { map.setView([sp.lat, sp.lon], 15); return; } map.setView([sp.lat, sp.lon], 15); check(sp.lat, sp.lon, "spot"); } }
  const ld = e.target.closest("[data-land]");
  if (ld) { e.preventDefault(); const [la, lo] = ld.dataset.land.split(",").map(Number); log("land", {}); map.setView([la, lo], 15); if (!routeOn()) check(la, lo, "land"); }
  const d = e.target.closest("[data-dir]"); if (d) log("directions", { spot:d.dataset.dir });
  if (e.target.id === "btn-share") share();
  if (e.target.id === "btn-report") openReport();
  if (e.target.id === "btn-offer") { e.preventDefault(); openReport("I can offer a launch spot"); }
  if (e.target.id === "btn-plan" && window.openPlan) { log("plan", {}); window.openPlan(last); }
  if (e.target.id === "btn-copy-ask" && last) { navigator.clipboard.writeText(last.askBody || "").then(() => { e.target.textContent = "Copied"; }, () => {}); log("ask", { how:"copy" }); }
  const ask = e.target.closest("[data-ask]"); if (ask) log("ask", { how:ask.dataset.ask });
  if (e.target.closest("#btn-finder, [data-finder]")) openFinder();
  if (e.target.id === "btn-near") openNear();
  const f = e.target.closest("[data-filter]"); if (f) { finderFilter = f.dataset.filter; openFinder(true); }
  const rt = e.target.closest("#btn-route, [data-route]"); if (rt && window.Route) Route.enter(rt.id === "btn-route" ? last : null);
});

// ---------- share + report ----------
async function share() {
  const url = location.href;
  log("share", {});
  try { if (navigator.share) await navigator.share({ title:"Can I launch here?", url }); else { await navigator.clipboard.writeText(url); alert("Link copied."); } } catch (e) {}
}
function reportText(f) {
  const l = last || {};
  return [`What: ${f.get("kind") || "[not chosen]"}`, `Details: ${f.get("details") || ""}`,
    `Where: ${l.lat?.toFixed(5)}, ${l.lon?.toFixed(5)} (${l.top ? l.top.name : "no mapped area"})`,
    `App said: ${l.st || ""} · rule ${l.r ? l.r.id : "none"} · verified ${l.r ? l.r.verified_on || "never" : ""}`,
    `Pilot type: ${pilot === "rec" ? "Recreational" : "Part 107"}`, `Contact: ${f.get("contact") || "(none)"}`,
    `Link: ${location.href}`, `Data: ${MAP.meta.osm_fetched}`].join("\n");
}
function openReport(kind) {
  $("#report-form").reset();
  if (kind) $(`#report-form input[value="${kind}"]`).checked = true;
  $("#report-where").textContent = last ? `${last.top ? last.top.name : "Unmapped spot"} · ${last.lat.toFixed(4)}, ${last.lon.toFixed(4)}` : "";
  $("#report-status").textContent = "";
  $("#report").showModal();
}
function reportPayload(f) {
  const l = last || {};
  return { kind:f.get("kind"), details:f.get("details") || "", contact:f.get("contact") || "", lat:l.lat, lon:l.lon,
    area:l.top ? l.top.name : "", area_id:l.top ? l.top.id : "", rule:l.r ? l.r.id : "", app_said:l.st || "",
    verified_on:l.r ? l.r.verified_on : "", pilot, v:MAP.meta.osm_fetched };
}
$("#report-send").onclick = async e => {
  e.preventDefault();
  const form = $("#report-form");
  if (!form.reportValidity()) return;
  const f = new FormData(form);
  $("#report-status").textContent = "Sending...";
  try {
    const res = await fetch("/api/report", { method:"POST", headers:{ "Content-Type":"application/json" }, body:JSON.stringify(reportPayload(f)) });
    if (!res.ok) throw new Error(res.status);
    log("report", { st:f.get("kind").slice(0, 16) });
    $("#report-status").textContent = "Thanks, it's in. To add a photo of the sign, use Email photo.";
  } catch (err) {
    $("#report-status").textContent = "Couldn't send (offline?). Use Email photo instead, or Copy text.";
  }
};
$("#report-email").onclick = () => {
  const form = $("#report-form");
  if (!form.reportValidity()) return;
  const f = new FormData(form);
  location.href = `mailto:${REPORT_TO}?subject=${encodeURIComponent("Launch map report: " + f.get("kind"))}&body=${encodeURIComponent(reportText(f) + "\n\n[Attach a photo of the sign if you have one]")}`;
};
$("#report-copy").onclick = async () => {
  try { await navigator.clipboard.writeText(reportText(new FormData($("#report-form")))); $("#report-copy").textContent = "Copied"; } catch (e) {}
};

// Anonymous usage events, batched and sent with sendBeacon (see About > Privacy). Location is rounded to ~1 km.
const DEVICE = store.get("device", null) || (() => { const id = Math.random().toString(36).slice(2, 12); store.set("device", id); return id; })();
const SESSION = Math.random().toString(36).slice(2, 12);
let queue = [];
function log(event, data) {
  const e = { t:Date.now(), event, pilot, ...data };
  if (e.lat != null) { e.lat = Math.round(e.lat * 100) / 100; e.lon = Math.round(e.lon * 100) / 100; }
  queue.push(e);
  if (queue.length >= 10) flush();
}
window.logEvent = log;
function flush() {
  if (!queue.length || location.protocol === "file:") return;
  const body = JSON.stringify({ v:MAP.meta.osm_fetched, device:DEVICE, session:SESSION, events:queue.splice(0) });
  try { navigator.sendBeacon ? navigator.sendBeacon("/api/event", new Blob([body], { type:"application/json" })) : fetch("/api/event", { method:"POST", body, keepalive:true }); } catch (e) {}
}
document.addEventListener("visibilitychange", () => { if (document.visibilityState === "hidden") flush(); });
addEventListener("pagehide", flush);

// ---------- start ----------
log("open", { how:new URLSearchParams(location.search).has("lat") ? "link" : "home" });
$("#intro-spots").innerHTML = `<h3>Places you can fly near the Bay Area</h3>${spotsHtml({ lat:37.62, lon:-122.22 }, 3)}`;
const q0 = new URLSearchParams(location.search);
if (q0.get("lat") && q0.get("long")) { const lat = +q0.get("lat"), lon = +q0.get("long"); map.setView([lat, lon], 15); check(lat, lon, "link"); }
loadTfrs();
if ("serviceWorker" in navigator && (location.protocol === "https:" || location.hostname === "localhost")) navigator.serviceWorker.register("sw.js");
