"""The standing plan of a city: evacuation zones, shelters, walking routes, substation areas.

Built once from the impact tables, before any emergency. The rules (rules.py) then only decide
WHEN each part of the plan is put into action.

Assumptions, all ours, none from the toolkit (changing one changes the result):
"""

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

from impact import NEVER
from rules import Asset

ASSUMPTIONS = {
    "zone_band_m": 0.5,  # evacuation zones are bands of the flood level, like lettered surge zones
    "walk_speed_m_s": 1.0,  # slow walking pace, mixed population
    "mobilisation_h": 1.0,  # from the order to people leaving
    "shelter_min_footprint_m2": 1000.0,  # a candidate shelter is an existing large building
    "shelter_min_capacity": 500,  # persons; smaller buildings are not worth staffing
    "shelter_usable_share": 0.5,  # of the floor area
    "shelter_m2_per_person": 3.5,
    "storey_m": 3.0,  # floors from height where no floor count exists
    "shelter_dry_margin_m": 2.0,  # stays dry this far above the worst-case level
    "shelter_search_km": 2.5,
    "road_close_lead_h": 1.0,
    "substation_lead_h": 2.0,
    "substation_service": "every resident hangs on the nearest substation (the toolkit has no distribution network)",
    "shelters": "no toolkit layer names shelters; candidates are buildings, not designated sites",
}
__doc__ += "".join(f"\n    {key}: {value}" for key, value in ASSUMPTIONS.items())


def metric(lon, lat, lat0: float) -> np.ndarray:
    return np.column_stack([np.asarray(lon) * 111320.0 * np.cos(np.deg2rad(lat0)), np.asarray(lat) * 110574.0])


def road_graph(roads: list[dict], lat0: float):
    """Nodes are road vertices (rounded to about 1 m), edges follow the lines, weights in metres."""
    index, rows, cols, weights = {}, [], [], []
    for road in roads:
        xy = road["xy"]
        keys = [(round(float(x), 5), round(float(y), 5)) for x, y in xy]
        ids = [index.setdefault(key, len(index)) for key in keys]
        seg = metric(xy[:, 0], xy[:, 1], lat0)
        length = np.hypot(*np.diff(seg, axis=0).T)
        rows += ids[:-1]
        cols += ids[1:]
        weights += length.tolist()
    nodes = np.asarray(list(index.keys()), dtype="float64")
    graph = coo_matrix((weights, (rows, cols)), shape=(len(index), len(index))).tocsr()
    return nodes, graph


