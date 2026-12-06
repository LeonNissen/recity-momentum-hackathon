"""Stage the transformation trailer's native frames and use the original demoreel builder."""

import argparse
import json
import shutil
import struct
import subprocess
import time
from pathlib import Path

from render import PRIMARY, ROOT, SKILL, run, sha
from render_v2 import prepare


def staged_frames(destination, sources):
    destination.mkdir(parents=True, exist_ok=True)
    provenance, frames = {}, []
    for index, (folder, native) in enumerate(sources, 1):
        actual = folder / f"{native:04d}.png"
        assert actual.exists(), actual
        link = destination / f"{index:04d}.png"
        if link.is_symlink():
            assert link.resolve() == actual.resolve(), link
        else:
            assert not link.exists(), link
            link.symlink_to(actual)
        key = str(folder)
        if key not in provenance:
            provenance[key] = json.loads((folder / "timings.json").read_text())
        frames.append({"frame": index, "source_folder": key, "native_frame": native})
    (destination / "timings.json").write_text(json.dumps({"fps": 8, "frames": frames, "source_sequences": provenance}, indent=2) + "\n")


def bookend_city_frames(frames, source, park):
    # Image2 filter reinitialisation at a resolution change resets trim/setpts.
    # Match the park's native dimensions before joining the two image sequences.
    with (park / "0017.png").open("rb") as handle:
        header = handle.read(24)
    assert header[:8] == b"\x89PNG\r\n\x1a\n"
    width, height = struct.unpack(">II", header[16:24])
    out = frames / "bookend-city-source"
    out.mkdir()
    started = time.monotonic()
    run(["ffmpeg", "-v", "error", "-threads", "4", "-framerate", "8", "-i", source / "%04d.png", "-frames:v", "8", "-vf", f"scale={width}:{height}:flags=lanczos", out / "%04d.png"])
    metadata = {"fps": 8, "frames": [{"frame": i} for i in range(1, 9)], "operation": "Lanczos normalization to park-native dimensions before sequencing", "width": width, "height": height, "wall_seconds": time.monotonic() - started, "source_sequence": json.loads((source / "timings.json").read_text())}
    (out / "timings.json").write_text(json.dumps(metadata, indent=2) + "\n")
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, default=PRIMARY / "runs/film/v2-source-clips")
    p.add_argument("--frames", type=Path, help="Fresh frame-staging folder; default is timestamped under runs/film")
    p.add_argument("--edit", type=Path, default=ROOT / "film/edit-v4.json")
    p.add_argument("--out", type=Path, default=PRIMARY / "runs/film")
    p.add_argument("--demoreel", type=Path, default=SKILL)
    args = p.parse_args()
    if args.frames is None:
        args.frames = args.out / ("v4-edit-" + time.strftime("%Y%m%d-%H%M%S"))
    args.frames.mkdir(parents=True, exist_ok=False)
    film = PRIMARY / "runs/film"
    hero = json.loads((film / "v4-scenes/hero.json").read_text())
    assert all(sha(ROOT / name) == value for name, value in hero["source_files"].items()), "Plan changed: prepare matching city geometry and evidence first"
    river = json.loads((film / "v4-scenes/river-film.json").read_text())
    assert river["plan_sha256"] == sha(ROOT / "data/rehousing/seattle-plan-compact_sponge.tif")
    normalized_city = bookend_city_frames(args.frames, film / "v4-frames/aftermath", film / "v3-morning-grounded/morning")
    specs = {
        "night": [(film / "v2-frames-review/night", f) for f in range(5, 29)],
        "morning": [(film / "v3-morning-grounded/morning", f) for f in range(1, 41)],
        "cameo": [(film / "v2-frames-review/connected", f) for f in range(1, 17)]
        + [(film / "v2-frames-review/evacuation", f) for f in range(1, 25)],
        "transformation": [(film / "v4-frames/transformation", f) for f in range(1, 97)],
        "storm": [(film / "v4-frames/storm", f) for f in range(1, 25)],
        "river": [(film / "v4-frames/river", f) for f in range(1, 33)],
        "landslide": [(film / "v3-slope-final/landslide", 1 + round(i * 63 / 47)) for i in range(48)],
        "stress": [(film / "v4-frames/stress", f) for f in range(1, 41)],
        "aftermath": [(normalized_city, f) for f in range(1, 9)]
        + [(film / "v3-morning-grounded/morning", f) for f in range(17, 41)],
    }
    assert sum(map(len, specs.values())) == 376
    preserved = {name: sha(film / name) for name in ["seattle-60s-v1.mp4", "seattle-60s-v2-rough.mp4", "seattle-60s-v3-rough.mp4"]}
    for name, sequence in specs.items():
        staged_frames(args.frames / name, sequence)
    prepare(args)
    assert all(sha(film / name) == value for name, value in preserved.items())
    name = json.loads(args.edit.read_text())["name"]
    path = args.out / (name + "-receipt.json")
    receipt = json.loads(path.read_text())
    receipt.pop("ghost_input_sha256", None)
    # Keep a tracked forecast plot independently of the temporary worktree.
    retained = args.out / "v4-source-clips"
    retained.mkdir(exist_ok=True)
    for source in list(receipt["sources"]):
        if source.startswith(str(ROOT)) and source.endswith(".png"):
            dst = retained / Path(source).name
            shutil.copy2(source, dst)
            entry = receipt["sources"].pop(source)
            assert sha(dst) == entry["sha256"]
            entry["original_assembly_path"] = source
            receipt["sources"][str(dst)] = entry
    receipt.update({
        "previous_deliveries_sha256": preserved, "transformation": hero,
        "river_map": river, "asset_manifest_sha256": sha(ROOT / "film/assets-manifest.json"),
        "source_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "render_scripts_sha256": {p.name: sha(p) for p in sorted((ROOT / "film").glob("*.py"))},
        "stress_source": {"sha256": sha(film / "v4-scenes/stress.json"), "interpretation": "Five separate mapped-zone tests, approximate reconstructed outlines, no compound solver"},
        "advice": {
            "adopted": ["one urban transformation", "moving resident lights and mapped blue-green restoration", "five-second response cameo", "few beauty shots", "separate worst-zone reveal", "warm park-cast bookend, not documentary recovery footage", "The Earth gets room. Seattle stays home."],
            "not_used": ["unqualified 500 m household-move title: district mean counts within-district moves as zero", "Autocity and U-Net detail: no screen time", "all hazards as one validated compound event", "everything solved or zero residual exposure"],
        },
    })
    path.write_text(json.dumps(receipt, indent=2) + "\n")
    print("Preserved v1/v2/v3; native input frames:", sum(map(len, specs.values())), flush=True)


if __name__ == "__main__":
    main()
