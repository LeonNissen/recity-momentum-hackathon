"""Render the local Seattle fallback, preserving demoreel's supplied brand clips.

Only stdlib plus installed ffmpeg/ffprobe. See film/README.md for source paths.
"""

import argparse
import csv
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRIMARY = ROOT
if ROOT.parent.name == "worktrees":
    PRIMARY = ROOT.parents[2]
SKILL = Path.home() / ".claude/plugins/cache/demoreel/demoreel/0.5.0/skills/demoreel"
FONT = "/System/Library/Fonts/Helvetica.ttc"


def run(args):
    subprocess.run([str(x) for x in args], check=True)


def probe(path):
    return json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)
    ]))


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def values():
    with (ROOT / "results/exposure.csv").open() as f:
        rows = {r["hazard"]: r for r in csv.DictReader(f)
                if r["city"] == "seattle" and r["design"] == "compact_sponge"}
    v = {}
    for name, hazard in [("slide", "landslide"), ("river", "flood_river"), ("coast", "flood_coast")]:
        for suffix, col in [("today", "residents_today"), ("after", "residents_after")]:
            v[f"{name}_{suffix}"] = f"{float(rows[hazard][col]):,.0f}"
    v["population"] = f"{float(rows['quake_pga']['residents_today']):,.0f}"
    wave = json.loads((ROOT / "data/hazards/seattle/flood_wave.json").read_text())
    assert wave["return_period_years"] == 100
    assert wave["toolkit_layer"] == "flood_river_rp100"
    # Guard against an accidental switch to an intermediate phase with end-state captions.
    with (ROOT / "data/phasing/seattle.csv").open() as f:
        phases = list(csv.DictReader(f))
    assert int(phases[-1]["year"]) == 2080
    for hazard in ("landslide", "flood_river", "flood_coast"):
        assert abs(float(phases[-1][hazard]) - float(rows[hazard]["residents_after"])) < 0.11
    population = float(rows["quake_pga"]["residents_today"])
    assert all(abs(float(p["residents_city"]) - population) < 0.2 for p in phases)
    return v


def drawtext(work, key, value, size, x, y, color="white"):
    p = work / f"{key}.txt"
    p.write_text(value)
    return (f"drawtext=fontfile='{FONT}':textfile='{p}':expansion=none:"
            f"fontsize={size}:fontcolor={color}:x={x}:y={y}")


