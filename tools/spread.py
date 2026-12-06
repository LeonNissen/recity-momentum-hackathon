"""Seattle arrival-cap comparison (#i112). Only --write creates files, all under data/spread/."""

import argparse
import hashlib
import json
from functools import partial

import numpy as np
from scipy import sparse
from scipy.optimize import linprog

import buildings_after
import citybench
import designer
import exposure
import shapes

STYLE = "compact_sponge"
CAPS = (60, 80, 100, 120)
SELECTED = 80
BLOCK_LIMIT = 8000
EPS = 1e-6
BASE = "data/shapes/seattle-compact_sponge.geojson"
COUNTS = "data/exposure/seattle--compact_sponge-buildings.json"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def allocate(room, ground, demand):
    """Use the fewest cells that fit, then minimise squared arrivals on those cells."""
    out = np.zeros_like(room, dtype=float)
    if demand <= 0:
        return out
    order = np.lexsort((ground, -room))
    cumulative = np.cumsum(room[order])
    require(demand <= cumulative[-1] + EPS, "Destination exceeds capacity")
    chosen = order[: np.searchsorted(cumulative, demand) + 1]
    # Fill the smallest capacities first. Once one can take the equal share, all larger ones can too.
    for remaining, cell in enumerate(chosen[::-1]):
        out[cell] = min(room[cell], demand / (len(chosen) - remaining))
        demand -= out[cell]
    require(abs(demand) < EPS, "Allocation lost residents")
    return out


