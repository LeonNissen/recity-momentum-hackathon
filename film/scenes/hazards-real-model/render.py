"""Prepare, render and verify individual v4 hazard clips, never assemble a film."""

import argparse
import hashlib
import json
import subprocess
import struct
import sys
from pathlib import Path

import numpy as np
from rasterio.warp import transform

ROOT = Path(__file__).resolve().parents[3]
PRIMARY = ROOT.parents[2] if ROOT.parent.name == "worktrees" else ROOT
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "film"))
from crop_city import crop  # noqa: E402

SHOTS = ["storm", "flood", "landslide", "aftermath", "wildfire", "earthquake"]
NOTES = {
    "storm": "Proposed Seattle / illustrative storm",
    "flood": "Baseline hydraulic scenario over current city geometry / compressed assumed clock",
    "landslide": "Landslide runout scenario / assumed release and friction / vegetation motion illustrated",
    "aftermath": "After the rain / proposed Seattle wetland / illustrative aftermath",
    "wildfire": "Baseline vegetation spread / tree glow illustrated / assumed wind and clock",
    "earthquake": "Seattle Fault / conditional loss probabilities / intensity sensitivity, not event time",
}


def run(command, **kwargs):
    subprocess.run([str(v) for v in command], check=True, **kwargs)


def prepare(out, runout_source, producer_manifest):
    producer = json.loads(producer_manifest.read_text())
    model_info = producer["files"]["seattle-2080.glb"]
    model = Path(model_info["path"])
    model_commit = producer["producer_model_commit"]
    assert len(model_commit) == 40
    # Exporters use the harbour/cascade Node assets; viewer fly-through controls
    # do not enter the GLB. Guard actual export dependencies plus every embedded
    # input hash below, rather than invalidating geometry for camera-editor edits.
    scope = ["tools/model3d", "data/styles", "data/model3d", "twin/future/harbour", "twin/future/cascade"]
    subprocess.run(["git", "diff", "--quiet", model_commit, "origin/main", "--", *scope], cwd=ROOT, check=True)
    with model.open("rb") as handle:
        source_hash = hashlib.file_digest(handle, "sha256").hexdigest()
    assert source_hash == model_info["sha256"] and model.stat().st_size == model_info["bytes"]
    out.mkdir(parents=True, exist_ok=True)
    with model.open("rb") as handle:
        assert handle.read(4) == b"glTF"
        handle.seek(12)
        length, _ = struct.unpack("<II", handle.read(8))
        metadata = json.loads(handle.read(length))["extras"]
    for name, expected in metadata["sha256"].items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == expected, f"Stale city source: {name}"
    (out / "model-source.json").write_text(json.dumps({
        "preparation_git_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "model_commit": model_commit, "required_model_commit": model_commit,
        "equivalent_origin_main": subprocess.check_output(["git", "rev-parse", "origin/main"], cwd=ROOT, text=True).strip(),
        "shared_model_source": producer,
        "verified_export_dependencies": scope,
        "metadata": metadata,
        "model_sha256": source_hash,
    }, indent=2)+"\n")
    for name, centre, radius in [
        ("wetland", (1812.398, -6474.187), 7000),
    ]:
        crop(model, out / f"crops/{name}.glb", centre, radius)
        crop(Path(producer["files"]["seattle-ring-city.glb"]["path"]), out / f"crops/{name}-ring.glb", centre, radius)
    path = ROOT / "data/hazards/seattle/physical_river.npz"
    source = np.load(path)
    west, south, east, north = source["bounds"]
    rows, cols = source["elevation_m"].shape
    lon, lat = np.meshgrid(west+(np.arange(cols)+0.5)*(east-west)/cols,
                          north-(np.arange(rows)+0.5)*(north-south)/rows)
    east_m, north_m = transform("EPSG:4326", "EPSG:32610", lon.ravel(), lat.ravel())
    meta = json.loads((PRIMARY / "runs/model3d/seattle-2080/input/meta.json").read_text())
    origin = np.asarray(meta["origin_utm"])
    xy = np.stack([east_m, north_m], axis=-1).reshape(rows, cols, 2)-origin
    selected = (abs(xy[..., 0]-1812.398)<600) & (abs(xy[..., 1]+6474.187)<600)
    rr, cc = np.where(selected)
    rs, cs = slice(rr.min(), rr.max()+1), slice(cc.min(), cc.max()+1)
    # Today/baseline hydraulic state is independent of a stale plan's retention
    # assumptions. Never represent old-plan arrays as the current plan's simulation.
    np.savez_compressed(out / "physical-water.npz", xy=xy[rs, cs], surface=source["surface_m"][:, rs, cs])
    manifest = json.loads(path.with_suffix(".json").read_text())
    info = {
        "source": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "field": "surface_m", "side": "baseline today hydraulic forcing over current proposal geometry",
        "limits": "Coarse DSM, assumed forcing, compressed time; not coupled to coastal forecast; no exposure or safety claim",
        "source_plan_inputs": manifest["inputs"],
        "model_source": json.loads((out / "crops/wetland.json").read_text()),
    }
    (out / "physical-water.json").write_text(json.dumps(info, indent=2)+"\n")
    for shot, filename in [("wildfire", "wildfire_spread"), ("earthquake", "earthquake_loss")]:
        path = ROOT / f"data/hazards/seattle/{filename}.npz"
        data = np.load(path)
        west, south, east, north = data["bounds"]
        shape = data["state"].shape[1:] if shot == "wildfire" else data["pga_g"].shape
        lon, lat = np.meshgrid(west+(np.arange(shape[1])+0.5)*(east-west)/shape[1],
                              north-(np.arange(shape[0])+0.5)*(north-south)/shape[0])
        east_m, north_m = transform("EPSG:4326", "EPSG:32610", lon.ravel(), lat.ravel())
        xy = np.stack([east_m, north_m], axis=-1).reshape(*shape, 2)-origin
        if shot == "wildfire":
            assert data["ignition_mask"][225, 70]
            active = np.argwhere(data["state"][36] == 2)
            assert len(active)
            r, c = active[np.argmin(((active-[225, 70])**2).sum(axis=1))]
            states = data["state"][:, r-5:r+6, c-5:c+6]
            field = {"state": states, "xy": xy[r-5:r+6, c-5:c+6], "centre": xy[r, c]}
        else:
            p = data["probability"][:, 0, ..., 3:].sum(axis=-1)
            candidates = (abs(xy[..., 0])<1400) & (abs(xy[..., 1])<1600)
            r, c = np.unravel_index(np.argmax(p[1]*candidates), shape)
            field = {"probability": p[:, r-4:r+5, c-4:c+5], "xy": xy[r-4:r+5, c-4:c+5], "centre": xy[r, c]}
        np.savez_compressed(out / f"{shot}-field.npz", **field)
        crop(model, out / f"crops/{shot}.glb", tuple(field["centre"]), 5000)
        crop(Path(producer["files"]["seattle-ring-city.glb"]["path"]), out / f"crops/{shot}-ring.glb", tuple(field["centre"]), 5000)
        (out / f"{shot}-source.json").write_text(json.dumps({
            "path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "side": "baseline today scenario on current city geometry", "centre": field["centre"].tolist(),
            "limits": "Vegetation states only" if shot == "wildfire" else "Conditional extensive+complete loss probability; intensity sensitivity, not temporal simulation",
        }, indent=2)+"\n")
    data = np.load(runout_source)
    xy = np.stack([data["easting_m"], data["northing_m"]], axis=-1)-origin
    centre = (xy*data["release_m"][..., None]).sum(axis=(0, 1))/data["release_m"].sum()
    np.savez_compressed(out / "runout-field.npz", xy=xy, **{k:data[k] for k in data.files})
    crop(model, out / "crops/runout.glb", tuple(centre), 5000)
    crop(Path(producer["files"]["seattle-ring-city.glb"]["path"]), out / "crops/runout-ring.glb", tuple(centre), 5000)
    (out / "runout-source.json").write_text(json.dumps({
        "source": str(runout_source), "repository_path": "data/hazards/seattle/landslide/r162c87_high.npz",
        "sha256": hashlib.sha256(runout_source.read_bytes()).hexdigest(), "centre": centre.tolist(),
        "surface": "bed_m + thickness_m", "time": "First 60 assumed scenario seconds compressed into five seconds",
        "limits": "Assumed release/friction, coarse DSM, vegetation motion illustrated; no forecast, structural damage or safety claim",
    }, indent=2)+"\n")


