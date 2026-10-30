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
const COLOR = { "Prohibited":"#d92d20", "Permit needed":"#f79009", "Permitted":"#12b76a", "Not verified":"#667085" };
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
function statusOf(r) {
  if (!r) return "Not verified";
  const s = r.takeoff_landing;
  if (s === "Prohibited" || s === "Not verified") return s;
  if (r.confidence === "low" || daysSince(lastChecked(r)) > EXPIRE_DAYS) return "Not verified";
  if (seasonallyClosed(r)) return "Prohibited";
  return s;
}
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
MAP.areas.forEach(a => {
  a.size = a.outer.reduce((s, r) => s + ringArea(r), 0);
  const pts = a.outer.flat();
  a.bbox = [Math.min(...pts.map(p => p[0])), Math.min(...pts.map(p => p[1])), Math.max(...pts.map(p => p[0])), Math.max(...pts.map(p => p[1]))];
});
const km = (a, b) => {
  const R = 6371, r = x => x * Math.PI / 180, dLat = r(b.lat - a.lat), dLon = r(b.lon - a.lon);
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(r(a.lat)) * Math.cos(r(b.lat)) * Math.sin(dLon / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(h));
};
const mi = k => k < 0.3 ? Math.round(k * 3280.84 / 10) * 10 + " ft" : (k * 0.621371).toFixed(1) + " mi";

// ---------- map ----------
const [W, S, E, N] = MAP.meta.bbox;
const map = L.map("map", { zoomControl:false, maxBounds:[[S - .3, W - .4], [N + .3, E + .4]], minZoom:9, tap:true })
  .fitBounds([[37.40, -122.20], [37.47, -122.10]]);
L.control.zoom({ position:"bottomleft" }).addTo(map);
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom:19, className:"basemap",
  attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors · FAA UAS Facility Maps' }).addTo(map);

MAP.cities.forEach(c => L.polygon(c.ring.map(([x, y]) => [y, x]), { color:"#98a2b3", weight:1, dashArray:"2 6", fill:false, interactive:false }).addTo(map));

const airLayer = L.layerGroup(), airLabels = L.layerGroup();
const ceilStyle = c => c === 0 ? ["#7a271a", .30] : c <= 100 ? ["#e04f16", .22] : c <= 300 ? ["#fdb022", .18] : ["#fde272", .10];
MAP.faa.forEach(([x1, y1, x2, y2, ceil]) => {
  const [col, op] = ceilStyle(ceil);
  L.rectangle([[y1, x1], [y2, x2]], { color:"#dc6803", weight:.5, opacity:.45, fillColor:col, fillOpacity:op, interactive:false }).addTo(airLayer);
  L.marker([(y1 + y2) / 2, (x1 + x2) / 2], { interactive:false, keyboard:false, icon:L.divIcon({ className:"ceil", html:String(ceil), iconSize:[30, 12] }) }).addTo(airLabels);
});
const syncAir = () => { const on = store.get("air", true);
  on ? airLayer.addTo(map) : airLayer.remove();
  on && map.getZoom() >= 14 ? airLabels.addTo(map) : airLabels.remove();
  $("#btn-air").classList.toggle("on", on); };
map.on("zoomend", syncAir); syncAir();

// Federal cautions: hard no-fly polygons (national security) and event TFR circles (stadium).
(MAP.cautions || []).forEach(c => c.outer
  ? L.polygon([...c.outer, ...c.inner].map(r => r.map(([x, y]) => [y, x])), { color:"#6927da", weight:2, fillColor:"#6927da", fillOpacity:.22, interactive:false }).addTo(map)
  : L.circle([c.lat, c.lon], { radius:c.radius_m, color:"#7a5af8", weight:1.5, dashArray:"6 4", fill:false, interactive:false }).addTo(map));

[...MAP.areas].sort((a, b) => b.size - a.size).forEach(a => {
  const st = statusOf(MAP.rules[a.rule]);
  L.polygon([...a.outer, ...a.inner].map(r => r.map(([x, y]) => [y, x])), {
    color:COLOR[st], weight: st === "Not verified" ? 1.2 : 1.6, dashArray: st === "Not verified" ? "4 4" : null,
    fillColor:COLOR[st], fillOpacity: st === "Not verified" ? .07 : .25, interactive:false }).addTo(map);
});

// Places you can fly (with conditions). Spots outside the map bbox still count for "nearest".
const SPOTS = MAP.spots.map(id => MAP.rules[id]).filter(Boolean).map(r => ({ r, lat:+r.lat, lon:+r.lon, st:statusOf(r) }))
  .filter(s => s.st === "Permitted" || s.st === "Permit needed");
