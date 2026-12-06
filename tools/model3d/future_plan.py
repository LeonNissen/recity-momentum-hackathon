"""Join the whole-city shapes, design interventions and today's population on their native grid."""

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import heritage  # noqa: E402
import rehousing  # noqa: E402
import shapes  # noqa: E402

STYLE = "compact_sponge"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read_plan(project, root=ROOT, city="seattle", style=STYLE):
    """`city`: seattle or a city of data/autocity/. Only Seattle must have historic districts (tools/heritage.py)."""
    inputs = rehousing.city_inputs(city, root)
    transform = inputs["profile"]["transform"]
    held = heritage.kept_cells(inputs, root)
    require(held is not None or city != "seattle", "Seattle heritage mask missing")
    if held is None:
        held = np.zeros(len(inputs["today"]), bool)

    def read(path):
        return json.loads((root / "data" / path).read_text())

    designs = read(f"styles/{city}.json")
    rules = designs.get("styles", {}).get(style, {})
    score = next(d for d in designs["designs"] if d["design"] == style)
    final = {}
    for ft in read(f"shapes/{city}-{style}.geojson")["features"]:
        key = shapes.cell_of_ring(transform, ft["geometry"]["coordinates"][0])
        require(key == ft["id"] and key not in final, f"Misaligned or duplicate shape {key}")
        final[key] = ft["properties"]
    changes = {}
    for ft in read(f"styles/{city}-{style}.geojson")["features"]:
        key = shapes.cell_of_ring(transform, ft["geometry"]["coordinates"][0])
        require(key not in changes, f"Duplicate intervention {key}")
        changes[key] = ft["properties"]

    rows, cols = np.nonzero(inputs["inside"])
    lon, lat = transform @ (cols + 0.5, rows + 0.5)
    centres = project(lon, lat)
    east = project(lon + transform.a / 2, lat) - project(lon - transform.a / 2, lat)
    north = project(lon, lat - transform.e / 2) - project(lon, lat + transform.e / 2)
    width, depth = np.linalg.norm(east, axis=1), np.linalg.norm(north, axis=1)
    angles = np.arctan2(east[:, 1], east[:, 0])
    cells, changed = [], []
    for i, (r, c) in enumerate(zip(rows, cols)):
        key = shapes.cell_id(r, c)
        p, action = final.pop(key, {}), changes.pop(key, {})
        before, after = float(inputs["today"][i]), p.get("residents", 0.0)
        if p:
            require(abs(p["residents_today"] - before) < 0.001, f"Stale baseline at {key}")
        if held[i]:
            # Decision of 5 December: the buildings of a historic district stay and take no new homes; residents in a zone may leave.
            require(not action and after <= before + 0.001, f"Historic district changed at {key}")
        homes = p.get("kind") == "new homes"
        grassland = bool(rules.get("exclude_grassland") and inputs["grassland"][i])
        require(not (grassland and (homes or after > before + 0.001)), f"New housing on grassland at {key}")
        if rules.get("empty_hazard_zones") and after > 0:
            require(all(s[i] == 0 for s in inputs["shares"].values()), f"Occupied hazard cell {key}")
        require(homes == (action.get("kind") == "new homes"), f"Housing mismatch at {key}")
        if action:
            require(
                abs(action["residents"] - after) < 0.051 and abs(action["residents_today"] - before) < 0.051,
                f"Population mismatch at {key}",
            )
            if homes:
                require(
                    p["floors"] == action["floors"]
                    and action["height_m"] == 3 * p["floors"]
                    # The designer caps the footprint at the cell's true area; the UTM width x depth drawn here
                    # runs up to ~0.1% short of it (5.8 m2 on a San Francisco cell), so compare with the true area.
                    and 0 < p["built_m2"] <= inputs["area_ha"][i] * 10_000 + 0.1,
                    f"Invalid home dimensions at {key}",
                )
            else:
                # The designer gives a cell back once half its built surface is freed, so a few restored cells keep residents.
                require(after < before and action["measure"], f"Restoration conflicts with occupied cell {key}")
        cell = dict(
            id=key,
            x=centres[i, 0],
            y=centres[i, 1],
            width=width[i],
            depth=depth[i],
            angle=angles[i],
            before=before,
            after=after,
            built=p.get("built_m2", 0.0),
            floors=p.get("floors", 0),
            height=action.get("height_m", 0),
            held=bool(held[i]),
            grassland=grassland,
            coastSafe=bool(
                inputs["homes_ha"][i] > 0
                and not grassland
                and not held[i]
                and all(v[i] == 0 for v in inputs["shares"].values())
            ),
            nearRail=bool(inputs["near_rail"][i]),
            measure=action.get("measure", ""),
            kind=action.get("kind", p.get("kind", "unchanged")),
            hazard=action.get("emptied_for") or "",
        )
        cells.append(cell)
        if action:
            changed.append(cell)
    require(not final and not changes, f"Plan extends outside the {city} grid")
    before = sum(c["before"] for c in cells)
    after = sum(c["after"] for c in cells)
    moved = sum(max(0, c["after"] - round(c["before"], 3)) for c in cells)
    homes = [c for c in changed if c["kind"] == "new homes"]
    # Published shapes round cell values to three decimals. Use the unrounded score for city totals.
    require(
        abs(before - after) < 1 and abs(after - score["residents"]) < 1 and abs(moved - score["moved"]) < 1,
        "Population does not reconcile to the solver",
    )
    require(
        len(homes) == score["style"]["receiving_cells"] and len(changed) - len(homes) == score["style"]["freed_cells"],
        "Intervention count mismatch",
    )
    summary = dict(
        style=style,
        emptyHazardZones=bool(rules.get("empty_hazard_zones")),
        excludeGrassland=bool(rules.get("exclude_grassland")),
        population=round(score["residents"]),
        moved=round(score["moved"]),
        receiving=len(homes),
        restored=len(changed) - len(homes),
        held=int(held.sum()),
        housed=round(sum(c["after"] for c in homes)),
        meanKm=score["mean_move_km"],
    )
    return cells, changed, summary, transform


def check_footprints(changed, areas):
    target = {c["id"]: c["built"] for c in changed if c["kind"] == "new homes"}
    require(target.keys() == areas.keys(), "Missing or extra housing cells")
    for key, area in target.items():
        require(abs(area - areas[key]) < 0.1, f"Model footprint differs from plan at {key}")
