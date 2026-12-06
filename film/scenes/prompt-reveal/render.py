"""Reuse the film crop/Cycles pipeline; render only the prompt-reveal scene."""

import argparse
import hashlib
import json
import shutil
import struct
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILM = HERE.parents[1]
ROOT = FILM.parent
sys.path.insert(0, str(FILM))
from crop_city import crop  # noqa: E402


def metadata(path):
    with path.open("rb") as stream:
        magic, version, length = struct.unpack("<III", stream.read(12))
        assert magic == 0x46546C67 and version == 2 and length == path.stat().st_size, path
        size, kind = struct.unpack("<II", stream.read(8))
        assert kind == 0x4E4F534A
        return json.loads(stream.read(size))["extras"]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, required=True, help="Fresh current-model seattle-2080-film.glb")
    p.add_argument("--today", type=Path, required=True, help="Matching seattle-today-delta.glb")
    p.add_argument("--camera", type=Path, default=HERE / "camera.json")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--prepare-only", action="store_true", help="Prepare verified crop layers for the quality renderer")
    p.add_argument("--look-root", type=Path, default=FILM / "modal_render")
    p.add_argument("--terrain", type=Path)
    p.add_argument("--hdri", type=Path)
    p.add_argument("--model-commit")
    p.add_argument("--required-commit")
    p.add_argument("--width", type=int, default=2560)
    p.add_argument("--samples", type=int, default=64)
    p.add_argument("--pack-blends", action="store_true")
    p.add_argument("--pack-only", action="store_true", help="Prepare both packed plates without rendering")
    args = p.parse_args()
    if not args.prepare_only:
        assert args.terrain and args.hdri and args.model_commit and args.required_commit
        assert args.width >= 1920 and args.samples >= 64, "Felix's minimum quality floor"
    proposed_meta, today_meta = metadata(args.source), metadata(args.today)
    ring = args.source.with_name("seattle-ring-city.glb")
    ring_meta = metadata(ring)
    assert proposed_meta["modelId"] == today_meta["modelId"], (
        "Current city and Today delta must be from one completed export"
    )
    assert proposed_meta["planId"] == today_meta["planId"]
    assert proposed_meta["modelId"] == ring_meta["modelId"]
    source_checks = [
        {"path": name, "match": hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == expected}
        for name, expected in proposed_meta["sha256"].items()
    ]
    assert source_checks and all(item["match"] for item in source_checks), source_checks
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "model-provenance.json").write_text(
        json.dumps(
            {
                "modelId": proposed_meta["modelId"],
                "planId": proposed_meta["planId"],
                "source": str(args.source),
                "today": str(args.today),
                "ring": str(ring),
                "sha256": proposed_meta.get("sha256", {}),
                "origin_utm": proposed_meta["originUTM"],
                "source_checks": source_checks,
                "renderer_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                "model_commit": args.model_commit,
                "required_commit": args.required_commit,
            },
            indent=2,
        )
        + "\n"
    )
    config = json.loads(args.camera.read_text())
    (args.out / "camera.json").write_text(json.dumps(config, indent=2) + "\n")
    target = args.out / "city-crop.glb"
    crop(args.source, target, config["crop_centre"], config["crop_radius"])
    today = args.out / "today-crop.glb"
    crop(args.today, today, config["crop_centre"], config["crop_radius"])
    crop(ring, args.out / "ring-crop.glb", config["crop_centre"], config["crop_radius"])
    if args.prepare_only:
        return
    # Keep the shared implementation immutable across the two long plate jobs.
    look_root = args.out / "look-snapshot"
    look_root.mkdir(exist_ok=True)
    for name in ("look.py", "terrain.py"):
        shutil.copy2(args.look_root / name, look_root / name)
    plates = args.out / "plates"
    receipts = {}
    for phase in ("today", "plan"):
        with (args.out / f"{phase}-render.log").open("w") as log:
            blend = ["--save-blend", str(args.out / f"{phase}.blend")] if args.pack_blends or args.pack_only else []
            if args.pack_only:
                blend += ["--pack-only"]
            subprocess.run(
                [
                    "uv",
                    "run",
                    "--no-project",
                    "--python",
                    "3.11",
                    "--with",
                    "bpy==4.5.*",
                    "python",
                    str(HERE / "quality.py"),
                    "--inputs",
                    str(args.out),
                    "--phase",
                    phase,
                    "--look-root",
                    str(look_root),
                    "--terrain",
                    str(args.terrain),
                    "--hdri",
                    str(args.hdri),
                    "--model-commit",
                    args.model_commit,
                    "--required-commit",
                    args.required_commit,
                    "--out",
                    str(plates),
                    "--width",
                    str(args.width),
                    "--samples",
                    str(args.samples),
                ]
                + blend,
                stdout=log,
                stderr=subprocess.STDOUT,
                check=True,
            )
        receipts[phase] = json.loads((plates / f"{phase}-receipt.json").read_text())
    if args.pack_only:
        (args.out / "packed-scenes.json").write_text(json.dumps(receipts, indent=2) + "\n")
        return
    (plates / "stills-receipt.json").write_text(
        json.dumps(
            {
                "width": args.width,
                "samples": args.samples,
                "camera": config,
                "threads": 2,
                "phase_receipts": receipts,
                "seconds": {phase: r["render_seconds"] for phase, r in receipts.items()},
            },
            indent=2,
        )
        + "\n"
    )
    subprocess.run(
        [
            "uv",
            "run",
            "--no-project",
            "--with",
            "pillow",
            "--with",
            "numpy",
            "python",
            str(HERE / "compose.py"),
            "--stills",
            str(plates),
            "--out",
            str(args.out),
            "--width",
            "1920",
            "--name",
            "prompt-reveal",
        ],
        check=True,
    )


if __name__ == "__main__":
    main()
