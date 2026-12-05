/* Route mode: plan a launch, waypoints and a landing, check the whole path, save, share, export.
   UI only; the checks live in route-core.js (window.RouteCore). Uses app.js globals (MAP, map, L, $, esc, store, pilot, last,
   sunTimes, km, mi, COLOR, tok, ICON, ensureTiles, loadedTiles, liveTfrs, tfrStatus, tfrFetchedAt, tfrArea, loadTfrs, overLayer,
   syncOver, share, check, log, fmtTime) and window.weatherAt from plan.js. Contract: docs/route-spec.json. */
"use strict";
(() => {
  const RC = window.RouteCore;
  const { LIMITS } = RC;
  const r5 = x => Math.round(x * 1e5) / 1e5;
  const ptKey = p => p ? `${p[0].toFixed(5)},${p[1].toFixed(5)}` : "";
  const LEGCOL = { no:COLOR["Prohibited"], cond:COLOR["Permit needed"], unk:COLOR["Not verified"], yes:COLOR["Permitted"] };
  const T = { white:tok("--white"), ink:tok("--ink"), board:tok("--board"), unk:tok("--unk"), paper:tok("--paper") };
  const MAX_TILES = 9, UNDO_MAX = 50, CHECK_MS = 300, ELEV_MS = 5000;
  const emptyRoute = () => ({ launch:null, wps:[], land:null });
  const complete = r => !!(r && r.launch && r.wps.length);
  const pad = n => String(n).padStart(2, "0");
  const localInput = d => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
  const fmtDay = d => d.toLocaleDateString([], { weekday:"short", month:"short", day:"numeric" });

  // ---------- state (memory only; permission, pilot type and names never go into links, exports or events) ----------
  const S = { route:emptyRoute(), t:null, w:30, sel:null, landPick:false, perm:{ launch:"", land:"" }, acc:null, res:null, name:"" };
  let overPrev = false;
  let active = false, pending = false, gen = 0, undoStack = [], cardPending = false, view = "result";
  let home = null, checkTimer = 0, hashTimer = 0, toastTimer = 0, lastTfrReq = 0, lastTap = null;

  // ---------- map layers ----------
  let pane = null, svgR = null, legLayer = null, pinLayer = null, dragLayer = null, legPaths = {};
  function layers() {
    if (pane) return;
    pane = map.createPane("route"); pane.style.zIndex = 450;
    svgR = L.svg({ pane:"route", padding:.5 });
    legLayer = L.layerGroup(); pinLayer = L.layerGroup(); dragLayer = L.layerGroup();
  }

  // ---------- helpers ----------
  const allPts = r => [r.launch, ...r.wps.map(w => [w.lat, w.lon]), ...(r.land ? [r.land] : [])].filter(Boolean);
  const clone = r => JSON.parse(JSON.stringify(r));
  const clampAlt = a => Math.max(LIMITS.ALT_MIN, Math.min(LIMITS.ALT_MAX, Math.round(a / LIMITS.ALT_STEP) * LIMITS.ALT_STEP));
  const perms = () => ({ launch:!!S.route.launch && S.perm.launch === ptKey(S.route.launch), land:!!S.route.land && S.perm.land === ptKey(S.route.land) });
  const baseKey = () => complete(S.route) ? [RC.encode(S.route, { t:S.t, w:S.w }), pilot, perms().launch, perms().land, tfrFetchedAt ? +tfrFetchedAt : ""].join("|") : "";
  // A result is current when nothing changed since it was computed (and, for "now", it is under 10 minutes old).
  const fresh = () => !!(S.res && !pending && S.res.base === baseKey() && (S.t || Date.now() - S.res.opts.now < 10 * 60e3));
  const nWps = () => S.route.wps.length;
  const evt = (how, extra = {}) => log("route", { how, verdict:S.res ? S.res.level : "", st:String(nWps()),
    ...(S.route.launch ? { lat:S.route.launch[0], lon:S.route.launch[1] } : {}), ...extra });
  const routeName = () => S.name.trim().slice(0, 40) || defaultName();
  const defaultName = () => {
    const top = S.res && S.res.launch && S.res.launch.top;
    return `Route from ${top ? top.name : S.route.launch ? S.route.launch.map(x => x.toFixed(4)).join(", ") : "here"}`.slice(0, 40);
  };

  function toast(msg) {
    const el = $("#rt-status");
    el.textContent = msg; el.classList.add("err");
    clearTimeout(toastTimer); toastTimer = setTimeout(renderStatus, 3500);
  }

  // ---------- model ops ----------
  function snapshot() {
    undoStack.push(JSON.stringify({ route:S.route, sel:S.sel }));
    if (undoStack.length > UNDO_MAX) undoStack.shift();
  }
  function undo() {
    const s = undoStack.pop();
    if (!s) return;
    const o = JSON.parse(s);
    S.route = o.route; S.sel = o.sel; S.landPick = false;
    commit();
  }
  const check_ = r => RC.validate(r, { counties:MAP.counties, bbox:MAP.meta.bbox, region:MAP.meta.region });
  // Apply a candidate route: validate, then commit (with undo) or toast and keep the old one.
  function apply(cand, sel) {
    const v = cand.launch ? check_(cand) : null;
    if (v) { toast(v.msg); draw(fresh() ? S.res : null); return false; }
    snapshot();
    if (!cand.launch || ptKey(cand.launch) !== ptKey(S.route.launch)) S.perm.launch = "";
    if (!cand.land || ptKey(cand.land) !== ptKey(S.route.land)) S.perm.land = "";
    S.route = cand;
    if (sel !== undefined) S.sel = sel;
    commit();
    return true;
  }
  async function addPoint(lat, lon) {
    const r = clone(S.route);
    if (r.wps.length >= LIMITS.MAX_WPS) return toast(`At most ${LIMITS.MAX_WPS} waypoints.`);
    let alt;
    if (r.wps.length) alt = r.wps[r.wps.length - 1].alt;
    else {
      await ensureTiles(RC.requiredTiles({ launch:r.launch, wps:[], land:null }, MAP.meta));
      alt = RC.defaultAlt(r.launch, MAP.faa);
    }
    if (JSON.stringify(r) !== JSON.stringify(S.route)) return; // changed while tiles loaded
    r.wps.push({ lat, lon, alt });
    apply(r, null);
  }
  function setLaunch(lat, lon, acc) {
    const r = clone(S.route); r.launch = [lat, lon];
    if (apply(r, null)) { S.acc = acc || null; ensureTiles(RC.requiredTiles({ launch:r.launch, wps:[], land:null }, MAP.meta)); }
  }
  function movePoint(kind, i, lat, lon) {
    const r = clone(S.route);
    if (kind === "launch") r.launch = [lat, lon];
    else if (kind === "land") r.land = [lat, lon];
    else Object.assign(r.wps[i], { lat, lon });
    if (apply(r) && kind === "launch") S.acc = null;
  }
  function delPoint(sel) {
    if (!sel) return;
    const r = clone(S.route);
    if (sel.k === "launch") {
      if (r.wps.length) { const w = r.wps.shift(); r.launch = [w.lat, w.lon]; } else { r.launch = null; r.land = null; }
    } else if (sel.k === "land") r.land = null;
    else r.wps.splice(sel.i, 1);
    if (apply(r, null) && sel.k === "launch") S.acc = null;
  }
  function setLand(on) {
    if (on) { S.landPick = true; renderStatus(); return; }
    S.landPick = false;
    if (S.route.land) { const r = clone(S.route); r.land = null; apply(r, null); } else renderBar();
  }
  function clearRoute() {
    if (!S.route.launch) return;
    apply(emptyRoute(), null);
    S.res = null; render();
  }
  function shiftAlt(d) {
    const r = clone(S.route), s = S.sel;
    if (!r.wps.length) return;
    if (s && s.k === "wp") r.wps[s.i].alt = clampAlt(r.wps[s.i].alt + d);
    else if (!s) r.wps.forEach(w => { w.alt = clampAlt(w.alt + d); });
    else return;
    if (JSON.stringify(r.wps) !== JSON.stringify(S.route.wps)) apply(r);
  }

  // After every committed edit: gray legs now, a check 300 ms later, the link in the hash, and the draft on the device.
  function commit(o = {}) {
    pending = complete(S.route);
    renderBar(); draw(null); renderStatus();
    if (view === "result") render(S.res, null, !fresh());
    scheduleCheck();
    clearTimeout(hashTimer); hashTimer = setTimeout(writeHash, CHECK_MS);
    if (!(o.keepDraft && !S.route.launch))
      store.set("route-draft", S.route.launch ? { enc:complete(S.route) ? RC.encode(S.route, { t:S.t, w:S.w }) : null, launch:S.route.launch } : null);
  }
  function scheduleCheck(ms = CHECK_MS) {
    clearTimeout(checkTimer);
    if (!complete(S.route)) { pending = false; return; }
    pending = true;
    checkTimer = setTimeout(recheck, ms);
  }
  function writeHash() {
    clearTimeout(hashTimer);
    if (!active) return;
    history.replaceState(null, "", location.pathname + (complete(S.route) ? "#" + RC.encode(S.route, { t:S.t, w:S.w }) : ""));
  }

  // ---------- network (both cached; failures give null and the core says what wasn't checked) ----------
  const elevCache = new Map(), wxCache = new Map();
  async function fetchElevation(pts, key) {
    if (elevCache.has(key)) return elevCache.get(key);
    const ac = new AbortController(), timer = setTimeout(() => ac.abort(), ELEV_MS);
    try {
      const u = `https://api.open-meteo.com/v1/elevation?latitude=${pts.map(p => p.lat.toFixed(5)).join(",")}&longitude=${pts.map(p => p.lon.toFixed(5)).join(",")}`;
      const res = await fetch(u, { signal:ac.signal });
      if (!res.ok) return null;
      const j = await res.json(), elev = j && j.elevation;
      if (!Array.isArray(elev) || elev.length !== pts.length || !elev.every(Number.isFinite)) return null;
      const v = { elev };
      elevCache.set(key, v);
      return v;
    } catch (e) { return null; } finally { clearTimeout(timer); }
  }
  async function weatherFor(ll, t) {
    const hour = new Date(t); hour.setMinutes(0, 0, 0);
    const k = `${ll[0].toFixed(2)},${ll[1].toFixed(2)}|${+hour}`, c = wxCache.get(k);
    if (c && Date.now() - c.at < (c.v ? 15 : 1) * 60e3) return c.v;
    let v = null;
    try {
      v = window.weatherAt ? await Promise.race([window.weatherAt(ll[0], ll[1], t), new Promise(r => setTimeout(() => r(null), 6000))]) : null;
    } catch (e) { v = null; }
    wxCache.set(k, { at:Date.now(), v:v || null });
    return v || null;
  }

  // ---------- check ----------
  async function recheck() {
    const g = ++gen, route = clone(S.route);
    clearTimeout(checkTimer);
    if (!active || !complete(route)) { pending = false; return; }
    pending = true; renderStatus(); syncActions();
    const keys = RC.requiredTiles(route, MAP.meta);
    if (keys.length > MAX_TILES) {
      pending = false; S.res = null;
      $("#rt-status").textContent = "Route covers too much area; split it.";
      if (view === "result") render(null, "Route covers too much area; split it into shorter routes.");
      return;
    }
    await ensureTiles(keys);
    if (g !== gen) return;
    const missing = keys.filter(k => !loadedTiles.has(k));
    // Refresh the live TFR feed if it's old; loadTfrs() calls refresh(), which re-checks the route.
    if ((!tfrFetchedAt || Date.now() - tfrFetchedAt > 30 * 60e3) && Date.now() - lastTfrReq > 60e3) { lastTfrReq = Date.now(); loadTfrs(); }
    const t = S.t || new Date(), smp = RC.samplePoints(route);
    const [ter, wx] = await Promise.allSettled([fetchElevation(smp, smp.map(p => `${p.lat},${p.lon}`).join(";")), weatherFor(route.launch, t)]);
    if (g !== gen) return;
    const data = { rules:MAP.rules, areas:MAP.areas, faa:MAP.faa, cautions:MAP.cautions || [], tfrs:liveTfrs,
      tfr:{ ok:String(tfrStatus).startsWith("checked"), fetchedAt:tfrFetchedAt, area:tfrArea },
      games:MAP.games || [], counties:MAP.counties || [], uncontrolledAirports:MAP.uncontrolled_airports || [], meta:MAP.meta, faaEffective:(MAP.meta.faa_effective || [])[0], missingTiles:missing };
    const p = perms();
    const opts = { t, windowMin:S.w, now:new Date(), pilot, permission:p,
      weather:wx.status === "fulfilled" ? wx.value : null, terrain:ter.status === "fulfilled" ? ter.value : null,
      sun:sunTimes(t, route.launch[0], route.launch[1]), acc:S.acc || undefined };
    const res = RC.analyze(route, data, opts);
    res.base = baseKey();
    S.res = res; pending = false;
    draw(res); renderStatus(); renderBar();
    if (view === "result") render(res);
    if (cardPending) { cardPending = false; openRouteCard(res); }
  }

  // ---------- map drawing ----------
  function legPoints(route) { return [route.launch, ...route.wps.map(w => [w.lat, w.lon]), route.land || route.launch]; }
  function line(pts, ic, ret, cls) {
    const w = ret ? 3 : 5, out = [];
    out.push(L.polyline(pts, { renderer:svgR, pane:"route", interactive:false, className:"leg-casing", color:T.white, weight:w + 3, opacity:.9, lineCap:"round" }));
    out.push(L.polyline(pts, { renderer:svgR, pane:"route", interactive:false, className:cls || `leg leg-${ic}`, lineCap:"round",
      color:cls ? T.board : LEGCOL[ic], weight:w, dashArray:cls ? "6 6" : ic === "unk" ? "8 6" : null }));
    return out;
  }
  function draw(res) {
    layers();
    legLayer.clearLayers(); pinLayer.clearLayers(); dragLayer.clearLayers(); legPaths = {};
    if (!active) return;
    legLayer.addTo(map); pinLayer.addTo(map); dragLayer.addTo(map);
    const route = S.route;
    if (complete(route)) {
      const P = legPoints(route), n = route.wps.length;
      if (res && res.pieces && res.pieces.length) {
        for (const pc of res.pieces) {
          const ls = line([pc.a, pc.b], pc.ic, pc.leg === n && !route.land);
          ls.forEach(l => l.addTo(legLayer));
          (legPaths[pc.leg] = legPaths[pc.leg] || []).push(ls[1]);
        }
      } else for (let i = 0; i <= n; i++) {
        const ls = line([P[i], P[i + 1]], "unk", i === n && !route.land, "leg-drag");
        ls.forEach(l => l.addTo(legLayer));
        legPaths[i] = [ls[1]];
      }
    }
    const pin = (ll, kind, i, label, extra) => {
      const sel = S.sel && S.sel.k === kind && (kind !== "wp" || S.sel.i === i);
      const m = L.marker(ll, { draggable:true, autoPan:true, keyboard:false, zIndexOffset:1000, title:label,
        icon:L.divIcon({ className:`rt-pt ${kind}${sel ? " sel" : ""}`, html:extra, iconSize:[36, 36], iconAnchor:[18, 18] }) });
      m.on("click", () => { S.sel = sel ? null : { k:kind, i }; renderBar(); if (!fresh() && !pending) scheduleCheck(0); draw(fresh() ? S.res : null); });
      m.on("dragstart", () => startDrag(kind, i));
      m.on("drag", e => moveDrag(e.target.getLatLng()));
      m.on("dragend", e => { const p = e.target.getLatLng(); endDrag(); movePoint(kind, i, r5(p.lat), r5(p.lng)); });
      m.addTo(pinLayer);
    };
    if (route.launch) {
      const st = res && res.launch ? res.launch.st : null;
      pin(route.launch, "launch", -1, "Launch", `<span${st ? ` style="background:${COLOR[st]};color:${T.white}"` : ""}>T</span>`);
    }
    const a0 = route.wps[0] && route.wps[0].alt;
    route.wps.forEach((w, i) => pin([w.lat, w.lon], "wp", i, `WP${i + 1} · ${w.alt} ft`,
      `<span>${i + 1}</span>${w.alt !== a0 ? `<em class="alt-tag">${w.alt}</em>` : ""}`));
    if (route.land) pin(route.land, "land", route.wps.length, "Land", "<span>L</span>");
  }
  // While dragging, only the legs next to the pin move (blue dashes); the check runs on dragend.
  let drag = null, dragRaf = 0;
  function startDrag(kind, i) {
    const r = S.route, n = r.wps.length, P = legPoints(r);
    const idx = kind === "launch" ? 0 : kind === "land" ? n + 1 : i + 1; // index into P
    const nb = [];
    if (kind === "launch") { if (n) { nb.push(P[1]); if (!r.land) nb.push(P[n]); } }
    else if (kind === "land") nb.push(P[n]);
    else { nb.push(P[idx - 1]); nb.push(P[idx + 1]); }
    dragLayer.clearLayers();
    drag = { lines:nb.map(p => L.polyline([p, p], { renderer:svgR, pane:"route", interactive:false, className:"leg-drag", color:T.board, weight:4, dashArray:"6 6" }).addTo(dragLayer)), nb };
  }
  function moveDrag(ll) {
    if (!drag || dragRaf) return;
    dragRaf = requestAnimationFrame(() => { dragRaf = 0; if (drag) drag.lines.forEach((l, k) => l.setLatLngs([drag.nb[k], ll])); });
  }
  function endDrag() { drag = null; cancelAnimationFrame(dragRaf); dragRaf = 0; dragLayer.clearLayers(); }

  // ---------- bar + status ----------
  function renderBar() {
    const bar = $("#route-bar");
    if (!bar) return;
    if (!bar.firstChild) bar.innerHTML = `<button type="button" id="rt-undo" aria-label="Undo">↶</button>
      <span class="alt"><button type="button" id="rt-alt-minus" aria-label="10 ft lower">−</button><span id="rt-alt"></span><button type="button" id="rt-alt-plus" aria-label="10 ft higher">+</button></span>
      <button type="button" id="rt-del">Delete</button><button type="button" id="rt-done">Done</button>`;
    const W = S.route.wps, s = S.sel;
    let label, minus = false, plus = false;
    if (s && s.k === "wp" && W[s.i]) { label = `WP${s.i + 1} · ${W[s.i].alt} ft`; minus = W[s.i].alt > LIMITS.ALT_MIN; plus = W[s.i].alt < LIMITS.ALT_MAX; }
    else if (s && s.k === "launch") label = "Launch";
    else if (s && s.k === "land") label = "Landing";
    else if (W.length) { label = `All · max ${Math.max(...W.map(w => w.alt))} ft`; minus = W.some(w => w.alt > LIMITS.ALT_MIN); plus = W.some(w => w.alt < LIMITS.ALT_MAX); }
    else label = "Alt —";
    $("#rt-alt").textContent = label;
    $("#rt-alt-minus").disabled = !minus; $("#rt-alt-plus").disabled = !plus;
    $("#rt-del").disabled = !s; $("#rt-undo").disabled = !undoStack.length;
  }
  function renderStatus() {
    const el = $("#rt-status");
    if (!el || !active) return;
    el.classList.remove("err");
    const tail = " · drag a point to move it";
    el.textContent = S.landPick ? "Tap the map to place the landing (L)"
      : !S.route.launch ? "Tap the map to set the launch (T)" + tail
      : !S.route.wps.length ? "Tap the map to add waypoint 1" + tail
      : pending ? "Checking…"
      : S.res ? `${S.res.label}: ${S.res.headline}` : "Tap the map to add a waypoint" + tail;
  }
  function syncActions() {
    const ok = fresh();
    document.querySelectorAll("#sheet-body [data-export]").forEach(b => { b.disabled = !ok || !S.res.exportable; });
    const c = $("#rt-card"); if (c) c.disabled = !ok;
  }

  // ---------- sheet ----------
  const srcHtml = s => !s ? "" : s.url ? ` <a target="_blank" rel="noopener" href="${esc(s.url)}">Source: ${esc(s.label)}</a>${s.date ? ` <span class="muted">(verified ${esc(s.date)})</span>` : ""}`
    : ` <span class="muted">${esc(s.label)}</span>`;
  const icOf = r => r.level === "info" ? "cond" : r.ic;
  function rowHtml(r, idx, chips, stale) {
    const ic = icOf(r);
    return `<div class="check"><span class="ic ${ic}">${r.level === "info" ? "i" : ICON[ic]}</span><div><b>${esc(r.title)}</b><div>${esc(r.body)}${srcHtml(r.src)}</div>${
      chips && r.legs && r.legs.length ? `<div class="leg-chips">${r.legs.slice(0, 6).map(i => `<button type="button" class="chip" data-leg="${i}">Leg ${i + 1}</button>`).join("")}</div>` : ""}${
      chips && r.fix ? `<button type="button" class="chip fix" data-fix="${idx}"${stale ? " disabled" : ""}>${esc(r.fix.label)}</button>` : ""}</div></div>`;
  }
  const ptName = (i, n, land) => i === 0 ? "Launch" : i === n + 1 ? (land ? "Land" : "Launch") : `WP${i}`;
  function legsTable(res) {
    const n = S.route.wps.length;
    const ovr = res.rows.filter(r => r.id === "overflight");
    const SHORT = { ns:"No-fly", tfr:"TFR", event:"Stadium", agl:"Height", ceiling:"Ceiling", overflight:"Fly-over", nearmiss:"Near miss", coverage:"Coverage" };
    return `<table class="legs-table"><tr><th>#</th><th>From → to</th><th>Length</th><th>Alt ft</th><th>Ceiling</th><th>Fly-over</th><th>Issues</th></tr>${
      res.legs.map(g => {
        const ov = ovr.filter(r => (r.legs || []).includes(g.i)), ovl = ov.length ? RC.worst(ov.map(r => r.ic)) : null;
        const iss = [...new Set(res.rows.filter(r => r.level !== "yes" && r.level !== "info" && (r.legs || []).includes(g.i)).map(r => SHORT[r.id] || r.id))];
        return `<tr><td>${g.i + 1}</td><td>${ptName(g.i, n, S.route.land)} → ${ptName(g.i + 1, n, S.route.land)}</td><td>${mi(g.lenM / 1000)}</td>
          <td>${g.h0 === g.h1 ? g.h0 : `${g.h0}→${g.h1}`}</td><td>${g.minCeil == null ? "—" : g.minCeil}</td>
          <td>${ovl ? `<span class="ic-s ${ovl}">${ICON[ovl]}</span>` : "—"}</td><td>${esc(iss.join(", ")) || "—"}</td></tr>`;
      }).join("")}</table>`;
  }
  function controlsHtml() {
    const wins = [15, 30, 60, 120].map(m => `<option value="${m}" ${S.w === m ? "selected" : ""}>${m} min</option>`).join("");
    return `<div class="rt-opts">
      <label><input type="checkbox" id="rt-land" ${S.route.land || S.landPick ? "checked" : ""}> Land somewhere else</label>
      <label>When <input type="datetime-local" id="rt-when" step="900" value="${S.t ? localInput(S.t) : ""}"></label>
      <label>For <select id="rt-win">${wins}</select></label>
      ${S.t ? "" : `<span class="muted">Empty = now</span>`}</div>`;
  }
  function render(res, err, stale) {
    if (!active) return;
    view = "result";
    const route = S.route, n = route.wps.length;
    let h;
    if (!route.launch) h = `<h2>Route</h2><p class="muted">Tap the map to set the launch (T), then tap to add up to ${LIMITS.MAX_WPS} waypoints. Altitudes are feet above takeoff. Drag a point to move it; tap it to select.</p>`;
    else if (!n) h = `<h2>Route</h2><p class="muted">Tap the map to add waypoint 1. The drone returns to the launch unless you choose a separate landing.</p>${controlsHtml()}`;
    else {
      const st = res && res.stats;
      h = `<h2>Route · ${n} ${n === 1 ? "waypoint" : "waypoints"}${st ? ` · ${st.lengthM < 1000 ? Math.round(st.lengthM) + " m" : (st.lengthM / 1000).toFixed(1) + " km"} · ~${Math.round(st.estMin)} min` : ""}</h2>`;
      h += controlsHtml();
      if (err) h += `<div class="verdict v-unk"><b>Not confirmed</b><span>${esc(err)}</span></div>`;
      else if (!res) h += `<p class="muted">Checking the whole path…</p>`;
      else {
        const fix = res.rows.find(r => r.fix);
        if (stale) h += `<p class="muted">Checking your changes… (the answer below is for the previous version)</p>`;
        h += `<div class="verdict ${res.cls}${stale ? " stale" : ""}"><b>${esc(res.label)}</b><span>${esc(res.headline)}${fix ? ` Fix: ${esc(fix.fix.label)}.` : ""}</span></div>`;
        h += `<div class="route-sub"><span>${esc(res.sub.ends)}</span><span>${esc(res.sub.over)}</span></div>`;
        for (const [k, e] of [["launch", res.launch], ["land", res.landing]]) if (e && (e.st === "Not verified" || e.st === "Permit needed"))
          h += `<label class="perm"><input type="checkbox" data-rt-perm="${k}" ${e.permission ? "checked" : ""}> I have the landowner's permission${e.st === "Permit needed" ? " or the permit" : ""} for the ${k === "launch" ? "launch" : "landing"} spot</label>`;
        const ord = { no:0, unk:1, cond:2 };
        const issues = res.rows.map((r, i) => [r, i]).filter(([r]) => r.level in ord).sort((a, b) => ord[a[0].level] - ord[b[0].level] || a[1] - b[1]).slice(0, 3);
        if (issues.length) h += `<div class="checks">${issues.map(([r, i]) => rowHtml(r, i, true, stale)).join("")}</div>`;
        h += `<details><summary>All checks and sources (${res.rows.length})</summary><div class="checks">${res.rows.map((r, i) => rowHtml(r, i, true, stale)).join("")}</div></details>`;
        if (res.legs && res.legs.length) h += `<details><summary>Legs</summary>${legsTable(res)}</details>`;
        const rth = res.stats.rthFt;
        const off = !res.exportable ? `<p class="warn">Export is off: the answer is Don't fly (${esc(res.headline.replace(/\.$/, ""))}).</p>` : "";
        h += `<h3>Save and export</h3>
          <div class="rt-save"><input type="text" id="rt-name" maxlength="40" value="${esc(S.name)}" placeholder="${esc(defaultName())}" aria-label="Route name"><button type="button" id="rt-save">Save</button></div>
          <div class="btns"><button type="button" id="rt-share">Share link</button><button type="button" id="rt-card">Route card</button></div>
          ${off}<p class="fine">Altitudes are above takeoff. In Litchi set Finish action = None and land by hand at ${route.land ? "Land" : "Launch"}. ${
            rth === 0 ? "A straight return home can cross a 0 ft cell: set RTH to the lowest altitude or take manual control." : `Set return-to-home altitude ≤ ${rth} ft.`}</p>
          <div class="ask"><button type="button" class="chip" data-export="gpx">GPX</button><button type="button" class="chip" data-export="kml">KML</button><button type="button" class="chip" data-export="litchi">Litchi CSV</button></div>`;
      }
    }
    if (route.launch) h += `<div class="btns"><button type="button" id="rt-clear">Clear route</button><button type="button" id="rt-my">My routes</button></div>`;
    else h += `<div class="btns"><button type="button" id="rt-my">My routes</button></div>`;
    h += `<p class="fine">Not legal advice and not a permit. Checks the landowner's rule at the launch and landing, what you fly over, FAA airspace and no-fly areas, TFRs, terrain, weather and daylight. Not checked: people, roads, wildlife, obstacles, heliports, posted signs, temporary closures.</p>`;
    // Re-checks rebuild the sheet: keep open <details>, the focused field and what's typed in it.
    const body = $("#sheet-body"), openD = [...body.querySelectorAll("details")].map(d => d.open);
    const f = document.activeElement && body.contains(document.activeElement) && document.activeElement.id ? document.activeElement : null;
    const fs = f && { id:f.id, v:f.value, a:f.selectionStart, b:f.selectionEnd };
    body.innerHTML = h;
    body.querySelectorAll("details").forEach((d, i) => { if (openD[i]) d.open = true; });
    if (fs) { const g = document.getElementById(fs.id); if (g) { if (fs.v != null && "value" in g) g.value = fs.v; g.focus({ preventScroll:true }); try { g.setSelectionRange(fs.a, fs.b); } catch (e) {} } }
    syncActions();
  }

  // ---------- saved routes ----------
  function saveRoute(name) {
    if (!complete(S.route)) return;
    const list = store.get("routes", []);
    if (name != null) S.name = name;
    const e = { id:Date.now().toString(36) + Math.random().toString(36).slice(2, 5), name:routeName(),
      saved:new Date().toISOString(), enc:RC.encode(S.route, { w:S.w }), level:S.res && fresh() ? S.res.level : "" };
    const next = [e, ...(Array.isArray(list) ? list : [])].slice(0, 20);
    store.set("routes", next);
    const back = store.get("routes", []);
    if (!Array.isArray(back) || !back[0] || back[0].id !== e.id) return toast("Couldn't save on this device; use Share link");
    toast(`Saved "${e.name}" on this device.`); $("#rt-status").classList.remove("err");
    evt("save");
  }
  function listRoutes() {
    view = "list";
    const list = store.get("routes", []);
    $("#sheet-body").innerHTML = `<h2>My routes</h2><p class="muted">Saved only in this browser. Opening one checks it again with today's data.</p>
      ${list.length ? `<ul class="spots">${list.map(e => `<li><span class="nm">${esc(e.name)}</span>
        <span class="req">Saved ${esc(new Date(e.saved).toLocaleDateString())} · Last check: ${esc(e.level ? RC.LABEL[e.level] : "not checked")}</span>
        <span class="go"><a href="#" data-saved-open="${esc(e.id)}">Open</a><a href="#" data-saved-del="${esc(e.id)}">Remove</a></span></li>`).join("")}</ul>`
        : `<p class="muted">No saved routes yet.</p>`}
      <div class="btns"><button type="button" id="rt-back">Back to the route</button></div>`;
    $("#sheet").classList.remove("collapsed");
  }
  function openSaved(id) {
    const e = store.get("routes", []).find(x => x.id === id), d = e && RC.decode(e.enc, { bbox:MAP.meta.bbox });
    if (!d) return toast("That saved route couldn't be read.");
    S.t = null; S.w = d.w; S.landPick = false;
    if (apply(d.route, null)) { fitRoute(); render(null); evt("open"); }
  }
  function delSaved(id) {
    store.set("routes", store.get("routes", []).filter(x => x.id !== id));
    listRoutes();
  }

  // ---------- exports ----------
  const linkFor = (card, t = S.t) => `${location.origin}${location.pathname}#${RC.encode(S.route, { t, w:S.w, card })}`;
  async function exportFile(kind) {
    const res = S.res;
    if (!fresh()) { toast("Checking the route again first; try once the answer updates."); return scheduleCheck(0); }
    if (!res.exportable) return;
    const name = routeName(), link = linkFor(false);
    const d = new Date(), day = `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
    const [ext, mime, text] = kind === "gpx" ? ["gpx", "application/gpx+xml", RC.toGpx(S.route, res, { name, link, now:d })]
      : kind === "kml" ? ["kml", "application/vnd.google-earth.kml+xml", RC.toKml(S.route, res, { name, link, now:d, terrain:res.opts.terrain })]
      : ["csv", "text/csv", RC.toLitchiCsv(S.route)];
    const fname = `route-${day}.${ext}`;
    evt(kind);
    try {
      const file = new File([text], fname, { type:mime });
      if (navigator.canShare && navigator.share && navigator.canShare({ files:[file] })) { await navigator.share({ files:[file], title:name }); return; }
    } catch (e) { if (e && e.name === "AbortError") return; }
    const url = URL.createObjectURL(new Blob([text], { type:mime })), a = document.createElement("a");
    a.href = url; a.download = fname; document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  // ---------- route card ----------
  function routeSvg(route, res) {
    const Wd = 320, Ht = 220, pts = allPts(route), P = RC.geom.proj(route.launch[0], route.launch[1]);
    const xy = p => P.xy([p[1], p[0]]);
    const XY = pts.map(xy), xs = XY.map(p => p[0]), ys = XY.map(p => p[1]);
    let [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
    const span = Math.max(x1 - x0, y1 - y0, 60), px = (span * 1.3 - (x1 - x0)) / 2, py = (span * 1.3 * Ht / Wd - (y1 - y0)) / 2;
    x0 -= Math.max(px, span * .15); x1 += Math.max(px, span * .15); y0 -= Math.max(py, span * .15); y1 += Math.max(py, span * .15);
    const k = Math.min(Wd / (x1 - x0), Ht / (y1 - y0)), cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
    const sx = p => { const [x, y] = xy(p); return [(Wd / 2 + (x - cx) * k).toFixed(1), (Ht / 2 - (y - cy) * k).toFixed(1)]; };
    const L2 = (a, b, col, dash, w) => { const [ax, ay] = sx(a), [bx, by] = sx(b); return `<line x1="${ax}" y1="${ay}" x2="${bx}" y2="${by}" stroke="${col}" stroke-width="${w}" stroke-linecap="round"${dash ? ` stroke-dasharray="${dash}"` : ""}/>`; };
    let body = "";
    if (res && res.pieces && res.pieces.length) body = res.pieces.map(pc => L2(pc.a, pc.b, LEGCOL[pc.ic], pc.ic === "unk" ? "6 4" : "", 4)).join("");
    else { const Q = legPoints(route); for (let i = 0; i + 1 < Q.length; i++) body += L2(Q[i], Q[i + 1], T.unk, "6 4", 3); }
    const pinS = (p, t, fill) => { const [x, y] = sx(p); return `<circle cx="${x}" cy="${y}" r="8" fill="${fill || T.white}" stroke="${T.ink}" stroke-width="1.5" class="pin"/><text x="${x}" y="${(+y + 3.5).toFixed(1)}" text-anchor="middle" font-size="9" font-weight="700" fill="${fill ? T.white : T.ink}">${t}</text>`; };
    const st = res && res.launch ? res.launch.st : null;
    body += route.wps.map((w, i) => pinS([w.lat, w.lon], i + 1)).join("") + (route.land ? pinS(route.land, "L") : "") + pinS(route.launch, "T", st ? COLOR[st] : T.ink);
    const bar = span * 1.3 > 1500 ? 500 : 100, bl = bar * k;
    body += `<g font-size="9" fill="${T.ink}"><line x1="10" y1="${Ht - 12}" x2="${(10 + bl).toFixed(1)}" y2="${Ht - 12}" stroke="${T.ink}" stroke-width="2"/><text x="10" y="${Ht - 16}">${bar} m</text>
      <path d="M${Wd - 16} 24 l6 -14 l6 14 l-6 -4z" fill="${T.ink}"/><text x="${Wd - 10}" y="34" text-anchor="middle">N</text></g>`;
    return `<svg class="route-svg" viewBox="0 0 ${Wd} ${Ht}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Route sketch"><rect width="${Wd}" height="${Ht}" fill="${T.paper}"/>${body}</svg>`;
  }
  function openRouteCard(res) {
    if (!res || !fresh()) { cardPending = true; return scheduleCheck(0); } // opens after the re-check
    const route = S.route, t = res.opts.t, end = new Date(+t + S.w * 60e3), n = route.wps.length;
    const link = linkFor(true, t), name = routeName();
    const cells = res.legs || [];
    const ceilAt = i => { // lowest ceiling of the legs touching point i (0 = launch)
      const ls = cells.filter(g => g.i === i || g.i === i - 1 || (i === 0 && g.ret)).map(g => g.minCeil).filter(c => c != null);
      return ls.length ? Math.min(...ls) : "—";
    };
    const prow = (i, role, p, ft) => `<tr><td>${i}</td><td>${role}</td><td>${p[0].toFixed(5)}, ${p[1].toFixed(5)}</td><td>${ft}</td><td>${ceilAt(typeof i === "number" ? i : i === "T" ? 0 : n + 1)}</td></tr>`;
    const rth = res.rows.find(r => r.id === "rth");
    $("#card-body").innerHTML = `
      <div class="card-head"><span>Route check (not a permit)</span><span>${esc(fmtDay(t))} · ${esc(fmtTime(t))}–${esc(fmtTime(end))} · ${pilot === "107" ? "Part 107" : "Recreational"}</span></div>
      <h2>${esc(name)}</h2>
      <div class="verdict ${res.cls}"><b>${esc(res.label)}</b><span>${esc(res.headline)}</span></div>
      <div class="route-sub"><span>${esc(res.sub.ends)}</span><span>${esc(res.sub.over)}</span></div>
      ${routeSvg(route, res)}
      <table class="legs-table"><tr><th>#</th><th>Point</th><th>Lat, lon</th><th>Ft above takeoff</th><th>Lowest ceiling</th></tr>
        ${prow("T", "Launch", route.launch, 0)}${route.wps.map((w, i) => prow(i + 1, `WP${i + 1}`, [w.lat, w.lon], w.alt)).join("")}${route.land ? prow("L", "Land", route.land, 0) : ""}</table>
      ${rth ? `<div class="row"><b>Return to home</b>${esc(rth.title)}. ${esc(rth.body)}</div>` : ""}
      <div class="checks">${res.rows.map((r, i) => rowHtml(r, i, false)).join("")}</div>
      <p class="fine">Not checked: people, roads, wildlife, obstacles, heliports, posted signs, temporary closures. Follow posted signs and officers' instructions.</p>
      <p class="fine">Made ${esc(new Date().toLocaleString())} at launch.natwong.dev. Not legal advice and not a permit.</p>
      <p class="fine">${esc(link)}</p>`;
    $("#card-share").onclick = async () => { try { navigator.share ? await navigator.share({ title:"Route check", url:link }) : (await navigator.clipboard.writeText(link), alert("Link copied.")); } catch (e) {} };
    const dlg = $("#card");
    if (!dlg.open) dlg.showModal();
    dlg.scrollTop = 0; dlg.focus({ preventScroll:true });
    evt("card");
  }

  // ---------- mode ----------
  function fitRoute() {
    const pts = allPts(S.route);
    if (!pts.length) return;
    const h = $("#sheet").getBoundingClientRect().height || 180;
    if (pts.length === 1) map.setView(pts[0], Math.max(map.getZoom(), 16), { animate:false });
    else map.fitBounds(L.latLngBounds(pts), { paddingTopLeft:[30, 130], paddingBottomRight:[60, h + 20], maxZoom:17, animate:false });
  }
  // A draft saved in an earlier session lives only in storage; keep it one Undo away before anything replaces it.
  function stashStoredDraft() {
    if (S.route.launch) return false;
    const d = store.get("route-draft", null), dec = d && d.enc && RC.decode(d.enc, { bbox:MAP.meta.bbox });
    if (!dec) return false;
    undoStack.push(JSON.stringify({ route:dec.route, sel:null }));
    return true;
  }
  function enter(spot, opts = {}) {
    const stashed = (spot || opts.link) ? stashStoredDraft() : false;
    if (!active) {
      active = true;
      home = { html:$("#sheet-body").innerHTML, url:location.pathname + location.search };
      document.body.classList.add("route-mode");
      $("#sheet").classList.add("collapsed"); $("#sheet").setAttribute("aria-live", "off");
      $("#route-bar").hidden = false; $("#rt-status").hidden = false;
      map.doubleClickZoom.disable();
      layers(); overPrev = store.get("over", false); store.set("over", true); syncOver();
      if (typeof pin !== "undefined" && pin) pin.remove();
      if (typeof accCircle !== "undefined" && accCircle) accCircle.remove();
    }
    view = "result";
    if (spot) {
      const lp = [r5(spot.lat), r5(spot.lon)], cand = emptyRoute(); cand.launch = lp;
      if (S.route.launch) snapshot(); // the old draft stays one undo away
      const v = check_(cand);
      if (v) toast(v.msg);
      else {
        S.route = cand; S.sel = null; S.t = null; S.perm = { launch:spot.permission ? ptKey(lp) : "", land:"" }; S.acc = spot.acc || null;
        ensureTiles(RC.requiredTiles({ launch:lp, wps:[], land:null }, MAP.meta));
      }
    } else if (!opts.link && !S.route.launch) {
      const d = store.get("route-draft", null), dec = d && d.enc && RC.decode(d.enc, { bbox:MAP.meta.bbox });
      if (dec) { S.route = dec.route; S.t = dec.t; S.w = dec.w; }
      else if (d && Array.isArray(d.launch) && d.launch.length === 2) S.route = { launch:d.launch.map(Number), wps:[], land:null };
      if (S.route.launch && check_(S.route)) S.route = emptyRoute();
      if (S.route.launch) fitRoute();
    }
    S.res = null;
    renderBar(); commit({ keepDraft:!!opts.link });
    if (stashed && spot) toast("Started a new route. Your previous draft is one Undo away.");
    if (!opts.link) evt("enter");
  }
  function exit() {
    if (!active) return;
    evt("exit");
    store.set("route-draft", S.route.launch ? { enc:complete(S.route) ? RC.encode(S.route, { t:S.t, w:S.w }) : null, launch:S.route.launch } : null);
    active = false; gen++; clearTimeout(checkTimer); clearTimeout(hashTimer); pending = false; S.landPick = false;
    legLayer.clearLayers(); pinLayer.clearLayers(); dragLayer.clearLayers();
    legLayer.remove(); pinLayer.remove(); dragLayer.remove();
    document.body.classList.remove("route-mode");
    $("#sheet").classList.remove("collapsed"); $("#sheet").setAttribute("aria-live", "polite");
    $("#route-bar").hidden = true; $("#rt-status").hidden = true;
    map.doubleClickZoom.enable();
    store.set("over", overPrev); syncOver();
    if (last) { check(last.lat, last.lon, last.how); history.replaceState(null, "", `?lat=${last.lat.toFixed(5)}&long=${last.lon.toFixed(5)}`); }
    else { if (home) $("#sheet-body").innerHTML = home.html; history.replaceState(null, "", location.pathname); }
  }
  function tap(lat, lon, how, acc) {
    if (!active || how === "search" || how === "spot") return;
    lat = r5(lat); lon = r5(lon);
    if (how === "gps") { if (!S.route.launch) setLaunch(lat, lon, acc); return; }
    const px = map.latLngToContainerPoint([lat, lon]), now = Date.now();
    if (lastTap && now - lastTap.t < 400 && Math.hypot(px.x - lastTap.x, px.y - lastTap.y) < 10) return;
    lastTap = { t:now, x:px.x, y:px.y };
    S.sel = null;
    if (!S.route.launch) return setLaunch(lat, lon, acc);
    if (S.landPick) {
      const r = clone(S.route); r.land = [lat, lon];
      S.landPick = false;
      if (!apply(r, null)) { S.landPick = true; renderStatus(); }
      return;
    }
    addPoint(lat, lon);
  }
  function openLink(str) {
    const d = RC.decode(String(str || "").replace(/^#/, ""), { bbox:MAP.meta.bbox });
    if (!d) {
      if (active) toast("This route link is damaged or from a newer version.");
      else { $("#sheet").classList.remove("collapsed"); $("#sheet-body").insertAdjacentHTML("afterbegin", `<div class="warn">This route link is damaged or from a newer version.</div>`); }
      return false;
    }
    if (!active) enter(null, { link:true });
    else stashStoredDraft();
    if (S.route.launch) snapshot();
    S.route = d.route; S.t = d.t; S.w = d.w; S.sel = null; S.landPick = false; S.perm = { launch:"", land:"" }; S.acc = null; S.res = null;
    cardPending = d.card;
    fitRoute(); commit(); scheduleCheck(0);
    evt("link");
    return true;
  }

  // ---------- events ----------
  document.addEventListener("click", e => {
    if (!active) return;
    const t = e.target, id = t.id;
    if (id === "rt-undo") return undo();
    if (id === "rt-alt-minus") return shiftAlt(-LIMITS.ALT_STEP);
    if (id === "rt-alt-plus") return shiftAlt(LIMITS.ALT_STEP);
    if (id === "rt-del") return delPoint(S.sel);
    if (id === "rt-done") return exit();
    if (id === "rt-save") return saveRoute($("#rt-name") ? $("#rt-name").value : "");
    if (id === "rt-share") { writeHash(); evt("share"); return share(); }
    if (id === "rt-card") return openRouteCard(S.res);
    if (id === "rt-clear") return clearRoute();
    if (id === "rt-my") return listRoutes();
    if (id === "rt-back") { if (!fresh() && !pending) scheduleCheck(0); return render(S.res, null, !fresh()); }
    const lg = t.closest("[data-leg]");
    if (lg) {
      const i = +lg.dataset.leg, P = legPoints(S.route);
      if (!P[i] || !P[i + 1]) return;
      $("#sheet").classList.add("collapsed");
      const h = $("#sheet").getBoundingClientRect().height;
      map.fitBounds(L.latLngBounds([P[i], P[i + 1]]), { paddingTopLeft:[30, 130], paddingBottomRight:[60, h + 20], maxZoom:18, animate:false });
      (legPaths[i] || []).forEach(p => { const el = p.getElement && p.getElement(); if (el) { el.classList.add("leg-flash"); setTimeout(() => el.classList.remove("leg-flash"), 2000); } });
      return;
    }
    const fx = t.closest("[data-fix]");
    if (fx && S.res) {
      const r = S.res.rows[+fx.dataset.fix];
      if (r && r.fix) { if (r.fix.kind === "land-home") S.landPick = false; apply(RC.applyFix(S.route, r.fix)); }
      return;
    }
    const ex = t.closest("[data-export]"); if (ex) return exportFile(ex.dataset.export);
    const so = t.closest("[data-saved-open]"); if (so) { e.preventDefault(); return openSaved(so.dataset.savedOpen); }
    const sd = t.closest("[data-saved-del]"); if (sd) { e.preventDefault(); return delSaved(sd.dataset.savedDel); }
  });
  document.addEventListener("change", e => {
    if (!active) return;
    const t = e.target;
    if (t.dataset && t.dataset.rtPerm) {
      const k = t.dataset.rtPerm, p = k === "launch" ? S.route.launch : S.route.land;
      S.perm[k] = t.checked && p ? ptKey(p) : "";
      return scheduleCheck(0);
    }
    if (t.id === "rt-land") return setLand(t.checked);
    if (t.id === "rt-name") { S.name = t.value; return; }
    if (t.id === "rt-when") { const d = t.value ? new Date(t.value) : null; S.t = d && !isNaN(d) ? d : null; return commit(); }
    if (t.id === "rt-win") { S.w = +t.value || 30; return commit(); }
  });
  document.addEventListener("input", e => { if (active && e.target.id === "rt-name") S.name = e.target.value; });
  addEventListener("hashchange", () => {
    const h = location.hash.slice(1);
    if (h.startsWith("route=") && !(active && complete(S.route) && h === RC.encode(S.route, { t:S.t, w:S.w }))) openLink(h);
  });

  window.Route = {
    get active() { return active; },
    enter, exit, tap,
    refresh() { if (active) scheduleCheck(0); },
    state() { return { route:clone(S.route), t:S.t, w:S.w, sel:S.sel, perm:{ ...S.perm }, res:S.res, key:S.res ? S.res.key : "", fresh:fresh(), pending }; },
    add(lat, lon) { // a tap without the double-tap guard
      lat = r5(lat); lon = r5(lon); S.sel = null;
      if (!S.route.launch) return setLaunch(lat, lon);
      if (S.landPick) { const r = clone(S.route); r.land = [lat, lon]; S.landPick = false; return apply(r, null); }
      return addPoint(lat, lon);
    },
    setAlt(i, ft) { if (!S.route.wps[i]) return; const r = clone(S.route); r.wps[i].alt = clampAlt(ft); S.sel = { k:"wp", i }; apply(r); renderBar(); },
    openLink,
  };

  if (location.hash.startsWith("#route=")) openLink(location.hash.slice(1));
})();
