"""Evacuation rule for the new blocks of a style: two ways out by road, and a refuge in walking reach (#i78).

Lessons behind it (docs/research/city-lessons.md): Athens, Mati 2018 (dead-end streets), Rio (every alarm
needs an escape route), Paris (a refuge within walking distance). Builds on tools/protect.py (#i65), which
measures the refuge reach of the residents who stay in a zone.

Data from the toolkit: the road features of the city (`export_features`, class only), the 100 m grid
(population, built surface, the four ground-zone bands). The new-home cells come from data/styles/ (our design).

Model (ours):
- **Street graph.** Every vertex of a road is a node; two roads meet where they share a vertex. The car graph
  holds the classes of CAR_CLASSES, the walking graph every class.
- **Two ways out.** A bridge is a road segment whose loss cuts the car graph in two. Take all bridges away: the
  largest piece left is the part of the city where every place has two road-disjoint ways to every other. A cell
  has two ways out when a car node within ACCESS_M of its centre lies in that piece. Roads that reach the city
  boundary continue outside, so their ends count as joined there.
- **Refuge.** As in protect.py: a land cell of the city outside all four ground zones. A cell on such ground is
  its own refuge; for any other cell the walk is the shortest path on the walking graph to a node in a refuge
  cell, plus the two straight ends.

Check: the residents of today's populated cells sum to the grid's population; the car graph's largest piece
without bridges is reported with its share of all car nodes; every new-home cell falls in exactly one class.

Run:  uv run --with networkx python tools/escape.py --city seattle [--styles compact_sponge] [--write] [--log]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parent / "hazards"))
import hazcommon as common  # noqa: E402

CAR_CLASSES = ("motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "residential", "living_street", "service")
GROUND_BANDS = {"flood_river": "flood_river:in_zone", "flood_coast": "flood_coast",
                "landslide": "landslide:in_zone", "liquefaction": "liquefaction:in_zone"}
ACCESS_M = 150.0  # assumption: a road node this close to the centre of a 100 m cell serves the cell
STRICT_ACCESS_M = 75.0  # sensitivity: the node has to lie in the cell or on its edge
REFUGE_M = 400.0  # the ticket's reach, the same as tools/protect.py
BOUNDARY_M = 150.0  # a dead end this close to the boundary is a road cut by the export, not a dead end
SETTLED = 1.0


def to_metres(lon, lat, lat0: float) -> np.ndarray:
    return np.column_stack([np.asarray(lon) * 111_320.0 * np.cos(np.radians(lat0)), np.asarray(lat) * 110_570.0])


def street_graph(lines: list[np.ndarray], lat0: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Nodes (lon, lat), edges (pairs of node indices, no doubles, no loops) and edge lengths in metres."""
    points = np.vstack(lines)
    nodes, inverse = np.unique(np.round(points, 7), axis=0, return_inverse=True)
    inverse = inverse.ravel()
    starts = np.cumsum([0] + [len(line) for line in lines])
    a = np.concatenate([inverse[s:e - 1] for s, e in zip(starts[:-1], starts[1:])])
    b = np.concatenate([inverse[s + 1:e] for s, e in zip(starts[:-1], starts[1:])])
    keep = a != b
    pairs = np.unique(np.sort(np.column_stack([a[keep], b[keep]]), axis=1), axis=0)
    xy = to_metres(nodes[:, 0], nodes[:, 1], lat0)
    return nodes, pairs, np.hypot(*(xy[pairs[:, 0]] - xy[pairs[:, 1]]).T)