SPOTS.forEach(s => L.marker([s.lat, s.lon], { title:s.r.unit_name, icon:L.divIcon({ className:"",
  html:`<div class="spot-pin" style="background:${COLOR[s.st]}"></div>`, iconSize:[22, 22], iconAnchor:[11, 22] }) })
  .on("click", () => { map.setView([s.lat, s.lon], Math.max(map.getZoom(), 15)); check(s.lat, s.lon, "spot"); }).addTo(map));

// ---------- live TFRs ----------
// /api/tfr proxies the FAA TFR feed (tfr.faa.gov has no CORS). If it fails or we're offline, say so instead of implying "none".
let liveTfrs = [], tfrStatus = "checking";
async function loadTfrs() {
  try {
    const res = await fetch("/api/tfr", { cache:"no-store" });
    if (!res.ok) throw new Error(res.status);
    const j = await res.json();
    liveTfrs = j.tfrs.map(t => ({ ...t, severity:"no", name:`Active TFR: ${t.name}`, detail:`${t.detail} (FAA NOTAM ${t.notam}).`, source_url:`https://tfr.faa.gov/` }));
    liveTfrs.forEach(c => L.polygon([...c.outer, ...c.inner].map(r => r.map(([x, y]) => [y, x])), { color:"#c11574", weight:2, dashArray:"3 3", fillColor:"#c11574", fillOpacity:.15, interactive:false }).addTo(map));
    tfrStatus = `checked ${new Date(j.fetched).toLocaleTimeString([], { hour:"numeric", minute:"2-digit" })}: ${liveTfrs.length ? liveTfrs.length + " active nearby" : "none active nearby"}`;
  } catch (e) { tfrStatus = "couldn't check live TFRs right now"; }
  if (last) check(last.lat, last.lon, last.how);
}

// ---------- airspace + verdict ----------
function cellAt([x, y]) {
  const c = MAP.faa.find(([x1, y1, x2, y2]) => x >= x1 && x <= x2 && y >= y1 && y <= y2);
  return c && { ceil:c[4], apts:c[5], cls:c[6] };
}
function cautionsAt(lat, lon) {
  const pt = [lon, lat];
  return [...(MAP.cautions || []), ...liveTfrs].filter(c => c.outer ? inArea(pt, c) : km({ lat, lon }, c) * 1000 <= c.radius_m);
}
function airCheck(cell) {
  const where = cell && `Class ${esc(cell.cls || "?")} airspace (${esc(cell.apts.replace(/\//g, ", "))})`;
  if (!cell) return { ic:"yes", t:"No FAA facility map grid here",
    d:`Usually uncontrolled airspace near the ground: up to 400 ft, no LAANC needed. Confirm in <a target="_blank" rel="noopener" href="https://www.faa.gov/uas/getting_started/b4ufly">B4UFLY</a>.` };
  if (cell.ceil === 0) return { ic:"no", t:`${where}, 0 ft on the FAA grid`,
    d: pilot === "rec" ? "LAANC can't approve flights here. Recreational flyers need an FAA-approved fixed site or other FAA authorization."
                       : "LAANC can't approve. Part 107: request further coordination in FAA DroneZone (often weeks)." };
  return { ic:"cond", t:`${where}: LAANC authorization required`,
    d:`Get LAANC approval in an FAA-approved app before flying, up to <strong>${cell.ceil} ft</strong>.` + (pilot === "107" ? " Higher needs DroneZone." : "") };
}
function verdict(st, r, cell, cautions) {
  const air0 = cell && cell.ceil === 0;
  const hard = cautions.find(c => c.severity === "no");
  if (hard) return ["v-no", "No. Federal flight restriction.", esc(hard.detail)];
  cautions = cautions.filter(c => c.when);
  if (st === "Prohibited") return ["v-no", "No. The landowner prohibits takeoff and landing here.", "Find a spot below."];
  if (st === "Not verified") return ["v-unk", "Unknown. Don't launch until you confirm.", "We haven't verified the landowner's rule. Check posted signs or ask the landowner."];
  const req = st === "Permit needed" ? firstSentence(r.permit_path) : "";
  if (air0) return ["v-cond", st === "Permit needed" ? "Only with permission, and the FAA grid says 0 ft." : "Landowner allows it, but the FAA grid says 0 ft.",
    `${esc(req)} Airspace: LAANC can't approve here, so you need separate FAA authorization.`];
  const airTxt = cell ? `with LAANC up to ${cell.ceil} ft` : "up to 400 ft";
  const ev = cautions.length ? ` Not during ${esc(cautions.map(c => c.when).join("; "))}.` : "";
  if (st === "Permit needed") return ["v-cond", `Only with permission, then ${airTxt}.`, esc(req) + ev];
  return ["v-yes", `Yes, ${airTxt}.`, "The landowner allows it. Check TFRs on the day." + ev];
}
const ICON = { yes:"✓", no:"✕", cond:"!", unk:"?" };
const AUTO_LABEL = { match:"quote still on page", baseline:"first automated check", unchanged:"page unchanged", changed:"page changed, review queued", "missing-quote":"quote not found, review queued", blocked:"site blocks automated checks", error:"check failed" };
const landIc = st => ({ "Prohibited":"no", "Permitted":"yes", "Permit needed":"cond" }[st] || "unk");

