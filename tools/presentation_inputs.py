"""Current analytical caption inputs for the model/film owner; never edit their shot assets (#i134)."""
import csv
import hashlib
import json
from pathlib import Path

import calllog

ROOT = Path(__file__).resolve().parents[1]


def main():
    with (ROOT / "results/exposure.csv").open() as stream:
        exposure = {r["hazard"]: r for r in csv.DictReader(stream)}
    with (ROOT / "data/phasing/seattle.csv").open() as stream:
        year10 = next(r for r in csv.DictReader(stream) if r["year"] == "2036")
    land = json.loads((ROOT / "data/landcarbon/seattle.json").read_text())["styles"]["compact_sponge"]
    after = float(exposure["landslide"]["residents_after"])
    reduction = round(100 * (1 - after / float(exposure["landslide"]["residents_today"])))
    folder = ROOT / "data/presentation"
    folder.mkdir(exist_ok=True)
    manifest = {"status": "owner review pending", "owners": {"pitch": "Codex: three-act pitch fly-through", "film": "Codex: film rough cut v2", "real_3d_model": "Florian"},
                "rule": "Original shot assets unchanged; copies preserve every source byte. Current analytical values are context for the owners. The dynamic pitch scoreboard reads committed results; owners review the rebuilt model and labels against this plan.",
                "current_plan_sha256": hashlib.sha256((ROOT / "data/styles/seattle-compact_sponge.geojson").read_bytes()).hexdigest(), "files": {}}
    for kind in ("pitch", "film"):
        source = ROOT / f"twin/shots/seattle-{kind}-2080.json"
        destination = folder / source.name
        destination.write_bytes(source.read_bytes())
        manifest["files"][kind] = {"source": str(source.relative_to(ROOT)), "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                                    "review_copy": str(destination.relative_to(ROOT))}
    numbers = [("landslide_residents", after, "residents"), ("landslide_reduction", reduction, "%"),
               ("year10_moved", float(year10["moved_cumulative"]), "residents"), ("freed_ha", land["emptied"]["freed_built_ha"], "ha")]
    manifest["plan_numbers"] = {key: value for key, value, _ in numbers}
    manifest_path = folder / "seattle-caption-inputs.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    calllog.make_own_record(ROOT, "tools/presentation_inputs.py: current analytical presentation context and byte-identical owner review copies; original assets unchanged",
        ["results/exposure.csv", "data/phasing/seattle.csv", "data/landcarbon/seattle.json", "data/styles/seattle-compact_sponge.geojson",
         "tools/presentation_inputs.py", *[f["source"] for f in manifest["files"].values()],
         *[f["review_copy"] for f in manifest["files"].values()], str(manifest_path.relative_to(ROOT))],
        [(f"seattle.caption_inputs.{key}", json.dumps(value), unit) for key, value, unit in numbers], "Codex: adopt revised plan")
    print(manifest["status"])


if __name__ == "__main__":
    main()
