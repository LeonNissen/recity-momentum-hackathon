"""Finale and end card only; opening/transition belongs to prompt-reveal.

Reproduce using the producer's announced current read-only export directory:
  uv run python film/scenes/before-after-finale/render.py --prepare --model-dir /absolute/current/model
  uv run python film/scenes/before-after-finale/render.py --stills --width 1920 --samples 64
  uv run python film/scenes/before-after-finale/render.py --compose

Review the native1080/64+sample proof before composing. Two Cycles
threads and two encoder threads keep this scene moderate alongside other renders.
All temporary files stay in this scene's output. No source GLB is modified, no
tree/house substitute is made, no asset is downloaded, no shared EDL is touched.
End-card text lives in one config.json value and is expanded from fetched main's
results/exposure.csv immediately before each composition. No rows are summed.
The original transition stays in the parent output, untouched. The finale
combines original model meshes with terrain-sampled toolkit maps, illustrative
ignition; it is deliberately labelled as an illustration, with no
joint-event probability, hazard interaction, evacuation or structural-survival claim.
River geometry uses the 100-year depth field; the separate scored end-card river
row is the source CSV's 500-year map. The receipt preserves both provenance paths.
"""
import argparse
import csv
import hashlib
import io
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FILM = ROOT / "film"
PRIMARY = Path(subprocess.check_output(["git", "rev-parse", "--git-common-dir"], cwd=ROOT, text=True).strip()).resolve().parent
HERE = Path(__file__).resolve().parent
OUT = PRIMARY / "runs/film/v4-scenes/before-after-finale"
FONT = "/System/Library/Fonts/Helvetica.ttc"
sys.path.insert(0, str(FILM))


def call(args):
    subprocess.run([str(x) for x in args], cwd=ROOT, check=True)


def prepare(out, config, model):
    import numpy as np
    import rasterio
    from crop_city import crop
    sys.path.insert(0, str(ROOT / "tools"))
    from model3d.prep import Projector
    from model_source import verify
    call(["git", "fetch", "origin"])
    required = subprocess.check_output(["git", "rev-parse", "origin/main"], cwd=ROOT, text=True).strip()
    provenance = verify(ROOT, model, required)
    (out / "model-source.json").write_text(json.dumps(provenance, indent=2)+"\n")
    crop(model / "seattle-2080.glb", out / "wide.glb", [0, -1000], 16000)
    for source, target in [("terrain.npz", "source-terrain.npz"), ("meta.json", "source-meta.json")]:
        if not (out / target).exists():
            shutil.copyfile(OUT / target, out / target)
    terrain = dict(np.load(out / "source-terrain.npz"))
    terrain = {k: v[::4, ::4] for k, v in terrain.items() if k in ["xy", "z", "wet", "lc_tree", "flood_river_rp100", "flood_coast", "landslide", "liquefaction"]}
    meta = json.loads((out / "source-meta.json").read_text())
    project = Projector(32610, *meta["origin_lonlat"])
    lon, lat = project.inverse(terrain["xy"].reshape(-1, 2))
    with rasterio.open(ROOT / "data/toolkit/20261206T021012Z-export_grid-2dc372/grid_100m_53b88e35.tif") as grid:
        bands = list(grid.descriptions)
        candidates = [i+1 for i, n in enumerate(bands) if n == "wildfire:in_zone"]
        assert candidates, bands
        col, row = (~grid.transform) * (lon, lat)
        r, c = np.floor(row).astype(int), np.floor(col).astype(int)
        inside = (r >= 0) & (r < grid.height) & (c >= 0) & (c < grid.width)
        fire = np.zeros(len(r))
        for i in candidates:
            band = np.nan_to_num(grid.read(i), nan=0)
            fire[inside] += band[r[inside], c[inside]]
    terrain["wildfire"] = fire.reshape(terrain["z"].shape)
    terrain["z"] = np.maximum(terrain["z"], 0)
    visible = (abs(terrain["xy"][:, :, 0]) < 15800) & (abs(terrain["xy"][:, :, 1]+1000) < 15800)
    for name in ["flood_river_rp100", "flood_coast", "landslide", "liquefaction", "wildfire"]:
        terrain[name] = np.where(visible & ~terrain["wet"].astype(bool), terrain[name], 0)
    np.savez_compressed(out / "hazard-surfaces.npz", **terrain)
    (out / "hazard-surfaces.json").write_text(json.dumps({"terrain": "runs/model3d/seattle-2080/input/terrain.npz", "prepared_by": "tools/model3d/prep.py", "wildfire_grid": "data/toolkit/20261206T021012Z-export_grid-2dc372/grid_100m_53b88e35.tif", "wildfire_band": "wildfire:in_zone", "river_field": "flood_river_rp100", "display": "Downsampled and limited to model crop; authored lift/ignition, not simulated hazard interactions"}, indent=2)+"\n")
    with (model / "seattle-2080.glb").open("rb") as handle:
        digest = hashlib.file_digest(handle, "sha256").hexdigest()
    assert digest == json.loads((out / "wide.json").read_text())["source_sha256"]
    (out / "shared-model-source.json").write_text(json.dumps({"canonical_source": str(model / "seattle-2080.glb"), "sha256": digest, "existing_crops_source_sha256": digest, "byte_identical": True}, indent=2)+"\n")


