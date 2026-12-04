"""Serve app/ locally with the same security headers as vercel.json, so CSP problems show up before deploy.

Usage: python3 -I scripts/serve.py [port] [tfr_fixture.json]   (default 8765) then open http://localhost:8765
/api/tfr is a Vercel function in production; locally it returns no TFRs, or the fixture file if given.
"""
import datetime
import functools
import http.server
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
HEADERS = [h for rule in json.load(open(ROOT / "vercel.json"))["headers"] if rule["source"] == "/(.*)" for h in rule["headers"]]


FIXTURE = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else None
POSTS = []


class Handler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/api/_posts"):
            body = json.dumps(POSTS).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)
            return
        if self.path.startswith("/api/tfr"):
            tfrs = json.loads(FIXTURE.read_text()) if FIXTURE else []
            body = json.dumps({"fetched": datetime.datetime.now(datetime.timezone.utc).isoformat(), "area": json.loads((ROOT / "api" / "_area.json").read_text()), "tfrs": tfrs, "local_stub": True}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().do_GET()

    def do_POST(self):
        # Local stand-ins for the Vercel functions /api/event and /api/report: record posts, GET /api/_posts lists them.
        n = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(n).decode("utf-8", "replace")
        POSTS.append({"path": self.path, "body": json.loads(body or "{}")})
        self.send_response(204 if self.path.startswith("/api/event") else 200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        if not self.path.startswith("/api/event"):
            self.wfile.write(b'{"ok":true,"id":"local"}')

    def end_headers(self):
        for h in HEADERS:
            self.send_header(h["key"], h["value"])
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *args):
        pass


port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Handler, directory=str(ROOT / "app"))).serve_forever()