function spotsHtml(here, n = 4) {
  const list = SPOTS.map(s => ({ ...s, d:km(here, s) })).sort((a, b) => a.d - b.d).slice(0, n);
  if (!list.length) return `<p class="muted">None in our data yet.</p>`;
  return `<ul class="spots">${list.map(s => `<li>
    <span class="nm"><span class="badge b-${dash(s.st)}">${s.st === "Permitted" ? "Open" : "Members / permit"}</span> ${esc(s.r.unit_name)}</span>
    <span class="req">${esc(s.st === "Permitted" ? (s.r.overflight_note || "") : firstSentence(s.r.permit_path))}</span>
    <span class="go">${mi(s.d)}<a href="#" data-spot="${esc(s.r.id)}">Show</a><a target="_blank" rel="noopener" data-dir="${esc(s.r.id)}" href="https://www.google.com/maps/dir/?api=1&destination=${s.lat},${s.lon}">Directions</a></span>
  </li>`).join("")}</ul>`;
}

// Which area decides the answer: a designated launch site (an explicit exception) if you're in one,
// otherwise the most restrictive area you're in (e.g. a city park on Stanford land follows Stanford's ban).
const RANK = { "Prohibited":0, "Not verified":1, "Permit needed":2, "Permitted":3 };
function decide(hits) {
  return hits.find(h => h.kind === "launch_site")
    || [...hits].sort((a, b) => RANK[statusOf(MAP.rules[a.rule])] - RANK[statusOf(MAP.rules[b.rule])] || a.size - b.size)[0];
}

