"""Assemble v2 using v1's verified demoreel path; v1 EDL and outputs are untouched.

Render frames first with rough_scene.py. This file is stdlib-only and uses local ffmpeg.
"""

import argparse
import json
import shutil
import sys
import time
from pathlib import Path

from render import PRIMARY, ROOT, SKILL, drawtext, probe, run, sha, values


def verified_delivery(built, out):
    """Validate the candidate before it can replace a previously ready delivery."""
    info = probe(built)
    vs = next(s for s in info["streams"] if s["codec_type"] == "video")
    assert abs(float(info["format"]["duration"]) - 60) < 0.02
    assert (vs["width"], vs["height"], vs["r_frame_rate"], int(vs["nb_frames"])) == (1920, 1080, "60/1", 3600)
    assert not any(s["codec_type"] == "audio" for s in info["streams"])
    run(["ffmpeg", "-v", "error", "-xerror", "-threads", "4", "-i", built, "-f", "null", "-"])
    temporary = out.with_name(f".{out.stem}-{time.time_ns()}.mp4")
    shutil.copy2(built, temporary)
    temporary.replace(out)
    return probe(out)


def make_cities(work, count):
    """Animated constellation uses the real benchmark roster, without inventing scores."""
    roster = json.loads((ROOT / "data/citybench/cities.json").read_text())["cities"]
    filters = []
    for i, city in enumerate(roster):
        x = 100 + (i % 5) * 365
        y = 195 + (i // 5) * 165
        filters += [
            drawtext(work, f"city-{i}", city["name"], 25, x + 22, y - 8),
        ]
    return filters


def prepare(args):
    edit = json.loads(args.edit.read_text())
    assert sum(s["seconds"] for s in edit["shots"]) == 60
    assert edit["shots"][0]["seconds"] == 3 and edit["shots"][-1]["seconds"] == 5
    args.out.mkdir(parents=True, exist_ok=True)
    work = args.out / ("build-v2-" + time.strftime("%Y%m%d-%H%M%S"))
    work.mkdir()
    v = {**values(), "cities": len(json.loads((ROOT / "data/citybench/cities.json").read_text())["cities"])}
    segments, timeline, sources = [], [], {}
    at = 0
    for i, s in enumerate(edit["shots"]):
        d = s["seconds"]
        if "brand" in s:
            at += d
            timeline.append({**s, "start": at - d, "end": at})
            continue
        cmd = ["ffmpeg", "-y", "-v", "error", "-threads", "4", "-filter_complex_threads", "2"]
        if "source" in s:
            src = args.source / s["source"]
            assert float(probe(src)["format"]["duration"]) >= d
            sources[str(src)] = {"sha256": sha(src), "probe": probe(src)}
            cmd += ["-i", src]
            filt = ["scale=1920:1080"]
        elif "frames" in s:
            folder = args.frames / s["frames"]
            manifest = json.loads((folder / "timings.json").read_text())
            assert len(manifest["frames"]) >= int((d + s.get("offset", 0)) * edit["render_fps"])
            assert all((folder / f"{f:04d}.png").exists() for f in range(1, 1 + len(manifest["frames"])))
            cmd += ["-framerate", str(edit["render_fps"]), "-start_number", "1", "-i", folder / "%04d.png"]
            sources[str(folder)] = {
                "timings": manifest,
                "first_sha256": sha(folder / "0001.png"),
                "last_sha256": sha(folder / f"{len(manifest['frames']):04d}.png"),
            }
            filt = [
                f"trim=start={s.get('offset', 0)}:duration={d}",
                "setpts=PTS-STARTPTS",
                "scale=1920:1080:flags=lanczos",
            ]
        else:
            card = args.out / "v2-cities.png"
            assert card.exists(), "Run uv run python film/city_cards.py first"
            sources[str(card)] = {
                "sha256": sha(card),
                "note": "Positive-population grid masks of benchmark cities, not redesign outcomes or boundary polygons",
            }
            cmd += ["-loop", "1", "-i", card]
            filt = make_cities(work, v["cities"])
        filt += ["setsar=1", "fps=60", "format=yuv420p"]
        if s["id"] in ["storm", "wave", "park", "landslide"]:
            filt += ["colorbalance=bs=.045:rs=-.025", "eq=saturation=.78"]
        elif s["id"] in ["morning", "aftermath"]:
            filt += ["colorbalance=rs=.025:bs=-.015"]
        filt += ["vignette=angle=.18", "noise=alls=1.2:allf=t"]
        # The picture fills the screen: one title and one modest persistent evidence line.
        title = s.get("title", "").format(**v)
        if title:
            filt += [drawtext(work, s["id"] + "-title", title, 48, 76, 825)]
        if s.get("subtitle"):
            filt += [drawtext(work, s["id"] + "-subtitle", s["subtitle"].format(**v), 37, 78, 894, "0xACC893")]
        if s["id"] == "connected":
            chart = ROOT / "hazard_ml/extreme_water/results/review/plots/historical-2022-24-minor-1672070400-h6.png"
            cmd += ["-loop", "1", "-i", chart]
            sources[str(chart)] = {
                "sha256": sha(chart),
                "note": "Real historical six-hour forecast plot, upper panel cropped; not a live phone screenshot",
            }
            filt += [
                "drawbox=x=1430:y=180:w=400:h=585:color=0x061018:t=fill",
                "drawbox=x=1440:y=190:w=380:h=565:color=0x254C5D:t=3",
                "drawbox=x=1570:y=205:w=110:h=7:color=0x566970:t=fill",
                drawtext(work, "phone-alert", "HIGH WATER", 36, 1466, 285, "0xFFB24A"),
                drawtext(work, "phone-lead", "6 h forecast", 31, 1466, 352),
                drawtext(work, "phone-source", "NOAA / historical replay", 21, 1466, 635),
            ]
        filt += [
            "drawbox=x=0:y=1007:w=iw:h=73:color=black@.75:t=fill",
            drawtext(work, s["id"] + "-note", s["note"], 25, 76, 1030),
            "tpad=stop_mode=clone:stop_duration=0.05",
        ]
        seg = work / f"{i:02d}-{s['id']}.mp4"
        if s["id"] == "connected":
            cmd += [
                "-filter_complex",
                "[0:v]"
                + ",".join(filt)
                + "[base];[1:v]crop=1785:438:145:315,scale=328:135[chart];[base][chart]overlay=1466:430:shortest=1[out]",
                "-map",
                "[out]",
            ]
        else:
            cmd += ["-vf", ",".join(filt)]
        cmd += [
            "-an",
            "-t",
            str(d + 0.05),
            "-c:v",
            "libx264",
            "-threads",
            "4",
            "-preset",
            "fast",
            "-crf",
            "21",
            "-pix_fmt",
            "yuv420p",
            seg,
        ]
        print("SEGMENT", at, s["id"], flush=True)
        run(cmd)
        segments.append((s, seg))
        timeline.append({**s, "start": at, "end": at + d})
        at += d
    hw = work / "demoreel"
    hw.mkdir()
    (hw / "video.json").write_text(
        json.dumps(
            {
                "project": "Seattle rough cut v2",
                "team": ["Resilient City"],
                "one_liner": "The warning before the storm",
                "beats": [
                    {"id": s["id"], "kind": "clip", "frame": "full", "src": str(seg), "dur": s["seconds"]}
                    for s, seg in segments
                ],
            },
            indent=2,
        )
    )
    run([sys.executable, args.demoreel / "scripts/hv.py", "build", hw, "--no-music"])
    built = next((hw / "out").glob("*.mp4"))
    out = args.out / (edit["name"] + ".mp4")
    info = verified_delivery(built, out)
    v1 = args.out / "seattle-60s-v1.mp4"
    v1_receipt = args.out / "seattle-60s-v1-receipt.json"
    v1_preserved = None
    if v1.exists() and v1_receipt.exists():
        v1_preserved = sha(v1) == json.loads(v1_receipt.read_text())["sha256"]
        assert v1_preserved, "v1 differs from its existing delivery receipt"
    for i, s in enumerate(timeline):
        dest = work / f"review-{i:02d}.jpg"
        run(
            [
                "ffmpeg",
                "-y",
                "-v",
                "error",
                "-ss",
                str(s["start"] + s["seconds"] / 2),
                "-i",
                out,
                "-frames:v",
                "1",
                "-vf",
                "scale=640:360",
                dest,
            ]
        )
    sheet = args.out / (edit["name"] + "-contact.jpg")
    run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-framerate",
            "1",
            "-i",
            work / "review-%02d.jpg",
            "-vf",
            "tile=3x4:padding=8:margin=8:color=0x101414",
            "-frames:v",
            "1",
            "-q:v",
            "2",
            sheet,
        ]
    )
    receipt = {
        "output": str(out),
        "sha256": sha(out),
        "probe": info,
        "values": v,
        "timeline": timeline,
        "sources": sources,
        "edl_sha256": sha(args.edit),
        "demoreel_sha256": sha(args.demoreel / "scripts/hv.py"),
        "data_sha256": {
            p: sha(ROOT / p)
            for p in ["results/exposure.csv", "data/citybench/cities.json", "data/hazards/seattle/flood_wave.json"]
        },
        "checks": {
            "seconds": 60,
            "frames": 3600,
            "content_seconds": 52,
            "shots": len(timeline),
            "full_decode_errors": 0,
            "audio_streams": 0,
        },
        "build": str(work),
        "render_fps": 8,
        "audio": "none",
        "v1_preserved": v1_preserved,
        "recovered_source_provenance": json.loads((args.source / "recovered/provenance.json").read_text()),
        "ghost_input_sha256": sha(ROOT / "film/ghost-footprints.json"),
        "warning": "rough illustrative cut; not a simulation, operational warning or final submission",
    }
    (args.out / (edit["name"] + "-receipt.json")).write_text(json.dumps(receipt, indent=2) + "\n")
    (args.out / (edit["name"] + "-edl.csv")).write_text(
        "start,end,shot\n" + "".join(f"{s['start']},{s['end']},{s['id']}\n" for s in timeline)
    )
    print(json.dumps({"video": str(out), "contact": str(sheet), "checks": receipt["checks"]}, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, default=PRIMARY / "runs/film/v2-source-clips")
    p.add_argument("--frames", type=Path, default=PRIMARY / "runs/film/v2-frames")
    p.add_argument("--edit", type=Path, default=ROOT / "film/edit-v2.json")
    p.add_argument("--out", type=Path, default=PRIMARY / "runs/film")
    p.add_argument("--demoreel", type=Path, default=SKILL)
    prepare(p.parse_args())
