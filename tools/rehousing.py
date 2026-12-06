"""Re-housing solver (#i16): where should each city's residents live so fewer sit in each worst-case zone?

Works on the toolkit's 100 m grids already in data/toolkit/ (the same files and the same count as
tools/citybench.py, which reproduces check_city to the resident). The server is not called in the loop:
the hazard maps are fixed, so a plan is scored locally and verified against the server at the end.

The plan is a linear program over the grid cells, solved with HiGHS (scipy):

  variables   p_i   residents in cell i after the plan
  locks       sum p_i = residents today                      (everyone stays)
              0 <= p_i <= upper_i                            (density cap, see below)
              sum_i share_h,i * p_i <= today's count, each h (no hazard row goes up)
  stage 1     minimise sum_h (residents in zone h) / (today's residents in zone h)
  stage 2     among plans within TOLERANCE of stage 1's gain, minimise residents moved

upper_i is today's residents, or the cap times the cell's built-up + open hectares if that is more.
New homes go only on cells that are not steep, not protected and have data for every hazard; tree
cover, water and wetland never take new homes (green land must not shrink). New homes also stay out of
the zones named in --receive-outside (default both floods): without it the program moves residents from a
cell in three zones into a cell in two, an 8 m river flood included (read_sites 1b37133e71b8a67d).

Run:  uv run python tools/rehousing.py                       # Kōchi, cap 150 residents/ha, plus a sweep
      uv run python tools/rehousing.py --city kochi --cap 200
      uv run python tools/rehousing.py --write --log         # data/rehousing/ and receipts
Method and results: docs/research/rehousing-solver.md
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import rasterio
from rasterio import features
from scipy import ndimage, sparse
from scipy.optimize import linprog

sys.path.insert(0, str(Path(__file__).resolve().parent))
import citybench  # noqa: E402

DEFAULT_RECEIVE_OUTSIDE = ("flood_river", "flood_coast")  # nobody gets a new home where a worst-case flood reaches
DEFAULT_CAP = 150.0  # residents per hectare of built-up + open ground; assumption, see the doc
SWEEP = (100.0, 150.0, 200.0, 300.0)
TOLERANCE = 0.01  # stage 2 may give up 1% of stage 1's gain to move fewer people
RAIL_REACH_M = 500.0  # residents this close to a railway line may not fall in number (rule v2)
BLOCK_CELLS = 20  # stage 3 moves residents between blocks of 20 x 20 cells, about 2 km (rule v2)
SETTLED_RESIDENTS = 20.0  # a cell with this many residents today counts as settled, for the edge rule of the styles
RULES = {"v1": (), "v2": ("built", "rail", "short"),  # v1: residents only (#i16); v2: #i54
         "v2_no_rail": ("built", "short"), "v2_no_built": ("rail", "short")}  # counterfactuals for #i57


def solve(today: np.ndarray, shares: dict[str, np.ndarray], upper: np.ndarray, tolerance: float = TOLERANCE,
          built: np.ndarray | None = None, keep: dict[str, np.ndarray] | None = None,
          blocks: np.ndarray | None = None, block_xy_km: np.ndarray | None = None) -> np.ndarray:
    """Residents per cell after the plan. All arrays are flat over the cells of the city."""
    return solve_full(today, shares, upper, tolerance, built, keep, blocks, block_xy_km)["plan"]


def solve_full(today: np.ndarray, shares: dict[str, np.ndarray], upper: np.ndarray, tolerance: float = TOLERANCE,
               built: np.ndarray | None = None, keep: dict[str, np.ndarray] | None = None,
               blocks: np.ndarray | None = None, block_xy_km: np.ndarray | None = None,
               held: np.ndarray | None = None, empty_hazard_zones: bool = False) -> dict:
    """The plan and how it was reached.

    Variables: leave_i (residents who leave cell i, 0..today_i) and arrive_i (0..upper_i - today_i);
    plan_i = today_i - leave_i + arrive_i. With built given, built m2 per zone may not rise either: a leaving
    resident takes the cell's built m2 per resident along, an arriving one brings the city average.
    keep: name -> mask of cells whose residents together may not fall (rail access).
    blocks and block_xy_km: a block id per cell and block centres; then a third stage moves residents between
    blocks and minimises resident-kilometres (moves inside a block count 0 km).
    held: mask of cells whose buildings stay and take no new homes (historic districts, #i76): nobody arrives,
    residents may leave, and a resident who leaves takes no built m2 along, so the cell's built m2 stays in its zones.
    """
    n = today.size
    total = float(today.sum())
    exposed = {h: float(s @ today) for h, s in shares.items()}
    weight = sum((shares[h] / exposed[h] for h, e in exposed.items() if e > 0), np.zeros(n))
    room = np.maximum(upper - today, 0.0)
    if held is not None:
        room = np.where(held, 0.0, room)
    # Fix departures and arrivals in every stage, including the distance tie-break.
    must_leave = np.zeros(n)
    if empty_hazard_zones:
        exposed_cells = np.logical_or.reduce([s > 0 for s in shares.values()])
        must_leave[exposed_cells] = today[exposed_cells]
        room[exposed_cells] = 0.0

    rows = []  # every row reads: change of a count <= 0
    for s in shares.values():  # residents in zone h: -s.leave + s.arrive <= 0
        rows.append(np.concatenate([-s, s]))
    if built is not None:
        per_resident = float(built.sum() / total)
        own = np.where(today > 0, built / np.where(today > 0, today, 1.0), 0.0)
        # Arriving residents bring the city average, or the cell's own m2 per resident if that is more: otherwise
        # leaving a cell and arriving in it again would lower built m2 on paper with nobody moving.
        brings = np.maximum(own, per_resident)
        takes = own if held is None else np.where(held, 0.0, own)  # buildings of held cells stay standing
        for s in shares.values():  # built m2 in zone h
            rows.append(np.concatenate([-s * takes, s * brings]))
    for mask in (keep or {}).values():  # residents on the masked cells may not fall: leave - arrive <= 0
        m = mask.astype(float)
        rows.append(np.concatenate([m, -m]))
    a_ub = sparse.csr_matrix(np.vstack(rows))
    b_ub = np.zeros(len(rows))
    a_eq = sparse.csr_matrix(np.concatenate([-np.ones(n), np.ones(n)])[None, :])
    bounds = np.vstack([np.column_stack([must_leave, today]), np.column_stack([np.zeros(n), room])])
    gain = np.concatenate([-weight, weight])  # change of the stage 1 objective

    first = linprog(gain, A_ub=a_ub, b_ub=b_ub, A_eq=a_eq, b_eq=[0.0], bounds=bounds, method="highs")
    if first.status != 0:
        raise RuntimeError(f"stage 1 failed: {first.message}")
    allowed = float(first.fun) * (1.0 - tolerance)  # first.fun <= 0: keep at least (1 - tolerance) of the gain

    moved_cost = np.concatenate([np.ones(n), np.zeros(n)])
    a_ub2 = sparse.vstack([a_ub, sparse.csr_matrix(gain[None, :])], format="csr")
    b_ub2 = np.concatenate([b_ub, [allowed]])
    second = linprog(moved_cost, A_ub=a_ub2, b_ub=b_ub2, A_eq=a_eq, b_eq=[0.0], bounds=bounds, method="highs")
    if second.status != 0:
        raise RuntimeError(f"stage 2 failed: {second.message}")
    x = second.x
    result = {"stage1_gain": float(first.fun), "moved": float(x[:n].sum())}

    if blocks is not None and block_xy_km is not None:
        x, flows = _shorten_moves(x, n, a_ub2, b_ub2, a_eq, bounds, today, room, blocks, block_xy_km, tolerance)
        result.update(flows)
    result["plan"] = np.clip(today - x[:n] + x[n:], 0.0, None)
    result["moved"] = float(x[:n].sum())
    return result


def _shorten_moves(x, n, a_ub, b_ub, a_eq, bounds, today, room, blocks, block_xy_km, tolerance):
    """Stage 3: residents travel from the block they leave to the block they arrive in; minimise resident-km
    while moving at most (1 + tolerance) times stage 2's residents and keeping stage 2's limits."""
    moved = float(x[:n].sum())
    leave_blocks = np.unique(blocks[today > 0])
    arrive_blocks = np.unique(blocks[room > 0])
    li = {b: k for k, b in enumerate(leave_blocks)}
    ai = {b: k for k, b in enumerate(arrive_blocks)}
    src = np.repeat(np.arange(len(leave_blocks)), len(arrive_blocks))
    dst = np.tile(np.arange(len(arrive_blocks)), len(leave_blocks))
    km = np.hypot(*(block_xy_km[leave_blocks[src]] - block_xy_km[arrive_blocks[dst]]).T)
    m = km.size
    # flow balance: sum_k f(j,k) - sum_{i in j} leave_i = 0 ; sum_j f(j,k) - sum_{i in k} arrive_i = 0
    leave_rows = sparse.csr_matrix((-np.ones(int((today > 0).sum())),
                                    ([li[b] for b in blocks[today > 0]], np.nonzero(today > 0)[0])), shape=(len(leave_blocks), n))
    arrive_rows = sparse.csr_matrix((-np.ones(int((room > 0).sum())),
                                     ([ai[b] for b in blocks[room > 0]], np.nonzero(room > 0)[0])), shape=(len(arrive_blocks), n))
    flow_out = sparse.csr_matrix((np.ones(m), (src, np.arange(m))), shape=(len(leave_blocks), m))
    flow_in = sparse.csr_matrix((np.ones(m), (dst, np.arange(m))), shape=(len(arrive_blocks), m))
    zeros_l = sparse.csr_matrix((len(leave_blocks), n))
    zeros_a = sparse.csr_matrix((len(arrive_blocks), n))
    a_eq3 = sparse.vstack([
        sparse.hstack([a_eq, sparse.csr_matrix((1, m))]),
        sparse.hstack([leave_rows, zeros_l, flow_out]),
        sparse.hstack([zeros_a, arrive_rows, flow_in]),
    ], format="csr")
    b_eq3 = np.zeros(a_eq3.shape[0])
    a_ub3 = sparse.vstack([
        sparse.hstack([a_ub, sparse.csr_matrix((a_ub.shape[0], m))]),
        sparse.csr_matrix(np.concatenate([np.ones(n), np.zeros(n), np.zeros(m)])[None, :]),
    ], format="csr")
    b_ub3 = np.concatenate([b_ub, [moved * (1.0 + tolerance)]])
    bounds3 = np.vstack([bounds, np.column_stack([np.zeros(m), np.full(m, np.inf)])])
    cost = np.concatenate([np.zeros(2 * n), km])
    third = linprog(cost, A_ub=a_ub3, b_ub=b_ub3, A_eq=a_eq3, b_eq=b_eq3, bounds=bounds3, method="highs")
    if third.status != 0:
        raise RuntimeError(f"stage 3 failed: {third.message}")
    flow = third.x[2 * n:]
    total = float(flow.sum())
    return third.x[:2 * n], {
        "resident_km": float(flow @ km),
        "mean_move_km": float(flow @ km / total) if total else 0.0,
        "share_moved_within_3km": float(flow[km <= 3.0].sum() / total) if total else 1.0,
        "longest_move_km": float(km[flow > 0.5].max()) if (flow > 0.5).any() else 0.0,
    }


def built_after(today: np.ndarray, plan: np.ndarray, built: np.ndarray, rules: str = "v2",
                held: np.ndarray | None = None) -> np.ndarray:
    """Built m2 per cell after the plan, an assumption: buildings leave with their residents, and new homes bring
    the city's average built m2 per resident (v2: or the cell's own, if more). Cells without residents keep theirs,
    and so do held cells (historic districts): their buildings stay when the residents move."""
    per_resident = float(built.sum() / today.sum())
    kept = np.where(today > 0, np.minimum(1.0, plan / np.where(today > 0, today, 1.0)), 1.0)
    if held is not None:
        kept = np.where(held, 1.0, kept)
    brings = per_resident
    if rules != "v1":
        brings = np.maximum(per_resident, np.where(today > 0, built / np.where(today > 0, today, 1.0), 0.0))
    return built * kept + brings * np.maximum(0.0, plan - today)


def city_inputs(key: str, root: Path) -> dict:
    city = next(c for c in citybench.CITIES if c["key"] == key)
    index = citybench.files_by_call_id(root)
    bands, area_ha, protected, sources, _ = citybench.load_city(city, root, index)
    population = bands["population"]
    inside = ~np.isnan(population)
    shares_full = {h: bands[b] for h, b in citybench.ZONE_BANDS.items()}
    unknown = np.logical_or.reduce([np.isnan(s) for s in shares_full.values()])

    def cover(classes) -> np.ndarray:
        return np.add.reduce([np.nan_to_num(bands[f"land_cover:{c}"]) for c in classes])

    homes_share = cover(("built-up",) + citybench.OPEN_CLASSES)
    steep = np.nan_to_num(bands["slope"], nan=90.0) > citybench.SLOPE_LIMIT_DEG
    blocked = steep | unknown | (protected if protected is not None else np.zeros_like(steep))
    homes_ha = np.where(blocked, 0.0, area_ha * homes_share)
    homes_by_class = {c: np.where(blocked, 0.0, area_ha * cover((c,)))[inside]
                      for c in ("built-up",) + citybench.OPEN_CLASSES}

    with rasterio.open(root / sources[0]) as src:
        profile = src.profile
    rail = np.zeros(population.shape, bool)
    shapes_ref = (index[city["grids"][0]].get("arguments", {}).get("area") or {}).get("shapes_ref")
    for record in index.values():  # the logged railways of the area the grids were cut with
        args = record.get("arguments", {})
        if record.get("tool") == "export_features" and args.get("kind") == "railways" and record.get("files") \
                and shapes_ref and (args.get("area") or {}).get("shapes_ref") == shapes_ref:
            path = record["files"][0]["path"]
            lines = [f["geometry"] for f in json.loads((root / path).read_text())["features"] if f.get("geometry")]
            if lines:
                rail = features.rasterize(lines, out_shape=population.shape, transform=profile["transform"],
                                          fill=0, all_touched=True, dtype="uint8").astype(bool)
            sources.append(path)
            break
    width_m = float(np.median(area_ha)) * 10_000 / 100.0
    rows, cols = np.nonzero(inside)
    block_shape = (population.shape[1] + BLOCK_CELLS - 1) // BLOCK_CELLS
    blocks = (rows // BLOCK_CELLS) * block_shape + cols // BLOCK_CELLS
    n_blocks = int(blocks.max()) + 1
    block_xy_km = np.zeros((n_blocks, 2))
    counts = np.bincount(blocks, minlength=n_blocks)
    block_xy_km[:, 0] = np.bincount(blocks, cols * width_m / 1000, n_blocks) / np.maximum(counts, 1)
    block_xy_km[:, 1] = np.bincount(blocks, rows * 0.1, n_blocks) / np.maximum(counts, 1)
    return {
        "city": city,
        "inside": inside,
        "today": population[inside],
        "built": np.nan_to_num(bands["built_surface"])[inside],
        "shares": {h: np.nan_to_num(s)[inside] for h, s in shares_full.items()},
        "homes_ha": homes_ha[inside],
        "grassland": bands["land_cover:grassland"][inside] > 0,
        "homes_ha_by_class": homes_by_class,
        "area_ha": area_ha[inside],
        "sources": sources,
        "profile": profile,
        "shape": population.shape,
        "rail_full": rail,
        "near_rail": (distance_m(rail, area_ha) <= RAIL_REACH_M)[inside],
        "to_settled_m": distance_m(inside & (np.nan_to_num(population) >= SETTLED_RESIDENTS), area_ha)[inside],
        "blocks": blocks,
        "block_xy_km": block_xy_km,
    }


def distance_m(mask: np.ndarray, area_ha: np.ndarray) -> np.ndarray:
    """Distance in metres from each cell centre to the nearest cell of the mask, on a lon/lat grid of 100 m cells."""
    width_m = float(np.median(area_ha)) * 10_000 / 100.0  # east-west width of a cell; north-south is 100 m
    if not mask.any():
        return np.full(mask.shape, np.inf)
    return ndimage.distance_transform_edt(~mask, sampling=(100.0, width_m))


def edge_margin(inputs: dict, cells: int = 1, hazards: tuple[str, ...] = ("flood_river", "flood_coast", "wildfire")) -> np.ndarray:
    """Cells within `cells` cells (diagonals included) of a cell one of the hazards touches, flat over the city's
    cells. The margin rule of tools/stress.py: a zone edge on a 100 m grid is not a line anyone should build against."""
    touched = np.zeros(inputs["shape"], bool)
    touched[inputs["inside"]] = np.logical_or.reduce([inputs["shares"][h] > citybench.TOUCHED for h in hazards])
    if cells > 0:
        touched = ndimage.binary_dilation(touched, structure=np.ones((3, 3), bool), iterations=cells)
    return touched[inputs["inside"]]


def evaluate(inputs: dict, cap: float, receive_outside: tuple[str, ...] = DEFAULT_RECEIVE_OUTSIDE, rules: str = "v2",
             edge_m: float | None = None, green_reserve: float = 0.0, also_barred: np.ndarray | None = None,
             held: np.ndarray | None = None, tolerance: float = TOLERANCE,
             empty_hazard_zones: bool = False, exclude_grassland: bool = False) -> dict:
    """One plan. edge_m: new homes only within this distance of a settled cell (grow from the edge of town).
    green_reserve: share of each cell's built-up + open ground kept free of new homes (trees, gardens).
    also_barred: cells that take no new homes on top of the zones of receive_outside (tools/stress.py: the margins).
    held: cells whose buildings stay and that take no new homes; their residents may move (tools/heritage.py:
    historic districts)."""
    today, shares = inputs["today"], inputs["shares"]
    threshold = 0.0 if tolerance == 0 else citybench.TOUCHED
    barred = np.logical_or.reduce([shares[h] > threshold for h in receive_outside]) if receive_outside else np.zeros(today.size, bool)
    if edge_m is not None:
        barred = barred | (inputs["to_settled_m"] > edge_m)
    if also_barred is not None:
        barred = barred | also_barred
    if exclude_grassland:
        barred = barred | inputs["grassland"]
    upper = np.maximum(today, np.where(barred, 0.0, cap * inputs["homes_ha"] * (1.0 - green_reserve)))
    chosen = RULES[rules]
    solved = solve_full(today, shares, upper, tolerance,
                        built=inputs["built"] if "built" in chosen else None,
                        keep={"rail": inputs["near_rail"]} if "rail" in chosen else None,
                        blocks=inputs["blocks"] if "short" in chosen else None,
                        block_xy_km=inputs["block_xy_km"] if "short" in chosen else None, held=held,
                        empty_hazard_zones=empty_hazard_zones)
    plan = solved["plan"]
    built_plan = built_after(today, plan, inputs["built"], rules, held)
    hazards = {}
    for h, s in shares.items():
        hazards[h] = {
            "residents_today": float(s @ today),
            "residents_plan": float(s @ plan),
            "built_m2_today": float(s @ inputs["built"]),
            "built_m2_plan": float(s @ built_plan),
        }
    largest = np.maximum.reduce(list(shares.values()))
    moved = float(np.maximum(0.0, today - plan).sum())
    grown = plan > today + 0.5
    return {
        "cap_residents_per_ha": cap,
        "receive_outside": list(receive_outside),
        "rules": rules,
        "edge_m": edge_m,
        "green_reserve": green_reserve,
        "near_rail_today": float(today[inputs["near_rail"]].sum()),
        "near_rail_plan": float(plan[inputs["near_rail"]].sum()),
        "arrived_in_flood_zone": float((np.maximum(0.0, plan - today)
                                        * np.maximum(shares["flood_river"], shares["flood_coast"])).sum()),
        "receiving_cells_over_300m_from_town": int(((plan > today + 0.5) & (inputs["to_settled_m"] > 300.0)).sum()),
        "mean_move_km": solved.get("mean_move_km"),
        "share_moved_within_3km": solved.get("share_moved_within_3km"),
        "longest_move_km": solved.get("longest_move_km"),
        "residents_today": float(today.sum()),
        "residents_plan": float(plan.sum()),
        "moved": moved,
        "cells_emptied_or_thinned": int((plan < today - 0.5).sum()),
        "cells_receiving": int(grown.sum()),
        "receiving_ha": float(inputs["homes_ha"][grown].sum()),
        "densest_receiving_per_homes_ha": float(np.max(plan[grown] / inputs["homes_ha"][grown])) if grown.any() else 0.0,
        "hazards": hazards,
        "union_low_today": float(largest @ today),
        "union_low_plan": float(largest @ plan),
        "_plan": plan,
    }


def write_grid(inputs: dict, plan: np.ndarray, path: Path) -> None:
    full_today = np.full(inputs["shape"], np.nan, dtype="float32")
    full_plan = np.full(inputs["shape"], np.nan, dtype="float32")
    full_today[inputs["inside"]] = inputs["today"]
    full_plan[inputs["inside"]] = plan
    profile = dict(inputs["profile"], count=3, dtype="float32", nodata=np.nan, compress="deflate", predictor=3)
    path.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(path, "w", **profile) as dst:
        for band, (name, values) in enumerate([("population_today", full_today), ("population_plan", full_plan),
                                               ("change", full_plan - full_today)], start=1):
            dst.write(values, band)
            dst.set_band_description(band, name)


def _with_change(plan: float, today: float) -> str:
    """A count with its change against today; without the change when today is 0 (a city with no rail data)."""
    return f"{plan:,.0f} ({(plan - today) / today:+.0%})" if today else f"{plan:,.0f}"


def table(results: list[dict]) -> str:
    hazards = list(results[0]["hazards"])
    head = "| Cap (residents/ha) | Moved | " + " | ".join(hazards) + " | Any zone (low) | Near rail | Mean move, km |"
    lines = [head, "|" + "---|" * (len(hazards) + 5)]
    r0 = results[0]
    lines.append("| today | 0 | " + " | ".join(f"{r0['hazards'][h]['residents_today']:,.0f}" for h in hazards)
                 + f" | {r0['union_low_today']:,.0f} | {r0['near_rail_today']:,.0f} | |")
    for r in results:
        cells = [_with_change(r["hazards"][h]["residents_plan"], r["hazards"][h]["residents_today"]) for h in hazards]
        lines.append(f"| {r['cap_residents_per_ha']:.0f} | {r['moved']:,.0f} | " + " | ".join(cells)
                     + f" | {_with_change(r['union_low_plan'], r['union_low_today'])}"
                     + f" | {_with_change(r['near_rail_plan'], r['near_rail_today'])}"
                     + (f" | {r['mean_move_km']:.1f} |" if r["mean_move_km"] is not None else " | |"))
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--city", default="kochi", help="a key of citybench.CITIES")
    parser.add_argument("--cap", type=float, default=DEFAULT_CAP, help="residents per ha of built-up + open ground")
    parser.add_argument("--receive-outside", default=",".join(DEFAULT_RECEIVE_OUTSIDE),
                        help="comma-separated zones where no new homes may go; empty for none")
    parser.add_argument("--rules", choices=sorted(RULES), default="v2",
                        help="v1: residents only (#i16); v2: also built m2 per zone, rail access, short moves (#i54)")
    parser.add_argument("--write", action="store_true", help="write data/rehousing/<city>-<rules>.json and <city>-plan-<rules>.tif")
    parser.add_argument("--log", action="store_true", help="log the plan's numbers as own numbers (calllog)")
    args = parser.parse_args(argv)
    root = citybench.repo_root()
    inputs = city_inputs(args.city, root)
    receive_outside = tuple(h for h in args.receive_outside.split(",") if h)
    caps = sorted(set(SWEEP) | {args.cap})
    results = [evaluate(inputs, cap, receive_outside, args.rules) for cap in caps]
    print(f"rules {args.rules}; new homes only outside: {', '.join(receive_outside) or 'no zone'}")
    chosen = next(r for r in results if r["cap_residents_per_ha"] == args.cap)
    print(f"{inputs['city']['name']}: residents today {chosen['residents_today']:,.0f}, in the plan {chosen['residents_plan']:,.0f}")
    print(table(results))

    if args.write:
        out = root / "data" / "rehousing"
        tif = out / f"{args.city}-plan-{args.rules}.tif"  # {city}-plan.tif is #i16's v1 file, cited by exposure.py
        write_grid(inputs, chosen["_plan"], tif)
        summary = {
            "city": args.city,
            "settings": {"rules": args.rules, "cap": args.cap, "receive_outside": list(receive_outside), "sweep": caps, "tolerance": TOLERANCE,
                         "slope_limit_deg": citybench.SLOPE_LIMIT_DEG, "zones": list(citybench.ZONE_BANDS)},
            "sources": inputs["sources"],
            "plan_grid": str(tif.relative_to(root)),
            "results": [{k: v for k, v in r.items() if not k.startswith("_")} for r in results],
        }
        (out / f"{args.city}-{args.rules}.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False) + "\n")
        print(f"wrote {tif.relative_to(root)} and data/rehousing/{args.city}-{args.rules}.json")
    if args.log:
        import calllog

        key = f"{args.city}.rehousing.cap{args.cap:.0f}" if args.rules == "v1" else f"{args.city}.rehousing.{args.rules}.cap{args.cap:.0f}"
        numbers = [(f"{key}.moved", json.dumps(round(chosen["moved"], 1)), "residents"),
                   (f"{key}.residents_plan", json.dumps(round(chosen["residents_plan"], 1)), "residents"),
                   (f"{key}.union_low_plan", json.dumps(round(chosen["union_low_plan"], 1)), "residents"),
                   (f"{key}.near_rail_plan", json.dumps(round(chosen["near_rail_plan"], 1)), "residents")]
        if chosen["mean_move_km"] is not None:
            numbers.append((f"{key}.mean_move_km", json.dumps(round(chosen["mean_move_km"], 2)), "km"))
            numbers.append((f"{key}.share_moved_within_3km", json.dumps(round(chosen["share_moved_within_3km"], 4)), "share"))
        for h, v in chosen["hazards"].items():
            numbers.append((f"{key}.{h}.residents_plan", json.dumps(round(v["residents_plan"], 1)), "residents"))
            numbers.append((f"{key}.{h}.built_m2_plan", json.dumps(round(v["built_m2_plan"], 1)), "m2"))
        calllog.make_own_record(
            root,
            step=f"tools/rehousing.py rules {args.rules}, linear program on the 100 m grids, cap {args.cap:.0f} residents per ha of "
                 "built-up + open ground; residents in zone = plan population times the zone's share per cell; "
                 "built m2 after the plan assumes buildings leave with residents and new homes bring the city average",
            sources=inputs["sources"], numbers=numbers, writer="tools/rehousing.py",
        )
        print(f"logged {len(numbers)} numbers under {key}.*")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