// ---------- check a point ----------
let pin = null, accCircle = null, last = null;
function check(lat, lon, how, acc) {
  const pt = [lon, lat];
  const near = MAP.areas.filter(a => pt[0] >= a.bbox[0] - .002 && pt[0] <= a.bbox[2] + .002 && pt[1] >= a.bbox[1] - .002 && pt[1] <= a.bbox[3] + .002);
  const hits = near.filter(a => inArea(pt, a)).sort((a, b) => a.size - b.size);
  const top = decide(hits), r = top ? MAP.rules[top.rule] : null, st = statusOf(r);
  const cell = cellAt(pt), cautions = cautionsAt(lat, lon);
  last = { lat, lon, top, r, st, cell, how, cautions };

  if (pin) pin.remove(); if (accCircle) accCircle.remove();
  pin = L.circleMarker([lat, lon], { radius:8, color:"#fff", weight:3, fillColor:"#1849a9", fillOpacity:1 }).addTo(map);
  if (acc) accCircle = L.circle([lat, lon], { radius:acc, color:"#1849a9", weight:1, fillOpacity:.08, interactive:false }).addTo(map);

  // Near a boundary? Warn if any nearby area with a different answer is within the threshold.
  const thr = Math.max(EDGE_M, acc || 0);
  const edge = near.map(a => ({ a, d:edgeDistM(pt, a), st:statusOf(MAP.rules[a.rule]) }))
    .filter(e => e.d <= thr && (e.a !== top ? e.st !== st : true)).sort((x, y) => x.d - y.d)[0];

  const [vc, vt, vs] = verdict(st, r, cell, cautions);
  const air = airCheck(cell);
  const stale = r && r.verified_on && daysSince(lastChecked(r)) > STALE_DAYS;
  const hist = r ? (MAP.history || {})[r.id] || [] : [];
  const others = hits.filter(h => h !== top && h.rule !== top.rule);
  let h = top ? `<h2>${esc(top.name)}</h2><p class="muted">${esc(top.owner || r.landowner)} · ${esc(r.jurisdiction_type)}${top.city ? " · " + esc(top.city) : ""}</p>`
              : `<h2>No park or campus mapped here</h2><p class="muted">${how === "gps" ? "Your location" : "Dropped pin"} · ${lat.toFixed(4)}, ${lon.toFixed(4)}</p>`;
  h += `<div class="verdict ${vc}"><b>${vt}</b><span>${vs}</span></div>`;
  if (acc && acc > 50) h += `<div class="warn">Your GPS is only accurate to about ${Math.round(acc)} m. Move to open sky or tap your exact spot on the map.</div>`;
  if (edge) h += `<div class="warn">You're about ${Math.round(edge.d)} m from the edge of <b>${esc(edge.a.name)}</b> (${esc(edge.st)}). Outlines can be off, so check posted signs.</div>`;
  h += `<div class="checks">
    <div class="check"><span class="ic ${landIc(st)}">${ICON[landIc(st)]}</span><div><b>Landowner: ${esc(st)}</b><div>${
      top ? esc(st === "Permit needed" ? firstSentence(r.permit_path) : st === "Not verified" ? (r.flags || "No verified rule yet.") : (r.quote ? `"${r.quote}"` : r.section_cite))
          : "Probably private property, a street or other public land. You need the owner's permission."}</div></div></div>
    <div class="check"><span class="ic ${air.ic}">${ICON[air.ic]}</span><div><b>Airspace: ${air.t}</b><div>${air.d}</div></div></div>
    <div class="check"><span class="ic ${tfrStatus.includes("none") ? "yes" : "unk"}">${tfrStatus.includes("none") ? "✓" : "?"}</span><div><b>Live TFRs: ${esc(tfrStatus)}</b><div>Still check <a target="_blank" rel="noopener" href="https://tfr.faa.gov/">tfr.faa.gov</a> right before you fly.</div></div></div>
    ${cautions.map(c => `<div class="check"><span class="ic ${c.severity === "no" ? "no" : "cond"}">${c.severity === "no" ? "✕" : "!"}</span><div><b>${esc(c.name)}</b><div>${esc(c.detail)} ${c.source_url ? `<a target="_blank" rel="noopener" href="${esc(c.source_url)}">Source</a>` : ""}</div></div></div>`).join("")}
  </div>`;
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
    <div class="btns"><button type="button" id="btn-plan" class="primary-btn">Plan a flight</button><button type="button" id="btn-share">Share</button></div>
    <div class="btns"><button type="button" id="btn-report">Report a problem</button><button type="button" id="btn-offer">Offer a launch spot</button></div>
    <p class="fine">Not legal advice. Always follow posted signs. <a href="about.html">About and sources</a> · <a target="_blank" rel="noopener" href="https://airaware.aloft.ai/?lat=${lat}&long=${lon}">Open in Aloft</a></p>`;
  $("#sheet-body").innerHTML = h; $("#sheet").scrollTop = 0;
  history.replaceState(null, "", `?lat=${lat.toFixed(5)}&long=${lon.toFixed(5)}`);
  last.verdict = vc; window.__last = last;
  log("check", { area: top ? top.id : "none", rule: r ? r.id : "", st, how, verdict: vc.slice(2), lat, lon });
}

// ---------- search ----------
const INDEX = [
  // One entry per name (CPAD splits some parks into several holdings); a.pt is precomputed well inside the shape.
  ...[...new Map(MAP.areas.filter(a => a.name && a.name !== "Unnamed park").sort((a, b) => b.size - a.size).map(a => [a.name, a])).values()]
    .map(a => ({ name:a.name, sub:`${a.city || a.owner || ""} · ${statusOf(MAP.rules[a.rule])}`, lat:a.pt[1], lon:a.pt[0], zoom:16 })),
  ...SPOTS.map(s => ({ name:s.r.unit_name, sub:`Place you can fly · ${s.st}`, lat:s.lat, lon:s.lon, zoom:15 })),
];
function showResults(items) {
  const ul = $("#results");
  ul.innerHTML = items.map((it, i) => `<li data-i="${i}">${esc(it.name)}<small>${esc(it.sub)}</small></li>`).join("");
  ul.hidden = !items.length; ul._items = items;
}
$("#q").addEventListener("change", () => log("search", {}));
$("#q").addEventListener("input", e => {
  const q = e.target.value.trim().toLowerCase();
  showResults(q.length < 2 ? [] : INDEX.filter(it => it.name.toLowerCase().includes(q)).slice(0, 8));
});
$("#search").addEventListener("submit", async e => {
  e.preventDefault();
  const q = $("#q").value.trim();
  if (!q) return;
  const local = INDEX.filter(it => it.name.toLowerCase().includes(q.toLowerCase()));
  if (local.length) return pick(local[0]);
  // Address search: one request per submit (no autocomplete), bounded to the Palo Alto area.
  try {
    const u = `https://nominatim.openstreetmap.org/search?format=jsonv2&limit=5&bounded=1&viewbox=${W},${N},${E},${S}&q=${encodeURIComponent(q)}`;
    const res = await (await fetch(u, { headers:{ "Accept-Language":"en" } })).json();
    showResults(res.map(x => ({ name:x.display_name.split(",").slice(0, 2).join(","), sub:x.display_name.split(",").slice(2, 4).join(","), lat:+x.lat, lon:+x.lon, zoom:17 })));
    if (!res.length) showResults([{ name:"No match in the Palo Alto area", sub:"Try a park name or street address", lat:null }]);
  } catch (err) { showResults([{ name:"Address search unavailable offline", sub:"Try a park name", lat:null }]); }
});
$("#results").addEventListener("click", e => { const li = e.target.closest("li"); if (li) pick($("#results")._items[+li.dataset.i]); });
function pick(it) {
  if (!it || it.lat == null) return;
  $("#results").hidden = true; $("#q").blur();
  map.setView([it.lat, it.lon], it.zoom, { animate:false }); check(it.lat, it.lon, "search");
}
map.on("click", e => { $("#results").hidden = true; check(e.latlng.lat, e.latlng.lng, "tap"); });

