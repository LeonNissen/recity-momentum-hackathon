"""Seattle forest-edge wildfire: a sourced stochastic cellular automaton, not a scored hazard map (#i138).

Freire & DaCamara (2019), baseline N1 / Alexandridis (2008): each burning cell attempts its eight
neighbours once, then burns out; p=p0(1+pveg)(1+pden)exp[V(c1+c2(cos(theta)-1))]exp(a*slope).
The 20 minute clock was calibrated in Portugal, not Seattle. Fuel mapping, uniform dry east wind,
ignitions and watered-planting effectiveness are explicitly assumed. No spotting or building ignition.
The toolkit WUI map is categorical, not a numerical high/low burn-probability map.

Run: uv run python tools/hazards/wildfire_spread.py --city seattle [--log]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import time

import numpy as np

import hazcommon as common

MODEL_URL = "https://nhess.copernicus.org/articles/19/169/2019/"
WIND_URL = "https://journals.ametsoc.org/view/journals/wefo/36/5/WAF-D-21-0028.1.xml"
CANOPY_CALL = "9ea99f75ea2cd102"  # logged Seattle export: tree_height (canopy height), elevation, slope
WOODY_WUI = "wildfire:WUI intermix, forest/shrubland/wetland"
MOORE = tuple((r, c) for r in (-1, 0, 1) for c in (-1, 0, 1) if r or c)
P0, SLOPE_A, WIND_C1, WIND_C2 = 0.58, 0.078, 0.045, 0.131
SEED = 138
LABEL = "Own wildfire spread scenario · assumed dry east wind and fuel transfer · not a forecast or safety claim"


def shifted(array: np.ndarray, dr: int, dc: int, fill=0) -> np.ndarray:
    """Move a source array by (dr,dc), with closed outer boundaries (never wrap across the city)."""
    out = np.full_like(array, fill)
    rows, cols = array.shape
    source = (slice(max(0, -dr), min(rows, rows - dr)), slice(max(0, -dc), min(cols, cols - dc)))
    target = (slice(max(0, dr), min(rows, rows + dr)), slice(max(0, dc), min(cols, cols + dc)))
    out[target] = array[source]
    return out


def spread_probability(pveg: np.ndarray, pden: np.ndarray, slope_rad: np.ndarray,
                       cosine_to_wind: float, wind_m_s: float) -> np.ndarray:
    """Published baseline probability, clipped to [0,1]. Literal arctan convention: slope in radians.

    The paper does not explicitly name slope units. We state our radians interpretation; a degree-angle
    sensitivity is run separately. This avoids presenting a disputed unit choice as a verified calibration.
    """
    wind = np.exp(wind_m_s * (WIND_C1 + WIND_C2 * (cosine_to_wind - 1)))
    return np.clip(P0 * (1 + pveg) * (1 + pden) * wind * np.exp(SLOPE_A * slope_rad), 0, 1)


def transition_fields(pveg, pden, elevation, cell_m, wind_m_s=20.0, wind_from_deg=90.0,
                      multiplier=None, slope_degrees=False) -> np.ndarray:
    """Probability per directed neighbour edge, stored at its receiving cell."""
    dy, dx = cell_m
    # Meteorological FROM 90 degrees (east) means TOWARD west. Row increases south.
    toward = np.radians(wind_from_deg + 180)
    wx, wy = np.sin(toward), np.cos(toward)
    fields = []
    for dr, dc in MOORE:
        distance = float(np.hypot(dr * dy, dc * dx))
        cosine = (dc * dx * wx - dr * dy * wy) / distance
        source_z = shifted(elevation, dr, dc, np.nan)
        slope = np.arctan((elevation - source_z) / distance)
        if slope_degrees:
            slope = np.degrees(slope)
        p = spread_probability(pveg, pden, slope, cosine, wind_m_s)
        p = np.nan_to_num(p)
        fields.append(p if multiplier is None else p * multiplier)
    return np.asarray(fields)


def run_ca(fuel: np.ndarray, seeds: np.ndarray, probability: np.ndarray, steps: int,
           random_seed: int = SEED) -> np.ndarray:
    """One reproducible baseline-N1 trajectory. States: 0 no fuel, 1 fuel, 2 burning, 3 burned.

    Each directed edge is attempted once, when its source burns, so independent uniforms can be drawn
    before the run. Reusing this edge field couples control/treatment without timing-dependent redraws:
    reducing edge probabilities cannot enlarge the reached set or advance arrival in this comparison.
    """
    if probability.shape != (8, *fuel.shape):
        raise ValueError("Expected one probability grid per Moore neighbour")
    if not seeds.any() or np.any(seeds & ~fuel):
        raise ValueError("At least one ignition, all on fuel cells, is required")
    random = np.random.default_rng(random_seed).random(probability.shape)
    transmit = random < probability
    state = np.where(fuel, 1, 0).astype(np.uint8)
    state[seeds] = 2
    stack = [state.copy()]
    for _ in range(steps):
        burning = state == 2
        ignited = np.zeros(fuel.shape, bool)
        for i, (dr, dc) in enumerate(MOORE):
            ignited |= shifted(burning, dr, dc) & transmit[i]
        ignited &= state == 1
        state[burning] = 3
        state[ignited] = 2
        stack.append(state.copy())
    return np.asarray(stack, dtype=np.uint8)


def fuel_parameters(land: common.Grid, canopy_height: np.ndarray, hazard: common.Grid):
    """Our mapping from fractional Seattle land cover/canopy to the paper's categorical fuel loadings.

    Forest/shrub 0.4 and agriculture -0.4 are published; grass uses agriculture as an explicit analogy.
    Fractional mixed cells use a vegetation-weighted interpolation. Density thresholds are assumptions.
    Toolkit WUI classes provide the ignition priority, not an invented fire-return probability.
    """
    woody = land.zero("land_cover:tree cover") + land.zero("land_cover:shrubland")
    grass = land.zero("land_cover:grassland") + land.zero("land_cover:cropland")
    vegetation = np.clip(woody + grass, 0, 1)
    inside = np.isfinite(hazard["population"])
    fuel = inside & (vegetation >= 0.10) & (land.zero("land_cover:water") < 0.5)
    pveg = np.where(fuel, -0.4 + 0.8 * woody / np.maximum(vegetation, 1e-12), -1)
    dense = (vegetation >= 0.75) & ((woody < grass) | (canopy_height >= 10))
    pden = np.where(vegetation < 0.25, -0.3, np.where(dense, 0.3, 0.0))
    return fuel, pveg, pden, vegetation


def ignition_cells(fuel, woody_wui, canopy_height, cell_m, count=4, separation_m=1500):
    """Highest woody-WUI-share cells first, canopy breaks ties; separated ignitions are a stress assumption."""
    rr, cc = np.nonzero(fuel & (woody_wui > 0))
    if not len(rr):
        raise ValueError("No woody WUI fuel available for ignition")
    ordering = np.lexsort((cc, rr, -canopy_height[rr, cc], -woody_wui[rr, cc]))
    chosen = []
    dy, dx = cell_m
    for i in ordering:
        r, c = int(rr[i]), int(cc[i])
        if all(np.hypot((r - a) * dy, (c - b) * dx) >= separation_m for a, b in chosen):
            chosen.append((r, c))
        if len(chosen) >= count:
            break
    mask = np.zeros(fuel.shape, bool)
    for r, c in chosen:
        mask[r, c] = True
    return mask, chosen


def firebreak_cells(grid, land, plan, shared):
    """The actual shown-plan emptied-cell measure, using designer.measures_for's priority and threshold."""
    import designer

    order = shared["measures"]["order"]
    shares = {h: grid.zero("flood_coast" if h == "flood_coast" else f"{h}:in_zone").ravel() for h in order}
    _, measure = designer.measures_for(shares, shared["measures"])
    constants = json.loads((common.ROOT / "tools/scorecard_constants.json").read_text())
    removed = constants["park_if_built_freed_share"]["value"]
    kept = plan.onto(grid, "buildings_kept")
    emptied = (grid.zero("built_surface") > 0) & (kept <= 1 - removed)
    return emptied & (measure.reshape(grid.shape) == "firebreak orchard and meadow") & np.isfinite(land["slope"])


