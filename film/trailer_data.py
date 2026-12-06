"""Prepare immutable, source-checked local inputs for the v4 trailer (#i131).

Cell pairings are an illustrative allocation from committed marginals, not solver
ODs, household records or walking routes. No plan or model source is changed.
"""

import json
import shutil
import subprocess

import numpy as np

from render import PRIMARY, ROOT, sha

OUT = PRIMARY / "runs/film/v4-scenes"
CENTRE = np.array([1812.398, -6474.187])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    city_source = ROOT / "twin/public/data/seattle"
    source = city_source / "seattle-plan.json"
    plan = json.loads(source.read_text())
    important = ["data/styles/seattle-compact_sponge.geojson", "data/shapes/seattle-compact_sponge.geojson"]
    for name in important:
        assert sha(ROOT / name) == plan["sha256"][name], f"City model needs regeneration after a plan change: {name}"
    retained = OUT / "source"
    retained.mkdir(exist_ok=True)
    shutil.copy2(source, retained / source.name)
    shutil.copy2(ROOT / "runs/model3d/seattle-2080/input/terrain.npz", OUT / "terrain.npz")
    fields = plan["fields"]
    cells = [dict(zip(fields, row)) for row in plan["cells"]]
    origins = [
        c for c in cells
        if c["before"] > 10 and c["after"] < 0.01
        and c["measure"] == "wetland and pond chain"
        and np.linalg.norm(np.array([c["x"], c["y"]]) - CENTRE) < 650
    ]
    origins.sort(key=lambda c: (-c["before"], c["id"]))
    origins = origins[:8]
    receivers = [
        c for c in cells
        if c["kind"] == "new homes" and c["after"] - c["before"] > 30
        and np.linalg.norm(np.array([c["x"], c["y"]]) - CENTRE) < 930
    ]
    assert len(origins) >= 4 and len(receivers) >= 2
    room = {c["id"]: c["after"] - c["before"] for c in receivers}
    routes = []
    for origin in origins:
        remaining = origin["before"] - origin["after"]
        ranked = sorted(receivers, key=lambda c: np.hypot(c["x"] - origin["x"], c["y"] - origin["y"]))
        for dest in ranked:
            amount = min(remaining, room[dest["id"]])
            if amount <= 0.001:
                continue
            count = max(2, min(12, round(amount / 4)))
            routes.append({
                "origin": origin, "destination": dest, "residents_represented": round(amount, 6),
                "tokens": count, "residents_per_token": amount / count,
                "straight_line_m": round(float(np.hypot(dest["x"] - origin["x"], dest["y"] - origin["y"])), 3),
            })
            remaining -= amount
            room[dest["id"]] -= amount
            if remaining < 0.001:
                break
        assert remaining < 0.001, "Selected receiving capacity must cover the illustrated lights"
    assert min(room.values()) >= -0.001
    hero = {
        "git_base_at_prepare": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "preparer_sha256": sha(ROOT / "film/trailer_data.py"),
        "plan_id": plan["planId"], "model_id": plan["modelId"],
        "source": str(retained / source.name), "original_export": str(source), "source_sha256": sha(source),
        "terrain_sha256": sha(OUT / "terrain.npz"),
        "source_files": {name: sha(ROOT / name) for name in important},
        "centre": CENTRE.tolist(), "routes": routes,
        "interpretation": "Illustrative cell allocation from plan marginals; not exported solver ODs or household/street routes",
        "mean_distance_boundary": {
            "district_model_mean_km": plan["summary"]["meanKm"],
            "within_district_moves_count_zero": True,
            "household_500_m_claim": False,
        },
        "geometry": {name: json.loads((OUT / (name + "-wide.json")).read_text()) for name in ["before", "after"]},
    }
    (OUT / "hero.json").write_text(json.dumps(hero, indent=2) + "\n")
    # Preserve the exported five separate scored-zone outlines, with their own boundary warning.
    stress = {
        "plan_id": plan["planId"], "source_sha256": sha(source), "boundary_note": plan["boundaryNote"],
        "boundaries": plan["boundaries"],
        "population_cells": [[c["x"], c["y"], c["after"]] for c in cells if c["after"] > 0.1],
        "restored_cells": [[c["x"], c["y"]] for c in cells if c["before"] > 0 and c["after"] < 0.01],
        "interpretation": "Five separate scored hazard-zone tests; approximate reconstructed outlines, no compound simulation",
    }
    assert set(stress["boundaries"]) == {"flood_river", "flood_coast", "liquefaction", "landslide", "wildfire"}
    (OUT / "stress.json").write_text(json.dumps(stress, separators=(",", ":")) + "\n")
    manifest = city_source / "seattle-hazards.json"
    meta = json.loads(manifest.read_text())
    assert meta["planId"] == plan["planId"], "Hazard mesh must match the regenerated city"
    layer = next(h for h in meta["hazards"] if h["id"] == "river")
    assert layer["steps"][-1]["value"] == 10 and "500" in layer["steps"][-1]["label"]
    binary = city_source / meta["bin"]
    blob = binary.read_bytes()
    for path in [manifest, binary]:
        shutil.copy2(path, retained / path.name)

    def read(section):
        return np.frombuffer(blob, dtype=np.dtype(section["type"]), count=section["length"], offset=section["offset"])

    position = read(layer["mesh"]["position"]).reshape(-1, 3)
    indices = read(layer["mesh"]["index"]).reshape(-1, 3)
    tri = position[indices, :2]
    mask = (tri[:, :, 0].max(1) >= CENTRE[0] - 1150) & (tri[:, :, 0].min(1) <= CENTRE[0] + 1150)
    mask &= (tri[:, :, 1].max(1) >= CENTRE[1] - 1150) & (tri[:, :, 1].min(1) <= CENTRE[1] + 1150)
    used, remap = np.unique(indices[mask], return_inverse=True)
    offsets = read(layer["mesh"]["levels"][-1])[used]
    np.savez_compressed(OUT / "river-film.npz", position=position[used], index=remap.reshape(-1, 3), offsets=offsets, dry_below=layer["mesh"]["dryBelow"])
    (OUT / "river-film.json").write_text(json.dumps({
        "source": str(retained / binary.name), "source_sha256": sha(binary),
        "manifest_sha256": sha(manifest), "plan_sha256": sha(ROOT / "data/rehousing/seattle-plan-compact_sponge.tif"),
        "plan_id": plan["planId"], "return_period_years": 500,
        "label": "Toolkit 500-year river depth / arrival illustrated",
        "source_layer": layer["source"],
        "source_step": {key: layer["steps"][-1][key] for key in ["value", "label", "is_"]},
        "counts": "Scored residential captions come from current results; source scenario after-counts are not used",
        "vertices": len(used), "faces": int(mask.sum()),
        "interpretation": "Native exported terrain and toolkit RP500 depth; authored dry-to-final interpolation, no hydrograph, physical clock or warning validation",
    }, indent=2) + "\n")
    print(json.dumps({"routes": len(routes), "tokens": sum(r["tokens"] for r in routes), "represented_residents": sum(r["residents_represented"] for r in routes), "mean_distance_claim_used": False, "water_vertices": len(used)}, indent=2))


if __name__ == "__main__":
    main()
