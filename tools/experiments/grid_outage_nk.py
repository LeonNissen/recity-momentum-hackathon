"""Grid outage study (N-1, N-2) on toolkit features: which substations going dark cut off most residents.

Defender's view only: what fails, who is in the dark, where a microgrid matters most.

Inputs, all from the toolkit: substations and power lines (export_features) and the population
band at 100 m (export_grid) for the same box.

Model, with its assumptions spelled out:
- Every 100 m cell is served by its nearest substation (the toolkit has no distribution network).
- A power line links every substation within SNAP_M of it, and line ends within SNAP_M of each
  other are joined.
- Power enters at the substation with the highest voltage and wherever a line leaves the box.
- A substation is dark when it is switched off or has no path to a source.

Usage: python grid_outage_nk.py <substations.geojson> <power_lines.geojson> <population_100m.tif> <out_dir>
"""

import itertools
import json
import sys
import time
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
import rasterio
from scipy.spatial import cKDTree
from shapely.geometry import box

subs_path, lines_path, pop_path, out = (Path(a) for a in sys.argv[1:5])
out.mkdir(parents=True, exist_ok=True)
SNAP_M = 300.0
t0 = time.time()

subs = gpd.read_file(subs_path)
lines = gpd.read_file(lines_path)
utm = subs.estimate_utm_crs()
subs_m, lines_m = subs.to_crs(utm), lines.to_crs(utm)

with rasterio.open(pop_path) as src:
    pop = np.nan_to_num(src.read(1).astype("float64"))
    rows, cols = np.nonzero(pop > 0)
    xs, ys = rasterio.transform.xy(src.transform, rows, cols)
    frame = gpd.GeoSeries([box(*src.bounds)], crs=src.crs).to_crs(utm).iloc[0]
    extent = [src.bounds.left, src.bounds.right, src.bounds.bottom, src.bounds.top]
cells = gpd.GeoSeries(gpd.points_from_xy(xs, ys), crs="EPSG:4326").to_crs(utm)
cell_xy = np.column_stack([cells.x, cells.y])
sub_xy = np.column_stack([subs_m.geometry.x, subs_m.geometry.y])
_, nearest = cKDTree(sub_xy).query(cell_xy)
residents = np.bincount(nearest, weights=pop[rows, cols], minlength=len(subs))


def top_voltage(text) -> float:
    try:
        return max(float(v) for v in str(text).split(";"))
    except ValueError:
        return 0.0


subs["kv"] = [top_voltage(v) / 1000 for v in subs["voltage"]]

# Graph: substations, line-end clusters, one node per line.
G = nx.Graph()
for i in range(len(subs)):
    G.add_node(("sub", i))
ends = []
for j, geom in enumerate(lines_m.geometry):
    G.add_node(("line", j))
    for i, p in enumerate(subs_m.geometry):
        if geom.distance(p) <= SNAP_M:
            G.add_edge(("line", j), ("sub", i))
    for c in (geom.coords[0], geom.coords[-1]):
        ends.append((j, c[0], c[1]))
end_xy = np.array([[e[1], e[2]] for e in ends])
for a, b in cKDTree(end_xy).query_pairs(SNAP_M):
    G.add_edge(("line", ends[a][0]), ("line", ends[b][0]))

sources = set()
if subs["kv"].max() > 0:
    sources.add(("sub", int(subs["kv"].idxmax())))
inner = frame.buffer(-SNAP_M)
for j, geom in enumerate(lines_m.geometry):  # features come back whole, so a line can run past the box
    if not inner.contains(geom):
        sources.add(("line", j))


def dark_substations(removed: tuple[int, ...]) -> set[int]:
    H = G.copy()
    H.remove_nodes_from([("sub", i) for i in removed])
    lit = set()
    for s in sources:
        if s in H:
            lit |= nx.node_connected_component(H, s)
    return {i for i in range(len(subs)) if ("sub", i) not in lit}


total = float(residents.sum())
base_dark = dark_substations(())
n1 = sorted(
    ({"off": [i], "dark": sorted(dark_substations((i,))), } for i in range(len(subs))),
    key=lambda r: -residents[r["dark"]].sum(),
)
n2 = sorted(
    ({"off": list(pair), "dark": sorted(dark_substations(pair))} for pair in itertools.combinations(range(len(subs)), 2)),
    key=lambda r: -residents[r["dark"]].sum(),
)
for r in n1 + n2:
    r["residents_dark"] = round(float(residents[r["dark"]].sum()))
    r["share"] = round(r["residents_dark"] / total, 3)

def label(i):
    return subs["name"].iloc[i] or f"substation {i}"
result = {
    "seconds": round(time.time() - t0, 2),
    "substations": len(subs),
    "power_lines": len(lines),
    "lines_touching_a_substation": int(sum(1 for j in range(len(lines)) if any(n[0] == "sub" for n in G[("line", j)]))),
    "sources": sorted(f"{k} {i}" for k, i in sources),
    "residents_in_box": round(total),
    "dark_with_nothing_removed": {"substations": sorted(base_dark), "residents": round(float(residents[sorted(base_dark)].sum()))},
    "residents_per_substation": [{"id": i, "name": label(i), "kv": subs["kv"].iloc[i], "residents": round(float(residents[i]))} for i in range(len(subs))],
    "n1_worst": n1[:5],
    "n2_worst": n2[:5],
}
(out / "grid_outage_nk.json").write_text(json.dumps(result, indent=2, ensure_ascii=False))
print(json.dumps({k: v for k, v in result.items() if k != "residents_per_substation"}, ensure_ascii=False))

# Map: lit and dark cells for the worst single loss.
worst = n1[0]
dark_cells = np.isin(nearest, worst["dark"])
img = np.full(pop.shape + (3,), 0.07)
level = np.clip(np.log1p(pop[rows, cols]) / np.log1p(pop.max()), 0.15, 1)
img[rows[~dark_cells], cols[~dark_cells]] = np.column_stack([level, level * 0.85, level * 0.35])[~dark_cells]
img[rows[dark_cells], cols[dark_cells]] = np.column_stack([level * 0.25, level * 0.25, level * 0.45])[dark_cells]
fig, ax = plt.subplots(figsize=(11, 6.6))
ax.imshow(img, extent=extent)
lines.plot(ax=ax, color="#7fd3ff", linewidth=0.8, alpha=0.8)
for i, p in enumerate(subs.geometry):
    off = i in worst["off"]
    ax.scatter(p.x, p.y, s=90 if off else 45, marker="X" if off else "o", color="#ff3b30" if off else "white", edgecolor="black", zorder=5)
    ax.annotate(str(i), (p.x, p.y), xytext=(4, 4), textcoords="offset points", color="white", fontsize=8)
ax.set_title(
    f"Substation {worst['off'][0]} off: {worst['residents_dark']:,} of {round(total):,} residents dark "
    f"({worst['share']:.0%}). Yellow = lit, blue-grey = dark",
    fontsize=10,
)
ax.set_xlim(extent[0], extent[1])
ax.set_ylim(extent[2], extent[3])
ax.set_axis_off()
fig.tight_layout()
fig.savefig(out / "grid_outage_nk.png", dpi=120)
