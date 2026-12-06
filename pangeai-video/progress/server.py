"""Tiny local progress page for the demoreel film. Reads state from the film folder on disk.

Run: python3 -I pangeai-video/progress/server.py   then open http://localhost:5290
"""
import json
import pathlib
import re
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

FILM = pathlib.Path(__file__).resolve().parent.parent
PAGE = pathlib.Path(__file__).resolve().parent / "index.html"
LOG = FILM / "progress" / "log.txt"
FPS = 60


def planned_seconds(steps_file):
    """Seconds of footage a step list records: waits after start, plus about 0.8 s per pointer move."""
    try:
        steps = json.loads(steps_file.read_text())
    except (OSError, ValueError):
        return 0
    total, started = 0.0, False
    for s in steps:
        if s.get("start"):
            started = True
            continue
        if not started:
            continue
        total += s.get("wait", 0)
        if any(k in s for k in ("click", "move", "hover", "drag")):
            total += 0.8
        if "scroll" in s:
            total += 0.6
    return total


def status():
    video = json.loads((FILM / "video.json").read_text())
    clips = []
    for beat in video["beats"]:
        if beat.get("kind") != "clip":
            continue
        name = beat["id"]
        rec = FILM / "rec"
        frames_dir = rec / f"{name}_frames"
        frames = len(list(frames_dir.glob("*"))) if frames_dir.is_dir() else 0
        want = round(planned_seconds(rec / f"{name}.steps.json") * FPS) or 1
        if (FILM / "clips" / f"{name}.mp4").exists():
            state, pct = "cut", 100
        elif (rec / f"{name}.mp4").exists():
            state, pct = "recorded", 100
        elif frames:
            state, pct = "recording", min(99, round(100 * frames / want))
        elif LOG.exists() and LOG.read_text().strip().endswith(f"{name}: recording"):
            state, pct = "loading", 0
        elif LOG.exists() and f"{name}: FAILED" in LOG.read_text():
            state, pct = "failed", 0
        else:
            state, pct = "waiting", 0
        clips.append({"name": name, "caption": re.sub(r"\*", "", beat.get("caption", "")),
                      "state": state, "pct": pct, "frames": frames, "want": want})
    films = sorted((FILM / "out").glob("*.mp4"), key=lambda p: p.stat().st_mtime)
    log = LOG.read_text().splitlines()[-12:] if LOG.exists() else []
    return {"project": video.get("project"), "clips": clips,
            "film": films[-1].name if films else None, "log": log}


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(FILM), **k)

    def do_GET(self):
        if self.path.startswith("/status"):
            body = json.dumps(status()).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)
        elif self.path in ("/", "/index.html"):
            body = PAGE.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(body)
        else:
            super().do_GET()  # serves out/*.mp4 and storyboard.html

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    print("progress page on http://localhost:5290")
    ThreadingHTTPServer(("127.0.0.1", 5290), Handler).serve_forever()
