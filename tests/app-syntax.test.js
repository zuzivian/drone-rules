// Guard: every shipped JS file parses, and nothing in the repo's app/ or scripts/ still has merge-conflict markers.
// (A conflicted app/sw.js once reached main: the service worker failed to load, so offline and rule updates broke.)
"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("fs"), path = require("path");
const ROOT = path.join(__dirname, "..");
const walk = d => fs.readdirSync(d, { withFileTypes:true }).flatMap(e => e.isDirectory() ? (e.name === "tiles" || e.name === "vendor" ? [] : walk(path.join(d, e.name))) : [path.join(d, e.name)]);

test("S1 shipped JS parses (app.js, sw.js, route-core.js, ...)", () => {
  for (const f of walk(path.join(ROOT, "app")).filter(f => f.endsWith(".js")))
    assert.doesNotThrow(() => new Function(fs.readFileSync(f, "utf8")), path.relative(ROOT, f));
});

test("S2 no merge-conflict markers in app/, scripts/, tests/, data/*.csv or data/*.json", () => {
  const files = [...walk(path.join(ROOT, "app")), ...walk(path.join(ROOT, "scripts")), ...walk(path.join(ROOT, "tests")),
                 ...fs.readdirSync(path.join(ROOT, "data")).filter(f => /\.(csv|json)$/.test(f)).map(f => path.join(ROOT, "data", f))]
    .filter(f => /\.(js|py|html|css|json|csv|md)$/.test(f));
  const bad = files.filter(f => /^(<{7} |={7}$|>{7} )/m.test(fs.readFileSync(f, "utf8")));
  assert.deepEqual(bad.map(f => path.relative(ROOT, f)), []);
});
