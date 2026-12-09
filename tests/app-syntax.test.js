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

test("S3 the map page doesn't load data.js (list page only); nothing it runs reads PLACES or window.DATA", () => {
  const read = f => fs.readFileSync(path.join(ROOT, "app", f), "utf8");
  const index = read("index.html");
  assert.ok(!/src="data\.js"/.test(index), "index.html must not load data.js");
  const scripts = [...index.matchAll(/<script[^>]*src="([^"]+)"/g)].map(m => m[1]).filter(s => !/^(https?:|\/)|vendor\//.test(s));
  for (const f of ["index.html", ...scripts])
    assert.ok(!/\bPLACES\b|window\.DATA\b/.test(read(f)), `${f} reads PLACES/window.DATA`);
  assert.ok(/src="data\.js"/.test(read("list.html")), "list.html still loads data.js");
  assert.ok(/"data\.js"/.test(read("sw.js")), "data.js stays in the SW shell for offline list use");
});

test("S4 a Permitted rule's condition (e.g. electric drones only) is shown with the yes, the spot lists and the finder", () => {
  const app = fs.readFileSync(path.join(ROOT, "app", "app.js"), "utf8");
  assert.match(app, /const cond = r && r\.condition \? esc\(r\.condition\)/);
  assert.match(app, /night \|\| cond \? "v-cond" : "v-yes"/, "a condition makes the yes conditional");
  assert.equal((app.match(/s\.r\.condition \|\| s\.r\.overflight_note/g) || []).length, 2, "spot list and finder");
});

