"""Evacuation by car out of the river flood zone, car by car with SUMO (#i26).

Data from the toolkit: roads (class, id, name only), the river flood zone and population at 20 m,
and the 100 m liquefaction and landslide zones, so that shelters stand on ground outside every zone.

Model (ours): a box around the densest part of the flood zone. Roads become a SUMO network; residents
in the zone become cars that leave within half an hour for the nearest shelter. Run with few and with
more shelters. Lanes, speeds, two-way roads, residents per car and the shelter sites are assumptions.

Check: every car of the demand is accounted for (arrived, or still driving at the cut-off, which is
then reported as INCONCLUSIVE for the tail), and the residents in the box against the zone's total.

Run:  uv run --with eclipse-sumo --with sumolib python tools/hazards/evacuation.py --city seattle [--log]
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

import hazcommon as common

# class: (lanes per direction, speed km/h). Assumptions: the toolkit's roads carry no lanes, speeds or directions.
DRIVE = {
    "motorway": (2, 90), "trunk": (2, 70), "primary": (2, 50), "secondary": (1, 50), "tertiary": (1, 40),
    "unclassified": (1, 30), "residential": (1, 30), "living_street": (1, 15), "service": (1, 15),
}
RESIDENTS_PER_CAR = 2.5  # assumption
MAX_CARS = 4000  # keeps one run to minutes; the share simulated is reported
DEPART_WINDOW_S = 1800  # assumption: everyone leaves within half an hour of the warning
END_S = 10800
BOX_HALF_KM = 2.5
SHELTER_COUNTS = (3, 8)
TRACK_PERIOD_S = 20


def densest_box(weight: np.ndarray, grid: common.Grid, half_km: float) -> list[float]:
    """[west, south, east, north] of the box of that half-width holding the most of `weight`."""
    from scipy import ndimage

    rows = max(int(round(half_km / (111.32 * abs(grid.transform.e)))), 1)
    lat = grid.transform.f + grid.shape[0] / 2 * grid.transform.e
    cols = max(int(round(half_km / (111.32 * np.cos(np.radians(lat)) * grid.transform.a))), 1)
    total = ndimage.uniform_filter(weight, size=(2 * rows + 1, 2 * cols + 1), mode="constant")
    r, c = np.unravel_index(int(np.argmax(total)), total.shape)
    west, north = grid.transform * (max(c - cols, 0), max(r - rows, 0))
    east, south = grid.transform * (min(c + cols + 1, grid.shape[1]), min(r + rows + 1, grid.shape[0]))
    return [west, south, east, north]


def far_apart(candidates: np.ndarray, centre: np.ndarray, k: int) -> list[int]:
    """k of the candidate points: the one nearest the centre first, then always the one farthest from those chosen."""
    chosen = [int(np.argmin(np.linalg.norm(candidates - centre, axis=1)))]
    while len(chosen) < min(k, len(candidates)):
        d = np.min(np.linalg.norm(candidates[:, None, :] - candidates[chosen][None, :, :], axis=2), axis=1)
        chosen.append(int(np.argmax(d)))
    return chosen


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--city", required=True)
    parser.add_argument("--log", action="store_true")
    args = parser.parse_args()
    import sumolib

    city = common.city_config(args.city)
    folder = common.out_dir(city)
    rng = np.random.default_rng(7)
    bin_dir = Path(sys.executable).parent
    grid = common.read_mosaic(city["grids_20m"])
    coarse = common.read_grid(city["grid_100m_hazards"])
    inside = common.inside_boundary(grid, city)
    people = np.where(inside, grid.zero("population"), 0.0)
    zone_share = np.where(inside, grid.zero("flood_river:in_zone"), 0.0)
    box = densest_box(people * zone_share, grid, BOX_HALF_KM)
    west, south, east, north = box
    cos0 = np.cos(np.radians((south + north) / 2))

    def metres(lon, lat):
        return np.column_stack([(np.asarray(lon) - west) * 111_320.0 * cos0, (np.asarray(lat) - south) * 110_570.0])

    def lonlat(xy):
        return np.column_stack([xy[:, 0] / (111_320.0 * cos0) + west, xy[:, 1] / 110_570.0 + south])

    # Network from the toolkit's roads inside the box.
    t0 = time.time()
    work = Path(tempfile.mkdtemp(prefix="sumo-evac-"))
    nodes: dict[tuple[int, int], str] = {}
    edge_lines, classes, segments = [], {}, 0
    for feature in common.load_features(city["roads"]):
        cls = feature["properties"].get("class")
        geometry = feature["geometry"]
        if cls not in DRIVE or geometry["type"] != "LineString":
            continue
        ll = np.asarray(geometry["coordinates"], dtype="float64")[:, :2]
        mid = ll.mean(axis=0)
        if not (west <= mid[0] <= east and south <= mid[1] <= north):
            continue
        xy = metres(ll[:, 0], ll[:, 1])
        a = nodes.setdefault((round(xy[0, 0]), round(xy[0, 1])), f"n{len(nodes)}")
        b = nodes.setdefault((round(xy[-1, 0]), round(xy[-1, 1])), f"n{len(nodes)}")
        if a == b:
            continue
        lanes, kmh = DRIVE[cls]
        classes[cls] = classes.get(cls, 0) + 1
        shape = " ".join(f"{x:.1f},{y:.1f}" for x, y in xy)
        back = " ".join(f"{x:.1f},{y:.1f}" for x, y in xy[::-1])
        edge_lines.append(f'<edge id="e{segments}" from="{a}" to="{b}" numLanes="{lanes}" speed="{kmh / 3.6:.2f}" shape="{shape}"/>')
        edge_lines.append(f'<edge id="r{segments}" from="{b}" to="{a}" numLanes="{lanes}" speed="{kmh / 3.6:.2f}" shape="{back}"/>')
        segments += 1
    (work / "plain.nod.xml").write_text(
        "<nodes>\n" + "\n".join(f'<node id="{n}" x="{k[0]}" y="{k[1]}"/>' for k, n in nodes.items()) + "\n</nodes>\n")
    (work / "plain.edg.xml").write_text("<edges>\n" + "\n".join(edge_lines) + "\n</edges>\n")
    run = subprocess.run(
        [str(bin_dir / "netconvert"), "--node-files", "plain.nod.xml", "--edge-files", "plain.edg.xml", "-o", "net.net.xml",
         "--keep-edges.components", "1", "--no-turnarounds", "true", "--junctions.join", "true", "--no-warnings", "true",
         "--offset.disable-normalization", "true"],
        cwd=work, capture_output=True, text=True)
    if run.returncode != 0:
        raise SystemExit("netconvert failed: " + run.stderr[-800:])
    net = sumolib.net.readNet(str(work / "net.net.xml"))
    edges = [e for e in net.getEdges() if e.allows("passenger")]
    mid_xy = np.array([sumolib.geomhelper.positionAtShapeOffset(e.getShape(), e.getLength() / 2) for e in edges])
    tree = cKDTree(mid_xy)
    network = {"build_seconds": round(time.time() - t0, 1), "road_segments_in_box": segments, "by_class": classes,
               "junctions": len(net.getNodes()), "directed_edges": len(edges),
               "lane_km": round(sum(e.getLength() * e.getLaneNumber() for e in edges) / 1000, 1)}
    print("network", json.dumps(network))

    # Demand: residents in the zone inside the box. Shelters: road edges beside ground outside every zone.
    rows, cols = np.indices(grid.shape)
    lon, lat = grid.transform * (cols + 0.5, rows + 0.5)
    in_box = (lon >= west) & (lon <= east) & (lat >= south) & (lat <= north) & inside
    origin = in_box & (zone_share >= 0.5) & (people > 0)
    residents_in_box = float((people * zone_share)[in_box].sum())
    cars_needed = float(people[origin].sum()) / RESIDENTS_PER_CAR
    n_cars = int(min(cars_needed, MAX_CARS))
    pick = rng.choice(int(origin.sum()), size=n_cars, p=people[origin] / people[origin].sum())
    start_xy = metres(lon[origin][pick], lat[origin][pick])
    _, from_idx = tree.query(start_xy)

    safe = in_box & (zone_share == 0) & (grid.zero("flood_coast") == 0)
    for band in ("liquefaction:in_zone", "landslide:in_zone"):
        safe &= np.nan_to_num(coarse.onto(grid, band), nan=1.0) < 0.5
    dist, near = tree.query(metres(lon[safe], lat[safe]))
    candidates = np.unique(near[dist < 60])
    centre = start_xy.mean(axis=0)

    def simulate(k: int, track: bool) -> dict:
        t1 = time.time()
        run_dir = work / f"shelters_{k}"
        run_dir.mkdir()
        shelters = candidates[far_apart(mid_xy[candidates], centre, k)]
        to_idx = shelters[np.argmin(np.linalg.norm(start_xy[:, None, :] - mid_xy[shelters][None, :, :], axis=2), axis=1)]
        departs = np.sort(rng.uniform(0, DEPART_WINDOW_S, n_cars))
        trips = ["<routes>", '<vType id="car" accel="2.6" decel="4.5" length="5" maxSpeed="30"/>']
        count = 0
        for i in range(n_cars):
            a, b = edges[from_idx[i]].getID(), edges[to_idx[i]].getID()
            if a != b:
                trips.append(f'<trip id="v{i}" type="car" depart="{departs[i]:.1f}" from="{a}" to="{b}"/>')
                count += 1
        trips.append("</routes>")
        (run_dir / "trips.xml").write_text("\n".join(trips))
        cmd = [str(bin_dir / "sumo"), "-n", str(work / "net.net.xml"), "-r", "trips.xml", "--tripinfo-output", "tripinfo.xml",
               "--end", str(END_S), "--device.rerouting.probability", "1", "--device.rerouting.period", "120",
               "--time-to-teleport", "300", "--ignore-route-errors", "true", "--no-step-log", "true", "--no-warnings", "true",
               "--seed", "7", "--step-length", "1"]
        if track:
            cmd += ["--fcd-output", "fcd.xml", "--device.fcd.period", str(TRACK_PERIOD_S)]
        done = subprocess.run(cmd, cwd=run_dir, capture_output=True, text=True)
        if done.returncode != 0:
            raise SystemExit("sumo failed: " + done.stderr[-600:])
        info = [(float(t.get("arrival")), float(t.get("duration")), float(t.get("routeLength")), float(t.get("timeLoss")))
                for t in ET.parse(run_dir / "tripinfo.xml").getroot().iter("tripinfo")]
        arrival, duration, length, loss = (np.array(c) for c in zip(*info))
        not_arrived = count - len(info)
        out = {
            "shelters": int(len(shelters)), "cars": count, "arrived_by_cut_off": len(info), "not_arrived_at_cut_off": not_arrived,
            "cut_off_minutes": END_S / 60,
            "minutes_until_50_percent_arrived": round(float(np.percentile(arrival, 50)) / 60, 1),
            "minutes_until_95_percent_arrived": round(float(np.percentile(arrival, 95)) / 60, 1),
            "last_arrival_minutes": round(float(arrival.max()) / 60, 1) if not_arrived == 0 else None,
            "tail": "complete" if not_arrived == 0 else f"INCONCLUSIVE: {not_arrived} cars still driving at the cut-off",
            "mean_trip_minutes": round(float(duration.mean()) / 60, 1), "mean_trip_km": round(float(length.mean()) / 1000, 2),
            "mean_time_lost_in_traffic_minutes": round(float(loss.mean()) / 60, 1),
            "wall_seconds": round(time.time() - t1, 1),
            "shelter_sites": [[round(float(x), 6), round(float(y), 6)] for x, y in lonlat(mid_xy[shelters])],
            "arrival_curve": [[m, int((arrival <= m * 60).sum())] for m in range(0, int(END_S / 60) + 1, 5)],
        }
        if track:
            paths: dict[str, list] = {}
            for _, step in ET.iterparse(run_dir / "fcd.xml", events=("end",)):
                if step.tag != "timestep":
                    continue
                t = int(float(step.get("time")))
                for v in step:
                    paths.setdefault(v.get("id"), []).append((float(v.get("x")), float(v.get("y")), t))
                step.clear()
            trips_out = []
            for points in paths.values():
                ll = lonlat(np.array([[p[0], p[1]] for p in points]))
                trips_out.append({"path": [[round(float(x), 5), round(float(y), 5)] for x, y in ll], "t": [p[2] for p in points]})
            (folder / f"evacuation_trips_{k}.json").write_text(json.dumps(
                {"note": "one car per entry, position every 20 s; t in seconds after the warning; deck.gl TripsLayer shape",
                 "trips": trips_out}, separators=(",", ":")) + "\n")
            out["trips_file"] = f"evacuation_trips_{k}.json"
        return out

    runs = [simulate(k, track=True) for k in SHELTER_COUNTS]
    plan = common.read_plan(city)
    design = None
    if plan is not None:
        after = common.plan_on_fine(plan, grid, people)
        left = float(after[origin].sum())
        design = {"plan": city["plan"], "residents_in_zone_in_box_today": round(float(people[origin].sum())),
                  "residents_in_zone_in_box_plan": round(left), "cars_needed_plan": round(left / RESIDENTS_PER_CAR),
                  "note": "After the re-housing plan (our own model) this many residents are left to evacuate from the same cells; no second SUMO run."}
    official = common.zone_residents(city, "flood_river")
    _picture(folder / "img" / "evacuation.png", net, lonlat, start_xy, runs, n_cars, city["name"], box)
    result = {
        "city": city["key"], "hazard": "flood_river", "kind": "own model (SUMO 1 s steps) on toolkit roads and population",
        "inputs": {"roads": city["roads"], "export_grid_20m": city["grids_20m"], "grid_100m": city["grid_100m_hazards"]},
        "timestep": "1 second", "box": box, "network": network,
        "demand": {"residents_in_zone_in_box": round(residents_in_box), "residents_per_car": RESIDENTS_PER_CAR,
                   "cars_needed": round(cars_needed), "cars_simulated": n_cars,
                   "share_simulated": round(n_cars / max(cars_needed, 1), 3), "shelter_candidate_edges": int(len(candidates))},
        "runs": runs, "design": design,
        "check": {"check_city_residents_in_zone": round(official, 1),
                  "share_of_the_zone_in_the_box": round(residents_in_box / official, 3)},
        "assumptions": [
            "Lanes and speed per road class as in DRIVE; every road is two-way; junctions have SUMO's default right of way, no signals.",
            f"{RESIDENTS_PER_CAR} residents per car; everyone drives; all leave within {DEPART_WINDOW_S // 60} minutes; no traffic besides the evacuees.",
            "Shelter sites are road edges beside ground outside the river, coastal, liquefaction and landslide zones, picked far apart. They are not planned sites.",
            "Roads stay open: water on the road, closed bridges and through traffic on the motorways are not modelled.",
        ],
        "use": "Shows what more shelters buy in minutes. The minutes are model output, not a measured evacuation time.",
    }
    if args.log:
        numbers = {}
        for run_ in runs:
            numbers[f"{city['key']}.sim.evacuation.shelters{run_['shelters']}.minutes_95_percent"] = (run_["minutes_until_95_percent_arrived"], "minutes")
            numbers[f"{city['key']}.sim.evacuation.shelters{run_['shelters']}.minutes_50_percent"] = (run_["minutes_until_50_percent_arrived"], "minutes")
        numbers[f"{city['key']}.sim.evacuation.cars_simulated"] = (n_cars, "cars")
        result["receipt_record"] = common.log_own(
            "tools/hazards/evacuation.py: SUMO run on a network built from the toolkit's roads in the box; cars from the "
            "population band inside the flood_river zone; percentiles of arrival time at the nearest shelter",
            grid.sources + coarse.sources + [common.rel(common.file_of(city["roads"]))], numbers)
    path = common.write_result(city, "evacuation", result)
    print("demand", json.dumps(result["demand"]), json.dumps(result["check"]), json.dumps(design))
    for run_ in runs:
        print({k: v for k, v in run_.items() if k not in ("arrival_curve", "shelter_sites")})
    print("wrote", common.rel(path))
    return 0


def _picture(path, net, lonlat, start_xy, runs, n_cars, name, box) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.6))
    for e in net.getEdges():
        ll = lonlat(np.array(e.getShape()))
        ax1.plot(ll[:, 0], ll[:, 1], color="#999", lw=0.3)
    start = lonlat(start_xy)
    ax1.scatter(start[:, 0], start[:, 1], s=2, color="#2e86c1", label="cars start (river flood zone)")
    for run_, colour, size, order in zip(runs, ("#c0392b", "#27ae60"), (150, 70), (5, 6)):
        sites = np.array(run_["shelter_sites"])
        ax1.scatter(sites[:, 0], sites[:, 1], s=size, marker="^", color=colour, edgecolor="black", label=f"{run_['shelters']} shelters", zorder=order)
        curve = np.array(run_["arrival_curve"])
        ax2.plot(curve[:, 0], curve[:, 1] / run_["cars"] * 100, color=colour,
                 label=f"{run_['shelters']} shelters: 95% in {run_['minutes_until_95_percent_arrived']} min")
    ax1.set_aspect(1 / np.cos(np.radians((box[1] + box[3]) / 2)))
    ax1.set_axis_off()
    ax1.legend(fontsize=8, loc="lower left")
    ax2.set_xlabel("minutes after the warning")
    ax2.set_ylabel("cars arrived at a shelter, %")
    ax2.grid(alpha=0.3)
    ax2.legend()
    fig.suptitle(f"{name}: SUMO evacuation of the river flood zone, {n_cars:,} cars (model output, assumptions in the result file)", fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


if __name__ == "__main__":
    raise SystemExit(main())