def captions(work, shot, v):
    filters = [
        "drawbox=x=0:y=0:w=iw:h=76:color=0x0A0B0B@0.94:t=fill",
        "drawbox=x=0:y=844:w=iw:h=236:color=0x0A0B0B@0.94:t=fill",
        "drawbox=x=78:y=878:w=7:h=112:color=0x37E1FB:t=fill",
        drawtext(work, shot["id"] + "-act", shot["act"], 25, 80, 26, "0x37E1FB"),
        drawtext(work, shot["id"] + "-type", "SEATTLE / 2080 PROPOSAL", 22, 1480, 29),
        drawtext(work, shot["id"] + "-title", shot["title"].format(**v), 56, 108, 878),
        drawtext(work, shot["id"] + "-sub", shot["subtitle"].format(**v), 32, 108, 951),
        drawtext(work, shot["id"] + "-note", shot.get("note", "Illustrative 3D / toolkit terrain and footprints / proposed blocks and planting"), 23, 108, 1021),
    ]
    return filters


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source-root", type=Path, default=PRIMARY / ".claude/worktrees/seattle-3d-model/runs/model3d/seattle/modal")
    ap.add_argument("--demoreel-root", type=Path, default=SKILL)
    ap.add_argument("--out-dir", type=Path, default=PRIMARY / "runs/film")
    ap.add_argument("--edit", type=Path, default=ROOT / "film/edit.json")
    args = ap.parse_args()
    args.brand_root = args.demoreel_root / "assets"
    args.demoreel_script = args.demoreel_root / "scripts/hv.py"
    edit = json.loads(args.edit.read_text())
    assert sum(s["seconds"] for s in edit["shots"]) == 60
    assert edit["fps"] == 60
    v = {**values(), "team": edit["team"], "organisation": edit["organisation"]}
    args.out_dir.mkdir(parents=True, exist_ok=True)
    work = args.out_dir / ("build-" + time.strftime("%Y%m%d-%H%M%S"))
    work.mkdir()
    sources = {}
    for s in edit["shots"]:
        for field in ("source", "before", "brand"):
            if field in s:
                p = (args.brand_root if field == "brand" else args.source_root) / s[field]
                info = probe(p)
                assert float(info["format"]["duration"]) >= s["seconds"], p
                sources[str(p)] = {"sha256": sha(p), "probe": info}
    segments, timeline, start = [], [], 0
    for i, s in enumerate(edit["shots"]):
        d = s["seconds"]
        cmd = ["ffmpeg", "-y", "-v", "error", "-threads", "4", "-filter_complex_threads", "2"]
        if "brand" in s:
            cmd += ["-i", args.brand_root / s["brand"]]
        elif "source" in s:
            cmd += ["-i", args.source_root / s["source"]]
            if "before" in s:
                cmd += ["-i", args.source_root / s["before"]]
        else:
            cmd += ["-f", "lavfi", "-i", f"color=c=0x0A0B0B:s=1920x1080:r=60:d={d}"]
        graph = []
        src = "[0:v]"
        if "before" in s:
            # Both files use the same moving camera. Transition daylight to storm,
            # or today's slope housing to the plan's forest, without a camera jump.
            graph += ["[1:v][0:v]blend=all_expr='A*(1-clip((T-1)/2,0,1))+B*clip((T-1)/2,0,1)'[blend]"]
            src = "[blend]"
        filters = [f"trim=duration={d}", "setpts=PTS-STARTPTS", "scale=1920:1080", "setsar=1", "fps=60", "format=yuv420p"]
        encoded_duration = d
        if "brand" not in s:
            # demoreel 0.5.0 beat_dur subtracts 0.05 s from available clip
            # duration. Three cloned guard frames keep its requested duration
            # exact; the guard frames are cut away by the demoreel build.
            filters += ["tpad=stop_mode=clone:stop_duration=0.05"]
            encoded_duration += 0.05
            if "gamma" in s:
                filters += [f"eq=gamma={s['gamma']}"]
            filters += captions(work, s, v)
            if s.get("card") == "proof":
                for j, (label, a, b) in enumerate([
                    ("LANDSLIDE ZONE", v["slide_today"], v["slide_after"]),
                    ("RIVER / 1-IN-500-YEAR", v["river_today"], v["river_after"]),
                    ("COAST / WORST-CASE MAP", v["coast_today"], v["coast_after"]),
                ]):
                    y = 205 + j * 190
                    filters += [drawtext(work, f"proof-label-{j}", label, 29, 110, y, "0x37E1FB"),
                                drawtext(work, f"proof-value-{j}", f"{a}   ->   {b}", 72, 110, y + 44)]
            elif s.get("card") == "team":
                filters += [drawtext(work, "team-project", "SEATTLE / RESILIENT CITY", 78, 108, 350),
                            drawtext(work, "team-roster", "Team and organisation names pending", 36, 112, 465, "0x37E1FB")]
        graph += [src + ",".join(filters) + "[out]"]
        out = work / f"{i:02d}-{s['id']}.mp4"
        cmd += ["-filter_complex", ";".join(graph), "-map", "[out]", "-an", "-t", str(encoded_duration),
                "-c:v", "libx264", "-threads", "4", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p", out]
        print(f"Rendering {start:02d}-{start+d:02d}s: {s['id']}", flush=True)
        run(cmd)
        segments.append(out)
        timeline.append({**s, "start": start, "end": start + d})
        start += d
    # Use the actual demoreel builder: its brand assets are licensed only
    # unmodified inside films made with that tool. Pre-captioned full-frame clips
    # take its ffmpeg path and need no HyperFrames/browser download.
    out = args.out_dir / (edit["name"] + ".mp4")
    hvwork = work / "demoreel"
    hvwork.mkdir()
    beats = []
    for s, seg in zip(edit["shots"], segments):
        if "brand" not in s:
            beats.append({"id": s["id"], "kind": "clip", "frame": "full", "src": str(seg), "dur": s["seconds"]})
    (hvwork / "video.json").write_text(json.dumps({
        "project": "Seattle fallback", "team": [edit["team"]], "one_liner": "Seattle, designed for the Earth",
        "beats": beats
    }, indent=2))
    run([sys.executable, args.demoreel_script, "build", hvwork, "--no-music"])
    built = next((hvwork / "out").glob("*.mp4"))
    shutil.copy2(built, out)
    info = probe(out)
    stream = next(s for s in info["streams"] if s["codec_type"] == "video")
    assert abs(float(info["format"]["duration"]) - 60) < 0.02
    assert (stream["width"], stream["height"], stream["r_frame_rate"], int(stream["nb_frames"])) == (1920, 1080, "60/1", 3600)
    # Full-file decode catches truncated frames, independently of container duration.
    run(["ffmpeg", "-v", "error", "-xerror", "-i", out, "-f", "null", "-"])
    frames = []
    for i, s in enumerate(timeline):
        p = work / f"review-{i:02d}.jpg"
        run(["ffmpeg", "-y", "-v", "error", "-ss", str(s["start"] + s["seconds"] / 2), "-i", out,
             "-frames:v", "1", "-vf", "scale=640:360", p])
        frames.append(p)
    sheet = args.out_dir / (edit["name"] + "-contact.jpg")
    run(["ffmpeg", "-y", "-v", "error", "-framerate", "1", "-i", work / "review-%02d.jpg",
         "-vf", "tile=3x4:padding=8:margin=8:color=0x101414", "-frames:v", "1", "-q:v", "2", sheet])
    receipt = {"output": str(out), "sha256": sha(out), "probe": info, "values": v,
               "sources": sources, "timeline": timeline, "edit_sha256": sha(args.edit),
               "demoreel_script_sha256": sha(args.demoreel_script),
               "data_sha256": {p: sha(ROOT / p) for p in ["results/exposure.csv", "data/phasing/seattle.csv", "data/hazards/seattle/flood_wave.json"]},
               "checks": {"shots": len(timeline), "duration_seconds": 60, "frames": 3600,
                          "full_decode_errors": 0, "numeric_captions_from_csv": 7, "wave_return_period_checks": 2,
                          "phase_endpoint_checks": 4, "phase_population_checks": len(list(csv.DictReader((ROOT / "data/phasing/seattle.csv").open())))},
               "audio": "none / no licensed track receipt established"}
    (args.out_dir / (edit["name"] + "-receipt.json")).write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps({"video": str(out), "contact_sheet": str(sheet), "checks": receipt["checks"]}, indent=2))


if __name__ == "__main__":
    main()