def textfilter(out, text, name, size, x, y, color="white"):
    path = out / (name + ".txt")
    path.write_text(text)
    return f"drawtext=fontfile={FONT}:textfile={path}:fontsize={size}:fontcolor={color}:x={x}:y={y}"


def encode(out, name, inputs, filters, fps, seconds):
    call(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-threads", "2", *inputs,
          "-filter_complex_threads", "1", "-filter_complex", filters, "-map", "[v]", "-t", seconds,
          "-r", fps, "-c:v", "libx264", "-threads", "2", "-crf", "18", "-pix_fmt", "yuv420p",
          "-movflags", "+faststart", out / (name + ".mp4")])


def evidence(out, config):
    call(["git", "fetch", "origin"])
    revision = subprocess.check_output(["git", "rev-parse", "origin/main"], cwd=ROOT, text=True).strip()
    raw = subprocess.check_output(["git", "show", f"{revision}:results/exposure.csv"], cwd=ROOT)
    values, rows = {}, []
    for row in csv.DictReader(io.StringIO(raw.decode())):
        if row["city"] == "seattle" and row["design"] == "compact_sponge" and row["scored"] == "yes":
            for source, key in [("residents_today", "today"), ("residents_after", "after")]:
                assert math.isfinite(float(row[source])) and float(row[source]) >= 0, row
                values[row["hazard"] + "_" + key] = f"{round(float(row[source])):,}"
            rows.append(row)
    assert {r["hazard"] for r in rows} == {"flood_river", "flood_coast", "landslide", "liquefaction", "wildfire"}
    assert len(rows) == 5
    text = config["end_card_text"].format(**values)
    (out / "end-card-config.json").write_text(json.dumps({"text": text, "source": "results/exposure.csv", "revision": revision, "sha256": hashlib.sha256(raw).hexdigest(), "rows": rows}, indent=2) + "\n")
    return text


def card_only(out, config):
    """Deterministic data graphic, independent of city rendering or cloud services."""
    from PIL import Image, ImageDraw, ImageFont
    text = evidence(out, config)
    canvas = Image.new("RGB", (1920, 1080), "#051c23")
    draw = ImageDraw.Draw(canvas)
    for i, line in enumerate(text.splitlines()):
        y = 95 if i == 0 else 207 if i == 1 else 305+(i-2)*108 if i < 7 else 967
        size = 62 if i == 0 else 27 if i in [1, 7] else 43
        draw.text((110, y), line, font=ImageFont.truetype(FONT, size), fill="#8ee6d2" if i == 0 else "white")
    canvas.save(out / "end-card-data-only.png", optimize=True)


