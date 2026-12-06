"""Which substation loss darkens most residents, and what a quake or flood takes out together (#i26, #i24).

Defender's view only: what fails, who is in the dark. Data, all from the toolkit: substations,
power lines, the 100 m population band and the hazard zone bands.

Model (ours, networkx), with its assumptions spelled out:
- Every 100 m cell is served by its nearest connected substation (the toolkit has no distribution network).
  A substation that reaches no source in the map is left out as a supplier and listed.
- A power line links every substation within SNAP_M of it; line ends within SNAP_M of each other join.
- Power enters where a line leaves the city boundary, and at the substations of the highest voltage.
- A substation is dark when it is switched off or has no path to a source.

Cases: nothing removed (the data gap), every single loss (N-1), every pair (N-2), and per hazard all
substations standing in the zone lost together.

Check: residents hung on substations sum to check_city's population; the "nothing removed" case says
how much of the result is missing map data rather than grid.

Run:  uv run --with networkx python tools/hazards/grid_outage.py --city seattle [--log]
"""

from __future__ import annotations

import argparse
import itertools
import json
from types import SimpleNamespace

import numpy as np
from scipy.spatial import cKDTree

import hazcommon as common

SNAP_M = 300.0  # assumption
DENSIFY_M = 50.0
HAZARD_BANDS = {"liquefaction": "liquefaction:in_zone", "landslide": "landslide:in_zone",
                "flood_river": "flood_river:in_zone", "flood_coast": "flood_coast", "wildfire": "wildfire:in_zone"}


def to_metres(lon, lat, lat0: float) -> np.ndarray:
    """Flat local metres; good to well under 1% across one city."""
    return np.column_stack([np.asarray(lon) * 111_320.0 * np.cos(np.radians(lat0)), np.asarray(lat) * 110_570.0])


def densify(xy: np.ndarray, step_m: float = DENSIFY_M) -> np.ndarray:
    """A polyline with extra points so that no two neighbours are further apart than step_m."""
    points = [xy[:1]]
    for a, b in zip(xy[:-1], xy[1:]):
        n = max(int(np.ceil(np.hypot(*(b - a)) / step_m)), 1)
        points.append(a + (b - a) * (np.arange(1, n + 1) / n)[:, None])
    return np.vstack(points)


def build_graph(sub_xy: np.ndarray, lines_xy: list[np.ndarray], snap_m: float = SNAP_M):
    """Nodes ('sub', i) and ('line', j); edges where a line passes a substation or two line ends meet."""
    import networkx as nx

    graph = nx.Graph()
    graph.add_nodes_from(("sub", i) for i in range(len(sub_xy)))
    graph.add_nodes_from(("line", j) for j in range(len(lines_xy)))
    sub_tree = cKDTree(sub_xy) if len(sub_xy) else None
    ends = []
    for j, xy in enumerate(lines_xy):
        if sub_tree is not None:
            for hits in sub_tree.query_ball_point(densify(xy), snap_m):
                for i in hits:
                    graph.add_edge(("line", j), ("sub", i))
        ends += [(j, xy[0]), (j, xy[-1])]
    if ends:
        end_xy = np.array([e[1] for e in ends])
        for a, b in cKDTree(end_xy).query_pairs(snap_m):
            if ends[a][0] != ends[b][0]:
                graph.add_edge(("line", ends[a][0]), ("line", ends[b][0]))
    return graph


def dark_substations(graph, sources: set, n_subs: int, removed: tuple[int, ...] = ()) -> list[int]:
    import networkx as nx

    pruned = graph.copy()
    pruned.remove_nodes_from([("sub", i) for i in removed])
    lit: set = set()
    for source in sources:
        if source in pruned and source not in lit:
            lit |= nx.node_connected_component(pruned, source)
    return [i for i in range(n_subs) if ("sub", i) not in lit]