// app.css budget: 18 KB (Nov brief §5.8); 22 KB for the sign card (slice 2); 26 KB for slice 4 (brand, place cards, celebration), approved 2026-12-05.
test("S5 Trailhead Warm tokens: no colour literals in app.js/route.js, no web fonts, app.css within 26 KB", () => {
  for (const f of ["app.js", "route.js"])
    assert.deepEqual(fs.readFileSync(path.join(ROOT, "app", f), "utf8").match(/#[0-9a-fA-F]{3,6}\b/g) || [], [], `${f}: read colours with tok()`);
  const css = fs.readFileSync(path.join(ROOT, "app", "app.css"), "utf8");
  assert.ok(!/@font-face|@import|fonts\.googleapis/.test(css), "system fonts only");
  assert.ok(css.length <= 26 * 1024, `app.css ${css.length} B`);
  for (const t of ["--paper", "--ink", "--board", "--no", "--cond", "--unk", "--yes", "--sans", "--sign", "--serif", "--mono"]) assert.ok(css.includes(`${t}:`), t);
  assert.ok(!/--bad|--ok\b|--permit\b/.test(css), "old state tokens removed");
});

test("S6 slice 3: legend chip, Sun toggle (aria-pressed, storage in try/catch), map textures", () => {
  const html = fs.readFileSync(path.join(ROOT, "app", "index.html"), "utf8"), app = fs.readFileSync(path.join(ROOT, "app", "app.js"), "utf8");
  assert.match(html, /id="legend"[^>]*aria-controls="layers"/); assert.match(html, /id="layers"/);
  assert.match(html, /id="btn-sun"[^>]*aria-pressed="false"/);
  assert.ok(!/(?<!try \{ )localStorage\.(get|set)Item\("sun"/.test(app.replace(/try \{[^}]*localStorage\.(get|set)Item\("sun"[^}]*\}/g, "")), "sun storage only inside try/catch");
  assert.match(app, /const sunOn = \(\) => document\.documentElement\.hasAttribute\("data-sun"\)/);
  for (const st of ["Prohibited", "Permit needed", "Not verified"]) assert.ok(app.includes(`"${st}": mk(`), `${st} has a texture`);
  assert.match(app, /st === "Permitted" \? \{ fillOpacity:\.35, fillPattern:null \}/, "solid pine only for Permitted");
});

test("S7 an operator's ban over an owner's Permitted names both sources and never reads as the owner's ban", () => {
  const app = fs.readFileSync(path.join(ROOT, "app", "app.js"), "utf8");
  assert.match(app, /\{ "Permit needed":"permit needed", "Permitted":"allowed" \}\[r\.owner_status\]/);
  assert.match(app, /The owner's own rule allows it \(\$\{esc\(r\.owner_cite\)\}\), but \$\{esc\(r\.managed_by\)\}, which operates this land, bans it \(\$\{esc\(r\.section_cite\)\}\)/);
});

test("S8 High sun: secondary card text and the agency strip are ink on white (measured outdoor legibility)", () => {
  const css = fs.readFileSync(path.join(ROOT, "app", "app.css"), "utf8");
  assert.match(css, /html\[data-sun\] \.vcard \.word, html\[data-sun\] \.vcard \.own, html\[data-sun\] \.v-src dt, html\[data-sun\] \.sheet \.muted \{ color:var\(--ink\); \}/);
  assert.match(css, /html\[data-sun\] \.v-src \{ background:var\(--card\);/);
});

test("S9 a fly-over copy's card subline names the manager's stricter fly-over rule, even with an owner condition", () => {
  const src = fs.readFileSync(path.join(ROOT, "app", "app.js"), "utf8");
  const def = src.match(/^const overBy = (r => .*);$/m);
  assert.ok(def, "overBy helper defined");
  const overBy = new Function(`return ${def[1]}`)();
  assert.equal(overBy({ over_from:"cdfw", over_by:"California Department of Fish and Wildlife", overflight:"Permit needed" }),
    " Flying over: permit needed (California Department of Fish and Wildlife).");
  assert.equal(overBy({ over_from:"usfws", over_by:"USFWS", overflight:"Prohibited" }), " Flying over: prohibited (USFWS).");
  assert.equal(overBy({ condition:"Electric only." }), "");
  assert.equal(overBy(undefined), "");
  // All three card sublines (spot list, finder, nearest public land) append it after the condition or permit text.
  assert.match(src, /s\.r\.overflight_note \|\| ""\) : firstSentence\(s\.r\.permit_path\)\) \+ overBy\(s\.r\)/);
  assert.match(src, /const fits = s => \(.*\) \+ overBy\(s\.r\);/);
  assert.match(src, /firstSentence\(c\.r\.permit_path\)\.replace\([^\n]*\) \+ overBy\(c\.r\)\)/);
});

test("S10 the source strip sits between the verdict headline and its explanation, date row first; '1 day ago', not '1 days ago'", () => {
  const src = fs.readFileSync(path.join(ROOT, "app", "app.js"), "utf8");
  assert.match(src, /<div class="verdict \$\{vc\}"><b>\$\{vt\}<\/b><dl class="v-src">\$\{src\}<\/dl><span>\$\{vs\}<\/span><\/div>/);
  assert.match(src, /src = `<dt>CHECKED<\/dt>/, "researched rows: date before source");
  assert.match(src, /src = `<dt>MAP DATA<\/dt>/, "unresearched rows: dated map data before owner");
  const def = src.match(/^const daysAgo = (d => .*);$/m);
  assert.ok(def, "daysAgo helper");
  const daysAgo = new Function("daysSince", `return ${def[1]}`)(n => n);  // stub: the "date" is already the day count
  assert.equal(daysAgo(1), "1 day ago"); assert.equal(daysAgo(5), "5 days ago"); assert.equal(daysAgo(0), "today"); assert.equal(daysAgo(-3), "today");
  // The strip's RE-CHECK tag is not a <span>, so ".verdict > span" stays the one explanation line.
  assert.match(src, /<i class="tag recheck">RE-CHECK DUE<\/i>/);
  const css = fs.readFileSync(path.join(ROOT, "app", "app.css"), "utf8");
  assert.match(css, /@media \(max-height:720px\)/);
});

test("S11 'Ban rests on the district order (unit page silent)' shows for exactly the 5 silent Santa Cruz units, never the other 9", () => {
  const src = fs.readFileSync(path.join(ROOT, "app", "app.js"), "utf8");
  const def = src.match(/^const orderOnly = (\(r, top\) => .*);$/m);
  assert.ok(def, "orderOnly helper");
  const orderOnly = new Function(`return ${def[1]}`)();
  const vm = require("vm"), ctx = { window:{} };
  vm.runInNewContext(fs.readFileSync(path.join(ROOT, "app", "map-data.js"), "utf8"), ctx);
  const r = ctx.window.MAP.rules["sp-santa-cruz-district-v4"];
  assert.ok(r, "v4 in the index");
  assert.equal(r.takeoff_landing, "Prohibited");
  // The index drops unit_match; the 14 units are Henry Cowell (v4's own page) plus the 13 that freshness 3c checked.
  const checked = fs.readFileSync(path.join(ROOT, "research", "freshness_3c_checks.jsonl"), "utf8").split("\n").filter(Boolean).map(l => JSON.parse(l).unit);
  const units = ["Henry Cowell Redwoods State Park", ...checked];
  assert.equal(new Set(units).size, 14);
  const silent = ["Lighthouse Field State Beach", "Twin Lakes State Beach", "The Forest of Nisene Marks State Park",
                  "Rancho San Andr\u00e9s Castro Adobe", "Santa Cruz Mission State Historic Park"];
  for (const u of units) assert.equal(orderOnly(r, { name:u }), silent.includes(u), u);
  assert.equal(units.filter(u => orderOnly(r, { name:u })).length, 5);
  assert.equal(orderOnly(r, null), false); assert.equal(orderOnly(undefined, { name:silent[0] }), false);
  // Only rules that carry the list ever show it.
  assert.deepEqual(Object.entries(ctx.window.MAP.rules).filter(([, x]) => x.units_order_only).map(([k]) => k), ["sp-santa-cruz-district-v4"]);
  // The note sits in the researched strip after the source; the verdict word and class come from the caller, untouched.
  assert.match(src, /<dd class="cite">\$\{cite\}<\/dd>\$\{orderOnly\(r, top\) \? `<dd class="oo">Ban rests on the district order \(unit page silent\)<\/dd>` : ""\}/);
});
