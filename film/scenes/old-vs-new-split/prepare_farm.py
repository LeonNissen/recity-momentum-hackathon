"""Stage a self-contained local SCRIPT bundle; never upload or launch a paid job."""

import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--look-dir", type=Path, required=True)
    parser.add_argument("--terrain-dir", type=Path, required=True)
    parser.add_argument("--hdri", type=Path, required=True)
    parser.add_argument("--required-model-commit", required=True)
    parser.add_argument("--look-test-only", action="store_true", help="Historical source permitted for at most three test stills, never final frames")
    parser.add_argument("--seconds", type=int, default=5, choices=[5, 6])
    parser.add_argument("--volume-manifest", type=Path, help="Bind only verified current-model content-addressed Volume paths")
    args = parser.parse_args()
    source = json.loads((args.out / "model/model-source.json").read_text())
    model_commit = source["producer_model_commit"]
    assert len(args.required_model_commit) == 40 and model_commit == args.required_model_commit
    if not args.look_test_only:
        subprocess.run(["git", "diff", "--quiet", model_commit + "..origin/main", "--", "tools/model3d", "twin/future", "data/styles", "data/model3d"], cwd=ROOT, check=True)
    models = {}
    for name in ["seattle-2080.glb", "seattle-today-delta.glb"]:
        path = args.out / "model" / name
        assert digest(path) == source["files"][name]["sha256"]
        models[name] = dict(path=str(path), sha256=source["files"][name]["sha256"])
    remote = json.loads(args.volume_manifest.read_text()) if args.volume_manifest else None
    if remote:
        for name in models:
            assert remote[name]["sha256"] == models[name]["sha256"]
            assert remote[name]["model_commit"] == model_commit
            assert remote[name]["path"].startswith("/vol/assets/")
    terrain = json.loads((args.terrain_dir / "seattle-horizon.json").read_text())
    assert digest(args.terrain_dir / "seattle-horizon.npz") == terrain["npz_sha256"]
    shots = json.loads((args.out / "shots.json").read_text())
    bundle = args.out / "farm-bundle"
    bundle.mkdir(exist_ok=True)
    receipt = dict(model_commit=model_commit, models=models, jobs=[], submitted=False,
                   native_source=[1920, 1080], native_panel_crop=[480, 0, 960, 1080],
                   samples=64, fps=24, frames_per_side=24 * args.seconds, duration_seconds=args.seconds,
                   terrain=terrain, source_script_sha256=digest(HERE / "farm_scene.py"))
    for hazard in ["river", "landslide", "wildfire"]:
        assets = bundle / hazard / "assets"
        library = assets / "library"
        library.mkdir(parents=True, exist_ok=True)
        for path in [args.look_dir / "look.py", args.look_dir / "terrain.py", ROOT / "film/rough_scene.py"]:
            shutil.copy2(path, library / path.name)
        shutil.copy2(HERE / "scene.py", library / "render_scene.py")
        shutil.copy2(args.out / "grids" / f"{hazard}.npz", assets / "scene-grid.npz")
        shutil.copy2(args.terrain_dir / "seattle-horizon.npz", assets / "seattle-horizon.npz")
        shutil.copy2(args.hdri, assets / "sky.hdr")
        shutil.copy2(HERE / "farm_scene.py", bundle / hazard / "farm_scene.py")
        for side in ["today", "plan"]:
            config = dict(hazard=hazard, side=side, shot=shots[hazard], native_frames=24 * args.seconds, fps=24,
                          stage="look-test-only" if args.look_test_only else "final-candidate",
                          model_commit=model_commit, required_model_commit=model_commit,
                          models=models, look_mode="proposed" if hazard == "wildfire" else "storm")
            local = bundle / hazard / f"{side}-local.json"
            local.write_text(json.dumps(config, indent=2) + "\n")
            remote_config = {**config, "models": {name: {"path": remote[name]["path"] if remote else "UNBOUND: await current-model Volume manifest",
                                                       "sha256": value["sha256"]} for name, value in models.items()}}
            (bundle / hazard / f"{side}-remote.json").write_text(json.dumps(remote_config, indent=2) + "\n")
            receipt["jobs"].append(dict(hazard=hazard, side=side, assets=str(assets), local_config=str(local),
                                        remote_bound=bool(remote)))
    receipt["bundle_sha256"] = {str(p.relative_to(bundle)): digest(p) for p in sorted(bundle.rglob("*")) if p.is_file() and p.name != "bundle-receipt.json"}
    (bundle / "bundle-receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps({k: receipt[k] for k in ["model_commit", "submitted", "samples", "fps", "frames_per_side"]}))


if __name__ == "__main__":
    main()