def encode(out, shot, preview, fps=24):
    base = out / ("preview" if preview else "frames") / shot
    if preview:
        # A readable, fast overview before spending on final sequences.
        return
    text = out / f"{shot}-caption.txt"
    text.write_text(NOTES[shot])
    clip = out / f"{shot}.mp4"
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-threads", "2", "-filter_threads", "2", "-framerate", fps,
         "-i", base / "%04d.png", "-vf",
         f"scale=1920:1080:flags=lanczos,fps=60,drawbox=x=0:y=ih-64:w=iw:h=64:color=black@0.55:t=fill,drawtext=fontfile=/System/Library/Fonts/Helvetica.ttc:textfile={text}:fontcolor=white:fontsize=22:x=40:y=h-44",
         "-t", "5", "-c:v", "libx264", "-threads", "2", "-crf", "18", "-preset", "fast", "-pix_fmt", "yuv420p", "-an", "-movflags", "+faststart", clip])
    probe = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-count_frames", "-show_streams", "-show_format", "-of", "json", str(clip)]))
    video = probe["streams"][0]
    assert (video["width"], video["height"], video["r_frame_rate"], int(video["nb_read_frames"])) == (1920, 1080, "60/1", 300)
    assert abs(float(probe["format"]["duration"])-5)<0.001 and len(probe["streams"]) == 1
    run(["ffmpeg", "-v", "error", "-threads", "2", "-i", clip, "-f", "null", "-"])
    (out / f"{shot}-probe.json").write_text(json.dumps(probe, indent=2)+"\n")
    (out / f"{shot}-timings.json").write_bytes((base / "timings.json").read_bytes())
    short = out / "short"
    short.mkdir(exist_ok=True)
    offset = {"storm": 0, "flood": 0.75, "landslide": 0, "aftermath": 0, "wildfire": 1.5, "earthquake": 1.5}[shot]
    run(["ffmpeg", "-v", "error", "-y", "-threads", "2", "-ss", offset, "-i", clip, "-t", "2.5",
         "-c:v", "libx264", "-threads", "2", "-crf", "18", "-preset", "fast", "-pix_fmt", "yuv420p", "-an",
         "-movflags", "+faststart", short / f"{shot}-2p5s.mp4"])


