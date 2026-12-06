"""Three flood models on one toolkit raster: bathtub, pysheds HAND, landlab OverlandFlow.

Input: a GeoTIFF from the toolkit's export_grid with the bands elevation, flood_river:in_zone,
flood_coast, population and water_occurrence (any order, read by band description).

1. Bathtub: the sea rises in steps; a cell floods when it lies below the level and is connected
   to permanent water. Residents under water per level, an animation, and the overlap with the
   toolkit's own coastal flood band.
2. pysheds: height above nearest drainage (HAND) from the elevation band, and its overlap with
   the toolkit's river flood zone.
3. landlab OverlandFlow: a cloudburst on the whole grid (shallow-water solver, de Almeida),
   depth frames and residents in water deeper than 0.3 m.

Usage: python flood_on_toolkit_raster.py <grid.tif> <out_dir>
"""

import json
import sys
import time
from pathlib import Path

import imageio.v2 as imageio
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from matplotlib.colors import LightSource
from rasterio.warp import Resampling, calculate_default_transform, reproject
from scipy import ndimage

src_path, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
result: dict = {"input": src_path.name}

with rasterio.open(src_path) as src:
    names = list(src.descriptions)
    band = {n: src.read(i + 1).astype("float64") for i, n in enumerate(names)}
    profile = src.profile
    bounds = src.bounds
    src_crs, src_transform = src.crs, src.transform

elev = band["elevation"]
pop = np.nan_to_num(band["population"])
occurrence = np.nan_to_num(band["water_occurrence"])
permanent_water = occurrence >= 75  # the toolkit's own rule for permanent water
result["grid"] = {"rows": elev.shape[0], "cols": elev.shape[1], "residents": round(float(pop.sum()))}

shade = LightSource(azdeg=315, altdeg=45).hillshade(np.nan_to_num(elev), vert_exag=3, dx=20, dy=20)
extent = [bounds.left, bounds.right, bounds.bottom, bounds.top]


def iou(a: np.ndarray, b: np.ndarray) -> float:
    return round(float((a & b).sum() / max((a | b).sum(), 1)), 3)


def frame(depth: np.ndarray, title: str, path: Path, vmax: float, base=shade, ext=extent) -> None:
    fig, ax = plt.subplots(figsize=(9, 5.6))
    ax.imshow(base, cmap="gray", extent=ext, vmin=0, vmax=1)
    water = np.ma.masked_where(~(depth > 0.02), depth)
    im = ax.imshow(water, cmap="Blues", extent=ext, vmin=-0.3 * vmax, vmax=vmax, alpha=0.85)
    ax.set_title(title, fontsize=11)
    ax.set_xticks([])
    ax.set_yticks([])
    fig.colorbar(im, ax=ax, fraction=0.03, pad=0.01, label="water depth, m")
    fig.tight_layout()
    fig.savefig(path, dpi=80)
    plt.close(fig)


# 1. Bathtub -----------------------------------------------------------------------------
t0 = time.time()
toolkit_coast = np.nan_to_num(band["flood_coast"]) >= 0.5
levels = np.arange(0, 6.01, 0.25)
rows, frames = [], []
for level in levels:
    low = (elev <= level) | permanent_water
    labels, _ = ndimage.label(low, structure=np.ones((3, 3)))
    wet_labels = np.unique(labels[permanent_water])
    flooded = np.isin(labels, wet_labels[wet_labels > 0]) & ~permanent_water
    depth = np.where(flooded, level - elev, 0.0)
    rows.append(
        {
            "level_m": float(level),
            "residents_under_water": round(float(pop[flooded].sum())),
            "area_km2": round(float(flooded.sum()) * 20 * 16.67 / 1e6, 2),
            "iou_with_toolkit_flood_coast": iou(flooded, toolkit_coast & ~permanent_water),
        }
    )
    path = out / f"bathtub_{int(level * 100):03d}.png"
    frame(depth, f"Sea level +{level:.2f} m: {rows[-1]['residents_under_water']:,} residents under water", path, 6)
    frames.append(imageio.imread(path))
imageio.mimsave(out / "bathtub.gif", frames, duration=0.25, loop=0)
best = max(rows, key=lambda r: r["iou_with_toolkit_flood_coast"])
result["bathtub"] = {"seconds": round(time.time() - t0, 1), "levels": rows, "best_match_to_toolkit": best}
print("bathtub", result["bathtub"]["seconds"], "s, best match", best)

