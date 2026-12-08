"""Minimal stand-in for playwright.sync_api that drives Node Playwright (bridge.js) over JSON lines.
Only the API surface scripts/e2e.py uses. Not for production."""
import base64, json, os, subprocess, itertools

BRIDGE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bridge.js")
PROP = {"keyboard", "mouse", "touchscreen", "chromium", "devices", "request", "first", "last", "url", "status", "type",
        "text", "viewport_size", "suggested_filename"}

class Error(Exception):
    pass
TimeoutError = Error

class _Conn:
    def __init__(self):
        self.p = subprocess.Popen(["node", BRIDGE], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
        self.ids, self.cbs, self.cbn, self.done = itertools.count(1), {}, itertools.count(1), {}
    def enc(self, v):
        if isinstance(v, Proxy): return {"$h": v._h}
        if isinstance(v, (bytes, bytearray)): return {"$b64": base64.b64encode(v).decode()}
        if callable(v):
            n = next(self.cbn); self.cbs[n] = v; return {"$cb": n}
        if isinstance(v, dict): return {k: self.enc(x) for k, x in v.items()}
        if isinstance(v, (list, tuple)): return [self.enc(x) for x in v]
        return v
    def dec(self, v):
        if isinstance(v, dict):
            if "$h" in v: return Proxy(self, v["$h"])
            if "$b64" in v: return base64.b64decode(v["$b64"])
            return {k: self.dec(x) for k, x in v.items()}
        if isinstance(v, list): return [self.dec(x) for x in v]
        return v
    def rpc(self, **m):
        i = m["id"] = next(self.ids)
        self.p.stdin.write(json.dumps(self.enc(m)) + "\n"); self.p.stdin.flush()
        while i not in self.done:
            line = self.p.stdout.readline()
            if not line: raise Error("bridge exited")
            r = json.loads(line)
            if "cb" in r:
                try:
                    self.cbs[r["cb"]](*[self.dec(a) for a in r["args"]])
                finally:
                    if r.get("wait"):
                        self.p.stdin.write(json.dumps({"op": "cbdone", "cid": r["cid"]}) + "\n"); self.p.stdin.flush()
                continue
            self.done[r["id"]] = r
        r = self.done.pop(i)
        if not r["ok"]: raise Error(r["err"])
        return self.dec(r["v"])

class Proxy:
    def __init__(self, conn, h): self._c, self._h = conn, h
    def __getattr__(self, name):
        if name.startswith("__"): raise AttributeError(name)
        if name in PROP: return self._c.rpc(op="getcall", h=self._h, name=name)
        if name.startswith("expect_"):
            return lambda **kw: _Expect(self, name[len("expect_"):])
        return lambda *a, **kw: self._c.rpc(op="call", h=self._h, name=name, args=list(a), kwargs=kw)
    def __getitem__(self, k): raise TypeError("not subscriptable")

class _Value:
    def __init__(self): self.value = None

class _Expect:
    def __init__(self, obj, event): self.obj, self.event, self.v = obj, event, _Value()
    def __enter__(self):
        self.p = self.obj._c.rpc(op="waitEvent", h=self.obj._h, name=self.event); return self.v
    def __exit__(self, *exc):
        if exc[0] is None: self.v.value = self.obj._c.rpc(op="await", h=self.p._h)
        return False

class _PW:
    def __enter__(self):
        self.c = _Conn(); return Proxy(self.c, 0)
    def __exit__(self, *exc):
        self.c.p.stdin.close(); self.c.p.terminate(); return False

def sync_playwright():
    return _PW()