def contact(out, preview):
    inputs = []
    for shot in SHOTS:
        base = out / ("preview" if preview else "frames") / shot
        for f, second in [(1, 0), (21, 2.5), (40, 4.8)]:
            path = base / f"{f:04d}.png"
            if not preview:
                path = out / f"contact-{shot}-{f}.jpg"
                run(["ffmpeg", "-v", "error", "-y", "-threads", "2", "-ss", second,
                     "-i", out / f"{shot}.mp4", "-frames:v", "1", "-threads", "2", path])
            inputs += ["-i", path]
    count = len(SHOTS)*3
    layout = "|".join(f"{i%3*640}_{i//3*360}" for i in range(count))
    filters = ";".join(f"[{i}:v]scale=640:360,drawtext=fontfile=/System/Library/Fonts/Helvetica.ttc:text={SHOTS[i//3]}:fontsize=23:fontcolor=white:box=1:boxcolor=black@0.6:x=14:y=14[v{i}]" for i in range(count))
    filters += ";"+"".join(f"[v{i}]" for i in range(count))+f"xstack=inputs={count}:layout={layout}[out]"
    run(["ffmpeg", "-v", "error", "-y", "-threads", "2", *inputs, "-filter_complex_threads", "1",
         "-filter_complex", filters, "-map", "[out]", "-frames:v", "1", "-threads", "2",
         out / ("preview-contact.jpg" if preview else "contact-sheet.jpg")])


