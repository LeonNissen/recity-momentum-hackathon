"""Export clickable evidence from saved Seattle inputs, without solving or exporting a model (#i206).

uv run python tools/plan_explanations.py
Rows preserve source precision; null means unknown. Hashes make stale evidence fail the gate.
District flows are never assigned to individual cells or households.
"""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

import numpy as np
import rasterio

import citybench
import designer
import heritage
import rehousing

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = Path("data/plan-explanations/seattle.json")
PLAN = "data/rehousing/seattle-plan-compact_sponge.tif"
STYLE = "data/styles/seattle-compact_sponge.geojson"
PROOF = "data/relocation-proof/"
FIELDS = ["id", "row", "col", "district", "today", "after", "kind", "measure", "held", "margin",
          "nearRail", "townDistanceM", "buildableHa", "zoneShares", "layerValues", "layerClasses"]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rows(root, name):
    with (root / PROOF / name).open() as stream:
        return list(csv.DictReader(stream))


def scalar(value):
    return float(value) if np.isfinite(value) else None


def export(root=ROOT):
    inputs = rehousing.city_inputs("seattle", root)
    index = citybench.files_by_call_id(root)
    bands, _, _, sources, _ = citybench.load_city(inputs["city"], root, index)
    shared, styles = designer.load_styles(root / "tools/styles.json")
    shared = designer.rules_of_city(shared, "seattle")
    floor_m2 = json.loads((root / "tools/energy_constants.json").read_text())["floor_m2_per_person"]["value"]["US"]
    style = designer.city_style("compact_sponge", styles["compact_sponge"], shared, floor_m2)
    with rasterio.open(root / PLAN) as src:
        if src.shape != inputs["shape"] or src.transform != inputs["profile"]["transform"]:
            raise ValueError("Saved plan and toolkit grids do not align")
        before, after = src.read(1), src.read(2)
    if not np.allclose(before[inputs["inside"]], inputs["today"], atol=1e-5, rtol=0):
        raise ValueError("Saved plan population differs from toolkit population")
    proof = json.loads((root / PROOF / "summary.json").read_text())
    if proof["plan_sha256"] != digest(root / STYLE):
        raise ValueError("Relocation proof belongs to a different style")
    for path, sha in proof["source_sha256"].items():
        if digest(root / path) != sha:
            raise ValueError(f"Relocation proof source changed: {path}")
    transform = inputs["profile"]["transform"]
    changed = {}
    for feature in json.loads((root / STYLE).read_text())["features"]:
        points = feature["geometry"]["coordinates"][0][:4]
        lon, lat = np.mean(points, axis=0)
        col, row = (~transform) * (lon, lat)
        changed[(int(row), int(col))] = feature["properties"]
    held = heritage.kept_cells(inputs, root)
    margin = rehousing.edge_margin(inputs, int(shared["margin_cells"]))
    homes = np.add.reduce([inputs["homes_ha_by_class"][c] for c in shared["receiving_classes"]])
    hazards = list(citybench.ZONE_BANDS)
    class_names = {h: [b for b in bands if b.startswith(h + ":") and not b.endswith(":in_zone")]
                   for h in hazards}
    band_sources = {}
    for call in inputs["city"]["grids"]:
        path = index[call]["files"][0]["path"]
        with rasterio.open(root / path) as src:
            for band in src.descriptions:
                band_sources.setdefault(band, {"path": path, "callId": call})
    source_paths = set(inputs["sources"] + sources + [PLAN, STYLE, "tools/styles.json", "tools/rehousing.py",
        "tools/citybench.py", "tools/designer.py", "tools/heritage.py", "tools/plan_explanations.py",
        "tools/energy_constants.json", "data/heritage/seattle-districts.geojson", "data/design/seattle/compact_sponge.json",
        "data/styles/seattle.json", "results/exposure.csv", PROOF + "summary.json", PROOF + "od.csv",
        PROOF + "receiving.csv", PROOF + "freed-cells.csv"])
    data = []
    for i, (row, col) in enumerate(zip(*np.nonzero(inputs["inside"]))):
        p = changed.get((row, col), {})
        shares = [scalar(bands[citybench.ZONE_BANDS[h]][row, col]) for h in hazards]
        values = [scalar(bands[h][row, col]) if h in bands else None for h in hazards]
        classes = [[scalar(bands[b][row, col]) for b in class_names[h]] for h in hazards]
        data.append([f"r{row}c{col}", int(row), int(col), int(inputs["blocks"][i]),
                     scalar(before[row, col]), scalar(after[row, col]), p.get("kind", "kept"), p.get("measure", ""),
                     bool(held[i]) if held is not None else False, bool(margin[i]), bool(inputs["near_rail"][i]),
                     scalar(inputs["to_settled_m"][i]), scalar(homes[i]), shares, values, classes])
    receiving = {f"r{r['row']}c{r['col']}": {k: float(r[k]) for k in
        ("residents_today", "residents_after", "eight_storey_capacity_m2", "floor_area_needed_m2")}
        for r in rows(root, "receiving.csv")}
    by_id = {r[0]: dict(zip(FIELDS, r)) for r in data}
    for cell_id, r in receiving.items():
        if not np.isclose(by_id[cell_id]["after"], r["residents_after"], atol=1e-4, rtol=1e-7):
            raise ValueError(f"Saved raster differs from audited receiving cell {cell_id}")
    flows = [{k: int(r[k]) if k.endswith("district") else float(r[k]) for k in
              ("origin_district", "destination_district", "residents", "solver_distance_km")}
             for r in rows(root, "od.csv")]
    restored = {f"r{r['row']}c{r['col']}": {k: r[k] for k in ("classification", "blockers", "historic_retained")}
                for r in rows(root, "freed-cells.csv")}
    return {"schema": 1, "city": "seattle", "style": "compact_sponge", "planSha256": proof["plan_sha256"],
        "sources": {p: digest(root / p) for p in sorted(source_paths)}, "bandSources": band_sources,
        "transform": list(transform)[:6], "shape": list(inputs["shape"]), "fields": FIELDS, "hazards": hazards,
        "classBands": class_names, "cells": data, "flows": flows, "receiving": receiving, "restored": restored,
        "rules": {"maxFloors": style["max_floors"], "edgeM": shared["edge_m"], "marginCells": shared["margin_cells"],
                  "railReachM": rehousing.RAIL_REACH_M, "emptyHazardZones": style["empty_hazard_zones"],
                  "cap": style["cap"], "greenReserve": style["green_reserve"]}}


def main():
    data = export()
    (ROOT / OUTPUT).write_text(json.dumps(data, separators=(",", ":"), allow_nan=False) + "\n")
    print(f"{OUTPUT}: {len(data['cells'])} cells, {len(data['flows'])} district flows, {len(data['sources'])} hashed sources")


if __name__ == "__main__":
    main()
