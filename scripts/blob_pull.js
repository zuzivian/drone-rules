// Export usage events and reports from the private Vercel Blob store for the weekly job.
// Usage: BLOB_READ_WRITE_TOKEN=... node scripts/blob_pull.js <since-YYYY-MM-DD> > export.json
// Reads only; raw records stay in Blob (they are never committed to the repo).
const { list, get } = require("@vercel/blob");

async function pull(prefix, since) {
  const out = [];
  let cursor;
  do {
    const page = await list({ prefix: prefix + "/", cursor, limit: 1000 });
    for (const b of page.blobs) {
      const day = b.pathname.split("/")[1] || "";
      if (day < since) continue;
      const res = await get(b.pathname, { access: "private" });
      out.push(JSON.parse(await new Response(res.stream).text()));
    }
    cursor = page.hasMore ? page.cursor : undefined;
  } while (cursor);
  return out;
}

(async () => {
  const since = process.argv[2] || new Date(Date.now() - 7 * 864e5).toISOString().slice(0, 10);
  const [events, reports] = await Promise.all([pull("events", since), pull("reports", since)]);
  process.stdout.write(JSON.stringify({ since, events, reports }));
})().catch(e => { console.error("blob_pull failed:", e.message); process.exit(1); });