def build(impact: dict, top_level_m: float | None = None) -> dict:
    a, lat0 = ASSUMPTIONS, impact["lat0"]
    worst = impact["worst_case_level_m"] if top_level_m is None else top_level_m
    level, pop, transform = impact["flood_level"], impact["population"], impact["transform"]

    # Residents by the level at which their cell floods.
    rows, cols = np.nonzero((pop > 0) & (level >= 0) & (level <= worst + a["zone_band_m"]))
    lon, lat = transform * (cols + 0.5, rows + 0.5)
    cell_xy, cell_pop, cell_level = metric(lon, lat, lat0), pop[rows, cols], level[rows, cols]

    # Candidate shelters: large buildings on ground that stays dry, outside the toolkit's flood zones.
    b = impact["buildings"]
    floors = np.maximum(np.maximum(b["floors"], np.floor(b["height_m"] / a["storey_m"])), 1)
    capacity = np.floor(b["area_m2"] * floors * a["shelter_usable_share"] / a["shelter_m2_per_person"])
    dry = (b["floods_at_m"] >= min(worst + a["shelter_dry_margin_m"], NEVER)) & ~b["in_toolkit_flood_zone"]
    big = (b["area_m2"] >= a["shelter_min_footprint_m2"]) & (capacity >= a["shelter_min_capacity"])
    cand = np.nonzero(dry & big & np.isfinite(b["floods_at_m"]))[0]
    cand_xy = metric(b["lon"][cand], b["lat"][cand], lat0)
    if len(cell_xy) and len(cand):
        near = cKDTree(cell_xy).query(cand_xy)[0] <= a["shelter_search_km"] * 1000
        cand, cand_xy = cand[near], cand_xy[near]

    # Walking distance on the toolkit's roads from every cell to its nearest candidate shelter.
    nodes, graph = road_graph(impact["roads"], lat0)
    node_xy = metric(nodes[:, 0], nodes[:, 1], lat0)
    tree = cKDTree(node_xy)
    shelter_snap, shelter_node = tree.query(cand_xy) if len(cand) else (np.array([]), np.array([], dtype=int))
    cell_snap, cell_node = tree.query(cell_xy) if len(cell_xy) else (np.array([]), np.array([], dtype=int))
    walk = np.full(len(cell_xy), np.inf)
    chosen = np.full(len(cell_xy), -1)
    if len(cand) and len(cell_xy):
        dist, _, source = dijkstra(graph, directed=False, indices=np.unique(shelter_node), min_only=True, return_predecessors=True)
        node_to_cand = {int(n): i for i, n in enumerate(shelter_node)}  # one shelter per node: the last listed
        walk = dist[cell_node] + cell_snap
        reachable = np.isfinite(walk)
        chosen[reachable] = [node_to_cand[int(s)] for s in source[cell_node[reachable]]]

    edges = np.round(np.arange(1.0, worst + a["zone_band_m"] + 1e-6, a["zone_band_m"]), 2)
    zones, shelters_used = [], {}
    lower = -0.01
    for number, upper in enumerate(edges, start=1):
        inside = (cell_level > lower) & (cell_level <= upper)
        lower = upper
        if not inside.any() or cell_pop[inside].sum() < 1:
            continue
        routed = inside & np.isfinite(walk)
        order = np.argsort(walk[routed])
        cum = np.cumsum(cell_pop[routed][order])
        p90_m = float(walk[routed][order][np.searchsorted(cum, 0.9 * cum[-1])]) if routed.any() else float("nan")
        walk_h = p90_m / a["walk_speed_m_s"] / 3600 if routed.any() else 2.0
        demand = {}
        for c, p in zip(chosen[routed], cell_pop[routed]):
            demand[int(c)] = demand.get(int(c), 0.0) + float(p)
        for c, p in demand.items():
            shelters_used.setdefault(c, {"residents": 0.0, "first_zone": number})["residents"] += p
        zones.append(
            Asset(
                "zone", f"zone {number}", float(cell_level[inside].min()), a["mobilisation_h"] + walk_h,
                {
                    "floods_from_m": float(cell_level[inside].min()), "floods_up_to_m": float(upper),
                    "residents": round(float(cell_pop[inside].sum())),
                    "residents_without_route": round(float(cell_pop[inside & ~np.isfinite(walk)].sum())),
                    "walk_p90_min": round(walk_h * 60) if routed.any() else None,
                    "shelters": sorted(demand, key=demand.get, reverse=True),
                },
            )  # fmt: skip
        )

    for zone in zones:
        listed = []
        for c in zone.facts["shelters"]:
            i, use = cand[c], shelters_used[c]
            listed.append(
                {
                    "name": f"shelter {c}", "lon": round(float(b["lon"][i]), 5), "lat": round(float(b["lat"][i]), 5),
                    "footprint_m2": round(float(b["area_m2"][i])), "floors_assumed": int(floors[i]),
                    "capacity": int(capacity[i]), "residents_assigned_all_zones": round(use["residents"]),
                    "over_capacity": bool(use["residents"] > capacity[i]), "first_opened_for": f"zone {use['first_zone']}",
                }
            )  # fmt: skip
        zone.facts["shelters"] = listed

    # Roads, grouped by the 0.1 m step at which water reaches them.
    road_groups = {}
    for road in impact["roads"]:
        if 0 <= road["floods_at_m"] <= worst + a["zone_band_m"]:
            group = road_groups.setdefault(round(road["floods_at_m"], 1), {"segments": 0, "km": 0.0, "named": {}})
            group["segments"] += 1
            group["km"] += road["km"]
            if road["name"] and road["class"] not in ("footway", "path", "steps", "cycleway", "pedestrian"):
                group["named"][road["name"]] = group["named"].get(road["name"], 0.0) + road["km"]
    road_assets = [
        Asset(
            "roads", f"roads at {lv:.1f} m", lv, a["road_close_lead_h"],
            {"segments": g["segments"], "km": round(g["km"], 1), "longest_named": sorted(g["named"], key=g["named"].get, reverse=True)[:5]},
        )  # fmt: skip
        for lv, g in sorted(road_groups.items())
    ]

    # Substations: who hangs on each, and at which level it floods.
    subs = impact["substations"]
    sub_assets = []
    if subs:
        prow, pcol = np.nonzero(pop > 0)
        plon, plat = transform * (pcol + 0.5, prow + 0.5)
        owner = cKDTree(metric([s["lon"] for s in subs], [s["lat"] for s in subs], lat0)).query(metric(plon, plat, lat0))[1]
        served = np.bincount(owner, weights=pop[prow, pcol], minlength=len(subs))
        for i, sub in enumerate(subs):
            if 0 <= sub["floods_at_m"] <= worst + a["zone_band_m"]:
                sub_assets.append(
                    Asset(
                        "substation", f"substation {i} ({sub['name'] or 'unnamed'})", sub["floods_at_m"], a["substation_lead_h"],
                        {"lon": round(sub["lon"], 5), "lat": round(sub["lat"], 5), "residents_on_it": round(float(served[i]))},
                    )  # fmt: skip
                )

    return {
        "worst_case_level_m": worst,
        "assets": zones + sub_assets + road_assets,
        "candidate_shelters": int(len(cand)),
        "road_nodes": int(len(nodes)),
        "assumptions": ASSUMPTIONS,
    }
