"""Local real-terrain Voellmy shallow granular runout (#i137), NOT a scored hazard map.

uv run python tools/hazards/landslide_runout.py --city seattle [--log]
Conservative donor-cell finite volumes for h, hu, hv; free-surface gravity and
stopping Coulomb + semi-implicit quadratic Voellmy drag. Horizontal grid, vertical
thickness, earth-pressure coefficient 1. No calibration, trigger or safety claim.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from rasterio.warp import transform as warp_transform

import hazcommon as common

G = 9.81
DENSITY = 2000.0
REACHED_M = 0.10
DRY = 1e-8
DISPLAY_VARIANT = "high"
CASES = {
    "low": {"depth_m": 1.0, "mu": 0.30, "xi_m_s2": 100.0},
    "central": {"depth_m": 2.0, "mu": 0.20, "xi_m_s2": 200.0},
    "high": {"depth_m": 3.0, "mu": 0.10, "xi_m_s2": 400.0},
}
LABEL = "Own physical runout model · assumed release/friction · not calibrated, not the scored susceptibility map"
SOURCES = [
    {"url": "https://ramms.ch/ramms-debrisflow/friction-parameters/", "supports": "Voellmy Coulomb plus speed-squared friction law; our solver is not RAMMS"},
    {"url": "https://ramms.ch/faq/", "supports": "Granular reference mu=0.2, xi=200 m/s²; calibration required"},
    {"url": "https://www.nature.com/articles/s41598-025-20303-3", "supports": "Published sensitivity spans mu=0.1–0.3 and xi=100–800 m/s²; not Seattle calibration"},
    {"url": "https://www.seattle.gov/emergency-management/disaster-impacts/all-hazards/landslides", "supports": "Common Seattle shallow slides less than 6–10 feet deep; chronic Alki/Perkins areas"},
    {"url": "https://www.seattle.gov/Documents/Departments/SDCI/About/LandslideStudyFigures.pdf", "supports": "Chronic areas include Pigeon Point, East Queen Anne, Beach Drive, Alki and Magnolia; regional context only"},
    {"url": "https://pubs.usgs.gov/of/2001/ofr-01-0357/", "supports": "Documented Alki slide became debris flow down an embankment and reached apartments; not this model's event"},
]


def spacing(grid: common.Grid) -> tuple[float, float]:
    lat = (grid.bounds[1] + grid.bounds[3]) / 2
    return abs(grid.transform.e) * 110570.0, abs(grid.transform.a) * 111320.0 * float(np.cos(np.radians(lat)))


def slope_degrees(elevation: np.ndarray, cell_m: tuple[float, float]) -> np.ndarray:
    gy, gx = np.gradient(elevation, *cell_m)
    return np.degrees(np.arctan(np.hypot(gx, gy)))


def advect(state: np.ndarray, dt: float, cell_m: tuple[float, float]) -> np.ndarray:
    """Closed-boundary donor-cell transport of mass AND both momenta.

    Positive face velocity points east / south. All three fluxes use the same
    donor, so mass is conserved to roundoff without clipping or renormalisation.
    """
    h = state[0]
    u = np.divide(state[1], h, out=np.zeros_like(h), where=h > DRY)
    v = np.divide(state[2], h, out=np.zeros_like(h), where=h > DRY)
    uf, vf = (u[:, :-1] + u[:, 1:]) / 2, (v[:-1] + v[1:]) / 2
    fx = uf[None] * np.where(uf[None] >= 0, state[:, :, :-1], state[:, :, 1:])
    fy = vf[None] * np.where(vf[None] >= 0, state[:, :-1], state[:, 1:])
    out = state.copy()
    out[:, :, :-1] -= dt / cell_m[1] * fx
    out[:, :, 1:] += dt / cell_m[1] * fx
    out[:, :-1] -= dt / cell_m[0] * fy
    out[:, 1:] += dt / cell_m[0] * fy
    return out


def force(state: np.ndarray, bed: np.ndarray, dt: float, cell_m: tuple[float, float], mu: float, xi: float) -> np.ndarray:
    """Gravity/free-surface pressure, stopping Coulomb and Voellmy speed drag.

    g_n = g / sqrt(1+|grad bed|²); du/dt=-g_n grad(bed+h).
    speed_new=max(speed_trial-dt*mu*g_n,0)/(1+dt*g*speed_trial/(xi*h)).
    No negative friction reversal at rest. h is unchanged by this source step.
    """
    h = state[0]
    by, bx = np.gradient(bed, *cell_m)
    sy, sx = np.gradient(bed + h, *cell_m)
    gn = G / np.sqrt(1 + bx * bx + by * by)
    u = np.divide(state[1], h, out=np.zeros_like(h), where=h > DRY) - dt * gn * sx
    v = np.divide(state[2], h, out=np.zeros_like(h), where=h > DRY) - dt * gn * sy
    speed = np.hypot(u, v)
    remaining = np.maximum(speed - dt * mu * gn, 0) / (1 + dt * G * speed / (xi * np.maximum(h, DRY)))
    factor = np.divide(remaining, speed, out=np.zeros_like(speed), where=(speed > 0) & (h > DRY))
    return np.array([h, h * u * factor, h * v * factor])


def solve(elevation: np.ndarray, release: np.ndarray, cell_m: tuple[float, float], mu: float, xi: float,
          seconds: np.ndarray) -> dict:
    """Adaptive conservative solve; record exact requested times, cumulative hits per substep."""
    elevation, release, seconds = (np.asarray(value, dtype="float64") for value in (elevation, release, seconds))
    if elevation.ndim != 2 or elevation.shape != release.shape or min(elevation.shape) < 2:
        raise ValueError("matching 2D terrain/release grids with at least two rows and columns required")
    if not np.isfinite(elevation).all() or not np.isfinite(release).all() or (release < 0).any():
        raise ValueError("finite terrain and nonnegative release required")
    if (len(cell_m) != 2 or not np.isfinite([*cell_m, mu, xi]).all() or min(cell_m) <= 0 or mu < 0 or xi <= 0
            or seconds.ndim != 1 or not len(seconds) or not np.isfinite(seconds).all()
            or seconds[0] != 0 or (np.diff(seconds) <= 0).any()):
        raise ValueError("positive cells/xi and increasing output times starting at zero required")
    bed = elevation - release
    state = np.array([release.copy(), np.zeros_like(release), np.zeros_like(release)])
    initial = float(release.sum() * np.prod(cell_m))
    mass_error, minimum_h, step_count, t = 0.0, 0.0, 0, 0.0
    reached = release >= REACHED_M
    peak_pressure = np.zeros_like(release)
    peak_depth, peak_speed = release.copy(), np.zeros_like(release)
    thickness, east, south, hits, pressures, kinetic = [], [], [], [], [], []
    for target in seconds:
        while t < target - 1e-9:
            h = state[0]
            u = np.divide(state[1], h, out=np.zeros_like(h), where=h > DRY)
            v = np.divide(state[2], h, out=np.zeros_like(h), where=h > DRY)
            signal = np.sqrt(G * np.maximum(h, 0))
            rate = np.max((np.abs(u) + signal) / cell_m[1] + (np.abs(v) + signal) / cell_m[0])
            dt = min(0.10, 0.20 / max(float(rate), 1e-9), float(target - t))
            forced = force(state, bed, dt, cell_m, mu, xi)
            # The source can accelerate the flow: enforce the donor positivity bound after it.
            uf = np.divide(forced[1], h, out=np.zeros_like(h), where=h > DRY)
            vf = np.divide(forced[2], h, out=np.zeros_like(h), where=h > DRY)
            courant = dt * float(np.max(np.abs(uf) / cell_m[1] + np.abs(vf) / cell_m[0]))
            if courant > 0.40:
                dt *= 0.40 / courant
                forced = force(state, bed, dt, cell_m, mu, xi)
            state = advect(forced, dt, cell_m)
            minimum_h = min(minimum_h, float(state[0].min()))
            if minimum_h < -1e-10 or not np.isfinite(state).all():
                raise RuntimeError("solver positivity/finite-state failure; no repair or renormalisation applied")
            mass_error = max(mass_error, abs(float(state[0].sum() * np.prod(cell_m)) - initial))
            h = state[0]
            speed = np.divide(np.hypot(state[1], state[2]), h, out=np.zeros_like(h), where=h >= REACHED_M)
            reached |= h >= REACHED_M
            peak_pressure = np.maximum(peak_pressure, DENSITY * speed * speed / 1000)
            peak_speed = np.maximum(peak_speed, speed)
            peak_depth = np.maximum(peak_depth, h)
            t += dt
            step_count += 1
        h = state[0]
        thickness.append(h.copy())
        east.append(np.divide(state[1], h, out=np.zeros_like(h), where=h > DRY))
        south.append(np.divide(state[2], h, out=np.zeros_like(h), where=h > DRY))
        hits.append(reached.copy())
        pressures.append(peak_pressure.copy())
        kinetic.append(float(0.5 * DENSITY * np.prod(cell_m) * np.sum(h * (east[-1] ** 2 + south[-1] ** 2))))
    moving = np.hypot(east[-1], south[-1])
    final = thickness[-1]
    edge = np.zeros(final.shape, bool)
    edge[[0, -1], :] = True
    edge[:, [0, -1]] = True
    return {"thickness_m": np.array(thickness, dtype="float32"), "velocity_east_m_s": np.array(east, dtype="float32"),
            "velocity_north_m_s": -np.array(south, dtype="float32"), "reached": np.array(hits),
            "peak_pressure_kpa": np.array(pressures, dtype="float32"), "bed_m": bed.astype("float32"),
            "max_depth_m": peak_depth.astype("float32"), "max_speed_m_s": peak_speed.astype("float32"),
            "check": {"initial_volume_m3": initial, "final_volume_m3": float(final.sum() * np.prod(cell_m)),
                      "max_mass_error_m3": mass_error, "relative_mass_error": mass_error / max(initial, 1),
                      "minimum_thickness_m": minimum_h, "steps": step_count, "boundary": "closed, no mass exits",
                      "volume_on_boundary_m3": float(final[edge].sum() * np.prod(cell_m)),
                      "max_boundary_thickness_m": float(final[edge].max()),
                      "peak_boundary_thickness_m": float(peak_depth[edge].max()),
                      "boundary_reached": bool(reached[edge].any()),
                      "final_moving_volume_fraction": float(final[moving > 0.1].sum() / max(final.sum(), 1e-12)),
                      "final_kinetic_j": kinetic[-1], "initial_kinetic_j": kinetic[0]}}


def rank_sites(coarse: common.Grid, plan: common.Grid, fine: common.Grid) -> tuple[list[dict], list[dict], str]:
    """Highest populated class present, removed residents * tan(90th percentile real slope).

    Candidate cells are intersected by geographic pixel centres, not rounded
    windows. Select three ranked distinct slopes, at least 500 m apart.
    """
    present = next(k for k in ("very high", "high", "moderate", "low", "very low")
                   if (coarse.zero(f"landslide:{k}") >= 0.5).any())
    slopes = slope_degrees(fine["elevation"], spacing(fine))
    dy, dx = spacing(fine)
    moved = plan.zero("population_today") - plan.zero("population_plan")
    candidates = []
    inv = ~fine.transform
    for r, c in zip(*np.nonzero((coarse.zero(f"landslide:{present}") >= 0.5) & (moved > 0))):
        w, n = coarse.transform * (int(c), int(r))
        e, s = coarse.transform * (int(c) + 1, int(r) + 1)
        fc0, fr0 = inv * (w, n)
        fc1, fr1 = inv * (e, s)
        rr = np.arange(max(0, int(np.ceil(fr0 - 0.5))), min(fine.shape[0], int(np.ceil(fr1 - 0.5))))
        cc = np.arange(max(0, int(np.ceil(fc0 - 0.5))), min(fine.shape[1], int(np.ceil(fc1 - 0.5))))
        if not rr.size or not cc.size:
            continue
        sample = slopes[np.ix_(rr, cc)]
        steep = float(np.percentile(sample, 90))
        if steep < 20:
            continue
        # A real steep pixel closest to the robust 90th percentile, not an isolated maximum.
        ir, ic = np.unravel_index(np.argmin(np.abs(sample - steep)), sample.shape)
        fr, fc = int(rr[ir]), int(cc[ic])
        if fine.zero("water_occurrence")[fr, fc] >= common.PERMANENT_WATER_PERCENT:
            continue
        lon, lat = fine.transform * (fc + 0.5, fr + 0.5)
        candidates.append({"cell": f"r{r}c{c}", "row": int(r), "col": int(c), "fine_row": fr, "fine_col": fc,
                           "lon": lon, "lat": lat, "slope_p90_degrees": steep, "release_pixel_slope_degrees": float(slopes[fr, fc]),
                           "residents_today": float(plan["population_today"][r, c]), "residents_plan": float(plan["population_plan"][r, c]),
                           "residents_removed": float(moved[r, c]), "rank_score": float(moved[r, c] * np.tan(np.radians(steep)))})
    ranked = sorted(candidates, key=lambda item: (-item["rank_score"], item["cell"]))
    selected = []
    for candidate in ranked:
        if all(np.hypot((candidate["fine_row"] - other["fine_row"]) * dy,
                        (candidate["fine_col"] - other["fine_col"]) * dx) >= 500 for other in selected):
            selected.append(candidate)
        if len(selected) == 3:
            break
    if len(selected) != 3:
        raise ValueError("fewer than three eligible distinct slopes")
    return selected, ranked, present


def release_patch(box: common.Grid, r: int, c: int, peak_m: float, highest_mask: np.ndarray) -> np.ndarray:
    """Assumed elliptical shallow cap, 55 m across-slope and 40 m downslope radii.

    Vertical thickness tapers to zero. Only real slopes >=18° and highest-class
    majority cells release; actual area/volume follow this terrain intersection.
    """
    dy, dx = spacing(box)
    gy, gx = np.gradient(box["elevation"], dy, dx)
    norm = max(float(np.hypot(gx[r, c], gy[r, c])), 1e-9)
    ry, cx = np.indices(box.shape)
    x, y = (cx - c) * dx, (ry - r) * dy
    along = (x * gx[r, c] + y * gy[r, c]) / norm
    across = (x * gy[r, c] - y * gx[r, c]) / norm
    radius = (along / 40) ** 2 + (across / 55) ** 2
    mask = (radius < 1) & (slope_degrees(box["elevation"], (dy, dx)) >= 18) & highest_mask
    return np.where(mask, peak_m * np.sqrt(np.maximum(1 - radius, 0)), 0.0)


def overlay(path: Path, thickness: np.ndarray) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    level = np.clip(thickness / 3, 0, 1)[..., None]
    rgb = np.array([0.92, 0.62, 0.28]) * (1 - level) + np.array([0.37, 0.16, 0.055]) * level
    alpha = np.where(thickness[..., None] >= REACHED_M, 0.90, 0.0)
    plt.imsave(path, np.concatenate([rgb, alpha], axis=2))


def array_sample(box: common.Grid, values: np.ndarray, lon: np.ndarray, lat: np.ndarray) -> np.ndarray:
    return np.nan_to_num(common.Grid({"x": values}, box.transform, []).sample("x", lon, lat))


def frame_numbers(box: common.Grid, state: dict, people: np.ndarray, after: np.ndarray, buildings: dict,
                  kept: np.ndarray, seconds: np.ndarray, paths: list[str]) -> list[dict]:
    frames = []
    for i, second in enumerate(seconds):
        h = state["thickness_m"][i]
        reached = state["reached"][i]
        hit = array_sample(box, reached, buildings["lon"], buildings["lat"]) >= 0.5
        now = h >= REACHED_M
        speed = np.hypot(state["velocity_east_m_s"][i], state["velocity_north_m_s"][i])
        frames.append({"second": float(second), "overlay": paths[i], "max_depth_m": float(h.max()),
                       "max_velocity_m_s": float(np.where(now, speed, 0).max()),
                       "residents_reached_today": float(people[reached].sum()), "residents_reached_plan": float(after[reached].sum()),
                       "residents_in_flow_today": float(people[now].sum()), "residents_in_flow_plan": float(after[now].sum()),
                       "buildings_reached_today": int(hit.sum()), "buildings_reached_plan": float(kept[hit].sum()),
                       "max_pressure_at_today_buildings_kpa": float(array_sample(box, state["peak_pressure_kpa"][i], buildings["lon"], buildings["lat"]).max(initial=0)),
                       "area_reached_m2": float(reached.sum() * np.prod(spacing(box)))})
    return frames


def preview(folder: Path, result: dict) -> None:
    """Scientific contact sheet and a soil/scarp section, using only saved arrays."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LightSource

    fig, axes = plt.subplots(3, 3, figsize=(12, 10), constrained_layout=True)
    for row, site in enumerate(result["sites"]):
        state = np.load(folder / site["variants"]["central"]["state_stack"]["file"])
        yy, xx = np.where(state["reached"][-1])
        r0, r1 = max(0, yy.min() - 5), min(len(state["y_m"]), yy.max() + 6)
        c0, c1 = max(0, xx.min() - 5), min(len(state["x_m"]), xx.max() + 6)
        window = (slice(r0, r1), slice(c0, c1))
        extent = [state["x_m"][c0], state["x_m"][c1 - 1], state["y_m"][r1 - 1], state["y_m"][r0]]
        shade = LightSource(315, 45).hillshade(state["elevation_m"][window], dx=site["grid"]["cell_m"][1], dy=site["grid"]["cell_m"][0])
        for col, second in enumerate((0, 12, float(state["seconds"][-1]))):
            i = int(np.argmin(np.abs(state["seconds"] - second)))
            ax = axes[row, col]
            ax.imshow(shade, cmap="gray", extent=extent, vmin=0, vmax=1)
            h = state["thickness_m"][i][window]
            im = ax.imshow(np.ma.masked_less(h, REACHED_M), cmap="YlOrBr", extent=extent, vmin=0, vmax=4, alpha=.95)
            ax.set_title(f"{site['cell']} · {second:g} s")
            ax.set_xlabel("Local east (m)")
            ax.set_ylabel("Local north (m)")
    fig.colorbar(im, ax=axes, label="Model thickness (m), shown from 0.10 m", shrink=.7)
    fig.suptitle("Own physical runout · central assumed releases/friction · toolkit surface terrain, not bare-earth lidar")
    fig.savefig(folder / "img/landslide_runout_contact.png", dpi=130)
    plt.close(fig)
    state = np.load(folder / result["state_stack"]["file"])
    row = int(np.argmax(state["release_m"].sum(axis=1)))
    x, bed, original, bottom = state["x_m"], state["bed_m"][row], state["elevation_m"][row], state["soil_bottom_m"][row]
    cols = np.flatnonzero(state["reached"][-1][row])
    fig, ax = plt.subplots(figsize=(10, 4), constrained_layout=True)
    ax.fill_between(x, bottom, bed, color="#815734", label="Soil volume (display bottom 20 m below bed, assumed)")
    ax.plot(x, original, color="#283e27", label="Original toolkit surface")
    ax.plot(x, bed, color="#4a2615", label="Bed after imposed release / scarp")
    for second, colour in ((0, "#d8a453"), (12, "#ed6e18"), (float(state["seconds"][-1]), "#ad3b19")):
        i = int(np.argmin(np.abs(state["seconds"] - second)))
        ax.plot(x, bed + state["thickness_m"][i, row], color=colour, label=f"Mass surface {second:g} s")
    ax.set_xlim(x[max(0, cols.min() - 5)], x[min(len(x) - 1, cols.max() + 5)])
    ax.set_xlabel("Local east (m)")
    ax.set_ylabel("Toolkit elevation (m)")
    ax.set_title(f"{result['selected_site']} · {result['display_variant']} sensitivity · soil/scarp section · row {row}")
    ax.legend(fontsize=8)
    fig.savefig(folder / "img/landslide_runout_section.png", dpi=150)
    plt.close(fig)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--city", default="seattle")
    parser.add_argument("--log", action="store_true")
    parser.add_argument("--seconds", type=int, default=240)
    args = parser.parse_args()
    city = common.city_config(args.city)
    fine = common.read_mosaic(city["grids_20m"])
    coarse = common.read_grid(city["grid_100m_hazards"])
    plan = common.read_plan(city)
    if plan is None:
        raise SystemExit("a current shown-plan raster is required")
    selected, ranked, highest = rank_sites(coarse, plan, fine)
    inside = common.inside_boundary(fine, city)
    people_city = np.where(inside, fine.zero("population"), 0.0)
    after_city = common.plan_on_fine(plan, fine, people_city)
    highest_fine = np.nan_to_num(coarse.onto(fine, f"landslide:{highest}")) >= 0.5
    buildings_city = common.building_points(city)
    folder = common.out_dir(city)
    (folder / "landslide").mkdir(exist_ok=True)
    seconds = np.arange(0, args.seconds + 1, 2, dtype="float64")
    sites = []
    # Documented-area names are context, not an inventory intersection or historical reconstruction.
    context = {"r162c87": "Pigeon Point / north Delridge vicinity; Pigeon Point is a documented chronic slide area",
               "r117c150": "East Queen Anne / Westlake vicinity; East Queen Anne is a documented chronic slide area",
               "r255c84": "Southern West Seattle slope; no exact documented historic-slide match established"}
    for candidate in selected:
        print(f"Running {candidate['cell']} {candidate['lon']:.6f},{candidate['lat']:.6f}", flush=True)
        fr, fc = candidate["fine_row"], candidate["fine_col"]
        dy, dx = spacing(fine)
        nr, nc = int(np.ceil(600 / dy)), int(np.ceil(600 / dx))
        r0, r1 = max(0, fr - nr), min(fine.shape[0], fr + nr + 1)
        c0, c1 = max(0, fc - nc), min(fine.shape[1], fc + nc + 1)
        window = (slice(r0, r1), slice(c0, c1))
        box = common.Grid({"elevation": fine["elevation"][window]}, fine.transform * fine.transform.translation(c0, r0), fine.sources)
        bounds = box.bounds
        brow, bcol = np.indices(box.shape)
        lon_grid, lat_grid = box.transform * (bcol + .5, brow + .5)
        east_utm, north_utm = warp_transform("EPSG:4326", city["utm"], lon_grid.ravel(), lat_grid.ravel())
        east_utm, north_utm = np.array(east_utm).reshape(box.shape), np.array(north_utm).reshape(box.shape)
        bmask = ((buildings_city["lon"] >= bounds[0]) & (buildings_city["lon"] < bounds[2]) &
                 (buildings_city["lat"] >= bounds[1]) & (buildings_city["lat"] < bounds[3]))
        buildings = {key: value[bmask] for key, value in buildings_city.items()}
        kept = common.buildings_kept(plan, buildings["lon"], buildings["lat"])
        if kept is None:
            raise ValueError("plan must include buildings_kept")
        variants = {}
        for name, params in CASES.items():
            release = release_patch(box, fr - r0, fc - c0, params["depth_m"], highest_fine[window])
            state = solve(box["elevation"], release, spacing(box), params["mu"], params["xi_m_s2"], seconds)
            stored_volumes = state["thickness_m"].sum(axis=(1, 2), dtype="float64") * np.prod(spacing(box))
            state["check"]["serialized_float32_relative_mass_error"] = float(
                np.max(np.abs(stored_volumes - state["check"]["initial_volume_m3"])) / state["check"]["initial_volume_m3"])
            stem = f"{candidate['cell']}_{name}"
            paths = [f"landslide/{stem}_{i:03d}.png" for i in range(len(seconds))]
            for path, h in zip(paths, state["thickness_m"]):
                overlay(folder / path, h)
            frames = frame_numbers(box, state, people_city[window], after_city[window], buildings, kept, seconds, paths)
            x_m = (np.arange(box.shape[1]) + 0.5) * spacing(box)[1]
            y_m = (box.shape[0] - np.arange(box.shape[0]) - 0.5) * spacing(box)[0]
            final_speed = np.hypot(state["velocity_east_m_s"][-1], state["velocity_north_m_s"][-1])
            deposit = np.where(final_speed <= 0.1, state["thickness_m"][-1], 0)
            np.savez_compressed(folder / f"landslide/{stem}.npz", seconds=seconds.astype("float32"), bounds=np.array(bounds),
                                x_m=x_m, y_m=y_m, elevation_m=box["elevation"].astype("float32"),
                                release_m=release.astype("float32"), soil_bottom_m=state["bed_m"] - 20,
                                deposit_m=deposit, still_moving_m=state["thickness_m"][-1] - deposit,
                                easting_m=east_utm, northing_m=north_utm,
                                **{k: v for k, v in state.items() if k != "check"})
            bpressure = array_sample(box, state["peak_pressure_kpa"][-1], buildings["lon"], buildings["lat"])
            bhit = array_sample(box, state["reached"][-1], buildings["lon"], buildings["lat"]) >= 0.5
            impacts = [{"id": str(buildings["id"][i]), "lon": float(buildings["lon"][i]), "lat": float(buildings["lat"][i]),
                        "buildings_kept_share": float(kept[i]), "peak_pressure_proxy_kpa": float(bpressure[i])} for i in np.flatnonzero(bhit)]
            impact_file = f"landslide/{stem}_buildings.json"
            (folder / impact_file).write_text(json.dumps(impacts, indent=1) + "\n")
            yy, xx = np.indices(box.shape)
            travelled = np.hypot((yy - (fr - r0)) * spacing(box)[0], (xx - (fc - c0)) * spacing(box)[1])
            resolution_check = None
            if not sites and name == "central":
                # Aggregate 2x2 source cells, conserving release volume. This is a
                # numerical sensitivity, not extra terrain information or calibration.
                nr2, nc2 = box.shape[0] // 2 * 2, box.shape[1] // 2 * 2
                aggregate = lambda a: a[:nr2, :nc2].reshape(nr2 // 2, 2, nc2 // 2, 2).mean(axis=(1, 3))  # noqa: E731
                coarser = solve(aggregate(box["elevation"]), aggregate(release),
                               tuple(2 * v for v in spacing(box)), params["mu"], params["xi_m_s2"], seconds)
                resolution_check = {"method": "2x2 mean terrain and release aggregation; same assumed volume, doubled cell dimensions",
                                    "coarse_cell_m": [2 * v for v in spacing(box)], "coarse_check": coarser["check"],
                                    "fine_max_speed_m_s": float(state["max_speed_m_s"].max()),
                                    "coarse_max_speed_m_s": float(coarser["max_speed_m_s"].max()),
                                    "fine_reached_area_m2": float(state["reached"][-1].sum() * np.prod(spacing(box))),
                                    "coarse_reached_area_m2": float(coarser["reached"][-1].sum() * 4 * np.prod(spacing(box))),
                                    "interpretation": "Grid sensitivity only; do not call coarse and fine agreement validation of the real event"}
            variants[name] = {"parameters_assumed": params, "release_area_m2": float((release > 0).sum() * np.prod(spacing(box))),
                              "mean_release_depth_m": float(release[release > 0].mean()),
                              "state_stack": {"file": f"landslide/{stem}.npz"}, "frames": frames, "check": state["check"],
                              "building_impacts": impact_file, "max_reach_from_release_center_m": float(travelled[state["reached"][-1]].max()),
                              "resolution_sensitivity": resolution_check,
                              "deposit": "deposit_m = final thickness where speed <=0.1 m/s; still_moving_m contains the remainder"}
            print(stem, json.dumps({"check": state["check"], "last": frames[-1]}), flush=True)
        sites.append({**candidate, "context": context.get(candidate["cell"], "No exact historic slide match established"),
                      "bounds": bounds, "grid": {"rows": box.shape[0], "cols": box.shape[1], "cell_m": spacing(box), "row_0": "north", "projected_crs": city["utm"]},
                      "variants": variants})
    primary = sites[0]
    plan_hash = hashlib.sha256((common.ROOT / city["plan"]).read_bytes()).hexdigest()
    film_cell = {"cell": "r201c108", "residents_today": float(plan["population_today"][201, 108]),
                 "residents_plan": float(plan["population_plan"][201, 108]),
                 "class_shares": {name: float(coarse.zero(f"landslide:{name}")[201, 108]) for name in ("moderate", "high", "very high")},
                 "note": "Film's prior illustration cell is not in the highest class present; physical shot uses the top ranked actual slope instead"}
    displayed = primary["variants"][DISPLAY_VARIANT]
    result = {"city": city["key"], "hazard": "landslide", "label": LABEL + " · high-mobility sensitivity", "kind": "own depth-averaged Voellmy finite-volume model",
              "bounds": primary["bounds"], "grid": primary["grid"], "frames": displayed["frames"],
              "summary": {"site": primary["cell"], "variant": DISPLAY_VARIANT, "duration_seconds": float(seconds[-1]),
                          "frames": len(seconds), "last": displayed["frames"][-1]},
              "state_stack": displayed["state_stack"], "sites": sites,
              "selected_site": primary["cell"], "display_variant": DISPLAY_VARIANT, "film_prior_cell": film_cell,
              "ranking": {"highest_class_present": highest, "eligible_cells": len(ranked), "score": "removed residents × tan(p90 elevation slope); >=20 degrees, class share>=0.5, >=500 m separation", "all_candidates": ranked},
              "inputs": {"elevation": fine.sources, "hazard_grid": coarse.sources, "plan": city["plan"], "plan_sha256": plan_hash,
                         "buildings_call_ids": city["buildings"], "toolkit_grain_m": {"elevation": 30, "susceptibility": 1000, "plan": 100}},
              "model": {"continuity": "dh/dt + div(h u)=0", "momentum": "d(hu)/dt+div(hu⊗u)=-g_n h grad(z_b+h)-Coulomb-Voellmy drag",
                        "normal_gravity": "g_n=g/sqrt(1+|grad z_b|²)", "pressure": "earth-pressure coefficient 1; vertical thickness on horizontal local grid",
                        "numerics": "first-order donor-cell mass/momentum advection; centred free-surface gradient source; stopping friction; dt<=0.1 s and CFL<=0.2 using |u|+sqrt(g h)",
                        "density_kg_m3_assumed": DENSITY, "impact_pressure": "rho |u|² in kPa, coefficient 1 assumed; cell-scale stagnation proxy, no structure interaction/damage prediction",
                        "reached_threshold_m": REACHED_M, "boundary": "closed at ~600 m from release; boundary contact invalidates unrestricted runout interpretation"},
              "check": {"all_mass_relative_error_below_1e_8": all(v["check"]["relative_mass_error"] < 1e-8 for s in sites for v in s["variants"].values()),
                        "all_serialized_mass_relative_error_below_1e_6": all(v["check"]["serialized_float32_relative_mass_error"] < 1e-6 for s in sites for v in s["variants"].values()),
                        "any_boundary_reached": any(v["check"]["boundary_reached"] for s in sites for v in s["variants"].values()),
                        "validation": "numerical mass conservation, nonnegative thickness, analytical incline/static/friction tests and low/central/high envelope; NOT historical-event calibration"},
              "assumptions": ["Failure is imposed at t=0, not predicted; rainfall/pore pressure and likelihood absent.",
                              "Elliptical release radii 55 m across-slope, 40 m along-slope; only >=18 degree terrain in highest mapped class releases. Area is assumed geometry, volume is area × tapered assumed depth.",
                              "Peak vertical release depths 1/2/3 m and mu 0.30/0.20/0.10, xi 100/200/400 m/s² bracket mobility, not event probabilities. Literature ranges are transferred, not calibrated Seattle parameters.",
                              "Toolkit Copernicus GLO-30 is a surface model, includes vegetation/roofs; exported 20 m angular grid is not 20 m isotropic and not bare-earth lidar. No extra detail is invented.",
                              "Horizontal-grid shallow-layer geometry uses effective static normal gravity and omits terrain-curvature corrections; steep-slope dynamics are approximate.",
                              "No entrainment, fragmentation, pore pressure, cohesion, building blockage, water interaction, structural failure or erosion beyond the prescribed release.",
                              "Uniform density 2000 kg/m³; no volume expansion. Film soil bottom 20 m below bed is a display assumption, not measured geology.",
                              "Residents are gridded, not tracked people; same runout meets today's residents and current plan's redistributed residents. Buildings use centre hits and retained shares, not integer new-building predictions.",
                              "Reached means >=0.10 m at any numerical substep; cumulative counts include release ground and never imply injury or death. New plan buildings lack within-cell locations and are excluded from retained-building count."],
              "film_coordinates": {"crs": "EPSG:4326 bounds; local east/north metres for meshes", "origin_lon_lat": [primary["bounds"][0], primary["bounds"][1]],
                                   "axes": "x east from west edge, y north from south edge, z original toolkit elevation metres; row0 north; x_m[col],y_m[row] are cell centres",
                                   "placement": "x_m/y_m approximate the angular grid in local metres; for exact city-model placement use easting_m,northing_m (EPSG:32610), subtract that model's UTM origin and keep z unchanged. Do not add x_m/y_m directly to a UTM origin.",
                                   "surface": "bed_m+thickness_m[frame]; exposed scarp= elevation_m-bed_m where mass leaves; soil prism between soil_bottom_m and bed_m; no vertical exaggeration",
                                   "arrays": "seconds[F], thickness_m/velocity_east_m_s/velocity_north_m_s/reached/peak_pressure_kpa[F,R,C]; bed_m/elevation_m/release_m/soil_bottom_m/max_depth_m/max_speed_m_s/deposit_m/still_moving_m[R,C]; bounds[4],x_m[C],y_m[R]; easting_m/northing_m[R,C] float64 EPSG:32610 for exact placement in existing film terrain",
                                   "deposit": "last thickness frame; mask velocities<=0.1 m/s to distinguish deposited from still-moving material; interpolate for film but add no source terrain detail"},
              "sources": SOURCES, "use": "Explains a possible local runout and why moving from slopes matters; toolkit scored susceptibility-zone numbers remain unchanged. No claim of safety."}
    if args.log:
        numbers = {f"{city['key']}.sim.runout.volume_m3": (displayed["check"]["initial_volume_m3"], "m3"),
                   f"{city['key']}.sim.runout.residents_today": (displayed["frames"][-1]["residents_reached_today"], "residents"),
                   f"{city['key']}.sim.runout.residents_plan": (displayed["frames"][-1]["residents_reached_plan"], "residents")}
        for site in sites:
            for variant_name, variant in site["variants"].items():
                prefix = f"{city['key']}.sim.runout.{site['cell']}.{variant_name}"
                last = variant["frames"][-1]
                numbers[f"{prefix}.release_volume_m3"] = (variant["check"]["initial_volume_m3"], "m3")
                numbers[f"{prefix}.reach_from_center_m"] = (variant["max_reach_from_release_center_m"], "m")
                for metric, unit in (("residents_reached_today", "residents"), ("residents_reached_plan", "residents"),
                                     ("buildings_reached_today", "buildings"), ("buildings_reached_plan", "building equivalents"),
                                     ("max_pressure_at_today_buildings_kpa", "kPa")):
                    numbers[f"{prefix}.{metric}"] = (last[metric], unit)
        result["receipt_record"] = common.log_own("Own Voellmy runout on toolkit elevation, assumed release and friction; local exposure not scored zone exposure",
                                               [*fine.sources, *coarse.sources, city["plan"], common.rel(Path(__file__)),
                                                *[common.rel(common.file_of(call)) for call in city["buildings"]]],
                                               numbers)
    preview(folder, result)
    common.write_result(city, "landslide_runout", result)
    print(f"Wrote {folder / 'landslide_runout.json'}; plan sha256 {plan_hash}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