def study(city: dict) -> SimpleNamespace:
    """Everything read and built once: the graph, its sources, and the residents hung on each substation."""
    grid = common.read_grid(city["grid_100m_hazards"])
    people = grid.zero("population")
    rows, cols = np.nonzero(people > 0)
    cell_lon, cell_lat = grid.transform * (cols + 0.5, rows + 0.5)
    lat0 = float(np.mean(cell_lat))

    substations = common.load_features(city["substations"])
    lines = common.load_features(city["power_lines"])
    sub_lon = np.array([f["geometry"]["coordinates"][0] for f in substations])
    sub_lat = np.array([f["geometry"]["coordinates"][1] for f in substations])
    sub_xy = to_metres(sub_lon, sub_lat, lat0)
    kv = np.array([max((float(v) for v in str(f["properties"].get("voltage") or "0").split(";") if v.strip().isdigit()), default=0.0) / 1000
                   for f in substations])
    names = [f["properties"].get("name") or f"unnamed {f['id']}" for f in substations]

    line_lonlat = []
    for feature in lines:
        geometry = feature["geometry"]
        parts = [geometry["coordinates"]] if geometry["type"] == "LineString" else geometry["coordinates"]
        line_lonlat += [np.asarray(part, dtype="float64")[:, :2] for part in parts if len(part) >= 2]
    lines_xy = [to_metres(xy[:, 0], xy[:, 1], lat0) for xy in line_lonlat]
    graph = build_graph(sub_xy, lines_xy)

    # Sources: lines with a point outside the boundary (the 100 m grid is empty there), and the top-voltage substations.
    sources = {("line", j) for j, xy in enumerate(line_lonlat) if np.isnan(grid.sample("flood_coast", xy[:, 0], xy[:, 1])).any()}
    lines_leaving = len(sources)
    if kv.max() > 0:
        sources |= {("sub", int(i)) for i in np.flatnonzero(kv == kv.max())}

    # Substations with no path to a source before anything is removed (no mapped line: traction rectifiers,
    # private yards) serve nobody in this model; their residents hang on the nearest connected substation.
    cell_xy = to_metres(cell_lon, cell_lat, lat0)
    unconnected = dark_substations(graph, sources, len(substations))
    _, naive = cKDTree(sub_xy).query(cell_xy)
    residents_near_unconnected = float(people[rows, cols][np.isin(naive, unconnected)].sum())
    serving = np.array([i for i in range(len(substations)) if i not in set(unconnected)])
    _, pick = cKDTree(sub_xy[serving]).query(cell_xy)
    nearest = serving[pick]
    served = np.bincount(nearest, weights=people[rows, cols], minlength=len(substations))
    total = float(served.sum())

    plan = common.read_plan(city)
    served_plan = plan_elsewhere = None
    if plan is not None:
        served_plan = np.bincount(nearest, weights=plan.zero("population_plan")[rows, cols], minlength=len(substations))
        plan_elsewhere = float(plan.zero("population_plan").sum() - served_plan.sum())  # newcomers in cells empty today
    return SimpleNamespace(
        grid=grid, people=people, rows=rows, cols=cols, cell_lon=cell_lon, cell_lat=cell_lat, substations=substations, sub_lon=sub_lon, sub_lat=sub_lat, kv=kv, names=names, line_lonlat=line_lonlat, lines_xy=lines_xy, graph=graph, sources=sources, lines_leaving=lines_leaving, unconnected=unconnected, residents_near_unconnected=residents_near_unconnected, nearest=nearest, served=served, total=total, served_plan=served_plan, plan_elsewhere=plan_elsewhere)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--city", required=True)
    parser.add_argument("--log", action="store_true")
    args = parser.parse_args()
    city = common.city_config(args.city)
    s = study(city)
    grid, people, rows, cols, substations, sub_lon, sub_lat, kv, names = (
        s.grid, s.people, s.rows, s.cols, s.substations, s.sub_lon, s.sub_lat, s.kv, s.names)
    cell_lon, cell_lat, line_lonlat, lines_xy, graph, sources = s.cell_lon, s.cell_lat, s.line_lonlat, s.lines_xy, s.graph, s.sources
    lines_leaving, unconnected, residents_near_unconnected = s.lines_leaving, s.unconnected, s.residents_near_unconnected
    nearest, served, total, served_plan, plan_elsewhere = s.nearest, s.served, s.total, s.served_plan, s.plan_elsewhere

    def case(removed: tuple[int, ...]) -> dict:
        dark = dark_substations(graph, sources, len(substations), removed)
        residents = float(served[dark].sum())
        out = {"off": [names[i] for i in removed], "off_index": list(removed), "dark_index": dark,
               "residents_dark": round(residents), "share": round(residents / total, 4)}
        if served_plan is not None:
            out["residents_dark_plan"] = round(float(served_plan[dark].sum()))
        return out

    base = case(())
    base_set = set(base["dark_index"])
    n1 = sorted((case((i,)) for i in range(len(substations))), key=lambda c: -c["residents_dark"])
    n2 = sorted((case(pair) for pair in itertools.combinations(range(len(substations)), 2)), key=lambda c: -c["residents_dark"])
    for c in n1 + n2:
        c["added_by_the_loss"] = c["residents_dark"] - base["residents_dark"]
    cascades = sum(1 for c in n1 if set(c["dark_index"]) - base_set - set(c["off_index"]))

    hazards = {}
    flags = {}
    for hazard, band in HAZARD_BANDS.items():
        in_zone = np.nan_to_num(grid.sample(band, sub_lon, sub_lat)) >= 0.5
        flags[hazard] = in_zone
        hazards[hazard] = {**case(tuple(int(i) for i in np.flatnonzero(in_zone))), "substations_in_zone": int(in_zone.sum())}
        hazards[hazard]["added_by_the_loss"] = hazards[hazard]["residents_dark"] - base["residents_dark"]

    touching = sum(1 for j in range(len(lines_xy)) if any(n[0] == "sub" for n in graph[("line", j)]))
    subs_with_line = sum(1 for i in range(len(substations)) if graph.degree(("sub", i)) > 0)
    table = [{"index": i, "name": names[i], "kv": float(kv[i]), "lon": round(float(sub_lon[i]), 6), "lat": round(float(sub_lat[i]), 6),
              "residents_served": round(float(served[i])), "touches_a_line": graph.degree(("sub", i)) > 0,
              "dark_with_nothing_removed": i in base_set,
              "zones": [h for h in HAZARD_BANDS if flags[h][i]]} for i in range(len(substations))]

    folder = common.out_dir(city)
    cells = [[round(float(lo), 5), round(float(la), 5), round(float(p), 1), int(s)]
             for lo, la, p, s in zip(cell_lon, cell_lat, people[rows, cols], nearest)]
    (folder / "grid_outage_cells.json").write_text(json.dumps(
        {"columns": ["lon", "lat", "residents", "substation_index"], "cells": cells}, separators=(",", ":")) + "\n")
    _picture(folder / "img" / "grid_outage.png", grid, people, rows, cols, nearest, line_lonlat, sub_lon, sub_lat,
             n1[0], hazards["liquefaction"], total, city["name"])

    result = {
        "city": city["key"], "scenario": "grid loss, by accident, attack or hazard", "kind": "own model (networkx) on toolkit features",
        "inputs": {"substations": city["substations"], "power_lines": city["power_lines"], "grid_100m": city["grid_100m_hazards"],
                   "check_city": city["check_city"]},
        "timestep": "none: a static connectivity study",
        "residents": round(total), "substations": len(substations), "power_line_parts": len(lines_xy),
        "data_quality": {
            "substations_touching_a_line": subs_with_line, "lines_touching_a_substation": touching,
            "lines_leaving_the_boundary": lines_leaving, "substations_with_a_voltage": int((kv > 0).sum()),
            "top_voltage_kv": float(kv.max()), "single_losses_that_darken_another_substation": cascades,
            "substations_left_out_no_path_to_a_source": [names[i] for i in unconnected],
            "residents_nearest_to_a_left_out_substation": round(residents_near_unconnected),
        },
        "nothing_removed": base, "n1_worst": n1[:8], "n2_worst": n2[:5], "hazard_compound": hazards,
        "substations_table": table, "cells_file": "grid_outage_cells.json",
        "design": None if served_plan is None else {
            "plan": city["plan"], "residents_in_cells_empty_today_not_assigned": round(plan_elsewhere),
            "note": "residents_dark_plan in every case: the same lost substations, the residents where the re-housing plan "
                    "puts them. Cells that are empty today and receive residents are not hung on a substation here.",
        },
        "check": {"check_city_population": round(float(common.check_city(city)["population_2025"]), 1),
                  "residents_hung_on_substations": round(total, 1)},
        "assumptions": [
            "Nearest connected substation serves each cell: the real feeder areas are not in the data.",
            "A substation with no path to a source in the map (no mapped line) is left out as a supplier; it is listed under data_quality.",
            f"A line within {SNAP_M:.0f} m of a substation is connected to it; line ends within {SNAP_M:.0f} m are joined.",
            "Power enters at the top-voltage substations and on every line that leaves the boundary.",
            "A substation in a hazard zone (half or more of its 100 m cell) is lost when the hazard strikes: a worst case, not a fragility estimate.",
            "No load flow: a substation with any path to a source counts as lit, however thin the path.",
        ],
        "use": "Scenario picture and a ranking of where a microgrid matters most. Residents per substation are sums of the "
               "toolkit's population band; which cells a substation serves is our assumption.",
    }
    if args.log:
        numbers = {
            f"{city['key']}.sim.grid.nothing_removed.residents_dark": (base["residents_dark"], "residents"),
            f"{city['key']}.sim.grid.n1_worst.residents_dark": (n1[0]["residents_dark"], "residents"),
            f"{city['key']}.sim.grid.n2_worst.residents_dark": (n2[0]["residents_dark"], "residents"),
            **{f"{city['key']}.sim.grid.{h}.residents_dark": (v["residents_dark"], "residents") for h, v in hazards.items()},
        }
        sources_files = grid.sources + [common.rel(common.file_of(city[k])) for k in ("substations", "power_lines")]
        result["receipt_record"] = common.log_own(
            "tools/hazards/grid_outage.py: population band summed over the 100 m cells whose nearest substation is switched "
            "off or has no path to a source in the substation and power-line graph (300 m snap)", sources_files, numbers)
    path = common.write_result(city, "grid_outage", result)
    print(json.dumps(result["data_quality"]))
    print("left out:", [names[i] for i in unconnected], "residents nearest to them:", round(residents_near_unconnected))
    print("nothing removed:", base["residents_dark"], "dark")
    for c in n1[:5]:
        print("N-1", c["off"], c["residents_dark"], f"{c['share']:.1%}", "plan", c.get("residents_dark_plan"))
    print("N-2", n2[0]["off"], n2[0]["residents_dark"], f"{n2[0]['share']:.1%}")
    for h, v in hazards.items():
        print(f"{h:13} {v['substations_in_zone']} substations in zone, {v['residents_dark']:,} dark ({v['share']:.1%}), plan {v.get('residents_dark_plan')}")
    print("wrote", common.rel(path))
    return 0