def two_way_nodes(count: int, pairs: np.ndarray, joined_outside: np.ndarray) -> np.ndarray:
    """True for the nodes of the largest piece that is left when every bridge is taken away.

    `joined_outside` marks nodes where a road leaves the city; they are tied to one outside node, so a road
    that is only cut by the export is not counted as a dead end.
    """
    import networkx as nx

    outside = count
    graph = nx.Graph()
    graph.add_nodes_from(range(count + 1))
    graph.add_edges_from(pairs.tolist())
    graph.add_edges_from((int(i), outside) for i in np.flatnonzero(joined_outside))
    bridges = {frozenset(edge) for edge in nx.bridges(graph)}
    kept = np.array([edge for edge in graph.edges if frozenset(edge) not in bridges], dtype=int).reshape(-1, 2)
    matrix = coo_matrix((np.ones(len(kept)), (kept[:, 0], kept[:, 1])), shape=(count + 1, count + 1))
    _, label = connected_components(matrix, directed=False)
    sizes = np.bincount(label)
    return (label == int(np.argmax(sizes)))[:count]


def walk_m(count: int, pairs: np.ndarray, lengths: np.ndarray, sources: np.ndarray) -> np.ndarray:
    """Shortest path in metres from every node to the nearest source node."""
    if not sources.any():
        return np.full(count, np.inf)
    matrix = coo_matrix((lengths, (pairs[:, 0], pairs[:, 1])), shape=(count, count)).tocsr()
    return dijkstra(matrix, directed=False, indices=np.flatnonzero(sources), min_only=True)


def cell_access(cell_xy: np.ndarray, node_xy: np.ndarray, good: np.ndarray, reach_m: float = ACCESS_M) -> tuple[np.ndarray, np.ndarray]:
    """Per cell: is any node within reach, and is any node within reach a good one."""
    if not len(node_xy):
        return np.zeros(len(cell_xy), bool), np.zeros(len(cell_xy), bool)
    hits = cKDTree(node_xy).query_ball_point(cell_xy, reach_m)
    return np.array([len(h) > 0 for h in hits]), np.array([bool(good[h].any()) for h in hits])


def cell_walk(cell_xy: np.ndarray, node_xy: np.ndarray, node_walk: np.ndarray, reach_m: float = ACCESS_M) -> np.ndarray:
    """Per cell the shortest walk to a source: straight to a node within reach, then along the graph."""
    out = np.full(len(cell_xy), np.inf)
    if not len(node_xy):
        return out
    for i, hits in enumerate(cKDTree(node_xy).query_ball_point(cell_xy, reach_m)):
        if hits:
            out[i] = float(np.min(np.hypot(*(node_xy[hits] - cell_xy[i]).T) + node_walk[hits]))
    return out


