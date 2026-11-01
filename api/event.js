// POST /api/event: anonymous usage events, batched by the app (navigator.sendBeacon).
// Privacy: no IP or user agent stored; location rounded to ~1 km; device id is a random string kept in the browser.
const { readJson, save, guard, str, num } = require("./_store");

const EVENTS = new Set(["open", "check", "spot", "directions", "report", "plan", "card", "search", "share", "finder", "ask", "permission", "route"]);

module.exports = async (req, res) => {
  if (!guard(req, res)) return;
  try {
    const body = await readJson(req);
    const events = (Array.isArray(body.events) ? body.events : []).slice(0, 50)
      .filter(e => e && EVENTS.has(e.event))
      .map(e => ({
        t: num(e.t, 0), event: e.event, how: str(e.how, 12), area: str(e.area, 40), rule: str(e.rule, 40),
        st: str(e.st, 16), verdict: str(e.verdict, 8), pilot: str(e.pilot, 4), spot: str(e.spot, 40),
        lat: num(e.lat, 2), lon: num(e.lon, 2),
      }));
    if (!events.length) return res.status(204).end();
    await save("events", { v: str(body.v, 20), device: str(body.device, 24), session: str(body.session, 24), events });
    res.status(204).end();
  } catch (e) {
    res.status(400).json({ error: "bad request" });
  }
};
