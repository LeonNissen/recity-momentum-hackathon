"""SUMO evacuation on toolkit data: cars leave the flood zone for shelters on high ground.

Builds a SUMO road network from the toolkit's roads GeoJSON (export_features), takes the
residents inside the toolkit's flood zone from an export_grid raster, turns them into cars,
and runs the microscopic traffic simulation headless, once with few shelters and once with more.

The toolkit's roads carry only class, id and name. Lanes, speed and direction are ASSUMED per
road class below, and every road is two-way. Shelter sites are picked by a simple rule (high,
dry, far apart), not planned. Numbers are for trying the tool, not facts about a city.

Usage: python sumo_evacuation.py <roads.geojson> <grid.tif> <zone band name> <out_dir>
Needs the pip packages eclipse-sumo and sumolib (netconvert and sumo come with eclipse-sumo).
"""

import json
import shutil
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import rasterio
import sumolib
from scipy.spatial import cKDTree

roads_path, grid_path, zone_band, out = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4])
out.mkdir(parents=True, exist_ok=True)
BIN = Path(sys.executable).parent
rng = np.random.default_rng(7)

# class: (lanes per direction, speed km/h). Assumptions.
DRIVE = {
    "motorway": (2, 80), "trunk": (2, 60), "primary": (2, 50), "secondary": (1, 50), "tertiary": (1, 40),
    "unclassified": (1, 30), "residential": (1, 30), "living_street": (1, 15), "service": (1, 15),
}
RESIDENTS_PER_CAR = 2.5  # assumption
MAX_CARS = 4000  # keeps one run to minutes; the share simulated is reported
DEPART_WINDOW_S = 1800  # everyone leaves within half an hour of the warning
SHELTER_MIN_ELEVATION_M = 8.0

result: dict = {}
t0 = time.time()
roads = gpd.read_file(roads_path)
utm = roads.estimate_utm_crs()
roads_m = roads.to_crs(utm)
drive = roads_m[roads_m["class"].isin(DRIVE)].reset_index(drop=True)
result["roads"] = {"segments": len(roads), "drivable": len(drive), "classes": roads["class"].value_counts().to_dict()}

x0, y0 = drive.total_bounds[:2]
nodes: dict[tuple[int, int], str] = {}


def node_id(x: float, y: float) -> str:
    key = (round(x), round(y))  # snap to 1 m
    return nodes.setdefault(key, f"n{len(nodes)}")


edge_lines = []
for i, (geom, cls) in enumerate(zip(drive.geometry, drive["class"])):
    c = list(geom.coords)
    a, b = node_id(*c[0][:2]), node_id(*c[-1][:2])
    if a == b:
        continue
    lanes, kmh = DRIVE[cls]
    shape = " ".join(f"{x - x0:.1f},{y - y0:.1f}" for x, y, *_ in c)
    back = " ".join(f"{x - x0:.1f},{y - y0:.1f}" for x, y, *_ in reversed(c))
    edge_lines.append(f'<edge id="e{i}" from="{a}" to="{b}" numLanes="{lanes}" speed="{kmh / 3.6:.2f}" shape="{shape}"/>')
    edge_lines.append(f'<edge id="r{i}" from="{b}" to="{a}" numLanes="{lanes}" speed="{kmh / 3.6:.2f}" shape="{back}"/>')
(out / "plain.nod.xml").write_text(
    "<nodes>\n" + "\n".join(f'<node id="{n}" x="{k[0] - x0:.1f}" y="{k[1] - y0:.1f}"/>' for k, n in nodes.items()) + "\n</nodes>\n"
)
(out / "plain.edg.xml").write_text("<edges>\n" + "\n".join(edge_lines) + "\n</edges>\n")
run = subprocess.run(
    [str(BIN / "netconvert"), "--node-files", "plain.nod.xml", "--edge-files", "plain.edg.xml", "-o", "net.net.xml",
     "--keep-edges.components", "1", "--no-turnarounds", "true", "--junctions.join", "true", "--no-warnings", "true"],
    cwd=out, capture_output=True, text=True,
)
if run.returncode != 0:
    sys.exit("netconvert failed: " + run.stderr[-800:])