def verify_native_sources(render_dir, frames):
    """A delivery-size video receipt cannot substitute for native source pixels."""
    from PIL import Image
    for frame in range(1, frames+1):
        with Image.open(render_dir / "frames" / f"{frame:06d}.png") as image:
            if image.size != (1920, 1080):
                raise ValueError(f"Native source frame {frame} is {image.size}; no upscaling allowed")
    source_probe = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
                                                      "-show_entries", "stream=width,height", "-of", "json", render_dir / "clip.mp4"]))
    source_video = source_probe["streams"][0]
    if (source_video["width"], source_video["height"]) != (1920, 1080):
        raise ValueError("Native source video must be 1920x1080; no upscaling allowed")


def compose(out, config, render_dir):
    from PIL import Image, ImageDraw
    from model_source import digest, verify
    call(["git", "fetch", "origin"])
    required = subprocess.check_output(["git", "rev-parse", "origin/main"], cwd=ROOT, text=True).strip()
    source = json.loads((out / "model-source.json").read_text())
    current = verify(ROOT, Path(source["canonical_source"]).parent, required)
    if current["sha256"] != source["sha256"] or current["sha256"] != json.loads((out / "wide.json").read_text())["source_sha256"]:
        raise ValueError("Reprepare the current model crop; source bytes changed")
    look = json.loads((out / "look-receipt.json").read_text())
    gpu = json.loads((render_dir / "receipt.json").read_text())
    request = json.loads((render_dir / "request.json").read_text())
    if digest(out / "finale-animated.blend") not in Path(request["blend"]).parts:
        raise ValueError("GPU job did not render this exact packed scene")
    if look["verified_model"]["sha256"] != current["sha256"]:
        raise ValueError("Look setup belongs to a different model")
    seconds = config["seconds"]
    if (gpu["width"], gpu["height"]) != (1920, 1080) or gpu["samples"] < 64 or look["samples"] < 64:
        raise ValueError("Native1080 and64+completed samples are required")
    if gpu["frames"] != seconds*gpu["fps"]:
        raise ValueError("Native frame count does not match the requested scene duration")
    native = render_dir / "clip.mp4"
    first = render_dir / "frames/000001.png"
    assert native.is_file() and first.is_file()
    verify_native_sources(render_dir, gpu["frames"])
    fps = config["delivery_fps"]
    prefix = ""
    base = "setsar=1,format=yuv420p"
    title = textfilter(out, "WHAT IF THEY ARRIVE TOGETHER?", prefix+"hazard-title", 48, 80, 62)
    # All zone layers appear together; independent triggers or probabilities are not asserted.
    labels = ",".join(textfilter(out, text, prefix+f"hazard-label-{i}", 28, x, 145, color)
                      for i, (text, x, color) in enumerate([
                          ("RIVER + COAST", 80, "0x77dce8"), ("LANDSLIDE", 520, "0xe9ac73"),
                          ("LIQUEFACTION", 925, "0xd7a0ef"), ("WILDFIRE", 1400, "0xffa573")]))
    labels += "," + textfilter(out, "CITYWIDE SHAKING + HEAT / STORM", prefix+"citywide-hazards", 24, 80, 192)
    note = textfilter(out, "SIMULTANEOUS-HAZARDS ILLUSTRATION / not a joint physical simulation\nRiver: toolkit 100-year extent / other colours: mapped risk zones / ignition authored", prefix+"hazard-note", 22, 80, 985)
    filters = f"[0:v]{base},fps={fps},drawbox=x=0:y=0:w=iw:h=240:color=black@0.57:t=fill,{title},{labels},drawbox=x=0:y=980:w=iw:h=100:color=black@0.65:t=fill,{note}[v]"
    encode(out, prefix+"02-all-hazards", ["-i", native], filters, fps, seconds)
    text = evidence(out, config)
    lines = text.splitlines()
    filters = f"[0:v]{base},eq=brightness=-0.17:saturation=0.55,drawbox=x=0:y=0:w=iw:h=ih:color=0x051c23@0.85:t=fill"
    for i, line in enumerate(lines):
        y = 95 if i == 0 else 207 if i == 1 else 305 + (i-2)*108 if i < 7 else 967
        filters += "," + textfilter(out, line, prefix+f"end-line-{i}", 62 if i == 0 else 27 if i in [1,7] else 43, 110, y, "0x8ee6d2" if i == 0 else "white")
    filters += "[v]"
    encode(out, prefix+"03-end-card", ["-loop", "1", "-framerate", str(fps), "-i", first], filters, fps, seconds)
    # Review actual decoded clip frames, not a separate design mock-up.
    sheet = Image.new("RGB", (960, 620), "#071c25")
    draw = ImageDraw.Draw(sheet)
    probes = []
    for i, name in enumerate(["02-all-hazards", "03-end-card"]):
        path = out / (prefix+name+".mp4")
        probe = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path]))
        video = probe["streams"][0]
        assert len(probe["streams"]) == 1
        assert (video["width"], video["height"], video["r_frame_rate"], int(video["nb_frames"])) == (1920, 1080, "60/1", seconds*fps)
        assert abs(float(probe["format"]["duration"])-seconds) < .001
        call(["ffmpeg", "-v", "error", "-threads", "2", "-i", path, "-f", "null", "-"])
        probes.append({"file": str(path), "probe": probe})
        for j, second in enumerate([0.25, seconds-.25]):
            frame = out / (prefix+f"review-{i}-{j}.png")
            call(["ffmpeg", "-y", "-v", "error", "-threads", "2", "-ss", second, "-i", path, "-frames:v", "1", frame])
            im = Image.open(frame)
            # Two columns, two rows, preserving the entire 16:9 frame.
            im = im.resize((480, 270))
            sheet.paste(im, (i*480, j*310+35))
            draw.text((i*480+12, j*310+12), f"{name} / {second}s", fill="white")
    sheet.save(out / (prefix+"contact-sheet.jpg"), quality=92)
    (out / "delivery-receipt.json").write_text(json.dumps({"clips": probes, "end_card": json.loads((out / "end-card-config.json").read_text()), "model": json.loads((out/"wide.json").read_text()), "model_source": json.loads((out/"model-source.json").read_text()), "canonical_source_verification": json.loads((out/"shared-model-source.json").read_text()), "shared_look": look, "native_render": gpu, "native_request": request, "native_motion": "Every24fps frame independently path traced; repeated to60fps delivery without invented intermediate motion", "scope": "Finale and end card only; original transition retained in parent output", "assembled_film": False}, indent=2) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=OUT / "quality-v4")
    p.add_argument("--prepare", action="store_true")
    p.add_argument("--model-dir", type=Path)
    p.add_argument("--stills", action="store_true")
    p.add_argument("--compose", action="store_true")
    p.add_argument("--card-only", action="store_true")
    p.add_argument("--render-dir", type=Path)
    p.add_argument("--width", type=int, default=1920)
    p.add_argument("--samples", type=int, default=64)
    p.add_argument("--plates", nargs="+", choices=["on", "off"], default=["on", "off"])
    p.add_argument("--pack-only", action="store_true")
    a = p.parse_args()
    config = json.loads((HERE / "config.json").read_text())
    assert 2 <= config["seconds"] <= 6 and config["delivery_fps"] == 60
    a.out.mkdir(parents=True, exist_ok=True)
    if a.prepare:
        if not a.model_dir:
            p.error("--prepare requires the announced --model-dir and its producer receipt")
        prepare(a.out, config, a.model_dir)
    if a.stills or a.pack_only:
        call(["uv", "run", "--no-project", "--python", "3.11", "--with", "bpy==4.5.*", "python", HERE / "scene.py", "--out", a.out, "--width", a.width, "--samples", a.samples, "--plates", *a.plates, *( ["--pack-only"] if a.pack_only else [] )])
    if a.compose:
        compose(a.out, config, a.render_dir or a.out / "gpu-clip-v1")
    if a.card_only:
        card_only(a.out, config)