# 2. pysheds HAND ------------------------------------------------------------------------
t0 = time.time()
try:
    if not hasattr(np, "in1d"):  # pysheds 0.5 still calls np.in1d, which numpy 2.4 removed
        np.in1d = np.isin
    from pysheds.grid import Grid

    dem_path = out / "elevation_only.tif"
    p1 = profile.copy()
    p1.update(count=1, dtype="float32", nodata=-9999.0)
    with rasterio.open(dem_path, "w", **p1) as dst:
        dst.write(np.nan_to_num(elev, nan=-9999.0).astype("float32"), 1)
    grid = Grid.from_raster(str(dem_path))
    dem = grid.read_raster(str(dem_path))
    inflated = grid.resolve_flats(grid.fill_depressions(grid.fill_pits(dem)))
    fdir = grid.flowdir(inflated)
    acc = grid.accumulation(fdir)
    streams = acc > 2000  # 2000 cells of 20 m: channels draining more than about 0.7 km2
    hand = np.asarray(grid.compute_hand(fdir, inflated, streams))
    toolkit_river = np.nan_to_num(band["flood_river:in_zone"]) >= 0.5
    hand_rows = [
        {"hand_below_m": h, "iou_with_toolkit_flood_river": iou((hand < h) & np.isfinite(hand), toolkit_river),
         "residents": round(float(pop[(hand < h) & np.isfinite(hand)].sum()))}
        for h in (1, 2, 3, 5, 8)
    ]
    result["pysheds_hand"] = {
        "seconds": round(time.time() - t0, 1),
        "stream_cells": int(np.asarray(streams).sum()),
        "toolkit_flood_river_residents": round(float(pop[toolkit_river].sum())),
        "thresholds": hand_rows,
    }
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.4))
    axes[0].imshow(shade, cmap="gray", extent=extent)
    axes[0].imshow(np.ma.masked_where(~((hand < 3) & np.isfinite(hand)), hand), cmap="Blues_r", extent=extent, alpha=0.8)
    axes[0].set_title("pysheds: height above nearest drainage under 3 m")
    axes[1].imshow(shade, cmap="gray", extent=extent)
    axes[1].imshow(np.ma.masked_where(~toolkit_river, band["flood_river"]), cmap="Blues", extent=extent, alpha=0.8)
    axes[1].set_title("toolkit: flood_river zone (1-in-500-year depth)")
    for ax in axes:
        ax.set_xticks([])
        ax.set_yticks([])
    fig.tight_layout()
    fig.savefig(out / "hand_vs_toolkit.png", dpi=110)
    plt.close(fig)
except Exception as exc:  # report, do not hide
    result["pysheds_hand"] = {"error": f"{type(exc).__name__}: {exc}", "seconds": round(time.time() - t0, 1)}
print("pysheds", result["pysheds_hand"])

# 3. landlab OverlandFlow ----------------------------------------------------------------
t0 = time.time()
from landlab import RasterModelGrid  # noqa: E402 (timed with the model)
from landlab.components import OverlandFlow  # noqa: E402

CELL = 20.0
RAIN_MM_PER_H, RAIN_HOURS, SIM_HOURS = 100.0, 1.0, 2.0
dst_crs = "EPSG:32653"  # UTM zone of the test box; change for another city
transform, width, height = calculate_default_transform(src_crs, dst_crs, elev.shape[1], elev.shape[0], *bounds, resolution=CELL)


def to_utm(a: np.ndarray, how: Resampling) -> np.ndarray:
    dst = np.full((height, width), np.nan, dtype="float64")
    reproject(a, dst, src_transform=src_transform, src_crs=src_crs, dst_transform=transform, dst_crs=dst_crs,
              resampling=how, src_nodata=np.nan, dst_nodata=np.nan)
    return dst


z = to_utm(elev, Resampling.bilinear)
hole = ~np.isfinite(z)
z[hole] = np.nanmax(z)
pop_utm = np.nan_to_num(to_utm(pop, Resampling.nearest))
pop_utm *= pop.sum() / max(pop_utm.sum(), 1)  # keep the box total; cells are approximate
water_utm = np.nan_to_num(to_utm(occurrence, Resampling.nearest)) >= 75
shade_utm = LightSource(azdeg=315, altdeg=45).hillshade(z, vert_exag=3, dx=CELL, dy=CELL)

mg = RasterModelGrid((height, width), xy_spacing=CELL)
mg.add_field("topographic__elevation", np.flipud(z).ravel().copy(), at="node")
mg.add_zeros("surface_water__depth", at="node")
of = OverlandFlow(mg, steep_slopes=True, mannings_n=0.05, rainfall_intensity=RAIN_MM_PER_H / 1000 / 3600)

elapsed, steps, next_frame, of_frames, series = 0.0, 0, 0.0, [], []
while elapsed < SIM_HOURS * 3600:
    of.rainfall_intensity = RAIN_MM_PER_H / 1000 / 3600 if elapsed < RAIN_HOURS * 3600 else 0.0
    dt = min(of.calc_time_step(), 30.0)
    of.run_one_step(dt=dt)
    elapsed += dt
    steps += 1
    if elapsed >= next_frame:
        h = np.flipud(mg.at_node["surface_water__depth"].reshape(height, width))
        deep = (h > 0.3) & ~water_utm
        series.append({"minute": round(elapsed / 60), "residents_in_over_30cm": round(float(pop_utm[deep].sum())),
                       "area_over_30cm_km2": round(float(deep.sum()) * CELL * CELL / 1e6, 2), "max_depth_m": round(float(h.max()), 2)})
        path = out / f"overland_{int(next_frame / 60):03d}.png"
        frame(np.where(water_utm, 0, h), f"Cloudburst {RAIN_MM_PER_H:.0f} mm/h for {RAIN_HOURS:.0f} h, minute {elapsed / 60:.0f}: "
              f"{series[-1]['residents_in_over_30cm']:,} residents in water over 0.3 m", path, 2, base=shade_utm, ext=None)
        of_frames.append(imageio.imread(path))
        next_frame += 600
imageio.mimsave(out / "overland.gif", of_frames, duration=0.4, loop=0)
result["landlab_overland_flow"] = {
    "seconds": round(time.time() - t0, 1), "steps": steps, "nodes": int(mg.number_of_nodes),
    "rain_mm_per_h": RAIN_MM_PER_H, "rain_hours": RAIN_HOURS, "simulated_hours": SIM_HOURS, "series": series,
}
print("landlab", result["landlab_overland_flow"]["seconds"], "s", steps, "steps", series[-1])

(out / "flood_results.json").write_text(json.dumps(result, indent=2))
