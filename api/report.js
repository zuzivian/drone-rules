// POST /api/report: "Report a problem" and "Offer a launch spot" submissions.
// Stored privately; the weekly job turns them into a GitHub issue and "last confirmed by a pilot" dates.
const { readJson, save, guard, str, num } = require("./_store");

const KINDS = new Set(["Rule is wrong", "Boundary is wrong", "I was stopped or told no", "I flew here with no issue",
  "I can offer a launch spot", "Other"]);

module.exports = async (req, res) => {
  if (!guard(req, res)) return;
  try {
    const b = await readJson(req);
    if (!KINDS.has(b.kind)) return res.status(400).json({ error: "unknown kind" });
    const record = {
      t: Date.now(), kind: b.kind, details: str(b.details, 2000), contact: str(b.contact, 200),
      lat: num(b.lat, 5), lon: num(b.lon, 5), area: str(b.area, 80), area_id: str(b.area_id, 40), rule: str(b.rule, 40),
      app_said: str(b.app_said, 20), verified_on: str(b.verified_on, 12), pilot: str(b.pilot, 4), v: str(b.v, 20),
    };
    const id = await save("reports", record);
    res.status(200).json({ ok: true, id: id.split("/").pop().replace(".json", "") });
  } catch (e) {
    res.status(400).json({ error: "bad request" });
  }
};