net = sumolib.net.readNet(str(out / "net.net.xml"))
edges = [e for e in net.getEdges() if e.allows("passenger")]
mid = np.array([sumolib.geomhelper.positionAtShapeOffset(e.getShape(), e.getLength() / 2) for e in edges]) + [x0, y0]
tree = cKDTree(mid)
result["network"] = {
    "build_seconds": round(time.time() - t0, 1), "nodes": len(net.getNodes()), "edges": len(edges),
    "lane_km": round(sum(e.getLength() * e.getLaneNumber() for e in edges) / 1000, 1),
}
print("network", result["network"])

# Residents in the zone, and candidate shelter ground.
with rasterio.open(grid_path) as src:
    names = list(src.descriptions)
    def read(n):
        return np.nan_to_num(src.read(names.index(n) + 1).astype("float64"))
    pop, zone, elev = read("population"), read(zone_band) >= 0.5, read("elevation")
    rr, cc = np.nonzero(np.ones_like(pop, dtype=bool))
    lon, lat = rasterio.transform.xy(src.transform, rr, cc)
pts = gpd.GeoSeries(gpd.points_from_xy(lon, lat), crs="EPSG:4326").to_crs(utm)
cx, cy = np.asarray(pts.x).reshape(pop.shape), np.asarray(pts.y).reshape(pop.shape)
bx0, by0, bx1, by1 = drive.total_bounds
inside = (cx >= bx0) & (cx <= bx1) & (cy >= by0) & (cy <= by1)
origin = inside & zone & (pop > 0)
residents_in_zone = float(pop[origin].sum())
cars_needed = residents_in_zone / RESIDENTS_PER_CAR
n_cars = int(min(cars_needed, MAX_CARS))
weights = pop[origin] / pop[origin].sum()
pick = rng.choice(origin.sum(), size=n_cars, p=weights)
ox, oy = cx[origin][pick], cy[origin][pick]
_, from_idx = tree.query(np.column_stack([ox, oy]))

dry = inside & ~zone & (elev >= SHELTER_MIN_ELEVATION_M)
dist, near = tree.query(np.column_stack([cx[dry], cy[dry]]))
cand = np.unique(near[dist < 60])  # edges with dry high ground beside them


def far_apart(k: int) -> list[int]:
    """k shelter edges: start at the one nearest the zone's centre of mass, then farthest-first."""
    centre = np.array([ox.mean(), oy.mean()])
    chosen = [int(cand[np.argmin(np.linalg.norm(mid[cand] - centre, axis=1))])]
    while len(chosen) < k:
        d = np.min(np.linalg.norm(mid[cand][:, None, :] - mid[chosen][None, :, :], axis=2), axis=1)
        chosen.append(int(cand[np.argmax(d)]))
    return chosen


result["demand"] = {
    "zone_band": zone_band, "residents_in_zone_in_box": round(residents_in_zone), "residents_per_car": RESIDENTS_PER_CAR,
    "cars_needed": round(cars_needed), "cars_simulated": n_cars, "share_simulated": round(n_cars / max(cars_needed, 1), 3),
    "shelter_candidate_edges": int(len(cand)),
}
print("demand", result["demand"])