// ---------- controls ----------
function setPilot(p) {
  pilot = p; store.set("pilot", p);
  document.querySelectorAll(".seg button").forEach(b => b.setAttribute("aria-pressed", b.dataset.pilot === p));
  if (last) check(last.lat, last.lon, last.how);
}
document.querySelectorAll(".seg button").forEach(b => b.onclick = () => setPilot(b.dataset.pilot));
setPilot(pilot);
$("#btn-air").onclick = () => { store.set("air", !store.get("air", true)); syncAir(); };
$("#btn-legend").onclick = () => { $("#legend").hidden = !$("#legend").hidden; };
$("#btn-locate").onclick = () => {
  if (!navigator.geolocation) return alert("Location is not available in this browser. Tap the map instead.");
  $("#btn-locate").classList.add("on");
  navigator.geolocation.getCurrentPosition(p => {
    $("#btn-locate").classList.remove("on");
    const { latitude:lat, longitude:lon, accuracy } = p.coords;
    map.setView([lat, lon], Math.max(map.getZoom(), 16)); check(lat, lon, "gps", accuracy);
  }, err => {
    $("#btn-locate").classList.remove("on");
    alert(err.code === 1 ? "Location permission is off. Turn it on for this site in your browser settings, or tap the map." : "Couldn't get your location. Tap the map instead.");
  }, { enableHighAccuracy:true, timeout:15000, maximumAge:30000 });
};
document.addEventListener("click", e => {
  const s = e.target.closest("[data-spot]");
  if (s) { e.preventDefault(); const sp = SPOTS.find(x => x.r.id === s.dataset.spot); if (sp) { log("spot", { spot:sp.r.id }); map.setView([sp.lat, sp.lon], 15); check(sp.lat, sp.lon, "spot"); } }
  const d = e.target.closest("[data-dir]"); if (d) log("directions", { spot:d.dataset.dir });
  if (e.target.id === "btn-share") share();
  if (e.target.id === "btn-report") openReport();
  if (e.target.id === "btn-offer") openReport("I can offer a launch spot");
  if (e.target.id === "btn-plan" && window.openPlan) { log("plan", {}); window.openPlan(last); }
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
$("#intro-spots").innerHTML = `<h3>Places you can fly near Palo Alto</h3>${spotsHtml({ lat:37.4419, lon:-122.1430 }, 3)}`;
const q0 = new URLSearchParams(location.search);
if (q0.get("lat") && q0.get("long")) { const lat = +q0.get("lat"), lon = +q0.get("long"); map.setView([lat, lon], 15); check(lat, lon, "link"); }
loadTfrs();
if ("serviceWorker" in navigator && (location.protocol === "https:" || location.hostname === "localhost")) navigator.serviceWorker.register("sw.js");
