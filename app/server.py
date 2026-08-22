"""Serve l'app repas et enregistre prix / placard / notes dans data/."""
from __future__ import annotations

import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "app"
DATA = ROOT / "data"
PORT = 8765
ALLOWED = {
    "/api/prices": DATA / "prices.json",
    "/api/pantry": DATA / "pantry.json",
    "/api/ratings": DATA / "ratings.json",
}


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def log_message(self, fmt, *args):
        print("[%s] %s" % (self.log_date_time_string(), fmt % args))

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path in ("/", "/app", "/app/"):
            self.send_response(302)
            self.send_header("Location", "/app/index.html")
            self.end_headers()
            return
        aliases = {
            "/semaine.html": APP / "semaine.html",
            "/semaine.txt": APP / "semaine.txt",
            "/app/semaine.html": APP / "semaine.html",
            "/app/semaine.txt": APP / "semaine.txt",
        }
        target = aliases.get(parsed.path)
        if target is not None and target.exists():
            data = target.read_bytes()
            ctype = "text/plain; charset=utf-8" if target.suffix == ".txt" else "text/html; charset=utf-8"
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        super().do_GET()

    def do_POST(self):
        parsed = urlparse(self.path)
        target = ALLOWED.get(parsed.path)
        if target is None:
            self.send_error(404, "Unknown API")
            return
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length)
        try:
            payload = json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError:
            self.send_error(400, "Invalid JSON")
            return
        payload["updatedAt"] = __import__("datetime").datetime.now().isoformat(timespec="seconds")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        body = json.dumps({"ok": True, "file": str(target.relative_to(ROOT))}).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    port = PORT
    try:
        server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    except OSError:
        port = PORT + 1
        server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    print("Cuisine http://127.0.0.1:%s/app/index.html" % port)
    server.serve_forever()