def simulate(k: int) -> dict:
    t0 = time.time()
    work = out / f"shelters_{k}"
    work.mkdir(exist_ok=True)
    shelters = far_apart(k)
    origins = np.column_stack([ox, oy])
    to_idx = np.array(shelters)[np.argmin(np.linalg.norm(origins[:, None, :] - mid[shelters][None, :, :], axis=2), axis=1)]
    departs = np.sort(rng.uniform(0, DEPART_WINDOW_S, n_cars))
    trips = ["<routes>", '<vType id="car" accel="2.6" decel="4.5" length="5" maxSpeed="30"/>']
    for i in range(n_cars):
        a, b = edges[from_idx[i]].getID(), edges[to_idx[i]].getID()
        if a != b:
            trips.append(f'<trip id="v{i}" type="car" depart="{departs[i]:.1f}" from="{a}" to="{b}"/>')
    trips.append("</routes>")
    (work / "trips.xml").write_text("\n".join(trips))
    cmd = [str(BIN / "sumo"), "-n", str(out / "net.net.xml"), "-r", "trips.xml", "--tripinfo-output", "tripinfo.xml",
           "--summary-output", "summary.xml", "--end", "10800", "--device.rerouting.probability", "1",
           "--device.rerouting.period", "120", "--time-to-teleport", "300", "--ignore-route-errors", "true",
           "--no-step-log", "true", "--no-warnings", "true", "--seed", "7"]
    run = subprocess.run(cmd, cwd=work, capture_output=True, text=True)
    if run.returncode != 0:
        return {"shelters": k, "error": run.stderr[-600:]}
    info = [(float(t.get("arrival")), float(t.get("duration")), float(t.get("routeLength")), float(t.get("timeLoss")))
            for t in ET.parse(work / "tripinfo.xml").getroot().iter("tripinfo")]
    arrival, duration, length, loss = (np.array(c) for c in zip(*info))
    steps = list(ET.parse(work / "summary.xml").getroot().iter("step"))
    return {
        "shelters": k, "wall_seconds": round(time.time() - t0, 1), "trips": len(trips) - 3, "arrived": int(len(info)),
        "simulated_seconds": float(steps[-1].get("time")),
        "minutes_until_50_percent_arrived": round(float(np.percentile(arrival, 50)) / 60, 1),
        "minutes_until_95_percent_arrived": round(float(np.percentile(arrival, 95)) / 60, 1),
        "minutes_until_last_arrived": round(float(arrival.max()) / 60, 1),
        "mean_trip_minutes": round(float(duration.mean()) / 60, 1), "mean_trip_km": round(float(length.mean()) / 1000, 2),
        "mean_time_lost_in_traffic_minutes": round(float(loss.mean()) / 60, 1),
        "_arrival": np.sort(arrival), "_shelters": [mid[s].tolist() for s in shelters],
    }


runs = [simulate(k) for k in (3, 8)]

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.2))
for e in edges:
    xs, ys = zip(*e.getShape())
    ax1.plot(np.array(xs) + x0, np.array(ys) + y0, color="#999", lw=0.3)
ax1.scatter(ox, oy, s=2, color="#2e86c1", label="cars start (flood zone)")
for r, colour in zip(runs, ("#c0392b", "#27ae60")):
    if "error" in r:
        continue
    s = np.array(r.pop("_shelters"))
    ax1.scatter(s[:, 0], s[:, 1], s=90, marker="^", color=colour, edgecolor="black", label=f"{r['shelters']} shelters", zorder=5)
    a = r.pop("_arrival")
    ax2.plot(a / 60, np.arange(1, len(a) + 1) / r["trips"] * 100, color=colour,
             label=f"{r['shelters']} shelters: 95% in {r['minutes_until_95_percent_arrived']} min")
ax1.set_aspect("equal")
ax1.set_axis_off()
ax1.legend(fontsize=8, loc="lower left")
ax2.set_xlabel("minutes after the warning")
ax2.set_ylabel("cars arrived at a shelter, %")
ax2.grid(alpha=0.3)
ax2.legend()
fig.suptitle(f"SUMO evacuation, {n_cars:,} cars from the '{zone_band}' zone", fontsize=11)
fig.tight_layout()
fig.savefig(out / "sumo_evacuation.png", dpi=120)

result["runs"] = runs
(out / "sumo_evacuation.json").write_text(json.dumps(result, indent=2))
for r in runs:
    print(json.dumps(r))
for big in ("plain.nod.xml", "plain.edg.xml"):
    (out / big).unlink()
shutil.rmtree(out / "__pycache__", ignore_errors=True)
