"""Preserve the previous shown plan and compare generated outputs for #i134.

Snapshot is a named immutable git archive, not an alternate shown-plan pointer.
No solver or result values are edited by this tool.
"""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tarfile

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "data/variants/seattle-before-zero-built-up"
ARCHIVE = FOLDER / "plan.tar.gz"
SCOPES = ("data/styles/seattle", "data/shapes/seattle", "data/rehousing/seattle", "data/landcarbon/",
          "data/design/seattle/", "data/scorecard/seattle", "data/siting/seattle", "data/phasing/seattle",
          "data/hazards/seattle/", "data/exposure/seattle", "data/compound/seattle", "data/escape/seattle",
          "data/heritage/seattle", "data/smart-capacity/", "data/calls/", "results/", "docs/design/seattle/")


def snapshot(commit):
    FOLDER.mkdir(parents=True, exist_ok=True)
    if ARCHIVE.exists():
        raise ValueError("Named prior variant already exists; never overwrite it")
    paths = subprocess.check_output(["git", "ls-tree", "-r", "--name-only", commit], cwd=ROOT, text=True).splitlines()
    paths = [p for p in paths if p.startswith(SCOPES) or p in ("README.md", "tools/styles.json")]
    with ARCHIVE.open("wb") as stream:
        subprocess.run(["git", "archive", "--format=tar.gz", commit, "--", *paths], cwd=ROOT, stdout=stream, check=True)
    manifest = {"name": "Seattle shown plan before zero-zone built-up-only adoption", "git_commit": commit,
                "archive": str(ARCHIVE.relative_to(ROOT)), "sha256": hashlib.sha256(ARCHIVE.read_bytes()).hexdigest(),
                "files": paths, "saved_shapes_ref": "100a3899a9ca918e"}
    (FOLDER / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    print(f"Preserved {len(paths)} files, {ARCHIVE.stat().st_size} bytes: {manifest['sha256']}")


def read_before(path):
    with tarfile.open(ARCHIVE) as archive:
        return archive.extractfile(path).read().decode()


def snapshot_physical(reference):
    commit = subprocess.check_output(["git", "rev-parse", reference], cwd=ROOT, text=True).strip()
    target = FOLDER / "physical-before-adoption.tar.gz"
    if target.exists():
        raise ValueError("Physical baseline already preserved; never overwrite")
    paths = subprocess.check_output(["git", "ls-tree", "-r", "--name-only", commit], cwd=ROOT, text=True).splitlines()
    paths = [p for p in paths if p.startswith(("data/hazards/seattle/physical", "data/calls/")) or p in
             ("tools/hazards/physical_flood.py", "tools/hazards/shallow_water.py", "tools/hazards/sponge.py",
              "docs/research/seattle-simulations.md")]
    with target.open("wb") as stream:
        subprocess.run(["git", "archive", "--format=tar.gz", commit, "--", *paths], cwd=ROOT, stdout=stream, check=True)
    manifest = {"commit": commit, "archive": str(target.relative_to(ROOT)), "files": paths,
                "sha256": hashlib.sha256(target.read_bytes()).hexdigest(), "bytes": target.stat().st_size,
                "note": "Physical scenarios arrived during #i134 integration; preserve their pre-adoption run and real receipts before replaying current plan"}
    (FOLDER / "physical-manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    print(f"Preserved physical baseline: {len(paths)} files, {target.stat().st_size} bytes")


def comparison():
    before_rows = list(csv.DictReader(io.StringIO(read_before("results/exposure.csv"))))
    after_rows = list(csv.DictReader((ROOT / "results/exposure.csv").open()))
    before = json.loads(read_before("data/styles/seattle.json"))
    after = json.loads((ROOT / "data/styles/seattle.json").read_text())
    def pick(data):
        return next(d for d in data["designs"] if d["design"] == "compact_sponge")
    old, new = pick(before), pick(after)
    oldland = json.loads(read_before("data/landcarbon/seattle.json"))["styles"]["compact_sponge"]
    newland = json.loads((ROOT / "data/landcarbon/seattle.json").read_text())["styles"]["compact_sponge"]
    rows = []
    for b in before_rows:
        if b["scored"] != "yes":
            continue
        a = next(a for a in after_rows if a["hazard"] == b["hazard"])
        rows.append({"hazard": b["hazard"], **{f"{field}_{when}": float(row[field]) for field in
                     ("residents_today", "residents_after", "buildings_today", "buildings_after", "built_m2_after")
                     for when, row in (("before", b), ("after", a))}})
    costs = {"movers": (old["moved"], new["moved"]), "receiving_ground_ha": (old["style"]["receiving_ha"], new["style"]["receiving_ha"]),
             "receiving_cells": (old["style"]["receiving_cells"], new["style"]["receiving_cells"]),
             "floors_median": (old["style"]["floors_median"], new["style"]["floors_median"]),
             "floors_max": (old["style"]["floors_max"], new["style"]["floors_max"]),
             "mean_move_km": (old["mean_move_km"], new["mean_move_km"]),
             "biomass_t_c": (oldland["biomass"]["after_mgc"], newland["biomass"]["after_mgc"]),
             "grass_crop_built_ha": (oldland["biomass"]["open_ground_built_on_ha"], newland["biomass"]["open_ground_built_on_ha"])}
    result = {"decision": "Felix, 6 December 01:20 PT", "before_variant": str(FOLDER.relative_to(ROOT)),
              "hazards": rows, "costs": costs}
    folder = ROOT / "data/plan-revision"
    folder.mkdir(exist_ok=True)
    (folder / "seattle.json").write_text(json.dumps(result, indent=1) + "\n")
    lines = ["| Hazard | Residents today | Previous plan | Revised plan | Buildings today | Previous plan | Revised plan |",
             "|---|---:|---:|---:|---:|---:|---:|"]
    for row in rows:
        fields = ("residents_today_before", "residents_after_before", "residents_after_after",
                  "buildings_today_before", "buildings_after_before", "buildings_after_after")
        lines.append("| " + row["hazard"] + " | " + " | ".join(f"{row[f]:,.1f}" for f in fields) + " |")
    lines += ["", "| Cost / property | Previous plan | Revised plan | Change |", "|---|---:|---:|---:|"]
    for name, (b, a) in costs.items():
        digits = 3 if name == "mean_move_km" else 1
        lines.append(f"| {name} | {b:,.{digits}f} | {a:,.{digits}f} | {a-b:+,.{digits}f} |")
    text = "\n".join(lines) + "\n"
    (folder / "seattle-table.md").write_text(text)
    import calllog

    units = {"movers": "residents", "receiving_ground_ha": "ha", "receiving_cells": "cells", "floors_median": "floors",
             "floors_max": "floors", "mean_move_km": "km", "biomass_t_c": "t C", "grass_crop_built_ha": "ha"}
    numbers = [(f"seattle.plan_revision.{name}.{when}", json.dumps(value), units[name])
               for name, values in costs.items() for when, value in zip(("before", "after"), values)]
    calllog.make_own_record(ROOT, "tools/plan_revision.py: compare archived previous shown-plan files with regenerated "
                           "exposure/styles/land-carbon outputs; no solver values edited", [str(ARCHIVE.relative_to(ROOT)),
                           "results/exposure.csv", "data/styles/seattle.json", "data/landcarbon/seattle.json",
                           "data/plan-revision/seattle.json", "tools/plan_revision.py"], numbers, "Codex: adopt revised plan")
    print(text)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", help="immutable baseline git commit to preserve before regeneration")
    parser.add_argument("--snapshot-physical", help="preserve physical scenarios that arrived during integration")
    args = parser.parse_args()
    if args.snapshot:
        snapshot(args.snapshot)
    elif args.snapshot_physical:
        snapshot_physical(args.snapshot_physical)
    else:
        comparison()