def classes(residents: np.ndarray, has_road: np.ndarray, two_ways: np.ndarray, refuge_walk: np.ndarray) -> dict:
    """Residents by the rule: two ways out and a refuge within REFUGE_M. Every cell falls in exactly one class."""
    near = refuge_walk <= REFUGE_M
    total = float(residents.sum())
    parts = {
        "two_ways_and_refuge": two_ways & near,
        "one_way_out_only": has_road & ~two_ways & near,
        "no_road_in_reach": ~has_road & near,
        "refuge_out_of_reach": ~near,
    }
    out = {"residents": round(total), "cells": int(len(residents))}
    for name, mask in parts.items():
        out[name] = {"residents": round(float(residents[mask].sum())), "cells": int(mask.sum()),
                     "share": round(float(residents[mask].sum()) / total, 4) if total else 0.0}
    out["share_with_two_ways_out"] = round(float(residents[two_ways].sum()) / total, 4) if total else 0.0
    out["share_with_refuge_in_reach"] = round(float(residents[near].sum()) / total, 4) if total else 0.0
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--city", required=True, help="a key of tools/hazards/cities.json")
    parser.add_argument("--styles", default="", help="comma-separated style names; default all in data/styles/<city>.json")
    parser.add_argument("--write", action="store_true", help="data/escape/<city>.json and one GeoJSON of failing cells per style")
    parser.add_argument("--log", action="store_true", help="log the numbers as own numbers (calllog)")
    args = parser.parse_args(argv)
    city = common.city_config(args.city)
    root = common.ROOT
    grid = common.read_grid(city["grid_100m_hazards"])
    people = grid.zero("population")
    inside = np.isfinite(grid["population"]) | np.isfinite(grid["flood_coast"])
    ground = np.maximum.reduce([grid.zero(band) for band in GROUND_BANDS.values()])
    refuge_cell = inside & (ground == 0) & ((people > 0) | (grid.zero("built_surface") > 0))
    rows, cols = np.nonzero(inside)
    lat0 = float(np.mean((grid.transform * (cols + 0.5, rows + 0.5))[1]))

    def cell_value(array: np.ndarray, lon, lat, fill):
        col, row = (~grid.transform) * (np.asarray(lon), np.asarray(lat))
        col, row = np.floor(col).astype(int), np.floor(row).astype(int)
        ok = (row >= 0) & (row < array.shape[0]) & (col >= 0) & (col < array.shape[1])
        out = np.full(len(ok), fill, dtype=array.dtype)
        out[ok] = array[row[ok], col[ok]]
        return out

    roads = common.load_features(city["roads"])
    kinds = np.array([f["properties"].get("class") or "unknown" for f in roads])
    lines = [np.asarray(f["geometry"]["coordinates"], dtype="float64")[:, :2] for f in roads]
    car_lines = [line for line, kind in zip(lines, kinds) if kind in CAR_CLASSES and len(line) >= 2]
    all_lines = [line for line in lines if len(line) >= 2]

    car_nodes, car_pairs, _ = street_graph(car_lines, lat0)
    car_xy = to_metres(car_nodes[:, 0], car_nodes[:, 1], lat0)
    degree = np.bincount(car_pairs.ravel(), minlength=len(car_nodes))
    node_inside = cell_value(inside, car_nodes[:, 0], car_nodes[:, 1], False)
    # A dead end next to the boundary: any of the four points BOUNDARY_M away lies outside the city.
    step_lon, step_lat = BOUNDARY_M / (111_320.0 * np.cos(np.radians(lat0))), BOUNDARY_M / 110_570.0
    near_edge = np.zeros(len(car_nodes), bool)
    for dx, dy in ((step_lon, 0), (-step_lon, 0), (0, step_lat), (0, -step_lat)):
        near_edge |= ~cell_value(inside, car_nodes[:, 0] + dx, car_nodes[:, 1] + dy, False)
    joined_outside = ~node_inside | ((degree == 1) & near_edge)
    core = two_way_nodes(len(car_nodes), car_pairs, joined_outside)

    walk_nodes, walk_pairs, walk_lengths = street_graph(all_lines, lat0)
    walk_xy = to_metres(walk_nodes[:, 0], walk_nodes[:, 1], lat0)
    node_walk = walk_m(len(walk_nodes), walk_pairs, walk_lengths, cell_value(refuge_cell, walk_nodes[:, 0], walk_nodes[:, 1], False))

    def judge(lon: np.ndarray, lat: np.ndarray, reach_m: float = ACCESS_M) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        xy = to_metres(lon, lat, lat0)
        has_road, two_ways = cell_access(xy, car_xy, core, reach_m)
        own_refuge = cell_value(refuge_cell, lon, lat, False)
        walk = np.where(own_refuge, 0.0, cell_walk(xy, walk_xy, node_walk, reach_m))
        return has_road, two_ways, walk, own_refuge

    # Today: every populated cell of the city, by the same rule.
    t_rows, t_cols = np.nonzero(inside & (people >= SETTLED))
    t_lon, t_lat = grid.transform * (t_cols + 0.5, t_rows + 0.5)
    t_people = people[t_rows, t_cols]
    today = classes(t_people, *judge(np.asarray(t_lon), np.asarray(t_lat))[:3])
    strict_today = classes(t_people, *judge(np.asarray(t_lon), np.asarray(t_lat), STRICT_ACCESS_M)[:3])
    today["with_a_node_within_75_m"] = {k: strict_today[k] for k in ("share_with_two_ways_out", "share_with_refuge_in_reach")} | {
        "two_ways_and_refuge_share": strict_today["two_ways_and_refuge"]["share"]}

    meta = json.loads((root / "data" / "styles" / f"{city['key']}.json").read_text())
    names = [s for s in args.styles.split(",") if s] or list(meta["styles"])
    styles, fails = {}, {}
    for name in names:
        path = root / "data" / "styles" / f"{city['key']}-{name}.geojson"
        homes = [f for f in json.loads(path.read_text())["features"] if f["properties"].get("kind") == "new homes"]
        rings = [np.asarray(f["geometry"]["coordinates"][0], dtype="float64")[:-1, :2] for f in homes]
        lon = np.array([ring[:, 0].mean() for ring in rings])
        lat = np.array([ring[:, 1].mean() for ring in rings])
        after = np.array([float(f["properties"]["residents"]) for f in homes])
        arriving = np.clip(after - np.array([float(f["properties"].get("residents_today") or 0.0) for f in homes]), 0.0, None)
        has_road, two_ways, walk, own_refuge = judge(lon, lat)
        result = classes(arriving, has_road, two_ways, walk)
        result["all_residents_of_the_new_home_cells"] = classes(after, has_road, two_ways, walk)
        strict = classes(arriving, *judge(lon, lat, STRICT_ACCESS_M)[:3])
        result["with_a_node_within_75_m"] = {k: strict[k] for k in ("share_with_two_ways_out", "share_with_refuge_in_reach")} | {
            "two_ways_and_refuge_share": strict["two_ways_and_refuge"]["share"], "no_road_in_reach_cells": strict["no_road_in_reach"]["cells"]}
        on_ground_zone = ~own_refuge
        result["arriving_on_ground_touched_by_a_zone"] = {
            "residents": round(float(arriving[on_ground_zone].sum())), "cells": int(on_ground_zone.sum()),
            "of_them_refuge_within_reach": round(float(arriving[on_ground_zone & (walk <= REFUGE_M)].sum())),
            "median_walk_m": round(float(np.median(walk[on_ground_zone & np.isfinite(walk)])), 0) if (on_ground_zone & np.isfinite(walk)).any() else None,
        }
        failing = ~(two_ways & (walk <= REFUGE_M))
        result["rule"] = {"cells_barred": int(failing.sum()), "arriving_residents_to_place_elsewhere": round(float(arriving[failing].sum())),
                          "file": f"data/escape/{city['key']}-{name}-fail.geojson"}
        result["source"] = common.rel(path)
        styles[name] = result
        fails[name] = {"type": "FeatureCollection", "features": [
            {"type": "Feature", "geometry": homes[i]["geometry"],
             "properties": {"style": name, "arriving": round(float(arriving[i]), 1), "residents": round(float(after[i]), 1),
                            "reason": "refuge out of reach" if walk[i] > REFUGE_M else ("no road in reach" if not has_road[i] else "one way out only"),
                            "walk_to_refuge_m": None if not np.isfinite(walk[i]) else round(float(walk[i]))}}
            for i in np.flatnonzero(failing)]}

    out = {
        "city": city["key"], "ticket": "#i78", "kind": "own model (street graph) on toolkit roads and zone bands, for the new-home cells of our styles",
        "inputs": {"roads": city["roads"], "grid_100m": city["grid_100m_hazards"], "styles": f"data/styles/{city['key']}.json"},
        "rule": f"two ways out by road and a refuge within {REFUGE_M:.0f} m on foot",
        "graph": {
            "road_features": len(roads), "car_features": len(car_lines), "car_classes": list(CAR_CLASSES),
            "car_nodes": int(len(car_nodes)), "car_segments": int(len(car_pairs)),
            "car_nodes_with_two_ways_out": int(core.sum()), "share_of_car_nodes": round(float(core.mean()), 4),
            "car_nodes_joined_outside_the_boundary": int(joined_outside.sum()),
            "walk_nodes": int(len(walk_nodes)), "walk_segments": int(len(walk_pairs)),
            "refuge_cells": int(refuge_cell.sum()), "city_cells": int(inside.sum()),
        },
        "today": today, "styles": styles,
        "check": {"grid_population": round(float(people[inside].sum())), "residents_in_settled_cells_today": today["residents"],
                  "residents_in_cells_under_one_resident": round(float(people[inside & (people < SETTLED)].sum()))},
        "assumptions": [
            f"A road node within {ACCESS_M:.0f} m of the centre of a 100 m cell serves the cell; the new blocks' own streets are not designed yet.",
            "Two ways out means two road-disjoint routes inside the car graph (no bridge between the cell and the rest). One-way streets, "
            "lanes, traffic and a road closed by the hazard itself are not modelled.",
            "Car classes: " + ", ".join(CAR_CLASSES) + ". Service roads count, so a block reached through a parking aisle counts as reached.",
            f"A road end within {BOUNDARY_M:.0f} m of the boundary, or outside it, continues outside the city.",
            "A refuge is any land cell (residents or built surface) outside the river flood, coastal flood, landslide and liquefaction zones, "
            "as in tools/protect.py: safe ground, not a shelter with a roof and beds (#i17).",
            "Walking uses every road class, footways and steps included, at their mapped length; slopes are not counted.",
        ],
        "use": "A test of a style's new blocks and a list of cells a solver rule would bar. No exposure count comes from it.",
    }
    for name, result in styles.items():
        print(f"{name:16} arriving {result['residents']:7,}  two ways {result['share_with_two_ways_out']:.1%}  refuge {result['share_with_refuge_in_reach']:.1%}  "
              f"both {result['two_ways_and_refuge']['share']:.1%}  barred cells {result['rule']['cells_barred']}  "
              f"(75 m: both {result['with_a_node_within_75_m']['two_ways_and_refuge_share']:.1%})")
    print(f"{'today':16} residents {today['residents']:7,}  two ways {today['share_with_two_ways_out']:.1%}  refuge {today['share_with_refuge_in_reach']:.1%}  "
          f"both {today['two_ways_and_refuge']['share']:.1%}  (75 m: both {today['with_a_node_within_75_m']['two_ways_and_refuge_share']:.1%})")
    print(json.dumps(out["graph"]))
    print("check", json.dumps(out["check"]))

    if args.log:
        key = f"{city['key']}.escape"
        numbers = {f"{key}.today.share_with_two_ways_out": (today["share_with_two_ways_out"], "share"),
                   f"{key}.today.two_ways_and_refuge.share": (today["two_ways_and_refuge"]["share"], "share")}
        for name, result in styles.items():
            numbers[f"{key}.{name}.arriving_residents"] = (result["residents"], "residents")
            numbers[f"{key}.{name}.share_with_two_ways_out"] = (result["share_with_two_ways_out"], "share")
            numbers[f"{key}.{name}.share_with_refuge_in_reach"] = (result["share_with_refuge_in_reach"], "share")
            numbers[f"{key}.{name}.two_ways_and_refuge.share"] = (result["two_ways_and_refuge"]["share"], "share")
            numbers[f"{key}.{name}.cells_barred"] = (result["rule"]["cells_barred"], "cells")
        sources = grid.sources + [common.rel(common.file_of(city["roads"]))] + [r["source"] for r in styles.values()]
        out["receipt_record"] = common.log_own(
            "tools/escape.py: residents arriving in the new-home cells of a style, summed over the cells that have a car-road node of "
            f"the bridge-free core within {ACCESS_M:.0f} m and a refuge cell within {REFUGE_M:.0f} m on the road graph", sources, numbers)
    if args.write:
        folder = root / "data" / "escape"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{city['key']}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
        for name, collection in fails.items():
            (folder / f"{city['key']}-{name}-fail.geojson").write_text(json.dumps(collection, separators=(",", ":")) + "\n")
        print("wrote", f"data/escape/{city['key']}.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