def firebreak_fraction(grid, plan, cells, area_km2):
    """Only freed built footprint becomes orchard/meadow; existing canopy is not assumed cleared.

    The subcell layout is unknown, so an area-weighted receiver-probability reduction is an assumed
    coarse-grid stand-in for reduced fuel continuity. It is not a resolved flame-blocking strip.
    """
    kept = np.nan_to_num(plan.onto(grid, "buildings_kept"), nan=1.0)
    freed = grid.zero("built_surface") * (1 - kept)
    return np.where(cells, np.clip(freed / np.maximum(area_km2 * 1e6, 1), 0, 1), 0)


def no_fire_margin(city, grid, actual_plan):
    """Resolve current design with only the wildfire component removed from the receiving-cell margin.

    The wildfire zone exclusion, both flood margins, all other constraints, and held heritage stay.
    This is a counterfactual siting calculation, not a replacement for the accepted plan.
    """
    import buildings_after
    import designer
    import rehousing

    cards, styles, shared, context_city, _ = designer.run(city["key"], common.ROOT, [city["plan_style"]])
    inputs = context_city["inputs"]
    if inputs["shape"] != grid.shape:
        raise ValueError("Counterfactual and accepted plan must share the analytical grid")
    style = styles[city["plan_style"]]
    settings = designer.plan_settings(style, shared, inputs)
    settings["also_barred"] = rehousing.edge_margin(inputs, int(shared.get("margin_cells", 0)),
                                                    hazards=("flood_river", "flood_coast"))
    solved = rehousing.evaluate(inputs, style["cap"], rules="v2", **settings)
    pop = np.zeros(grid.shape)
    pop[inputs["inside"]] = solved["_plan"]
    kept = np.ones(grid.shape)
    flat_kept = buildings_after.kept_share(inputs["today"], solved["_plan"])
    kept[inputs["inside"]] = np.where(inputs["_held"], 1, flat_kept)
    accepted = actual_plan.onto(grid, "population_plan")
    current = np.zeros(grid.shape)
    current[inputs["inside"]] = cards[1]["_plan"]
    return pop, kept, shared, float(np.max(np.abs(np.nan_to_num(accepted) - current))), inputs["sources"]


