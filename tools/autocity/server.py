"""The autocity API on http://127.0.0.1:5274, for twin/index.html (Vite proxies /api to it).

  POST /api/locate   {"name": "Tacoma", "country": "US"}            -> {"job": id}   find_place through an agent
  POST /api/run      {"ref", "name", "key", "country", "country_iso2"} -> {"job": id}   fetch, improve, twin
  GET  /api/jobs/<id>                                                 -> the job's status and events
  GET  /api/jobs                                                      -> every job of this server, newest first
  GET  /api/cities                                                    -> the cities in data/autocity/
  GET  /api/cities/<key>/result                                       -> a finished city's plan, rules and baseline

Run: uv run python -m tools.autocity.server   (or `make autocity`, which also starts the twin)
Local only: it starts Claude Code sessions that spend money, so it listens on 127.0.0.1 alone.
"""

from __future__ import annotations

import json
import os
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import cli, jobs

PORT = int(os.environ.get("AUTOCITY_PORT", "5274"))
REF = re.compile(r"^[0-9a-f]{16}$")
KEY = re.compile(r"^[a-z0-9_]{1,40}$")


class Handler(BaseHTTPRequestHandler):
    def send(self, status: int, payload):
        body = json.dumps(payload, ensure_ascii=False, default=str).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):  # quiet: the jobs log what matters
        pass

    def do_GET(self):
        path = self.path.split("?")[0].rstrip("/")
        if path == "/api/jobs":
            return self.send(200, {"jobs": jobs.all_jobs()})
        if path.startswith("/api/jobs/"):
            job = jobs.get(path.rsplit("/", 1)[1])
            return self.send(200, job.view()) if job else self.send(404, {"error": "no such job"})
        if path.startswith("/api/cities/") and path.endswith("/result"):
            key = path.split("/")[3]
            if not KEY.match(key):
                return self.send(400, {"error": "bad city key"})
            try:
                return self.send(200, cli.result(key))
            except KeyError as error:
                return self.send(404, {"error": str(error.args[0])})
        if path == "/api/cities":
            import autocity_registry

            cities = autocity_registry.cities(cli.ROOT)
            for city in cities:
                key = city["key"]
                folder = cli.ROOT / "twin" / "public" / "data" / key
                city["has_model"] = all((folder / f"{key}-{suffix}").is_file()
                                        for suffix in ("plan.json", "2080.glb", "today-delta.glb"))
            return self.send(200, {"cities": cities,
                                   "countries": sorted(cli.supported_countries())})
        return self.send(404, {"error": "not found"})

    def do_POST(self):
        path = self.path.rstrip("/")
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        except ValueError:
            return self.send(400, {"error": "body is not JSON"})
        try:
            if path == "/api/locate":
                name = str(body.get("name", "")).strip()
                if not name or len(name) > 120:
                    return self.send(400, {"error": "name a place, at most 120 characters"})
                level = body.get("admin_level")
                params = {"name": name, "country": (str(body.get("country") or "").strip() or None),
                          "admin_level": int(level) if level not in (None, "") else None}
                return self.send(202, {"job": jobs.start("locate", params).id})
            if path == "/api/run":
                if not REF.match(str(body.get("ref", ""))) or not KEY.match(str(body.get("key", ""))):
                    return self.send(400, {"error": "ref (16 hex) and key (a-z, 0-9, _) are required"})
                if body.get("country_iso2") not in cli.supported_countries():
                    return self.send(400, {"error": f"no energy constants for {body.get('country')}"})
                params = {k: body.get(k) for k in ("ref", "key", "name", "country", "country_iso2")}
                bbox = body.get("bbox")
                if isinstance(bbox, list) and len(bbox) == 4 and all(isinstance(v, (int, float)) for v in bbox):
                    params["bbox"] = bbox
                return self.send(202, {"job": jobs.start("run", params).id})
        except jobs.JobError as error:
            return self.send(409, {"error": str(error)})
        return self.send(404, {"error": "not found"})


def main():
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"autocity API on http://127.0.0.1:{PORT} (repo {cli.ROOT})", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