def transport(leaving, room, ground, blocks, centres, rail, rail_min, block_limit):
    """Fix departures and minimise the original block-centre resident-km with capped destinations."""
    group = 2 * blocks + rail.astype(int)
    supply = np.bincount(blocks, weights=leaving)
    capacity = np.bincount(group, weights=room)
    origins = np.flatnonzero(supply > 0)
    targets = np.flatnonzero(capacity > 0)
    require(len(targets) > 0 and len(origins) > 0, "Need departures and eligible destinations")
    # One variable per origin block and destination (block, rail access) pair.
    src = np.repeat(np.arange(len(origins)), len(targets))
    dst = np.tile(np.arange(len(targets)), len(origins))
    columns = np.arange(len(src))
    edge_km = np.linalg.norm(centres[origins[src]] - centres[targets[dst] // 2], axis=1)
    outgoing = sparse.csr_matrix((np.ones(len(src)), (src, columns)))
    incoming = sparse.csr_matrix((np.ones(len(dst)), (dst, columns)))
    _, block_row = np.unique(targets[dst] // 2, return_inverse=True)
    per_block = sparse.csr_matrix((np.ones(len(dst)), (block_row, columns)))
    rail_row = -(targets[dst] % 2)
    result = linprog(
        edge_km,
        A_eq=outgoing,
        b_eq=supply[origins],
        A_ub=sparse.vstack([incoming, per_block, sparse.csr_matrix(rail_row[None, :])]),
        b_ub=np.r_[capacity[targets], np.full(per_block.shape[0], block_limit), -rail_min],
        method="highs",
    )
    require(result.success, f"Infeasible or failed transport: {result.message}")
    arrivals = np.zeros_like(room, dtype=float)
    for target, demand in zip(targets, incoming @ result.x, strict=True):
        cells = (group == target) & (room > 0)
        arrivals[cells] = allocate(room[cells], ground[cells], demand)
    require(abs(arrivals.sum() - leaving.sum()) < EPS, "Flow imbalance")
    require(arrivals[rail].sum() + EPS >= rail_min, "Lost rail access")
    require(np.bincount(blocks, weights=arrivals).max() <= block_limit + EPS, "Block cap exceeded")
    return arrivals, float(result.fun / leaving.sum()), float(result.x[edge_km <= 3].sum() / leaving.sum())


def features(inputs, plan, built, floors):
    return shapes.features(
        *np.nonzero(inputs["inside"]),
        inputs["profile"]["transform"],
        plan,
        built,
        inputs["today"],
        inputs["built"],
        floors,
        plan > inputs["today"] + 0.5,
        inputs["shares"],
    )


def capacity(inputs, style, shared, baseline):
    settings = designer.plan_settings(style, shared, inputs)
    require(
        set(settings["receive_outside"]) == set(inputs["shares"]) and shared["margin_cells"] == 1,
        "Expected Seattle's five zones and one-cell margin",
    )
    # Stricter than the solver's 0.001 touched threshold. Even a sliver must receive zero.
    clear = np.maximum.reduce(list(inputs["shares"].values())) == 0
    eligible = clear & ~settings["also_barred"] & ~settings["held"]
    eligible &= (inputs["to_settled_m"] <= settings["edge_m"]) & (baseline >= inputs["today"])
    ground = inputs["homes_ha"] * (1 - style["green_reserve"])
    return np.where(eligible, np.maximum(style["cap"] * ground - inputs["today"], 0), 0), ground


def concentration(arrivals):
    shares = arrivals / arrivals.sum()
    hhi = float(shares @ shares)
    return {
        "peak": float(arrivals.max()),
        "top_100_share": float(np.sort(shares)[-100:].sum()),
        "hhi": hhi,
        "effective_cells": 1 / hhi,
    }


def inventory(root, inputs):
    data = exposure.load("seattle", root)
    require(np.array_equal(inputs["inside"], data["inside"]), "Footprint grid differs")
    buildings = exposure.read_buildings(data["building_paths"])
    cells = exposure.cells_of_buildings(data, buildings)
    average = float(buildings["area_m2"][cells["index"] >= 0].mean())
    return cells["count"][inputs["inside"]], average, data


def measure(plan, mean, nearby, *, inputs, style, shared, floor_area, baseline, stock, average, room, ground):
    today, held = inputs["today"], inputs["_held"]
    arrivals = np.maximum(plan - today, 0)
    grown = arrivals > 0.5
    built = designer.built_of_plan(inputs, plan, style, shared)
    floors = designer.floors_needed(plan, inputs["homes_ha"], style, shared, floor_area)
    require(abs(plan.sum() - today.sum()) < EPS and plan.min() >= 0, "Population changed")
    require(np.allclose(np.minimum(today, plan), np.minimum(today, baseline), atol=EPS, rtol=0), "Departures changed")
    require(np.all(arrivals <= room + EPS), "Arrival outside eligible capacity")
    require(np.all(floors[arrivals > EPS] <= style["max_floors"]), "Height limit exceeded")
    require(np.array_equal(built[held], inputs["built"][held]), "Historic footprint changed")
    rail = inputs["near_rail"]
    require(plan[rail].sum() + EPS >= max(today[rail].sum(), baseline[rail].sum()), "Rail loss")
    kept = np.where(held, 1, buildings_after.kept_share(today, plan))
    added = np.maximum(0, built - inputs["built"] * kept)
    require(np.all(added[grown] > 0), "Receiving cell without added footprint")
    hazards = {}
    for name, share in inputs["shares"].items():
        require(share @ arrivals < EPS and share @ added < EPS, f"New exposure in {name}")
        buildings = float(share @ (stock * kept + added / average))
        require(buildings <= share @ stock + EPS, f"Building increase in {name}")
        people, area = float(share @ plan), float(share @ built)
        require(people <= share @ today + EPS and area <= share @ inputs["built"] + EPS, f"Increase in {name}")
        hazards[name] = {
            "residents_today": float(share @ today),
            "residents": people,
            "built_m2_today": float(share @ inputs["built"]),
            "built_m2": area,
            "buildings_today": float(share @ stock),
            "buildings": buildings,
        }
    block_totals = np.bincount(inputs["blocks"], weights=arrivals)
    block_stats = concentration(block_totals)
    metrics = {
        "peak_block": block_stats["peak"],
        "effective_blocks": block_stats["effective_cells"],
        "block_hhi": block_stats["hhi"],
        "residents": float(plan.sum()),
        "moved": float(arrivals.sum()),
        "mean_km": mean,
        "within_3km": nearby,
        "near_rail": float(plan[inputs["near_rail"]].sum()),
        "receiving_cells": int(grown.sum()),
        "positive_cells": int((arrivals > EPS).sum()),
        "ground_ha": float(ground[grown].sum()),
        "new_footprint_ha": float(added.sum() / 10000),
        "estimated_buildings": float((stock * kept + added / average).sum()),
        "built_ha": float(built.sum() / 10000),
        "median_floors": float(np.median(floors[grown])),
        "max_floors": int(floors[grown].max()),
        "eight_storey_cells": int((grown & (floors == 8)).sum()),
        "held_cells": int(held.sum()),
        "leaving_held": float((today - plan)[held].sum()),
        **concentration(arrivals),
        "hazards": hazards,
    }
    return metrics, built, floors


def run(root):
    cards, styles, shared, city, _ = designer.run("seattle", root, [STYLE])
    base, inputs, style = cards[1], city["inputs"], styles[STYLE]
    saved = json.loads((root / "data/styles/seattle.json").read_text())
    expected = next(c for c in saved["designs"] if c["design"] == STYLE)
    require(expected == {k: v for k, v in base.items() if not k.startswith("_")}, "Baseline scorecard drift")
    original = base["_plan"]
    cells = features(inputs, original, base["_built"], base["_floors"])
    require(cells == json.loads((root / BASE).read_text())["features"], "Baseline shapes drift")
    counts = json.loads((root / COUNTS).read_text())
    room, ground = capacity(inputs, style, shared, original)
    today = inputs["today"]
    leaving = np.maximum(today - original, 0)
    previous = np.maximum(original - today, 0)
    rail = inputs["near_rail"]
    stock, average, data = inventory(root, inputs)
    compare = partial(
        measure,
        inputs=inputs,
        style=style,
        shared=shared,
        floor_area=base["style"]["floor_m2_per_person"],
        baseline=original,
        stock=stock,
        average=average,
        room=room,
        ground=ground,
    )
    baseline, _, _ = compare(original, base["mean_move_km"], base["share_moved_within_3km"])
    require(abs(baseline["new_footprint_ha"] * 10000 - counts["new_footprint_m2"]) < EPS, "Footprint drift")
    for hazard, row in baseline["hazards"].items():
        saved_row = counts["rows"][hazard]["cell_share"]
        require(abs(row["buildings"] - saved_row["after"]) < EPS, f"Building count drift in {hazard}")
    sources = [
        *city["sources"],
        *(str(p.relative_to(root)) for p in data["building_paths"]),
        "tools/styles.json",
        "tools/energy_constants.json",
        "tools/scorecard_constants.json",
        "data/heritage/seattle-districts.geojson",
        "data/styles/seattle.json",
        BASE,
        COUNTS,
    ]
    report = {
        "city": "seattle",
        "style": STYLE,
        "selected_cap": SELECTED,
        "block_limit": BLOCK_LIMIT,
        "baseline_shapes": len(cells),
        "grid_call_ids": inputs["city"]["grids"],
        "building_call_ids": data["building_call_ids"],
        "mean_building_m2": average,
        "sources_sha256": {p: hashlib.sha256((root / p).read_bytes()).hexdigest() for p in sources},
        "baseline": baseline,
        "variants": {},
    }
    # Keep every new destination visible under the standard >0.5 resident map convention.
    visible_room = np.where(room > 0.5, room, 0)
    # A cell-only control shows whether the busiest destination simply moves to another block.
    scenarios = [("cell_only", SELECTED, float(today.sum()))]
    scenarios.extend((str(limit), limit, BLOCK_LIMIT) for limit in CAPS)
    for label, limit, block_limit in scenarios:
        arrivals, mean, nearby = transport(
            leaving,
            np.minimum(visible_room, limit),
            ground,
            inputs["blocks"],
            inputs["block_xy_km"],
            rail,
            previous[rail].sum(),
            block_limit,
        )
        plan = today - leaving + arrivals
        metrics, built, floors = compare(plan, mean, nearby)
        require(metrics["peak"] <= limit + EPS, "Arrival cap exceeded")
        require(metrics["positive_cells"] == metrics["receiving_cells"], "Unmapped fractional destination")
        require(metrics["hazards"] == baseline["hazards"], "Scored exposure changed")
        report["variants"][label] = metrics
        if label == str(SELECTED):
            selected = features(inputs, plan, built, floors)
            positions = {shapes.cell_id(r, c): j for j, (r, c) in enumerate(zip(*np.nonzero(inputs["inside"])))}
            for feature in selected:
                j = positions[feature["id"]]
                feature["properties"].update(
                    residents=float(plan[j]),
                    residents_today=float(today[j]),
                    built_m2=float(built[j]),
                    arrivals=float(arrivals[j]),
                    heritage=bool(inputs["_held"][j]),
                )
            require(
                abs(sum(f["properties"]["residents"] for f in selected) - today.sum()) < EPS, "Export dropped residents"
            )
            maps = (previous, arrivals)
    chosen = report["variants"][str(SELECTED)]
    require(chosen["top_100_share"] < baseline["top_100_share"] / 2, "Top 100 share did not halve")
    require(chosen["block_hhi"] < baseline["block_hhi"], "Block concentration did not fall")
    return report, selected, inputs, city["bands"]["land_cover:water"], maps


def draw(path, inputs, water, maps):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap, ListedColormap

    inside = inputs["inside"]
    background = np.where(inside, np.where(water >= 0.5, 1, 2), 0)
    terrain = ListedColormap(["white", "#c9e2ea", "#e6e8e6"])
    palette = LinearSegmentedColormap.from_list("arrivals", ["#ffb434", "#ec592d", "#96305d", "#331745"])
    fig, axes = plt.subplots(1, 2, figsize=(9, 8), layout="constrained")
    for ax, values, title in zip(
        axes, maps, ("Compact sponge", f"{SELECTED} per cell · {BLOCK_LIMIT:,} per block"), strict=True
    ):
        grid = np.zeros(inside.shape)
        grid[inside] = values
        ax.imshow(background, cmap=terrain, interpolation="nearest")
        image = ax.imshow(np.ma.masked_less_equal(grid, 0), cmap=palette, vmin=0, vmax=200, interpolation="nearest")
        ax.set_aspect(1 / np.median(inputs["area_ha"]))
        ax.set_title(f"{title}\n{(values > 0.5).sum():,} receiving cells · peak {values.max():.0f}", fontsize=13)
        ax.set_axis_off()
    fig.colorbar(
        image,
        ax=axes,
        orientation="horizontal",
        shrink=0.75,
        pad=0.02,
        label="Arriving residents per grid cell · Seattle · north up",
    )
    fig.savefig(path, dpi=170)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    root = citybench.repo_root()
    report, selected, inputs, water, maps = run(root)
    for label, row in {"baseline": report["baseline"], **report["variants"]}.items():
        print(label, {k: round(v, 5) for k, v in row.items() if k != "hazards"})
    if args.write:
        out = root / "data/spread"
        out.mkdir(parents=True, exist_ok=True)
        draw(out / "arrivals.png", inputs, water, maps)
        layer = {
            "type": "FeatureCollection",
            "metadata": {
                "city": "seattle",
                "design": "spread",
                "arrival_cap": SELECTED,
                "block_limit": BLOCK_LIMIT,
                "status": "comparison only",
            },
            "features": selected,
        }
        (out / "seattle.geojson").write_text(json.dumps(layer, separators=(",", ":")) + "\n")
        report["geojson_sha256"] = hashlib.sha256((out / "seattle.geojson").read_bytes()).hexdigest()
        (out / "seattle.json").write_text(json.dumps(report, indent=1) + "\n")


if __name__ == "__main__":
    main()
