"""Assemble the three requested real-scene replacements, preserving the v2 delivery."""

import argparse
import json
import subprocess
from pathlib import Path

from render import PRIMARY, ROOT, SKILL, sha
from render_v2 import prepare


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, default=PRIMARY / "runs/film/v2-source-clips")
    p.add_argument("--frames", type=Path, default=PRIMARY / "runs/film/v3-edit-inputs")
    p.add_argument("--edit", type=Path, default=ROOT / "film/edit-v3.json")
    p.add_argument("--out", type=Path, default=PRIMARY / "runs/film")
    p.add_argument("--demoreel", type=Path, default=SKILL)
    args = p.parse_args()
    args.frames.mkdir(parents=True, exist_ok=True)
    for name in ["night", "connected", "evacuation", "morning", "storm", "park", "aftermath", "landslide"]:
        source = (
            PRIMARY / "runs/film/v2-frames-review" / name
            if name in ["night", "connected", "evacuation"]
            else PRIMARY / "runs/film/v3-morning-grounded" / name
            if name == "morning"
            else PRIMARY / "runs/film/v3-slope-final" / name
            if name == "landslide"
            else PRIMARY / "runs/film/v3-frames" / name
        )
        link = args.frames / name
        if link.exists():
            assert link.resolve() == source.resolve(), f"Unexpected input at {link}"
        else:
            link.symlink_to(source, target_is_directory=True)
    v2 = args.out / "seattle-60s-v2-rough.mp4"
    before = sha(v2)
    prepare(args)
    assert sha(v2) == before, "v2 delivery changed"
    name = json.loads(args.edit.read_text())["name"]
    receipt = args.out / (name + "-receipt.json")
    data = json.loads(receipt.read_text())
    data.pop("ghost_input_sha256", None)
    data["previous_v2_sha256"] = before
    data["asset_manifest_sha256"] = sha(ROOT / "film/assets-manifest.json")
    data["asset_manifest"] = json.loads((ROOT / "film/assets-manifest.json").read_text())
    data["actual_scene_crops"] = {
        p.name: json.loads(p.read_text()) for p in (PRIMARY / "runs/film/v3-scenes").glob("*.json")
    }
    data["actual_scene_inputs"] = {
        p: sha(PRIMARY / "runs/model3d/seattle-2080/input" / p)
        for p in ["terrain.npz", "buildings.npz", "trees.npz", "redesign.npz", "flood_wave.npz"]
    }
    data["source_commit"] = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    data["render_scripts_sha256"] = {p.name: sha(p) for p in sorted((ROOT / "film").glob("*.py"))}
    data["edit_sha256"] = sha(args.edit)
    data["quality_boundary"] = (
        "Actual Seattle park/bluff geometry; local illustrative sunrise scene with stylised backpacked characters; water arrival and landslide failure are not physics validation"
    )
    receipt.write_text(json.dumps(data, indent=2) + "\n")
    print("Preserved v2:", before, flush=True)


if __name__ == "__main__":
    main()
