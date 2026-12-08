// Node side of scripts/pwbridge: a minimal playwright.sync_api stand-in that runs scripts/e2e.py on Node Playwright
// (for environments without Python Playwright). Line-delimited JSON over stdin/stdout; see playwright/sync_api.py.
const pw = require("playwright");
const readline = require("readline");
const H = [pw]; const send = m => process.stdout.write(JSON.stringify(m) + "\n");
const waiters = new Map(); let cid = 0;
const isPlain = v => v && typeof v === "object" && (v.constructor === Object || Array.isArray(v));
function enc(v) {
  if (v === undefined || v === null) return null;
  if (Buffer.isBuffer(v)) return { $b64: v.toString("base64") };
  if (typeof v !== "object" && typeof v !== "function") return v;
  if (Array.isArray(v)) return v.map(enc);
  if (v.constructor === Object) { const o = {}; for (const k in v) o[k] = enc(v[k]); return o; }
  H.push(v); return { $h: H.length - 1 };
}
function dec(v, wait) {
  if (v === null || typeof v !== "object") return v;
  if (Array.isArray(v)) return v.map(x => dec(x, wait));
  if ("$h" in v) return H[v.$h];
  if ("$b64" in v) return Buffer.from(v.$b64, "base64");
  if ("$cb" in v) { const cb = v.$cb; return (...a) => { const c = ++cid; send({ cb, cid:c, args:a.slice(0, 1).map(enc), wait }); if (wait) return new Promise(r => waiters.set(c, r)); }; }
  const o = {}; for (const k in v) o[k] = dec(v[k], wait); return o;
}
const camel = s => s.replace(/_([a-z])/g, (_, c) => c.toUpperCase());
const camelKeys = o => { const r = {}; for (const k in o) if (o[k] !== null) r[camel(k)] = o[k]; return r; };
const fnLike = s => typeof s === "string" && /^\s*(async\s+)?(\([^)]*\)|[A-Za-z_$][\w$]*)\s*=>|^\s*(async\s+)?function\b/.test(s);
const asCall = (s, arg) => `(${s})(${arg === undefined ? "" : JSON.stringify(arg)})`;
async function run(m) {
  const obj = H[m.h];
  if (m.op === "await") return enc(await obj);
  if (m.op === "waitEvent") { const p = obj.waitForEvent(m.name); p.catch(() => {}); H.push(p); return { $h: H.length - 1 }; }
  const name = camel(m.name);
  if (m.op === "getcall") { const v = obj[name]; return enc(typeof v === "function" ? await v.call(obj) : v); }
  const wait = name === "route";
  let args = (m.args || []).map(a => dec(a, wait)); const kw = camelKeys(dec(m.kwargs || {}, wait));
  // Strings become real JS functions: the app's CSP forbids eval, and Playwright evaluates string predicates with eval,
  // while Python Playwright sends function source (callFunctionOn), which CSP doesn't block.
  const toFn = (s, isLoc) => typeof s !== "string" ? s : fnLike(s)
    ? (isLoc ? new Function("el", "arg", `return (${s})(el, arg)`) : new Function("arg", `return (${s})(arg)`))
    : (isLoc ? new Function("el", `return (${s})`) : new Function(`return (${s})`));
  if (name === "evaluate" || name === "evaluateHandle") {
    const isLoc = obj.constructor && /Locator|ElementHandle/.test(obj.constructor.name);
    return enc(await obj[name](toFn(args[0], isLoc), args[1]));
  }
  if (name === "waitForFunction") return enc(await obj.waitForFunction(toFn(args[0]), args[1], kw));
  if (Object.keys(kw).length) args.push(kw);
  const fn = obj[name]; if (typeof fn !== "function") throw new Error(`${obj.constructor && obj.constructor.name}.${name} is not a function`);
  return enc(await fn.apply(obj, args));
}
readline.createInterface({ input: process.stdin }).on("line", async line => {
  const m = JSON.parse(line);
  if (m.op === "cbdone") { const r = waiters.get(m.cid); waiters.delete(m.cid); r && r(); return; }
  try { send({ id:m.id, ok:true, v: await run(m) }); } catch (e) { send({ id:m.id, ok:false, err: String(e && e.message || e).slice(0, 2000) }); }
});
