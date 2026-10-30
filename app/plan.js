/* Flight plan + flight card. Uses globals from app.js (MAP, statusOf, airCheck, cellAt, cautionsAt, km, esc, pilot, ICON, logEvent). */
"use strict";
(() => {
  const STADIUM = { lat:37.4345, lon:-122.161108, radius_m:5556 };
  const pad = n => String(n).padStart(2, "0");
  const localInput = d => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
  const fmtTime = d => d.toLocaleTimeString([], { hour:"numeric", minute:"2-digit" });
  const fmtDay = d => d.toLocaleDateString([], { weekday:"short", month:"short", day:"numeric" });

  // Sunrise/sunset (NOAA approximation, good to ~1-2 minutes). Returns Date objects for the local day of d.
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

  // Stanford home games from the weekly job (ESPN schedule). Restriction: 1 hr before kickoff to 1 hr after the end
  // (we assume games run 3.5 hr). Kickoff TBD: treat the whole day as restricted.
  function gameAt(t) {
    for (const g of MAP.games || []) {
      const k = new Date(g.kickoff);
      if (g.tbd) { if (k.toDateString() === t.toDateString()) return { g, from:null, to:null }; continue; }
      const from = new Date(k - 3600e3), to = new Date(+k + 4.5 * 3600e3);
      if (t >= from && t <= to) return { g, from, to };
    }
    return null;
  }

  async function weatherAt(lat, lon, t) {
    const u = `https://api.open-meteo.com/v1/forecast?latitude=${lat.toFixed(3)}&longitude=${lon.toFixed(3)}&hourly=wind_speed_10m,wind_gusts_10m,precipitation_probability&wind_speed_unit=mph&timezone=auto&forecast_days=16`;
    const j = await (await fetch(u)).json();
    const key = `${t.getFullYear()}-${pad(t.getMonth() + 1)}-${pad(t.getDate())}T${pad(t.getHours())}:00`;
    const i = j.hourly.time.indexOf(key);
    if (i < 0) return null;
    return { wind:j.hourly.wind_speed_10m[i], gust:j.hourly.wind_gusts_10m[i], rain:j.hourly.precipitation_probability[i] };
  }

  const row = (ic, title, body) => ({ ic, title, body });
  const worst = rows => ["no", "unk", "cond", "yes"].find(k => rows.some(r => r.ic === k)) || "yes";

  async function buildPlan(spot, t) {
    const { lat, lon, r, st, cell } = spot;
    const rows = [];
    // 1. Landowner
    rows.push(row({ "Prohibited":"no", "Permitted":"yes", "Permit needed":"cond" }[st] || "unk", `Landowner: ${st}`,
      st === "Not verified" ? "We haven't verified the rule. Don't launch until the landowner or a posted sign says you can."
        : st === "Permit needed" ? (r.permit_path || "") : (r && r.quote ? `"${r.quote}"` : (r ? r.section_cite : ""))));
    // 2. Airspace
    const air = airCheck(cell);
    rows.push(row(air.ic, `Airspace: ${air.t}`, air.d.replace(/<[^>]+>/g, "")));
    // 3. Federal restrictions (static) + TFRs
    const caut = cautionsAt(lat, lon).filter(c => c.severity === "no");
    caut.forEach(c => rows.push(row("no", c.name, c.detail)));
    const soon = Math.abs(t - Date.now()) < 6 * 3600e3;
    rows.push(soon ? row(caut.some(c => c.name.startsWith("Active TFR")) ? "no" : "yes", "Live TFRs", "Checked from the FAA feed just now. Check tfr.faa.gov again right before you fly.")
                   : row("cond", "TFRs", "Temporary restrictions can appear at short notice. Check tfr.faa.gov or a B4UFLY app on the day."));
    // 4. Stadium game day
    if (km({ lat, lon }, STADIUM) * 1000 <= STADIUM.radius_m) {
      const hit = gameAt(t);
      rows.push(hit ? row("no", `Game day: ${hit.g.name}`, hit.from
          ? `Stadium TFR about ${fmtTime(hit.from)} to ${fmtTime(hit.to)} (1 hr before kickoff to 1 hr after the game; end time estimated).`
          : "Kickoff time not set yet, so treat the whole day as restricted within 3 nm of Stanford Stadium.")
        : row("yes", "No Stanford home game then", "Within 3 nm of Stanford Stadium, game days are restricted. None at this time per the schedule."));
    }
    // 5. Daylight
    const sun = sunTimes(t, lat, lon);
    const civilRise = new Date(+sun.rise - 30 * 60e3), civilSet = new Date(+sun.set + 30 * 60e3);
    rows.push(t >= sun.rise && t <= sun.set ? row("yes", "Daylight", `Sunrise ${fmtTime(sun.rise)}, sunset ${fmtTime(sun.set)}.`)
      : row("cond", t >= civilRise && t <= civilSet ? "Twilight" : "Night",
        `Sunrise ${fmtTime(sun.rise)}, sunset ${fmtTime(sun.set)}. At night or twilight your drone needs anti-collision lighting visible for 3 statute miles.` +
        (pilot === "107" ? " Part 107 night flight also needs current training (14 CFR 107.29)." : "")));
    // 6. Weather
    let wx = null;
    try { wx = await weatherAt(lat, lon, t); } catch (e) {}
    rows.push(!wx ? row("unk", "Weather", "No forecast for that time (more than 16 days out, or offline).")
      : row(wx.gust >= 25 ? "no" : wx.gust >= 15 || wx.rain >= 50 ? "cond" : "yes", "Weather (forecast)",
        `Wind ${Math.round(wx.wind)} mph, gusts ${Math.round(wx.gust)} mph, ${wx.rain ?? "?"}% chance of rain.` +
        (wx.gust >= 25 ? " Too gusty for most small drones." : wx.gust >= 15 ? " Gusty: check your drone's wind limit." : "")));
    // 7. Pilot paperwork
    rows.push(row("cond", pilot === "107" ? "Part 107 paperwork" : "Recreational paperwork", pilot === "107"
      ? "Carry your remote pilot certificate. Drone registered under Part 107, marked, Remote ID on."
      : "Carry your TRUST certificate. Drone over 250 g registered and marked, Remote ID on. Follow a community-based safety organization's guidelines."));
    return { rows, overall:worst(rows), sun };
  }

  const LABEL = { no:"Don't fly", unk:"Not confirmed", cond:"Go only if you meet the conditions", yes:"Looks good" };
  const CLS = { no:"v-no", unk:"v-unk", cond:"v-cond", yes:"v-yes" };
  const rowsHtml = rows => `<div class="checks">${rows.map(r => `<div class="check"><span class="ic ${r.ic}">${ICON[r.ic]}</span><div><b>${esc(r.title)}</b><div>${esc(r.body)}</div></div></div>`).join("")}</div>`;

  let current = null;
  async function render(t) {
    const spot = current, body = $("#plan-body");
    body.innerHTML = `<p class="muted">Checking...</p>`;
    const plan = await buildPlan(spot, t);
    spot.plan = { t, ...plan };
    body.innerHTML = `<div class="verdict ${CLS[plan.overall]}"><b>${LABEL[plan.overall]}</b><span>${esc(spot.top ? spot.top.name : "This spot")} · ${fmtDay(t)} ${fmtTime(t)}</span></div>${rowsHtml(plan.rows)}`;
  }

  window.openPlan = spot => {
    if (!spot) return;
    current = spot;
    const t = new Date(Date.now() + 15 * 60e3); t.setMinutes(Math.ceil(t.getMinutes() / 15) * 15, 0, 0);
    $("#plan-when").value = localInput(t);
    $("#plan").showModal();
    $("#plan").scrollTop = 0;
    render(t);
  };
  $("#plan-when").addEventListener("change", e => { const t = new Date(e.target.value); if (!isNaN(t)) render(t); });
  $("#plan-card").addEventListener("click", () => { $("#plan").close(); openCard(current, current.plan.t); });

  // ---------- flight card ----------
  async function openCard(spot, t) {
    if (!spot.plan || +spot.plan.t !== +t) { current = spot; spot.plan = { t, ...(await buildPlan(spot, t)) }; }
    const { r, top, st, lat, lon } = spot, p = spot.plan;
    const link = `${location.origin}${location.pathname}?lat=${lat.toFixed(5)}&long=${lon.toFixed(5)}&t=${encodeURIComponent(t.toISOString())}&card=1`;
    $("#card-body").innerHTML = `
      <div class="card-head"><span>Flight card</span><span>${esc(fmtDay(t))} · ${esc(fmtTime(t))}</span></div>
      <h2>${esc(top ? top.name : "Unmapped spot")}</h2>
      <p class="muted">${esc(top ? (top.owner || r.landowner) : "Owner unknown")} · ${lat.toFixed(5)}, ${lon.toFixed(5)}</p>
      <div class="verdict ${CLS[p.overall]}"><b>${LABEL[p.overall]}</b><span>Landowner: ${esc(st)} · ${esc(pilot === "107" ? "Part 107" : "Recreational")} pilot</span></div>
      ${r && r.source_url ? `<div class="row"><b>Rule</b>${r.quote ? `"${esc(r.quote)}"` : ""}<div class="muted">${esc(r.section_cite)} · verified ${esc(r.verified_on || "[never]")}</div><div class="muted">${esc(r.source_url)}</div></div>` : ""}
      ${r && r.permit_path && st !== "Prohibited" ? `<div class="row"><b>Permission</b>${esc(r.permit_path)}</div>` : ""}
      ${rowsHtml(p.rows)}
      <p class="fine">Made ${esc(new Date().toLocaleString())} at launch.natwong.dev. Not legal advice and not a permit. Rules and TFRs can change; follow posted signs and officers' instructions.</p>
      <p class="fine">${esc(link)}</p>`;
    $("#card-share").onclick = async () => { try { navigator.share ? await navigator.share({ title:"Flight card", url:link }) : (await navigator.clipboard.writeText(link), alert("Link copied.")); } catch (e) {} };
    const dlg = $("#card");
    dlg.showModal();
    dlg.scrollTop = 0; dlg.focus({ preventScroll:true }); // showModal focuses the first button (at the bottom) and scrolls to it
    logEvent("card", { verdict:p.overall });
  }
  $("#card-print").addEventListener("click", () => window.print());

  // Deep link: ?lat&long&t=ISO&card=1 reopens a card.
  const q = new URLSearchParams(window.__initialSearch || location.search);
  if (q.get("card") && q.get("t")) {
    const t = new Date(q.get("t"));
    const wait = setInterval(() => { if (window.__last && !isNaN(t)) { clearInterval(wait); openCard(window.__last, t); } }, 100);
    setTimeout(() => clearInterval(wait), 5000);
  }
})();
