"""Seattle Fault planning loss estimate, not a wave-propagation simulation (#i138).

The named event is Washington DNR's published M7.2 Seattle Fault scenario. Its
event-specific ShakeMap is NOT our input: the toolkit supplies 475-year rock PGA
at 5 km. We explicitly use that as a demand proxy, with assumed 0.75/1/1.5
intensity sensitivities. Magnitude enters only the Hazus liquefaction correction.

FEMA Hazus 5.1 equivalent-PGA structural fragilities (Tables 5-28/29, not spectral
displacement curves), class-based liquefaction and settlement (Tables 4-10/11/13,
5-32) provide a reproducible loss calculation. Height and footprint do not reveal
construction, code vintage or foundation. All building types are assumptions;
this is a transfer of reference-spectrum fragilities, NOT a full Hazus analysis.

Run: uv run python tools/hazards/earthquake_loss.py --city seattle [--log]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path

import numpy as np
from scipy.special import ndtr

import hazcommon as common

STATES = ("none", "slight", "moderate", "extensive", "complete")
TYPES = ("W1", "W2", "C1L", "C1M", "C1H")
CLASSES = ("very low", "low", "moderate", "high", "very high")
MAGNITUDE = 7.2
GROUNDWATER_FT = 5.0  # assumption; the toolkit has no groundwater depth
BETA = 0.64
SEED = 138072
SCALES = (0.75, 1.0, 1.5)  # assumptions, NOT event ShakeMaps or return periods
# FEMA Hazus 5.1 Tables 5-29 / 5-28, PGA in g; all four dispersions 0.64.
MEDIANS = {
    "moderate_code": np.array([
        [0.24, 0.43, 0.91, 1.34], [0.20, 0.35, 0.64, 1.13],
        [0.16, 0.23, 0.41, 0.77], [0.13, 0.21, 0.49, 0.89], [0.11, 0.18, 0.41, 0.74],
    ]),
    "high_code": np.array([
        [0.26, 0.55, 1.28, 2.01], [0.26, 0.56, 1.15, 2.08],
        [0.21, 0.35, 0.70, 1.37], [0.15, 0.27, 0.73, 1.61], [0.11, 0.22, 0.62, 1.35],
    ]),
}
LIQ_A = np.array([4.16, 5.57, 6.67, 7.67, 9.09])
LIQ_B = np.array([1.08, 1.18, 1.00, 0.92, 0.82])
LIQ_MAP_SHARE = np.array([0.02, 0.05, 0.10, 0.20, 0.25])
SETTLEMENT_IN = np.array([0.0, 1.0, 2.0, 6.0, 12.0])
HAZUS_URL = "https://www.fema.gov/sites/default/files/documents/fema_hazus-earthquake-model-technical-manual-5-1.pdf"
DNR_URL = "https://dnr.wa.gov/sites/default/files/2025-03/ger_seismic_scenario_seattle.pdf"
SOURCES = [
    {"url": DNR_URL, "title": "Washington DNR: Modeling a Magnitude 7.2 Earthquake on the Seattle Fault Zone (2012)",
     "document_sha256": "dd49013c3ebe7ba33d712b3259b6d1fef71a872cf76bcf65a694dc384ee83294",
     "use": "Named event magnitude only; its event-specific shaking and regional loss totals are not imported"},
    {"url": HAZUS_URL, "title": "FEMA Hazus Earthquake Model Technical Manual 5.1",
     "document_sha256": "f92baffc2793e060b5167e26f90c0d96615c228acbbab6d14d3c1662c3276ea9",
     "use": "5.4.3 Tables 5-28/29 equivalent-PGA; 4.2.2 Tables 4-10/11/13 and Eqs4-9/10/11; 5.5 Table5-32; 8.5 Table8-29"},
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fragility(pga: np.ndarray, medians: np.ndarray, beta: float | np.ndarray = BETA) -> np.ndarray:
    """P[D >= slight/moderate/extensive/complete], using PGA in g, not Sa or Sd."""
    pga = np.asarray(pga, dtype=float)
    if np.any(pga < 0) or np.any(np.asarray(medians) <= 0) or np.any(np.asarray(beta) <= 0):
        raise ValueError("PGA must be nonnegative; medians and dispersions positive")
    with np.errstate(divide="ignore"):
        return ndtr(np.log(pga[..., None] / medians) / beta)


def liq_probability(pga: np.ndarray, magnitude: float = MAGNITUDE,
                    groundwater_ft: float = GROUNDWATER_FT) -> np.ndarray:
    """Hazus Eq4-9: conditional probability times susceptible map share / (KM*KW)."""
    if not 5 <= magnitude <= 9 or groundwater_ft < 0:
        raise ValueError("Magnitude must be 5..9 and groundwater depth nonnegative")
    km = 0.0027 * magnitude**3 - 0.0267 * magnitude**2 - 0.2055 * magnitude + 2.9188
    kw = 0.022 * groundwater_ft + 0.93
    conditional = np.clip(np.asarray(pga)[..., None] * LIQ_A - LIQ_B, 0, 1)
    return np.clip(conditional * LIQ_MAP_SHARE / (km * kw), 0, 1)


def ground_failure_exceedance(pga: np.ndarray, class_shares: np.ndarray,
                              settlement_factor: float = 1.0) -> np.ndarray:
    """Severe settlement damage per mapped class, mixed by toolkit class shares.

    Hazus Table5-32 shallow-foundation median settlement 10in, beta1.2;
    Table4-13 characteristic settlement, sensitivity at 0.5/1/2 times that.
    80% extensive, 20% complete conditional severe damage (manual p5-64).
    No lateral spread, surface rupture or slope failure is inferred.
    """
    shares = np.asarray(class_shares)
    if np.any(shares < 0) or np.any(shares.sum(axis=-1) > 1.0001) or settlement_factor <= 0:
        raise ValueError("Invalid class shares or settlement factor")
    with np.errstate(divide="ignore"):
        p_severe_given_liq = ndtr(np.log(SETTLEMENT_IN * settlement_factor / 10.0) / 1.2)
    severe = np.sum(liq_probability(pga) * shares * p_severe_given_liq, axis=-1)
    return np.stack([severe, severe, severe, 0.2 * severe], axis=-1)


def damage_probabilities(pga: np.ndarray, types: np.ndarray, class_shares: np.ndarray,
                         code: str = "moderate_code", settlement_factor: float = 1.0) -> np.ndarray:
    """Independent shaking and settlement damage, maximum of the two states.

    Dependence is unknown; the independence assumption is reported. All selected
    structural curves have equal dispersion so their exceedances cannot cross.
    """
    shaking = fragility(pga, MEDIANS[code][types])
    settlement = ground_failure_exceedance(pga, class_shares, settlement_factor)
    exceedance = 1 - (1 - shaking) * (1 - settlement)
    return np.concatenate([1 - exceedance[..., :1],
                           exceedance[..., :-1] - exceedance[..., 1:], exceedance[..., -1:]], axis=-1)


def assumed_types(height: np.ndarray, footprint: np.ndarray) -> np.ndarray:
    """Hypothesis, not classification: W1 small low, W2 large low, C1 by height.

    W1 1-2 storeys <=5000ft2 is Hazus Table5-1; 3m/storey and assigning wood or
    concrete from geometry are ours. Missing height defaults to 6m and is counted.
    """
    h = np.where(np.isfinite(height) & (height > 0), height, 6.0)
    stories = np.maximum(1, np.ceil(h / 3.0)).astype(int)
    out = np.where(stories <= 3, 2, np.where(stories <= 7, 3, 4))
    out = np.where(stories <= 2, np.where(footprint <= 464.5152, 0, 1), out)
    return out.astype(int)


def point_cells(grid: common.Grid, lon: np.ndarray, lat: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    col, row = (~grid.transform) * (lon, lat)
    rr, cc = np.floor(row).astype(int), np.floor(col).astype(int)
    valid = (rr >= 0) & (rr < grid.shape[0]) & (cc >= 0) & (cc < grid.shape[1])
    flat = np.clip(rr, 0, grid.shape[0] - 1) * grid.shape[1] + np.clip(cc, 0, grid.shape[1] - 1)
    valid &= np.isfinite(grid["population"].ravel()[flat])
    return flat, valid


def group_inventory(grid: common.Grid, buildings: dict, plan: common.Grid) -> dict:
    """Group stock by 100m cell and assumed type; residents use proxy floor area.

    Today's and plan residents are assigned to the SAME local vulnerability mix;
    there is no assumed retrofit benefit. Plan current-stock building counts use
    the existing buildings_kept band. Missing stock has one virtual resident
    proxy, never counted as a physical building. New buildings are not counted.
    """
    cells, valid = point_cells(grid, buildings["lon"], buildings["lat"])
    types = assumed_types(buildings["height_m"], buildings["footprint_m2"])
    cells, types = cells[valid], types[valid]
    floor_area = buildings["footprint_m2"][valid] * np.maximum(1, np.nan_to_num(buildings["height_m"][valid], nan=6) / 3)
    group = cells * len(TYPES) + types
    size = int(np.prod(grid.shape)) * len(TYPES)
    counts = np.bincount(group, minlength=size)
    floor = np.bincount(group, weights=floor_area, minlength=size)
    floor_per_cell = floor.reshape(-1, len(TYPES)).sum(axis=-1)
    today = grid.zero("population").ravel()
    after = np.nan_to_num(plan["population_plan"]).ravel()
    no_stock = (floor_per_cell == 0) & ((today > 0) | (after > 0))
    virtual_ids = np.nonzero(no_stock)[0] * len(TYPES) + TYPES.index("C1M")
    floor[virtual_ids] = 1.0
    floor_per_cell = floor.reshape(-1, len(TYPES)).sum(axis=-1)
    selected = np.nonzero((counts > 0) | (floor > 0))[0]
    cell, typ = selected // len(TYPES), selected % len(TYPES)
    denominator = np.maximum(floor_per_cell[cell], 1e-300)
    resident_share = floor[selected] / denominator
    weights_today, weights_plan = today[cell] * resident_share, after[cell] * resident_share
    kept = np.nan_to_num(plan["buildings_kept"], nan=1).ravel()[cell]
    return {"cells": cell, "types": typ, "counts": counts[selected], "kept": kept,
            "residents_today": weights_today, "residents_plan": weights_plan,
            "valid_buildings": int(valid.sum()), "outside_buildings": int((~valid).sum()),
            "missing_height_buildings": int((~np.isfinite(buildings["height_m"][valid])).sum()),
            "virtual_cells": int(no_stock.sum()),
            "virtual_residents_today": float(today[no_stock].sum()), "virtual_residents_plan": float(after[no_stock].sum()),
            "type_counts": {name: int((types == i).sum()) for i, name in enumerate(TYPES)}}


def mc_damage(probs: np.ndarray, inventory: dict, trials: int, seed: int) -> tuple[dict, dict, dict]:
    """Independent multinomial state samples, exact counts conditional on proxy inventory.

    Residents and retained-building equivalents share each group's sampled damage
    fraction. Same draw on both cities isolates relocation, with no retrofit credit.
    """
    rng = np.random.default_rng(seed)
    n = inventory["counts"]
    effective_n = np.maximum(n, 1)
    sampled = {side: {measure: np.zeros((trials, len(STATES))) for measure in ("buildings", "residents")}
               for side in ("today", "plan")}
    for iteration in range(trials):
        draws = rng.multinomial(effective_n, probs)
        fractions = draws / effective_n[:, None]
        for side in ("today", "plan"):
            weights = inventory[f"residents_{side}"]
            stock = n if side == "today" else n * inventory["kept"]
            sampled[side]["residents"][iteration] = weights @ fractions
            sampled[side]["buildings"][iteration] = stock @ fractions
    distributions, expectation, checks = {}, {}, {}
    for side in ("today", "plan"):
        distributions[side], expectation[side] = {}, {}
        for measure in ("buildings", "residents"):
            values = sampled[side][measure]
            weights = inventory[f"residents_{side}"] if measure == "residents" else (
                n if side == "today" else n * inventory["kept"])
            analytical = weights @ probs
            expectation[side][measure] = dict(zip(STATES, analytical.tolist()))
            distributions[side][measure] = {
                state: {"mean": round(float(values[:, k].mean()), 3),
                        **dict(zip(("p05", "p50", "p95"), np.round(np.quantile(values[:, k], [0.05, 0.5, 0.95]), 3).tolist()))}
                for k, state in enumerate(STATES)}
            se = values.std(axis=0, ddof=1) / np.sqrt(trials)
            checks[f"{side}_{measure}_max_mc_mean_error_se"] = float(np.max(np.abs(values.mean(axis=0) - analytical) / np.maximum(se, 1e-9)))
            checks[f"{side}_{measure}_max_total_error"] = float(np.max(np.abs(values.sum(axis=1) - weights.sum())))
    return distributions, expectation, {"values": sampled, **checks}


def facility_survival(city: dict, grid: common.Grid, class_shares: np.ndarray,
                       scale: float, trials: int, seed: int) -> dict:
    """Conditional screening, not operational clearance, capacity or network survival."""
    points = []
    source_files = []
    for kind, suffix in (("shelter", "shelters"), ("transit_stop", "stops")):
        path = common.ROOT / "data/siting" / f"{city['key']}-{suffix}.geojson"
        if not path.exists():
            continue
        source_files.append(common.rel(path))
        for feature in json.loads(path.read_text())["features"]:
            lon, lat = feature["geometry"]["coordinates"][:2]
            points.append({"id": str(feature["id"]), "kind": kind, "lon": lon, "lat": lat,
                           "name": feature["properties"].get("name"), "proxy": "C1L moderate-code support building (assumed)"})
    for feature in common.load_features(city["substations"]):
        lon, lat = feature["geometry"]["coordinates"][:2]
        voltage_raw = feature["properties"].get("voltage")
        voltage = max((float(v) for v in (voltage_raw or "0").split(";") if v.replace(".", "", 1).isdigit()), default=0)
        # Hazus section8.5.3.1: low34.5..150kV, medium150..350kV, high>=350kV.
        # Smaller/non-transmission substations are outside the published taxonomy.
        voltage_class = "low" if 34500 <= voltage < 150000 else "high" if voltage >= 350000 else "medium"
        points.append({"id": str(feature["id"]), "kind": "substation", "lon": lon, "lat": lat,
                       "name": feature["properties"].get("name"), "voltage": voltage_raw,
                       "voltage_class": voltage_class,
            "proxy": f"Hazus {voltage_class}-voltage unanchored components (anchoring unknown; medium if voltage missing/outside taxonomy)"})
    if not points:
        return {"points": [], "sources": source_files}
    lon, lat = np.array([p["lon"] for p in points]), np.array([p["lat"] for p in points])
    flat, valid = point_cells(grid, lon, lat)
    shaking = grid["quake_pga"].ravel()[flat] * scale
    severe = ground_failure_exceedance(np.nan_to_num(shaking), class_shares.reshape(-1, 5)[flat])[:, 1]
    rng = np.random.default_rng(seed)
    probabilities = np.full(len(points), np.nan)
    for i, point in enumerate(points):
        if not valid[i] or not np.isfinite(shaking[i]):
            point["status"] = "not modelled: outside/missing shaking"
            point["probability_usable_proxy"] = None
            continue
        if point["kind"] == "substation":
            median, beta = {"low": (0.26, 0.50), "medium": (0.20, 0.50), "high": (0.13, 0.40)}[point["voltage_class"]]
            p_mod = float(ndtr(np.log(shaking[i] / median) / beta)) if shaking[i] > 0 else 0.0
        else:
            p_mod = float(fragility(np.array(shaking[i]), MEDIANS["moderate_code"][2])[1])
        probabilities[i] = (1 - p_mod) * (1 - severe[i])
        point.update({"pga_proxy_g": round(float(shaking[i]), 4),
                      "probability_usable_proxy": round(float(probabilities[i]), 5),
                      "status": "conditional candidate; inspect" if probabilities[i] >= 0.8 else "inspection priority; usability uncertain"})
    counts = {}
    for kind in ("shelter", "substation", "transit_stop"):
        mask = np.array([p["kind"] == kind for p in points]) & np.isfinite(probabilities)
        p = probabilities[mask]
        usable = (rng.random((trials, len(p))) < p).sum(axis=1)
        counts[kind] = {"total": int(mask.sum()), "mean_usable_proxy": round(float(p.sum()), 3),
                        **dict(zip(("p05", "p50", "p95"), np.quantile(usable, [.05, .5, .95]).tolist()))}
    return {"definition": "usable proxy = none/slight structural damage; actual operation, access, utilities, rails and capacity unmodelled",
            "same_sites_today_and_plan": True, "no_retrofit_or_network_improvement_assumed": True,
            "sources": source_files, "counts": counts, "points": points}


def write_overlay(path: Path, value: np.ndarray, inside: np.ndarray) -> None:
    """Orange/red = model probability >=moderate damage, not shaking or observed damage."""
    import matplotlib.pyplot as plt

    p = np.clip(np.nan_to_num(value), 0, 1)
    rgba = np.stack([0.95 + 0.05 * p, 0.80 * (1 - p), 0.10 + 0.10 * (1 - p), np.where(inside, 0.25 + 0.65 * p, 0)], axis=-1)
    plt.imsave(path, rgba)


def run(city: dict, trials: int, seed: int, log: bool) -> dict:
    if trials < 100:
        raise ValueError("Use at least 100 Monte Carlo trials")
    grid = common.read_grid(city["grid_100m_hazards"])
    plan = common.read_plan(city)
    if plan is None or "buildings_kept" not in plan.bands:
        raise ValueError("Runtime plan with buildings_kept required; run shown_plan.py first")
    if grid.shape != plan.shape or grid.transform != plan.transform:
        raise ValueError("Plan and hazard grid alignment differs; no implicit resampling of resident totals")
    buildings = common.building_points(city)
    inventory = group_inventory(grid, buildings, plan)
    shares = np.stack([grid.zero(f"liquefaction:{name}") for name in CLASSES], axis=-1)
    # Absent classes remain unmodelled ground-failure susceptibility, not zero risk.
    inside = np.isfinite(grid["population"])
    pga_known = np.isfinite(grid["quake_pga"])
    missing_people = float((grid.zero("population") + np.nan_to_num(plan["population_plan"]))[inside & ~pga_known].sum())
    if missing_people > 0:
        raise ValueError(f"Missing shaking for {missing_people} residents; cannot silently assign no damage")
    pga = np.nan_to_num(grid["quake_pga"])
    out = common.out_dir(city)
    image_dir = out / "earthquake_loss"
    image_dir.mkdir(exist_ok=True)
    cell_index, typ = inventory["cells"], inventory["types"]
    resident_profiles = np.stack([inventory["residents_today"], inventory["residents_plan"]])
    frames, probability_stacks, mc_arrays = [], [], {}
    central_distribution = central_expectation = central_checks = central_facilities = None
    for index, scale in enumerate(SCALES):
        prob = damage_probabilities(pga.ravel()[cell_index] * scale, typ, shares.reshape(-1, 5)[cell_index])
        if not np.all(np.isfinite(prob)) or np.min(prob) < -1e-12:
            raise ValueError("Nonfinite or negative damage probability")
        distributions, expectation, mc = mc_damage(prob, inventory, trials, seed)
        facilities = facility_survival(city, grid, shares, scale, trials, seed + 1)
        expected_cell = np.zeros((2, int(np.prod(grid.shape)), len(STATES)))
        for side in range(2):
            numerator = np.zeros((int(np.prod(grid.shape)), len(STATES)))
            for state in range(len(STATES)):
                numerator[:, state] = np.bincount(cell_index, weights=resident_profiles[side] * prob[:, state], minlength=len(numerator))
            denominator = np.bincount(cell_index, weights=resident_profiles[side], minlength=len(numerator))
            expected_cell[side] = np.divide(numerator, denominator[:, None], out=np.zeros_like(numerator), where=denominator[:, None] > 0)
        expected_cell = expected_cell.reshape(2, *grid.shape, len(STATES))
        # Empty resident cells still show the count-weighted stock vulnerability.
        stock_numerator = np.zeros((int(np.prod(grid.shape)), len(STATES)))
        for state in range(len(STATES)):
            stock_numerator[:, state] = np.bincount(cell_index, weights=inventory["counts"] * prob[:, state], minlength=len(stock_numerator))
        stock_denominator = np.bincount(cell_index, weights=inventory["counts"], minlength=len(stock_numerator))
        stock_prob = np.divide(stock_numerator, stock_denominator[:, None], out=np.zeros_like(stock_numerator), where=stock_denominator[:, None] > 0).reshape(*grid.shape, len(STATES))
        for side in range(2):
            empty = expected_cell[side].sum(axis=-1) == 0
            expected_cell[side][empty] = stock_prob[empty]
        probability_stacks.append(expected_cell.astype("float32"))
        overlay, overlay_plan = f"earthquake_loss/quake_{index:03d}.png", f"earthquake_loss/quake_plan_{index:03d}.png"
        write_overlay(out / overlay, expected_cell[0, ..., 2:].sum(axis=-1), inside & (expected_cell[0].sum(axis=-1) > 0))
        write_overlay(out / overlay_plan, expected_cell[1, ..., 2:].sum(axis=-1), inside & (expected_cell[1].sum(axis=-1) > 0))
        frame = {"label": f"{scale:g}× toolkit PGA proxy; assumed intensity sensitivity", "pga_scale": scale,
                 "overlay": overlay, "overlay_plan": overlay_plan,
                 "pga_proxy_g_min": round(float(pga[pga_known].min() * scale), 4),
                 "pga_proxy_g_max": round(float(pga[pga_known].max() * scale), 4),
                 "distributions": distributions, "expectation": expectation,
                 "facility_counts": facilities["counts"]}
        for side in ("today", "plan"):
            for measure in ("residents", "buildings"):
                frame[f"{measure}_affected_{side}"] = round(sum(expectation[side][measure][state] for state in STATES[2:]), 3)
                mc_arrays[f"{side}_{measure}_scale{index}"] = mc["values"][side][measure]
        frames.append(frame)
        if scale == 1:
            central_distribution, central_expectation = distributions, expectation
            central_checks = {key: value for key, value in mc.items() if key != "values"}
            central_facilities = facilities
    central_prob = damage_probabilities(pga.ravel()[cell_index], typ, shares.reshape(-1, 5)[cell_index])
    high_code = damage_probabilities(pga.ravel()[cell_index], typ, shares.reshape(-1, 5)[cell_index], code="high_code")
    settlement_sensitivity = {}
    for factor in (0.5, 1, 2):
        probability = damage_probabilities(pga.ravel()[cell_index], typ, shares.reshape(-1, 5)[cell_index], settlement_factor=factor)
        settlement_sensitivity[str(factor)] = {
            side: round(float(inventory[f"residents_{side}"] @ probability[:, 3:].sum(axis=-1)), 3)
            for side in ("today", "plan")}
    np.savez_compressed(out / "earthquake_loss.npz", probability=np.stack(probability_stacks), pga_g=pga.astype("float32"),
                        liquefaction_class_shares=shares.astype("float32"), bounds=np.array(grid.bounds),
                        pga_scales=np.array(SCALES), **mc_arrays)
    source_paths = grid.sources + plan.sources + [common.rel(common.file_of(c)) for c in city["buildings"]]
    source_paths += [common.rel(common.file_of(city["substations"]))] + central_facilities["sources"]
    source_paths += [common.rel(Path(__file__)), "tools/hazards/cities.json"]
    hashes = {path: sha256(common.ROOT / path) for path in source_paths}
    measured_zone = float((grid.zero("population") * grid.zero("liquefaction:in_zone")).sum())
    check = {"probability_sum_max_error": float(np.max(np.abs(central_prob.sum(axis=-1) - 1))),
             "probability_min": float(central_prob.min()), "pga_missing_residents": missing_people,
             "toolkit_liquefaction_zone_residents": measured_zone,
             "check_city_liquefaction_zone_residents": common.zone_residents(city, "liquefaction"),
             "toolkit_zone_absolute_error": abs(measured_zone - common.zone_residents(city, "liquefaction")),
             "resident_inventory_today_absolute_error": abs(float(inventory["residents_today"].sum()) - float(grid.zero("population").sum())),
             "resident_inventory_plan_absolute_error": abs(float(inventory["residents_plan"].sum()) - float(np.nansum(plan["population_plan"]))),
             "residents_without_liquefaction_class_today": float((grid.zero("population") * np.clip(1 - shares.sum(axis=-1), 0, 1)).sum()),
             "residents_without_liquefaction_class_plan": float((np.nan_to_num(plan["population_plan"]) * np.clip(1 - shares.sum(axis=-1), 0, 1)).sum()),
             **central_checks,
             "validation_scope": "Formula/unit/ledger checks and sensitivity only; no observed event damage or local construction inventory available"}
    result = {
        "city": city["key"], "kind": "own model: probabilistic loss estimate on toolkit hazard maps",
        "label": "Seattle Fault M7.2 planning loss estimate · toolkit PGA proxy · assumed building types · no safety claim",
        "use": "Conditional damage-state distributions and facility screening, not wave propagation or an event-specific ShakeMap",
        "model": {"governing_model": "Lognormal equivalent-PGA structural fragilities + class-conditioned liquefaction settlement + Monte Carlo",
                  "exceedance": "P[D>=ds|PGA] = Phi(ln(PGA/median_ds)/beta)",
                  "combination": "max(shaking damage, settlement damage), independent failure modes assumed",
                  "building_types": list(TYPES), "damage_states": list(STATES), "beta": BETA,
                  "fragility_medians_g": {code: dict(zip(TYPES, values.tolist())) for code, values in MEDIANS.items()},
                  "central_code": "moderate_code for BOTH cities, assumed",
                  "liq_classes": list(CLASSES), "liq_conditional_a": LIQ_A.tolist(), "liq_conditional_b": LIQ_B.tolist(),
                  "liq_map_proportion": LIQ_MAP_SHARE.tolist(), "settlement_characteristic_inches": SETTLEMENT_IN.tolist(),
                  "settlement_severe_median_inches": 10, "settlement_beta": 1.2, "settlement_complete_share": 0.2,
                  "magnitude": MAGNITUDE, "groundwater_depth_ft": GROUNDWATER_FT},
        "data": {"toolkit_pga": "GEM 2023 475-year rock PGA, native 5km; NOT DNR event shaking",
                 "toolkit_liquefaction": "Native 1km susceptibility class shares; categorical transfer to Hazus is assumed",
                 "buildings": "Toolkit footprints and heights; no construction, vintage, foundation or occupancy data",
                 "plan": city["plan"], "plan_sha256": hashes[city["plan"]],
                 "residents_today": float(grid.zero("population").sum()),
                 "residents_plan": float(np.nansum(plan["population_plan"])),
                 "source_sha256": hashes, "call_ids": [city["grid_100m_hazards"], *city["buildings"], city["substations"]]},
        "assumptions": [
            "M7.2 names DNR's published Seattle Fault event and enters liquefaction duration correction; no rupture or event shaking is computed",
            "0.75x/1x/1.5x toolkit PGA are assumed demand sensitivities, not time steps, event ShakeMaps or exceedance probabilities",
            "Hazus equivalent-PGA reference spectrum is Mw~7 WUS soil D and distance>15km; toolkit PGA is on rock; using its numbers directly is an uncalibrated proxy with no site amplification or near-fault spectral correction",
            "All construction types and moderate-code vintage are assumed from height/footprint: <=2 storeys small W1/large W2; other heights C1L/M/H; 3m/storey, missing height6m",
            "Resident vulnerability uses today's local proxy floor-area mix in both cities, even where the plan replaces buildings; no code/retrofit improvement assumed",
            "Cells with residents and no buildings use one virtual C1M resident proxy; virtual proxies never add buildings",
            "Plan building numbers are retained equivalents of today's stock from buildings_kept; new physical buildings are unplaced and excluded, so this is not a total future-building loss estimate",
            "Toolkit liquefaction classes transferred to Hazus categories; groundwater5ft, all shallow foundations, characteristic settlement; missing class is unmodelled ground failure",
            "Ground-failure severe damage split80% extensive/20% complete; shaking and ground-failure states independent; no lateral spreading/surface rupture/landslide loss",
            "Conditional independent multinomial draws by 100m cell/type; residents proportional to proxy floor area and equal damage fraction within each group; percentiles exclude inventory/epistemic uncertainty",
            "Facility usable means none/slight damage proxy; shelter/stop support structures assumed C1L moderate code, substations unanchored; no access, network, capacity, utilities or inspection clearance model",
        ],
        "sources": SOURCES,
        "library_docs": {"context7": "Unavailable: monthly quota exceeded; official NumPy2.5/SciPy1.18 documentation fetched instead",
                         "urls": ["https://numpy.org/doc/stable/reference/random/generated/numpy.random.Generator.multinomial.html",
                                  "https://docs.scipy.org/doc/scipy/reference/generated/scipy.special.ndtr.html",
                                  "https://numpy.org/doc/stable/reference/generated/numpy.savez_compressed.html"]},
        "bounds": grid.bounds, "crs": "EPSG:4326",
        "grid": {"rows": grid.shape[0], "cols": grid.shape[1], "nominal_cell_m": 100, "row0": "north",
                 "pga_native_m": 5000, "liquefaction_native_m": 1000},
        "frame_axis": "Assumed PGA intensity multiplier, NOT elapsed time; central estimate is frame1 (1x)",
        "affected_definition": "Expected moderate-or-worse structural/settlement damage; residents are assigned to proxy buildings, not casualties",
        "overlay_definition": "Cell resident-weighted probability of moderate-or-worse damage; stock-weighted where no residents; orange-to-red0..1",
        "frames": frames, "central_frame": 1,
        "distributions": central_distribution, "expectation": central_expectation,
        "monte_carlo": {"trials": trials, "seed": seed, "paired_today_plan": True,
                        "percentiles": [5, 50, 95], "interval_scope": "Sampling variability conditional on assumed inventory and fixed demand"},
        "inventory": {key: value for key, value in inventory.items() if key not in
                      ("cells", "types", "counts", "kept", "residents_today", "residents_plan")},
        "by_assumed_type": {name: {
            side: {measure: dict(zip(STATES, (weights[typ == i] @ central_prob[typ == i]).tolist()))
                   for measure, weights in (
                       ("residents", inventory[f"residents_{side}"]),
                       ("buildings", inventory["counts"] if side == "today" else inventory["counts"] * inventory["kept"]))}
            for side in ("today", "plan")}
            for i, name in enumerate(TYPES)},
        "facilities": central_facilities,
        "infrastructure": [{**point, "p_usable": point.get("probability_usable_proxy"),
                            "usability_rule": central_facilities["definition"]}
                           for point in central_facilities["points"]],
        "sensitivity": {"pga_multipliers": list(SCALES),
                        "settlement_factor_extensive_or_complete_residents": settlement_sensitivity,
                        "all_high_code_assumption_moderate_or_worse_residents": {
                            side: round(float(inventory[f"residents_{side}"] @ high_code[:, 2:].sum(axis=-1)), 3)
                            for side in ("today", "plan")}},
        "state_stack": {"file": "earthquake_loss.npz", "probability": "[sensitivity, today/plan, row, col, damage_state] float32; cell-weighted",
                        "monte_carlo": "{today|plan}_{buildings|residents}_scale{0|1|2}: [trial, state] float64",
                        "other": "pga_g,row/col; liquefaction_class_shares,row/col/class; bounds;pga_scales; row0north"},
        "check": check,
    }
    if log:
        numbers = {f"{city['key']}.sim.earthquake_loss.{measure}_{side}_moderate_or_worse":
                   (frames[1][f"{measure}_affected_{side}"], "residents" if measure == "residents" else "building equivalents")
                   for side in ("today", "plan") for measure in ("residents", "buildings")}
        result["receipt_record"] = common.log_own("earthquake_loss.py: conditional PGA-proxy fragility loss estimate; see manifest assumptions", source_paths, numbers)
    common.write_result(city, "earthquake_loss", result)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--city", required=True)
    parser.add_argument("--trials", type=int, default=512)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--log", action="store_true")
    args = parser.parse_args()
    started = time.perf_counter()
    result = run(common.city_config(args.city), args.trials, args.seed, args.log)
    print(json.dumps({"file": f"data/hazards/{args.city}/earthquake_loss.json", "seconds": round(time.perf_counter() - started, 2),
                      "plan_sha256": result["data"]["plan_sha256"], "central": result["frames"][1],
                      "check": result["check"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
