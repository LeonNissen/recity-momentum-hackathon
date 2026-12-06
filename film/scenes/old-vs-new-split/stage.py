"""Copy and validate an existing shared export + tracked hazard inputs; no render/export/cloud call."""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

from views import digest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-export", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists() and any(args.out.iterdir()):
        raise FileExistsError("Choose a fresh staging folder")
    model = args.out / "model"
    model.mkdir(parents=True, exist_ok=True)
    source = json.loads((args.source_export / "model-source.json").read_text())
    producer = source["producer_model_commit"]
    subprocess.run(["git", "diff", "--quiet", producer + "..origin/main", "--", "tools/model3d", "twin/future", "data/styles", "data/model3d"], cwd=ROOT, check=True)
    for name in ["seattle-2080.glb", "seattle-today-delta.glb"]:
        path = args.source_export / name
        assert digest(path) == source["files"][name]["sha256"]
        shutil.copy2(path, model / name)
    for name in ["seattle-plan.json", "model-source.json"]:
        shutil.copy2(args.source_export / name, model / name)
    plan = digest(ROOT / "data/rehousing/seattle-plan-compact_sponge.tif")
    simulations = args.out / "simulations"
    simulations.mkdir()
    for name in ["physical_river", "wildfire_spread"]:
        base = ROOT / "data/hazards/seattle"
        manifest = json.loads((base / f"{name}.json").read_text())
        assert manifest["inputs"]["plan_sha256"] == plan
        for suffix in [".npz", ".json"]:
            shutil.copy2(base / (name + suffix), simulations / (name + suffix))
    base = ROOT / "data/hazards/seattle"
    manifest = json.loads((base / "landslide_runout.json").read_text())
    assert manifest["inputs"]["plan_sha256"] == plan
    runout = args.out / "runout-source"
    (runout / "landslide").mkdir(parents=True)
    stack = base / manifest["state_stack"]["file"]
    shutil.copy2(stack, runout / "landslide" / stack.name)
    shutil.copy2(base / "landslide_runout.json", runout / "landslide_runout.json")
    (runout / "delivery.json").write_text(json.dumps(dict(source_kind="tracked repository output, not a new simulation",
        repository_commit=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        plan_sha256=plan, manifest_sha256=digest(runout / "landslide_runout.json"),
        state_stacks={stack.name: digest(stack)}), indent=2) + "\n")
    for script, options in [("views.py", ["--hazards", "river,wildfire"]),
                            ("landslide.py", ["--source", str(runout)])]:
        subprocess.run([sys.executable, str(HERE / script), "--out", str(args.out), "--no-crops", *options], cwd=ROOT, check=True)
    print(json.dumps(dict(model_commit=producer, plan_sha256=plan, output=str(args.out), rendered=False)))


if __name__ == "__main__":
    main()
