// Vercel serverless function: GET /api/tfr
// Proxies the FAA TFR feed (tfr.faa.gov sends no CORS headers) and returns only TFRs near the nine Bay Area counties.
// Cached at the edge for 10 minutes so we don't hit the FAA on every page view.

const FEED = "https://tfr.faa.gov/geoserver/TFR/ows?service=WFS&version=1.1.0&request=GetFeature" +
  "&typeName=TFR:V_TFR_LOC&outputFormat=application/json&srsName=EPSG:4326";
const AREA = [-123.95, 36.58, -120.9, 39.17]; // [west, south, east, north]: MAP.meta.bbox [-123.65,36.88,-121.2,38.87] plus 0.3°

function rings(geom) {
  const polys = geom.type === "Polygon" ? [geom.coordinates] : geom.type === "MultiPolygon" ? geom.coordinates : [];
  return { outer: polys.map(p => p[0]), inner: polys.flatMap(p => p.slice(1)) };
}

function overlaps(outer) {
  const pts = outer.flat();
  const xs = pts.map(p => p[0]), ys = pts.map(p => p[1]);
  return Math.max(...xs) >= AREA[0] && Math.min(...xs) <= AREA[2] && Math.max(...ys) >= AREA[1] && Math.min(...ys) <= AREA[3];
}

async function nearbyTfrs(fetchImpl = fetch) {
  const res = await fetchImpl(FEED, { headers: { "User-Agent": "launch.natwong.dev TFR check" } });
  if (!res.ok) throw new Error(`FAA feed ${res.status}`);
  const data = await res.json();
  return (data.features || []).filter(f => f.geometry).map(f => {
    const p = f.properties || {}, g = rings(f.geometry);
    return {
      id: String(p.GID), notam: String(p.NOTAM_KEY || "").split("-")[0], name: p.TITLE || "Temporary flight restriction",
      detail: `${p.LEGAL || "TFR"} restriction${p.STATE ? " in " + p.STATE : ""}. Drones are prohibited inside unless the NOTAM allows them`,
      outer: g.outer, inner: g.inner,
    };
  }).filter(t => t.outer.length && overlaps(t.outer));
}

module.exports = async (req, res) => {
  try {
    const tfrs = await nearbyTfrs();
    res.setHeader("Cache-Control", "public, s-maxage=600, stale-while-revalidate=300");
    res.status(200).json({ fetched: new Date().toISOString(), area: AREA, tfrs });
  } catch (e) {
    res.setHeader("Cache-Control", "no-store");
    res.status(502).json({ error: "Could not reach the FAA TFR feed", detail: String(e.message || e) });
  }
};
module.exports.nearbyTfrs = nearbyTfrs;