def _picture(path, grid, people, rows, cols, nearest, line_lonlat, sub_lon, sub_lat, worst, quake, total, name) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    west, south, east, north = grid.bounds
    aspect = 1 / np.cos(np.radians((south + north) / 2))
    level = np.clip(np.log1p(people[rows, cols]) / np.log1p(people.max()), 0.15, 1)
    fig, axes = plt.subplots(1, 2, figsize=(13, 8.2))
    for ax, case, title in ((axes[0], worst, f"Worst single loss: {', '.join(worst['off'])}"),
                            (axes[1], quake, "All substations on liquefiable ground lost")):
        dark = np.isin(nearest, case["dark_index"])
        img = np.full(people.shape + (3,), 0.07)
        img[rows[~dark], cols[~dark]] = np.column_stack([level, level * 0.85, level * 0.35])[~dark]
        img[rows[dark], cols[dark]] = np.column_stack([level * 0.25, level * 0.25, level * 0.5])[dark]
        ax.imshow(img, extent=[west, east, south, north], aspect=aspect)
        for xy in line_lonlat:
            ax.plot(xy[:, 0], xy[:, 1], color="#7fd3ff", lw=0.6, alpha=0.8)
        off = np.isin(np.arange(len(sub_lon)), case["off_index"])
        ax.scatter(sub_lon[~off], sub_lat[~off], s=28, color="white", edgecolor="black", zorder=5)
        ax.scatter(sub_lon[off], sub_lat[off], s=70, marker="X", color="#ff3b30", edgecolor="black", zorder=6)
        ax.set_xlim(west, east)
        ax.set_ylim(south, north)
        ax.set_axis_off()
        ax.set_title(f"{title}\n{case['residents_dark']:,} of {round(total):,} residents dark ({case['share']:.0%})", fontsize=9)
    fig.suptitle(f"{name}: grid loss on the toolkit's substations and power lines. Yellow lit, blue-grey dark, X switched off", fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


if __name__ == "__main__":
    raise SystemExit(main())
