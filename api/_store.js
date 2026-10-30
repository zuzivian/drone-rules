// Shared helpers for the logging functions. Files starting with "_" are not routes on Vercel.
// Storage: Vercel Blob store "drone-rules-events" (private). The weekly job reads and aggregates it.
const { put } = require("@vercel/blob");
const crypto = require("crypto");

const MAX_BODY = 16 * 1024;

async function readJson(req) {
  if (req.body && typeof req.body === "object") return req.body;
  const raw = typeof req.body === "string" ? req.body : await new Promise((resolve, reject) => {
    let s = "";
    req.on("data", c => { s += c; if (s.length > MAX_BODY) reject(new Error("too large")); });
    req.on("end", () => resolve(s));
    req.on("error", reject);
  });
  if (raw.length > MAX_BODY) throw new Error("too large");
  return JSON.parse(raw || "{}");
}

const str = (v, n) => (typeof v === "string" ? v.slice(0, n) : "");
const num = (v, dp) => (Number.isFinite(+v) ? Math.round(+v * 10 ** dp) / 10 ** dp : null);

async function save(prefix, record) {
  const day = new Date().toISOString().slice(0, 10);
  const name = `${prefix}/${day}/${Date.now()}-${crypto.randomBytes(4).toString("hex")}.json`;
  await put(name, JSON.stringify(record), { access: "private", contentType: "application/json", addRandomSuffix: false });
  return name;
}

function guard(req, res) {
  if (req.method !== "POST") { res.status(405).json({ error: "POST only" }); return false; }
  // Only accept posts from our own pages (blocks drive-by abuse from other sites; not a security boundary).
  const origin = req.headers.origin || req.headers.referer || "";
  if (origin && !/^https:\/\/(launch\.natwong\.dev|[a-z0-9-]+\.vercel\.app)|^http:\/\/localhost/.test(origin)) {
    res.status(403).json({ error: "bad origin" }); return false;
  }
  return true;
}

module.exports = { readJson, save, guard, str, num };