def point_grid(grid, lon, lat):
    col, row = (~grid.transform) * (lon, lat)
    row, col = np.floor(row).astype(int), np.floor(col).astype(int)
    inside = (row >= 0) & (row < grid.shape[0]) & (col >= 0) & (col < grid.shape[1])
    return row, col, inside


def building_counts(grid, buildings, kept):
    """Centroid cell counts, matching other hazard outputs; fractional retained equivalents in the plan."""
    row, col, inside = point_grid(grid, buildings["lon"], buildings["lat"])
    result = np.zeros(grid.shape)
    np.add.at(result, (row[inside], col[inside]), kept[inside])
    return result


def reached_numbers(reached, area, people, buildings):
    return {"burned_km2": round(float(area[reached].sum()), 4),
            "residents_affected": round(float(people[reached].sum()), 2),
            "buildings_affected": round(float(buildings[reached].sum()), 2)}


def overlay(path, state):
    # Reuse the repository's existing matplotlib PNG API. Orange active front, dark red consumed fuel.
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    rgba = np.zeros((*state.shape, 4), dtype=np.uint8)
    rgba[state == 3] = [174, 47, 30, 185]
    rgba[state == 2] = [255, 177, 34, 245]
    plt.imsave(path, rgba)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--city", required=True)
    parser.add_argument("--hours", type=int, default=24)
    parser.add_argument("--wind-m-s", type=float, default=20.0)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--log", action="store_true")
    args = parser.parse_args(argv)
    if args.hours <= 0 or args.wind_m_s < 0:
        parser.error("hours must be positive and wind nonnegative")
    started = time.monotonic()
    city = common.city_config(args.city)
    if city["key"] != "seattle":
        parser.error("The logged canopy input is Seattle-specific")
    grid = common.read_grid(city["grid_100m_hazards"])
    land = common.read_grid(city["grid_100m_land"])
    terrain = common.read_grid(city["grid_100m_solar"])
    canopy = common.read_grid(CANOPY_CALL)
    plan = common.read_plan(city)
    if plan is None or "buildings_kept" not in plan.bands:
        raise ValueError("Run shown_plan.py first: accepted plan and buildings_kept are required")
    elevation = terrain.onto(grid, "elevation")
    height = canopy.onto(grid, "tree_height")
    dy = abs(grid.transform.e) * 110_570
    dx = abs(grid.transform.a) * 111_320 * np.cos(np.radians(np.mean(grid.bounds[1::2])))
    cell_m = (float(dy), float(dx))
    fuel, pveg, pden, vegetation = fuel_parameters(land, height, grid)
    fuel &= np.isfinite(elevation) & np.isfinite(height)
    seeds, chosen = ignition_cells(fuel, grid.zero(WOODY_WUI), height, cell_m)
    counter_people, counter_kept, shared, mismatch, solver_sources = no_fire_margin(city, grid, plan)
    cell_area = grid.cell_km2()
    treatment = firebreak_cells(grid, land, plan, shared) & fuel
    planted_fraction = firebreak_fraction(grid, plan, treatment, cell_area)
    # No measured Seattle treatment performance exists. The paper's low road/vegetation loadings motivate
    # testing a reduction, but the 80% reduction here is an assumption, with 0/50/80/100% sensitivity.
    multiplier = 1 - 0.8 * planted_fraction
    probabilities = transition_fields(pveg, pden, elevation, cell_m, args.wind_m_s)
    steps = args.hours * 3
    baseline = run_ca(fuel, seeds, probabilities, steps, args.seed)
    treated = run_ca(fuel, seeds, probabilities * multiplier[None], steps, args.seed)
    area = cell_area * vegetation  # vegetation area represented in each reached mixed cell, not its buildings
    people = grid.zero("population")
    after = np.nan_to_num(plan.onto(grid, "population_plan"))
    buildings = common.building_points(city)
    kept = common.buildings_kept(plan, buildings["lon"], buildings["lat"])
    b_today = building_counts(grid, buildings, np.ones(len(kept)))
    b_after = building_counts(grid, buildings, kept)
    counter_grid = common.Grid({"kept": counter_kept}, grid.transform, [])
    counter_b_kept = counter_grid.sample("kept", buildings["lon"], buildings["lat"])
    b_counter = building_counts(grid, buildings, np.nan_to_num(counter_b_kept, nan=1))
    output = common.out_dir(city)
    images = output / "wildfire_spread"
    images.mkdir(exist_ok=True)
    frames = []
    for index, (state, treated_state) in enumerate(zip(baseline, treated)):
        reached, reached_plan = state >= 2, treated_state >= 2
        today_n = reached_numbers(reached, area, people, b_today)
        plan_n = reached_numbers(reached_plan, area, after, b_after)
        bare_n = reached_numbers(reached, area, after, b_after)
        counter_n = reached_numbers(reached_plan, area, counter_people, b_counter)
        file, plan_file = f"wildfire_spread/fire_{index:03d}.png", f"wildfire_spread/fire_plan_{index:03d}.png"
        overlay(output / file, state)
        overlay(output / plan_file, treated_state)
        frames.append({"minute": index * 20, "overlay": file, "overlay_plan": plan_file,
                       "burned_km2": today_n["burned_km2"], "burned_km2_plan": plan_n["burned_km2"],
                       "reached_cell_footprint_km2": round(float(cell_area[reached].sum()), 4),
                       "reached_cell_footprint_km2_plan": round(float(cell_area[reached_plan].sum()), 4),
                       "residents_affected_today": today_n["residents_affected"],
                       "residents_affected_plan": plan_n["residents_affected"],
                       "buildings_affected_today": today_n["buildings_affected"],
                       "buildings_affected_plan": plan_n["buildings_affected"],
                       "plan_without_firebreak": bare_n, "plan_without_fire_margin": counter_n})
    np.savez_compressed(output / "wildfire_spread.npz", state=baseline, state_plan=treated,
                        elevation_m=elevation.astype("float32"), canopy_height_m=height.astype("float32"),
                        vegetation_fraction=vegetation.astype("float32"), firebreak_mask=treatment,
                        planted_fraction=planted_fraction.astype("float32"),
                        ignition_mask=seeds, minutes=np.arange(steps + 1) * 20, bounds=grid.bounds)
    final = baseline[-1] >= 2
    wui = grid.zero("wildfire:in_zone")
    high_area = float(area[final].dot(wui[final]))
    burned_area = float(area[final].sum())
    flammable_area = float(area[fuel].sum())
    wui_fuel_share = float((area * wui)[fuel].sum() / flammable_area)
    overlap = high_area / burned_area if burned_area else 0
    sensitivities = []
    for label, prob in [("no_wind", transition_fields(pveg, pden, elevation, cell_m, 0)),
                        ("half_wind", transition_fields(pveg, pden, elevation, cell_m, args.wind_m_s / 2)),
                        ("slope_angle_degrees", transition_fields(pveg, pden, elevation, cell_m, args.wind_m_s,
                                                                  slope_degrees=True)),
                        ("planting_reduction_50pct", probabilities * (1 - 0.5 * planted_fraction)[None]),
                        ("planting_reduction_100pct", probabilities * (1 - planted_fraction)[None]),
                        ("whole_designated_cell_reduction_80pct_upper_bound", probabilities * np.where(treatment, 0.2, 1)[None])]:
        stack = run_ca(fuel, seeds, prob, steps, args.seed)
        numbers = reached_numbers(stack[-1] >= 2, area, after, b_after)
        sensitivities.append({"case": label, **numbers})
    # The fixed step is transferred, so assess same 24 h horizon at half and double the assumed duration.
    for minute in (10, 40):
        stack = run_ca(fuel, seeds, probabilities, args.hours * 60 // minute, args.seed)
        sensitivities.append({"case": f"time_step_{minute}min", "assumed_step_minutes": minute,
                              **reached_numbers(stack[-1] >= 2, area, people, b_today)})
    sources = sorted(set(grid.sources + land.sources + terrain.sources + canopy.sources + plan.sources + solver_sources
                         + [common.rel(common.file_of(c)) for c in city["buildings"]]
                         + ["tools/styles.json", "tools/scorecard_constants.json", "tools/designer.py", "tools/rehousing.py", "tools/buildings_after.py"]))
    plan_path = common.ROOT / city["plan"]
    zone_today = float((people * wui).sum())
    official = common.zone_residents(city, "wildfire")
    result = {
        "city": city["key"], "label": LABEL, "kind": "own model: stochastic cellular-automaton wildfire spread",
        "use": "Explanatory stress scenario, never the scored WUI exposure, a forecast, or proof of safety",
        "affected_definition": "Residents in reached cells; fractional retained equivalents of today's building centroids in those cells. Vegetation burns in the model; structural ignition and new/rebuilt buildings are not estimated",
        "clock_note": "20-minute steps transferred from a Portugal calibration; Seattle clock unvalidated. Dry-east stress case is not maximum burned area across tested wind settings; the no-wind baseline spreads more broadly",
        "bounds": grid.bounds, "crs": "EPSG:4326",
        "grid": {"rows": grid.shape[0], "cols": grid.shape[1], "nominal_resolution_m": 100,
                 "cell_north_south_m": round(dy, 3), "cell_east_west_m": round(dx, 3), "row_0": "north"},
        "model": {"name": "Freire & DaCamara 2019 baseline N1, after Alexandridis 2008",
                  "url": MODEL_URL, "equations": "1-4; states/rules in section 2.3; parameters and time in 2.5",
                  "p0": P0, "a_s": SLOPE_A, "c1": WIND_C1, "c2": WIND_C2,
                  "slope_angle_unit": "radians (literal atan; source does not explicitly specify; degree sensitivity included)",
                  "wind_speed_unit": "m/s", "step_minutes": 20, "spotting": False,
                  "seed": args.seed, "neighbours": 8, "burning_duration_steps": 1},
        "wind": {"speed_m_s": args.wind_m_s, "from_compass_degrees": 90, "toward": "west",
                 "status": "assumed uniform dry east wind for Seattle stress case, not a measured Seattle event",
                 "source": WIND_URL,
                 "basis": "Mass et al. 2021 document dry east/northeast flow and regional 30-40 kt east winds across the Cascade crest in September 2020; local uniformity and duration are assumed"},
        "inputs": {"files": sources, "sha256": {s: hashlib.sha256((common.ROOT / s).read_bytes()).hexdigest() for s in sources},
                   "plan": city["plan"], "plan_sha256": hashlib.sha256(plan_path.read_bytes()).hexdigest(),
                   "canopy_call": CANOPY_CALL, "toolkit_classes": "WUI classes, not ordered severity classes"},
        "ignitions": [{"row": r, "col": c, "lon": (grid.transform * (c + .5, r + .5))[0],
                       "lat": (grid.transform * (c + .5, r + .5))[1],
                       "woody_wui_share": round(float(grid[WOODY_WUI][r, c]), 5)} for r, c in chosen],
        "frames": frames,
        "state_stack": {"file": "wildfire_spread.npz", "arrays": ["state", "state_plan", "elevation_m", "canopy_height_m", "vegetation_fraction", "firebreak_mask", "planted_fraction", "ignition_mask", "minutes", "bounds"],
                        "states": {"0": "no modelled vegetation fuel", "1": "unburned fuel", "2": "burning", "3": "consumed vegetation"}},
        "area_definition": "burned_km2 sums modelled vegetation fraction times cell area where burning or consumed; reached_cell_footprint_km2 is the full reached-cell envelope. Subcell burn extent is not resolved",
        "comparisons": {"firebreak_cells": int(treatment.sum()), "firebreak_km2": round(float(cell_area[treatment].sum()), 4),
                        "firebreak_planted_footprint_km2": round(float((cell_area * planted_fraction).sum()), 4),
                        "treatment_probability_multiplier": "1 - 0.8 * freed_built_footprint_fraction; 80% local effectiveness is assumed, existing forest not cleared",
                        "current_plan": frames[-1],
                        "margin_only_counterfactual": "Remove only wildfire component of one-cell receiving margin; keep flood margins, wildfire zone exclusion and other current constraints; solve current design. Spread and accepted planting held fixed",
                        "no_fire_margin_residents_total": round(float(counter_people.sum()), 3),
                        "sensitivity": sensitivities},
        "check": {
            "states_valid": bool(np.isin(baseline, [0, 1, 2, 3]).all() and np.isin(treated, [0, 1, 2, 3]).all()),
            "reached_cells_never_unburn": bool((np.diff((baseline >= 2).astype(int), axis=0) >= 0).all()),
            "no_nonfuel_ignition": bool(not np.any((baseline >= 2) & ~fuel[None])),
            "treatment_reached_subset_at_every_frame": bool(not np.any((treated >= 2) & (baseline < 2))),
            "toolkit_zone_residents": round(official, 3), "zone_population_sum": round(zone_today, 3),
            "zone_sum_error_residents": round(zone_today - official, 6),
            "ignitions_all_at_highest_available_woody_wui_share": bool(np.allclose(grid[WOODY_WUI][seeds], np.max(grid.zero(WOODY_WUI)[fuel]))),
            "burned_area_share_in_toolkit_wui": round(overlap, 4),
            "burned_cell_vegetation_area_weighted_by_toolkit_class_km2": {name.removeprefix("wildfire:"): round(float((area * grid.zero(name))[final].sum()), 4)
                                                for name in grid.bands if name.startswith("wildfire:") and name != "wildfire:in_zone"},
            "class_overlap_note": "Fractional class shares multiplied by reached-cell vegetation area; mixed cells/resolution differences may overlap the water class. This does not mean water burns. Majority-water land-cover cells are excluded from fuel",
            "flammable_area_share_in_toolkit_wui": round(wui_fuel_share, 4),
            "wui_enrichment": round(overlap / wui_fuel_share, 3) if wui_fuel_share else None,
            "interpretation": "INCONCLUSIVE as a perimeter validation: WUI is categorical homes-meet-vegetation context, not an observed scar or ordered burn-risk map. Enrichment is weak and does not establish calibrated timing or a correct fire perimeter",
            "accepted_raster_vs_current_solver_max_residents_cell": round(mismatch, 6),
            "today_population_total": round(float(people.sum()), 3), "plan_population_total": round(float(after.sum()), 3),
            "conservation": "No mass or energy conservation is claimed. Finite cell-state accounting, monotone reached area, majority-water-cell exclusion, probability bounds and mapped WUI consistency are checked"},
        "assumptions": [
            "Four simultaneous ignitions, 1.5 km apart, prioritise highest woody-WUI share then canopy height. WUI intermix forest is a categorical ignition priority, not a published high-risk probability rank",
            "The Portugal 20-minute/100-m time transfer is uncalibrated for Seattle; actual degree-grid cells are rectangular and neighbour lengths use their real dimensions. 10/40-minute and wind sensitivities are included",
            "Vegetation fraction at least 10%, water less than 50%; mixed fuel uses published forest/shrub +0.4 and agriculture -0.4 loadings, with grass treated like agriculture. Sparse below 25% cover; dense at 75% cover and woody canopy at least 10m. These Seattle mappings are assumptions",
            "Mapped firebreak orchard/meadow is the shown plan's emptied-cell treatment assigned by designer.measures_for, limited to freed built footprint. Watering/maintenance is assumed to reduce local ignition transmission 80%; each cell's incoming probability is multiplied by 1-0.8*planted_fraction. Subcell arrangement is unknown, so this area-weighted continuity proxy is an assumption. Existing forest is not cleared. 50/100% effectiveness and whole-cell-treatment upper bounds are tested; direct ignitions are unchanged",
            "The one-cell margin is a siting constraint, never a vegetation-clearing firebreak. Its separate counterfactual resolves population without that margin; no claimed change to the toolkit's fixed scored WUI map",
            "Buildings reached means building centroid in a cell with burning/consumed vegetation, not structural ignition or loss. Plan counts fractional retained equivalents of today's buildings; new/rebuilt building geometry is unavailable to this model and excluded",
            "Residents are resident-grid exposure, not people present, injuries or evacuation. No fuel moisture measurement, suppression, ember spotting, crown fire, atmospheric coupling or building-to-building spread is modelled",
            "Dry-east wind is the requested stress narrative, not the model's maximising wind. The baseline one-step-burnout CA suppresses transverse/upwind transmission under strong wind; no wind burns a larger area in this sensitivity. This limitation is not hidden by choosing the most dramatic result",
        ],
        "runtime_seconds": round(time.monotonic() - started, 3),
        "library_docs": {"context7": "monthly quota exceeded; official NumPy random and SciPy binary_dilation docs consulted instead",
                         "numpy": "https://numpy.org/doc/stable/reference/random/generated/numpy.random.Generator.random.html",
                         "scipy": "https://docs.scipy.org/doc/scipy/reference/generated/scipy.ndimage.binary_dilation.html"},
    }
    if args.log:
        last = frames[-1]
        numbers = {f"{city['key']}.sim.wildfire_spread.{k}": (last[k], "residents" if "residents" in k else "buildings" if "buildings" in k else "km2")
                   for k in ("burned_km2", "burned_km2_plan", "residents_affected_today", "residents_affected_plan", "buildings_affected_today", "buildings_affected_plan")}
        result["receipt_record"] = common.log_own("Sourced N1 cellular automaton wildfire stress scenario; toolkit inputs, assumed Seattle mapping and wind; not scored exposure", sources + ["tools/hazards/wildfire_spread.py"], numbers)
    common.write_result(city, "wildfire_spread", result)
    print(json.dumps({"file": common.rel(output / "wildfire_spread.json"), "final": frames[-1], "check": result["check"], "runtime_seconds": result["runtime_seconds"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