def audit(out):
    outputs = []
    for shot in SHOTS:
        for short in [False, True]:
            path = out / "short" / f"{shot}-2p5s.mp4" if short else out / f"{shot}.mp4"
            if short:
                probe = json.loads(subprocess.check_output([
                    "ffprobe", "-v", "error", "-count_frames", "-show_streams", "-show_format", "-of", "json", str(path)]))
            else:
                # Written by encode only after its independent complete decode succeeded.
                probe = json.loads((out / f"{shot}-probe.json").read_text())
            stream = probe["streams"][0]
            expected_frames, seconds = (150, 2.5) if short else (300, 5)
            assert len(probe["streams"]) == 1
            assert (stream["width"], stream["height"], stream["r_frame_rate"], int(stream["nb_read_frames"])) == (1920, 1080, "60/1", expected_frames)
            assert abs(float(probe["format"]["duration"])-seconds) < 0.001
            assert int(probe["format"]["size"]) == path.stat().st_size
            decoded = subprocess.run([
                "ffmpeg", "-v", "error", "-threads", "2", "-i", str(path), "-f", "null", "-"],
                check=True, capture_output=True)
            assert not decoded.stderr.strip(), decoded.stderr.decode(errors="replace")
            with path.open("rb") as handle:
                digest = hashlib.file_digest(handle, "sha256").hexdigest()
            outputs.append({"path": str(path), "sha256": digest, "bytes": path.stat().st_size,
                            "seconds": seconds, "frames": expected_frames, "delivery_fps": 60,
                            "width": 1920, "height": 1080, "audio_streams": 0, "full_decode_errors": 0})
    receipt = {
        "scene": "hazards-real-model", "outputs": outputs,
        "code_commit_at_audit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "model": json.loads((out / "model-source.json").read_text()),
        "native_renders": {s: json.loads((out / f"{s}-timings.json").read_text()) for s in SHOTS},
        "contact_sheet": str(out / "contact-sheet.jpg"),
        "assembled_film": False,
    }
    (out / "receipt.json").write_text(json.dumps(receipt, indent=2)+"\n")
    print(json.dumps({"clips": len(outputs), "frames": sum(v["frames"] for v in outputs), "decode_errors": 0}))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=PRIMARY / "runs/film/v4-scenes/hazards-real-model")
    p.add_argument("--prepare", action="store_true")
    p.add_argument("--preview", action="store_true")
    p.add_argument("--shots", default=",".join(SHOTS))
    p.add_argument("--encode-only", action="store_true")
    p.add_argument("--contact-only", action="store_true")
    p.add_argument("--width", type=int, default=1280)
    p.add_argument("--samples", type=int, default=8)
    p.add_argument("--runout-source", type=Path, default=ROOT / "data/hazards/seattle/landslide/r162c87_high.npz")
    p.add_argument("--audit-only", action="store_true")
    p.add_argument("--producer-manifest", type=Path)
    p.add_argument("--internal-scout", action="store_true")
    args = p.parse_args()
    if args.audit_only:
        audit(args.out)
        return
    if args.prepare:
        assert args.producer_manifest, "Use the verified current shared export manifest"
        prepare(args.out, args.runout_source, args.producer_manifest)
        return
    if not args.contact_only:
        for shot in args.shots.split(","):
            assert shot in SHOTS
            if not args.encode_only:
                assert args.internal_scout, "Final renders use quality.py; this legacy path is internal scouting only"
                with (args.out / f"{shot}-{'preview' if args.preview else 'render'}.log").open("w") as log:
                    run(["uv", "run", "--no-project", "--python", "3.11", "--with", "bpy==4.5.*", "python",
                         HERE / "scene.py", "--out", args.out, "--shot", shot, "--width", 640 if args.preview else args.width,
                         "--samples", 4 if args.preview else args.samples, *(["--preview"] if args.preview else [])],
                        stdout=log, stderr=subprocess.STDOUT)
            encode(args.out, shot, args.preview, fps=8 if args.internal_scout else 24)
    ready = all((args.out / "preview" / s / "0040.png").exists() for s in SHOTS) if args.preview else all((args.out / f"{s}.mp4").exists() for s in SHOTS)
    if ready:
        contact(args.out, args.preview)


if __name__ == "__main__":
    main()
