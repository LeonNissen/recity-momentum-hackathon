"""Energy sizing for any toolkit city (#i18): cooling demand, rooftop and ground solar, wind, storage.

From the toolkit's 100 m grids already in data/toolkit/ (the ones tools/citybench.py loads):
cooling demand under the projected cooling degree days, rooftop solar on the built surface,
ground solar and wind only on ground that is clear of every hazard zone, not protected, not
steep, without tree cover and without mapped biomass, and the battery that keeps cooling on
through a grid cut on a design hot day. Every constant comes from tools/energy_constants.json,
where it has a source or the label "assumption".

Run:  uv run python tools/energy.py --city san_francisco          # tables on the screen
      uv run python tools/energy.py --city kochi --write --log    # data/energy/ and receipts
Method, constants and results: docs/research/energy-sizing.md
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
import rasterio
from rasterio import features
from scipy import ndimage
from scipy.optimize import linprog

import autocity_registry
import citybench

CONSTANTS_FILE = Path(__file__).with_name("energy_constants.json")
COUNTRY = {  # key of citybench.CITIES -> key of the per-country constants
    "kochi": "JP", "san_francisco": "US", "lisbon": "PT", "hamburg": "DE", "rotterdam": "NL",
    "miami": "US", "new_orleans": "US", "charleston": "US", "norfolk": "US", "honolulu": "US", "portland": "US",
    "seattle": "US",
}
COUNTRY.update({k: v for k, v in autocity_registry.countries().items() if k not in COUNTRY})  # tools/autocity/README.md
FIELD_COVER = ("grassland", "cropland", "bare", "shrubland")  # ground a field or a turbine may stand on
BIOMASS_SWEEP = (0.0, 2.0, 5.0)  # Mg C per ha: how much more ground a looser biomass rule would open


# --- constants -----------------------------------------------------------------


def load_constants(path: Path = CONSTANTS_FILE) -> dict:
    """The constants file: {name: {"value", "unit", "status": "sourced"|"assumption"|"toolkit", "source", ...}}."""
    entries = json.loads(path.read_text())
    for name, entry in entries.items():
        if entry.get("status") not in ("sourced", "derived", "assumption", "toolkit"):
            raise ValueError(f"{name}: status must be sourced, derived, assumption or toolkit")
        if entry["status"] in ("sourced", "derived") and not entry.get("url"):
            raise ValueError(f"{name}: a sourced constant needs its url")
    return entries


def value(constants: dict, name: str, country: str | None = None) -> float:
    entry = constants[name]["value"]
    if isinstance(entry, dict):
        if country not in entry:
            raise KeyError(f"{name}: no value for country {country}; add it to {CONSTANTS_FILE.name} with its source")
        return float(entry[country])
    return float(entry)


# --- small physical models, on plain numbers -----------------------------------------


def day_length_hours(latitude_deg: float, day_of_year: int) -> float:
    """Hours between sunrise and sunset (sunrise equation, no refraction)."""
    declination = math.radians(23.44) * math.sin(2 * math.pi * (284 + day_of_year) / 365)
    x = -math.tan(math.radians(latitude_deg)) * math.tan(declination)
    return 24.0 * math.acos(min(1.0, max(-1.0, x))) / math.pi


def solar_shape(latitude_deg: float, hours: int = 24) -> np.ndarray:
    """Share of a day's solar yield in each hour: a half sine between sunrise and sunset on a midsummer day."""
    day = 202 if latitude_deg >= 0 else 21  # 21 July, 21 January
    length = day_length_hours(latitude_deg, day)
    rise, fall = 12 - length / 2, 12 + length / 2
    edges = np.clip(np.arange(hours + 1, dtype=float), rise, fall)
    cumulative = (1 - np.cos(np.pi * (edges - rise) / length)) / 2  # integral of the half sine, 0 to 1
    return np.diff(cumulative)


def cooling_shape(mean_c: float, range_k: float, base_c: float, peak_hour: float = 15.0) -> tuple[np.ndarray, float]:
    """Hourly share of a day's cooling demand and the day's degree days, for a sinusoidal temperature."""
    hours = np.arange(24) + 0.5
    temperature = mean_c + range_k / 2 * np.cos(2 * np.pi * (hours - peak_hour) / 24)
    above = np.maximum(temperature - base_c, 0.0)
    degree_days = float(above.sum() / 24)
    return (above / above.sum() if above.sum() > 0 else above), degree_days


def wind_capacity_factor(mean_speed: np.ndarray | float, cut_in: float, rated: float, cut_out: float) -> np.ndarray:
    """Capacity factor of a generic turbine for a Rayleigh wind with the given mean speed.

    Power rises with the cube of the speed between cut-in and rated, is flat to cut-out, zero outside.
    """
    mean = np.atleast_1d(np.asarray(mean_speed, dtype=float))
    v = np.linspace(0.0, 40.0, 801)
    curve = np.where((v >= cut_in) & (v < rated), (v**3 - cut_in**3) / (rated**3 - cut_in**3), 0.0)
    curve = np.where((v >= rated) & (v <= cut_out), 1.0, curve)
    sigma = np.maximum(mean, 1e-6)[:, None] * math.sqrt(2 / math.pi)
    density = v / sigma**2 * np.exp(-(v**2) / (2 * sigma**2))
    factor = np.trapezoid(density * curve, v, axis=1)
    return np.where(np.isnan(mean), np.nan, factor)


def battery_for_cut(load: np.ndarray, solar: np.ndarray, round_trip: float) -> dict:
    """Smallest battery (MWh) that serves `load` in every hour of a grid cut with `solar` available.

    The battery starts full (charged from the grid before the cut). Linear program: minimise the
    energy capacity; charging and discharging each lose sqrt(round_trip).
    """
    hours = len(load)
    eff = math.sqrt(round_trip)
    # variables: E, charge[0..T), discharge[0..T), soc[0..T]  (soc[0] = E)
    n = 1 + 2 * hours + hours + 1
    i_ch, i_dis, i_soc = 1, 1 + hours, 1 + 2 * hours
    cost = np.zeros(n)
    cost[0] = 1.0
    cost[i_ch:i_ch + 2 * hours] = 1e-6  # no charging and discharging in the same hour
    a_eq, b_eq = [], []
    row = np.zeros(n)
    row[i_soc], row[0] = 1.0, -1.0
    a_eq.append(row)
    b_eq.append(0.0)
    for t in range(hours):
        row = np.zeros(n)
        row[i_soc + t + 1], row[i_soc + t], row[i_ch + t], row[i_dis + t] = 1.0, -1.0, -eff, 1.0 / eff
        a_eq.append(row)
        b_eq.append(0.0)
    a_ub, b_ub = [], []
    for t in range(hours):
        row = np.zeros(n)  # load[t] <= solar[t] - charge[t] + discharge[t]  (surplus solar is curtailed)
        row[i_ch + t], row[i_dis + t] = 1.0, -1.0
        a_ub.append(row)
        b_ub.append(solar[t] - load[t])
        row = np.zeros(n)  # soc[t+1] <= E
        row[i_soc + t + 1], row[0] = 1.0, -1.0
        a_ub.append(row)
        b_ub.append(0.0)
    bounds = [(0, None)] + [(0, float(s)) for s in solar] + [(0, None)] * hours + [(0, None)] * (hours + 1)
    result = linprog(cost, A_ub=np.array(a_ub), b_ub=np.array(b_ub), A_eq=np.array(a_eq), b_eq=np.array(b_eq),
                     bounds=bounds, method="highs")
    if not result.success:
        raise RuntimeError(f"battery sizing failed: {result.message}")
    discharge = result.x[i_dis:i_dis + hours]
    direct = np.minimum(load, solar)
    return {"energy_mwh": float(result.x[0]), "power_mw": float(discharge.max()),
            "served_by_solar_directly": float(direct.sum() / load.sum()) if load.sum() else 1.0}


def worst_cut(day_load: np.ndarray, day_solar: np.ndarray, cut_hours: int, round_trip: float) -> dict:
    """The cut start hour that needs the largest battery."""
    worst = None
    for start in range(24):
        index = (start + np.arange(cut_hours)) % 24
        sized = battery_for_cut(day_load[index], day_solar[index], round_trip)
        if worst is None or sized["energy_mwh"] > worst["energy_mwh"]:
            worst = dict(sized, cut_starts_at_hour=start)
    return worst


# --- the sizing, on plain arrays ---------------------------------------------------


def eligible_ground(bands: dict, area_ha: np.ndarray, protected: np.ndarray | None, max_slope_deg: float,
                    max_biomass_mgc_ha: float, avoid: np.ndarray | None = None,
                    hazards: tuple[str, ...] = tuple(citybench.ZONE_BANDS)) -> tuple[np.ndarray, np.ndarray, dict]:
    """Cells where a solar field or a turbine may stand, the hectares usable in each, and why the rest is out.

    Rule: inside the city, every hazard of `hazards` modelled and absent, not protected, not steeper than the limit,
    no tree cover, wetland or water in the cell, biomass known and not above the limit. The usable
    part of a cell is its grassland, cropland, bare and shrubland share.
    """
    inside = ~np.isnan(bands["population"])
    cover = np.add.reduce([np.nan_to_num(bands[f"land_cover:{name}"]) for name in FIELD_COVER])
    blocked = np.add.reduce([np.nan_to_num(bands[f"land_cover:{name}"])
                             for name in ("tree cover", "water", "wetland", "mangroves")])
    hazard = np.zeros_like(inside)
    for name in hazards:
        band = citybench.ZONE_BANDS[name]
        hazard |= np.isnan(bands[band]) | (bands[band] > citybench.TOUCHED)
    slope = np.nan_to_num(bands["slope"], nan=90.0)
    biomass_ha = bands["biomass"] / area_ha  # the band is Mg C per cell
    steps = [
        ("has_open_ground", cover > citybench.TOUCHED),
        ("clear_of_the_hazard_zones", ~hazard),
        ("not_protected", ~protected if protected is not None else np.ones_like(inside)),
        ("not_steep", slope <= max_slope_deg),
        ("no_trees_water_wetland", blocked <= citybench.TOUCHED),
        ("biomass_known_and_within_limit", ~np.isnan(biomass_ha) & (biomass_ha <= max_biomass_mgc_ha)),
    ]
    if avoid is not None:
        steps.append(("not_ground_for_new_homes", ~avoid))
    keep, funnel = inside.copy(), {}
    funnel["open_ground_in_city_ha"] = float((area_ha * cover)[inside].sum())
    for name, mask in steps:
        keep &= mask
        funnel[f"after_{name}_ha"] = float((area_ha * cover)[keep].sum())
    return keep, np.where(keep, area_ha * cover, 0.0), funnel


def fields_from_cells(keep: np.ndarray, usable_ha: np.ndarray, min_ha: float) -> tuple[np.ndarray, int]:
    """Group touching cells into fields; drop fields smaller than `min_ha`. Returns labels (0 = none) and the count."""
    labels, count = ndimage.label(keep, structure=np.ones((3, 3)))
    if count == 0:
        return labels, 0
    sizes = ndimage.sum(usable_ha, labels, index=np.arange(1, count + 1))
    order = [i + 1 for i in np.argsort(-sizes) if sizes[i] >= min_ha]
    renumber = np.zeros(count + 1, dtype=int)
    renumber[order] = np.arange(1, len(order) + 1)
    return renumber[labels], len(order)


def nearest_km(lon: float, lat: float, points: list[tuple[float, float]]) -> float | None:
    if not points:
        return None
    best = min(math.hypot((lon - x) * 111.320 * math.cos(math.radians(lat)), (lat - y) * 111.132) for x, y in points)
    return float(best)


def size_city(bands: dict, area_ha: np.ndarray, transform, protected: np.ndarray | None, constants: dict, country: str,
              substations: list[tuple[float, float]] | None = None, cut_hours: int = 72,
              max_biomass_mgc_ha: float = 0.0, avoid: np.ndarray | None = None,
              hazards: tuple[str, ...] = tuple(citybench.ZONE_BANDS),
              footprint_m2: float | None = None) -> dict:
    """All energy numbers of one city. Arrays hold NaN where the toolkit gave no value."""
    c = lambda name: value(constants, name, country)  # noqa: E731
    population = bands["population"]
    inside = ~np.isnan(population)
    people = np.where(inside, population, 0.0)
    residents = float(people.sum())
    rows, cols = np.nonzero(inside)
    latitude = float(transform.f + transform.e * (rows.mean() + 0.5))

    def filled(name: str) -> tuple[np.ndarray, int]:
        """A band with its gaps inside the city set to the city's mean; the number of cells filled."""
        band = bands[name]
        gaps = inside & np.isnan(band)
        return np.where(inside, np.where(gaps, np.nanmean(band[inside]), band), 0.0), int(gaps.sum())

    # --- cooling demand under the projected cooling degree days
    cdd, cdd_gaps = filled("cooling_degree_days")
    cdd_mean = float((cdd * people)[inside].sum() / residents)  # where people live
    floor_m2 = residents * c("floor_m2_per_person")
    cooling_thermal_gwh = floor_m2 * cdd_mean * c("cooling_kwh_th_per_m2_cdd") / 1e6
    cooling_gwh = cooling_thermal_gwh / c("ac_seasonal_cop")
    design_mean = c("design_day_tmax_c") - c("diurnal_range_k") / 2
    load_shape, design_dd = cooling_shape(design_mean, c("diurnal_range_k"), c("cdd_base_c"))
    design_day_mwh = cooling_gwh * 1000 * design_dd / cdd_mean
    day_load = design_day_mwh * load_shape  # MWh per hour = MW
    total_gwh = residents * c("electricity_kwh_per_capita") / 1e6
    demand = {
        "residents": residents, "cdd_where_people_live": cdd_mean, "cdd_cells_filled_with_city_mean": cdd_gaps,
        "floor_area_m2": floor_m2, "cooling_thermal_gwh_per_year": cooling_thermal_gwh,
        "cooling_electricity_gwh_per_year": cooling_gwh, "design_day_degree_days": design_dd,
        "design_day_cooling_mwh": design_day_mwh, "peak_cooling_mw": float(day_load.max()),
        "electricity_today_gwh_per_year": total_gwh,
    }

    # --- rooftop solar on the built surface
    pvout, pvout_gaps = filled("solar_pvout")  # kWh per kWp per day
    built_m2 = np.where(inside, np.nan_to_num(bands["built_surface"]), 0.0)
    roof_kwp = built_m2 * c("roof_usable_share") * c("pv_kwp_per_m2")
    roof_mwp = float(roof_kwp.sum() / 1000)
    roof_gwh = float((roof_kwp * pvout * 365).sum() / 1e6)
    roof_pvout = float((roof_kwp * pvout).sum() / roof_kwp.sum()) if roof_kwp.sum() else float("nan")
    flood = np.maximum(np.nan_to_num(bands["flood_river:in_zone"]), np.nan_to_num(bands["flood_coast"]))
    dry_kwp = roof_kwp * (1.0 - flood)  # roofs that stand outside both flood zones
    dry_mwp = float(dry_kwp.sum() / 1000)
    dry_pvout = float((dry_kwp * pvout).sum() / dry_kwp.sum()) if dry_kwp.sum() else float("nan")
    rooftop = {"mwp_outside_flood_zones": dry_mwp, "gwh_per_year_outside_flood_zones": float((dry_kwp * pvout * 365).sum() / 1e6),
               "mapped_footprint_m2": footprint_m2,
               "mwp_on_mapped_footprints": footprint_m2 * c("roof_usable_share") * c("pv_kwp_per_m2") / 1000 if footprint_m2 else None,
               "built_surface_m2": float(built_m2.sum()), "usable_roof_m2": float(built_m2.sum() * c("roof_usable_share")),
               "mwp": roof_mwp, "gwh_per_year": roof_gwh, "pvout_kwh_per_kwp_day": roof_pvout,
               "pvout_cells_filled_with_city_mean": pvout_gaps}

    # --- ground solar: only ground that passes every rule
    keep, usable_ha, funnel = eligible_ground(bands, area_ha, protected, c("pv_max_slope_deg"), max_biomass_mgc_ha, avoid, hazards)
    labels, count = fields_from_cells(keep, usable_ha, c("field_min_ha"))
    mw_per_ha = c("ground_pv_mwp_per_km2") / 100
    tree = np.nan_to_num(bands["land_cover:tree cover"])
    fields = []
    for number in range(1, count + 1):
        cells = labels == number
        ha = float(usable_ha[cells].sum())
        mwp = ha * mw_per_ha
        r, k = np.nonzero(cells)
        lon = float(transform.c + transform.a * (k.mean() + 0.5))
        lat = float(transform.f + transform.e * (r.mean() + 0.5))
        field_pvout = float((usable_ha * pvout)[cells].sum() / ha)
        fields.append({
            "id": number, "lon": lon, "lat": lat, "cells": int(cells.sum()), "ha": ha, "mwp": mwp,
            "pvout_kwh_per_kwp_day": field_pvout, "gwh_per_year": mwp * field_pvout * 365 / 1000,
            "biomass_mgc": float(np.nansum(bands["biomass"][cells])), "tree_cover_ha": float((area_ha * tree)[cells].sum()),
            "max_slope_deg": float(np.nanmax(bands["slope"][cells])),
            "max_hazard_share": float(max(np.nanmax(bands[citybench.ZONE_BANDS[h]][cells]) for h in hazards)),
            "cover_ha": {name: float((area_ha * np.nan_to_num(bands[f"land_cover:{name}"]))[cells].sum()) for name in FIELD_COVER},
            "substation_km": nearest_km(lon, lat, substations or []),
        })
    ground = {"funnel_ha": funnel, "fields": len(fields), "ha": float(sum(f["ha"] for f in fields)),
              "mwp": float(sum(f["mwp"] for f in fields)), "gwh_per_year": float(sum(f["gwh_per_year"] for f in fields)),
              "biomass_on_field_ground_mgc": float(sum(f["biomass_mgc"] for f in fields)),
              "tree_cover_on_field_ground_ha": float(sum(f["tree_cover_ha"] for f in fields)),
              "max_biomass_mgc_per_ha": max_biomass_mgc_ha}
    ground["looser_biomass_rule"] = []
    for limit in BIOMASS_SWEEP:
        k2, ha2, _ = eligible_ground(bands, area_ha, protected, c("pv_max_slope_deg"), limit, avoid, hazards)
        ground["looser_biomass_rule"].append({
            "max_biomass_mgc_per_ha": limit, "ha": float(ha2.sum()), "mwp": float(ha2.sum() * mw_per_ha),
            "biomass_on_that_ground_mgc": float(np.nansum(np.where(k2, bands["biomass"], 0.0)))})

    # --- wind: the same ground rule, enough wind, nobody living close
    speed = bands["wind_speed_100m"]
    setback_cells = max(1, round(c("wind_setback_m") / 100))
    lived_in = ndimage.binary_dilation(people > 0, iterations=setback_cells)
    wind_keep, wind_ha, _ = eligible_ground(bands, area_ha, protected, c("wind_max_slope_deg"), max_biomass_mgc_ha, avoid, hazards)
    open_and_clear = wind_keep
    windy = open_and_clear & (speed >= c("wind_min_speed_ms"))
    sited = windy & ~lived_in
    factor = wind_capacity_factor(np.where(sited, speed, np.nan).ravel(), c("turbine_cut_in_ms"), c("turbine_rated_ms"),
                                  c("turbine_cut_out_ms")).reshape(speed.shape)
    wind_mw_cell = np.where(sited, wind_ha / 100 * c("wind_mw_per_km2"), 0.0)
    wind_mw = float(wind_mw_cell.sum())
    wind = {
        "speed_100m_city_median_ms": float(np.nanmedian(speed[inside])),
        "speed_100m_city_max_ms": float(np.nanmax(speed[inside])),
        "speed_100m_max_on_eligible_ground_ms": float(np.nanmax(speed[open_and_clear])) if open_and_clear.any() else None,
        "city_ha_windy_enough": float(area_ha[inside & (speed >= c("wind_min_speed_ms"))].sum()),
        "open_ground_windy_enough_ha": float((area_ha * np.add.reduce([np.nan_to_num(bands[f"land_cover:{name}"]) for name in FIELD_COVER]))[
            inside & (speed >= c("wind_min_speed_ms"))].sum()),
        "eligible_ground_ha": float(wind_ha[open_and_clear].sum()),
        "of_it_windy_enough_ha": float(wind_ha[windy].sum()),
        "of_it_outside_setback_ha": float(wind_ha[sited].sum()),
        "mw": wind_mw,
        "gwh_per_year": float(np.nansum(wind_mw_cell * np.nan_to_num(factor)) * 8760 / 1000),
        "capacity_factor": float(np.nansum(wind_mw_cell * np.nan_to_num(factor)) / wind_mw) if wind_mw else None,
        "speed_on_sites_ms": float((wind_mw_cell * np.nan_to_num(speed)).sum() / wind_mw) if wind_mw else None,
    }

    # --- storage: cooling through a grid cut on design hot days, rooftop solar only
    day_solar = dry_mwp * dry_pvout * solar_shape(latitude)  # MW per hour, long-term mean day, roofs outside the flood zones
    battery = worst_cut(day_load, day_solar, cut_hours, c("battery_round_trip")) if dry_mwp else None
    storage = {"cut_hours": cut_hours, "design_day_solar_mwh": float(day_solar.sum()),
               "design_day_cooling_mwh": design_day_mwh, **(battery or {})}

    # --- land kept green: what the design changes
    clean_gwh = roof_gwh + ground["gwh_per_year"] + wind["gwh_per_year"]
    biomass_total = float(np.nansum(bands["biomass"][inside]))
    green = {
        "biomass_today_mgc": biomass_total,
        "biomass_after_mgc": biomass_total - ground["biomass_on_field_ground_mgc"],
        "tree_cover_today_ha": float((area_ha * tree)[inside].sum()),
        "tree_cover_after_ha": float((area_ha * tree)[inside].sum()) - ground["tree_cover_on_field_ground_ha"],
        "biomass_cells_without_value": int((inside & np.isnan(bands["biomass"])).sum()),
    }
    balance = {
        "clean_gwh_per_year": clean_gwh,
        "clean_over_cooling": clean_gwh / cooling_gwh if cooling_gwh else None,
        "clean_share_of_electricity_today": clean_gwh / total_gwh if total_gwh else None,
        "cooling_share_of_electricity_today": cooling_gwh / total_gwh if total_gwh else None,
        "dry_rooftop_mwp_over_peak_cooling_mw": dry_mwp / demand["peak_cooling_mw"] if demand["peak_cooling_mw"] else None,
    }
    return {"latitude": latitude, "demand": demand, "rooftop": rooftop, "ground_solar": ground, "field_list": fields,
            "wind": wind, "storage": storage, "green": green, "balance": balance, "_labels": labels,
            "_day_load_mw": day_load, "_day_solar_mw": day_solar}


# --- reading the toolkit files -------------------------------------------------------


def feature_file(index: dict[str, dict], shapes_ref: str | None, kind: str) -> dict | None:
    """The logged export_features record of one kind for the area the city's grids were cut with."""
    for record in index.values():
        args = record.get("arguments", {})
        if record.get("tool") == "export_features" and args.get("kind") == kind and record.get("files") \
                and (args.get("area") or {}).get("shapes_ref") == shapes_ref and shapes_ref:
            return record
    return None


def points_of(path: Path) -> list[tuple[float, float]]:
    """One lon/lat per feature: the point itself or the mean of its outline."""
    points = []
    for feature in json.loads(path.read_text())["features"]:
        geometry = feature.get("geometry") or {}
        coords = np.array(list(_flatten(geometry.get("coordinates", []))), dtype=float).reshape(-1, 2)
        if len(coords):
            points.append((float(coords[:, 0].mean()), float(coords[:, 1].mean())))
    return points


def footprint_area_m2(path: Path) -> float:
    """Sum of the polygon areas of a GeoJSON file, holes taken out (shoelace on a local metre grid)."""
    def ring(points) -> float:
        a = np.asarray(points, dtype=float)
        x = a[:, 0] * 111_320.0 * math.cos(math.radians(a[:, 1].mean()))
        y = a[:, 1] * 111_132.0
        return abs(float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))) / 2

    total = 0.0
    for feature in json.loads(path.read_text())["features"]:
        geometry = feature.get("geometry") or {}
        polygons = {"Polygon": [geometry.get("coordinates")], "MultiPolygon": geometry.get("coordinates")}.get(geometry.get("type"), [])
        for polygon in polygons:
            total += ring(polygon[0]) - sum(ring(hole) for hole in polygon[1:])
    return total


def _flatten(coords):
    if coords and isinstance(coords[0], (int, float)):
        yield coords[0]
        yield coords[1]
    else:
        for part in coords:
            yield from _flatten(part)


def run_city(key: str, root: Path, constants: dict, cut_hours: int = 72, max_biomass_mgc_ha: float = 0.0,
             avoid_plan: bool = False, hazards: tuple[str, ...] = tuple(citybench.ZONE_BANDS)) -> dict:
    city = next((c for c in citybench.CITIES if c["key"] == key), None)
    if city is None:
        raise SystemExit(f"unknown city '{key}'; known: {', '.join(c['key'] for c in citybench.CITIES)}")
    if key not in COUNTRY:
        raise SystemExit(f"no country for '{key}': add it to COUNTRY in tools/energy.py")
    index = citybench.files_by_call_id(root)
    bands, area_ha, protected, sources, _ = citybench.load_city(city, root, index)
    with rasterio.open(root / sources[0]) as src:
        transform, profile = src.transform, src.profile
    shapes_ref = (index[city["grids"][0]].get("arguments", {}).get("area") or {}).get("shapes_ref")
    call_ids = list(city["grids"]) + ([city["protected"]] if city.get("protected") else [])
    substations, inputs = None, {}
    record = feature_file(index, shapes_ref, "substations")
    if record:
        path = record["files"][0]["path"]
        substations = points_of(root / path)
        sources.append(path)
        call_ids.append(record["call_id"])
        inputs["substations"] = {"count": len(substations), "call_id": record["call_id"]}
    avoid = None
    if avoid_plan:
        plan = root / "data" / "rehousing" / f"{key}-plan.tif"
        with rasterio.open(plan) as src:
            avoid = np.nan_to_num(src.read(3)) > 0.5  # band 3 is the change in residents
        sources.append(str(plan.relative_to(root)))
    footprint_m2 = None
    record = feature_file(index, shapes_ref, "buildings")  # only cities whose buildings came as one file
    if record:
        path = record["files"][0]["path"]
        footprint_m2 = footprint_area_m2(root / path)
        sources.append(path)
        call_ids.append(record["call_id"])
    result = size_city(bands, area_ha, transform, protected, constants, COUNTRY[key], substations, cut_hours,
                       max_biomass_mgc_ha, avoid, hazards, footprint_m2)
    if substations is not None:  # how many substations stand in a flood zone today
        flooded = 0
        for lon, lat in substations:
            col, row = int((lon - transform.c) / transform.a), int((lat - transform.f) / transform.e)
            if 0 <= row < area_ha.shape[0] and 0 <= col < area_ha.shape[1]:
                share = max(np.nan_to_num(bands[citybench.ZONE_BANDS[h]][row, col]) for h in ("flood_river", "flood_coast"))
                flooded += share > citybench.TOUCHED
        inputs["substations"]["on_a_flood_zone_cell"] = int(flooded)
    used = {name: {k: v for k, v in entry.items() if k in ("value", "unit", "status")} for name, entry in constants.items()}
    for entry in used.values():
        if isinstance(entry["value"], dict):
            entry["value"] = entry["value"].get(COUNTRY[key])
    result.update({"key": key, "name": city["name"], "country": COUNTRY[key], "sources": sources,
                   "call_ids": call_ids, "inputs": inputs, "constants": used, "avoid_rehousing_plan": avoid_plan, "field_hazards": list(hazards),
                   "_transform": transform, "_profile": profile})
    return result


# --- output -----------------------------------------------------------------------------

# (path into the result, key suffix, unit, digits) of every number that gets a receipt
HEADLINES = [
    (("demand", "residents"), "residents", "residents", 0),
    (("demand", "cdd_where_people_live"), "cdd_2041_2060", "degree days per year", 1),
    (("demand", "cooling_electricity_gwh_per_year"), "cooling_gwh", "GWh per year", 1),
    (("demand", "peak_cooling_mw"), "peak_cooling_mw", "MW", 1),
    (("demand", "design_day_cooling_mwh"), "design_day_cooling_mwh", "MWh", 0),
    (("demand", "electricity_today_gwh_per_year"), "electricity_today_gwh", "GWh per year", 0),
    (("rooftop", "built_surface_m2"), "built_surface_m2", "m2", 0),
    (("rooftop", "mwp"), "rooftop_mwp", "MWp", 1),
    (("rooftop", "gwh_per_year"), "rooftop_gwh", "GWh per year", 1),
    (("rooftop", "pvout_kwh_per_kwp_day"), "rooftop_pvout", "kWh per kWp per day", 3),
    (("rooftop", "mwp_outside_flood_zones"), "rooftop_mwp_outside_flood_zones", "MWp", 1),
    (("rooftop", "gwh_per_year_outside_flood_zones"), "rooftop_gwh_outside_flood_zones", "GWh per year", 1),
    (("rooftop", "mapped_footprint_m2"), "mapped_footprint_m2", "m2", 0),
    (("rooftop", "mwp_on_mapped_footprints"), "rooftop_mwp_on_mapped_footprints", "MWp", 1),
    (("ground_solar", "fields"), "fields", "fields", 0),
    (("ground_solar", "ha"), "field_ha", "ha", 1),
    (("ground_solar", "mwp"), "field_mwp", "MWp", 1),
    (("ground_solar", "gwh_per_year"), "field_gwh", "GWh per year", 1),
    (("ground_solar", "biomass_on_field_ground_mgc"), "field_biomass_mgc", "Mg C", 1),
    (("ground_solar", "tree_cover_on_field_ground_ha"), "field_tree_cover_ha", "ha", 2),
    (("wind", "speed_100m_city_median_ms"), "wind_median_ms", "m/s", 2),
    (("wind", "speed_100m_max_on_eligible_ground_ms"), "wind_max_on_eligible_ground_ms", "m/s", 2),
    (("wind", "speed_100m_city_max_ms"), "wind_max_ms", "m/s", 2),
    (("wind", "city_ha_windy_enough"), "wind_city_ha_windy_enough", "ha", 1),
    (("wind", "open_ground_windy_enough_ha"), "wind_open_ground_windy_enough_ha", "ha", 1),
    (("wind", "eligible_ground_ha"), "wind_eligible_ha", "ha", 1),
    (("wind", "of_it_windy_enough_ha"), "wind_eligible_windy_ha", "ha", 1),
    (("wind", "of_it_outside_setback_ha"), "wind_sited_ha", "ha", 1),
    (("wind", "mw"), "wind_mw", "MW", 1),
    (("wind", "gwh_per_year"), "wind_gwh", "GWh per year", 1),
    (("substations", "count"), "substations", "substations", 0),
    (("substations", "on_a_flood_zone_cell"), "substations_on_a_flood_zone_cell", "substations", 0),
    (("storage", "energy_mwh"), "battery_mwh", "MWh", 0),
    (("storage", "power_mw"), "battery_mw", "MW", 1),
    (("storage", "served_by_solar_directly"), "cut_served_without_battery", "share", 3),
    (("green", "biomass_today_mgc"), "biomass_today_mgc", "Mg C", 0),
    (("green", "biomass_after_mgc"), "biomass_after_mgc", "Mg C", 0),
    (("green", "tree_cover_today_ha"), "tree_cover_today_ha", "ha", 1),
    (("green", "tree_cover_after_ha"), "tree_cover_after_ha", "ha", 1),
    (("balance", "clean_gwh_per_year"), "clean_gwh", "GWh per year", 1),
    (("balance", "clean_over_cooling"), "clean_over_cooling", "ratio", 2),
    (("balance", "clean_share_of_electricity_today"), "clean_share_of_electricity", "share", 3),
]
FIELD_NUMBERS = [("ha", "ha", 2), ("mwp", "MWp", 2), ("gwh_per_year", "GWh per year", 2),
                 ("pvout_kwh_per_kwp_day", "kWh per kWp per day", 3), ("biomass_mgc", "Mg C", 2),
                 ("tree_cover_ha", "ha", 2), ("max_slope_deg", "degrees", 1), ("max_hazard_share", "share", 3),
                 ("substation_km", "km", 2)]


def rounded(number: float | None, digits: int):
    if number is None:
        return None
    return int(round(number)) if digits == 0 else round(float(number), digits)


def receipts(result: dict) -> tuple[dict, list[tuple[str, str, str]], list[dict]]:
    """The headline numbers as {value, unit, receipt}, the list to log, and the fields with receipts."""
    prefix = f"{result['key']}.energy"
    shown, to_log = {}, []
    grid = {"substations": result.get("inputs", {}).get("substations", {})}
    for path, name, unit, digits in HEADLINES:
        number = rounded({**result, **grid}[path[0]].get(path[1]), digits)
        if number is None:
            continue
        shown[name] = {"value": number, "unit": unit, "receipt": f"{prefix}.{name}"}
        to_log.append((f"{prefix}.{name}", json.dumps(number), unit))
    fields = []
    for field in result["field_list"]:
        entry = {"id": field["id"], "lon": round(field["lon"], 5), "lat": round(field["lat"], 5), "cells": field["cells"],
                 "cover_ha": {k: round(v, 2) for k, v in field["cover_ha"].items()}}
        for name, unit, digits in FIELD_NUMBERS:
            number = rounded(field[name], digits)
            if number is None:
                continue
            key = f"{prefix}.field{field['id']}.{name}"
            entry[name] = {"value": number, "unit": unit, "receipt": key}
            to_log.append((key, json.dumps(number), unit))
        fields.append(entry)
    return shown, to_log, fields


def fields_geojson(result: dict, fields: list[dict]) -> dict:
    """One polygon (the outline of its cells) per solar field, with the numbers that place it."""
    labels = result["_labels"].astype("int32")
    by_id = {f["id"]: f for f in fields}
    parts: dict[int, list] = {}
    for geometry, number in features.shapes(labels, mask=labels > 0, transform=result["_transform"]):
        parts.setdefault(int(number), []).append(geometry["coordinates"])
    out = []
    for number, polygons in sorted(parts.items()):
        properties = {"project": "solar_field", "city": result["key"], **by_id[number]}
        out.append({"type": "Feature", "properties": properties,
                    "geometry": {"type": "MultiPolygon", "coordinates": polygons}})
    return {"type": "FeatureCollection", "features": out}


def n(number: float | None, digits: int = 0) -> str:
    return "n/a" if number is None else f"{number:,.{digits}f}"


def markdown(result: dict) -> str:
    d, r, g, w, s, gr, b = (result[k] for k in ("demand", "rooftop", "ground_solar", "wind", "storage", "green", "balance"))
    sub = result.get("inputs", {}).get("substations", {})
    lines = [f"### {result['name']}: energy sizing (tools/energy.py, our model on toolkit grids)\n",
             "| Number | Value |", "|---|---|",
             f"| Residents (toolkit grid) | {n(d['residents'])} |",
             f"| Cooling degree days 2041 to 2060 where people live | {n(d['cdd_where_people_live'], 1)} |",
             f"| Cooling electricity a year | {n(d['cooling_electricity_gwh_per_year'], 1)} GWh |",
             f"| Peak cooling load on the design day | {n(d['peak_cooling_mw'], 1)} MW |",
             f"| Electricity today, per-capita figure times residents | {n(d['electricity_today_gwh_per_year'])} GWh |",
             f"| Rooftop solar | {n(r['mwp'], 1)} MWp, {n(r['gwh_per_year'], 1)} GWh a year, PVOUT {n(r['pvout_kwh_per_kwp_day'], 2)} |",
             f"| Of it on roofs outside both flood zones | {n(r['mwp_outside_flood_zones'], 1)} MWp, {n(r['gwh_per_year_outside_flood_zones'], 1)} GWh a year |",
             f"| Low case: the same on the mapped building footprints | {n(r['mwp_on_mapped_footprints'], 1)} MWp on {n(r['mapped_footprint_m2'])} m2 |",
             f"| Ground solar | {g['fields']} fields, {n(g['ha'], 1)} ha, {n(g['mwp'], 1)} MWp, {n(g['gwh_per_year'], 1)} GWh a year |",
             f"| Wind | {n(w['mw'], 1)} MW on {n(w['of_it_outside_setback_ha'], 1)} ha, {n(w['gwh_per_year'], 1)} GWh a year; "
             f"city median {n(w['speed_100m_city_median_ms'], 2)} m/s, best eligible ground "
             f"{n(w['speed_100m_max_on_eligible_ground_ms'], 2)} m/s; {n(w['open_ground_windy_enough_ha'], 1)} ha of open ground has enough wind, "
             f"{n(w['of_it_windy_enough_ha'], 1)} ha of it passes the ground rules |",
             f"| Clean power over cooling demand | {n(b['clean_over_cooling'], 2)} times |",
             f"| Clean power over electricity today | {n(100 * b['clean_share_of_electricity_today'], 1)}% |",
             f"| Battery for a {s['cut_hours']} h grid cut on design hot days | {n(s.get('energy_mwh'))} MWh, {n(s.get('power_mw'), 1)} MW; "
             f"without it these roofs serve {n(100 * s.get('served_by_solar_directly', 0), 1)}% of cooling in the cut |",
             f"| Substations (toolkit features), and how many stand on a cell touched by a flood zone | "
             f"{n(sub.get('count'))} and {n(sub.get('on_a_flood_zone_cell'))} |",
             f"| Biomass today and after | {n(gr['biomass_today_mgc'])} and {n(gr['biomass_after_mgc'])} Mg C |",
             f"| Tree cover today and after | {n(gr['tree_cover_today_ha'], 1)} and {n(gr['tree_cover_after_ha'], 1)} ha |",
             "", "Ground that passes each rule, in order (ha of grassland, cropland, bare and shrubland):", ""]
    lines += [f"- {name.removesuffix('_ha').replace('_', ' ')}: {n(ha, 1)}" for name, ha in g["funnel_ha"].items()]
    lines += ["", "| Biomass limit (Mg C per ha) | Ground | MWp | Biomass on that ground (Mg C) |", "|---|---|---|---|"]
    lines += [f"| {x['max_biomass_mgc_per_ha']:g} | {n(x['ha'], 1)} ha | {n(x['mwp'], 1)} | {n(x['biomass_on_that_ground_mgc'], 1)} |"
              for x in g["looser_biomass_rule"]]
    if result["field_list"]:
        lines += ["", "| Field | ha | MWp | PVOUT | Biomass Mg C | Tree cover ha | Max slope | Max hazard share | Substation km |",
                  "|---|---|---|---|---|---|---|---|---|"]
        lines += [f"| {f['id']} | {n(f['ha'], 2)} | {n(f['mwp'], 2)} | {n(f['pvout_kwh_per_kwp_day'], 3)} | {n(f['biomass_mgc'], 2)} | "
                  f"{n(f['tree_cover_ha'], 2)} | {n(f['max_slope_deg'], 1)} | {n(f['max_hazard_share'], 3)} | {n(f['substation_km'], 2)} |"
                  for f in result["field_list"][:15]]
        if len(result["field_list"]) > 15:
            lines.append(f"\n{len(result['field_list']) - 15} smaller fields are in the GeoJSON.")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--city", required=True, help="a key of citybench.CITIES")
    parser.add_argument("--cut-hours", type=int, default=72, help="length of the grid cut the battery covers")
    parser.add_argument("--max-biomass", type=float, default=0.0,
                        help="Mg C per ha a cell may hold and still take a field or a turbine (default 0)")
    parser.add_argument("--field-hazards", default=",".join(citybench.ZONE_BANDS),
                        help="comma-separated hazard zones no field or turbine may touch (default: all five)")
    parser.add_argument("--avoid-plan", action="store_true",
                        help="keep fields off cells that gain residents in data/rehousing/<city>-plan.tif")
    parser.add_argument("--write", action="store_true", help="write data/energy/<city>.json, -fields.geojson and .md")
    parser.add_argument("--log", action="store_true", help="log the numbers as own numbers (calllog)")
    args = parser.parse_args(argv)
    root = citybench.repo_root()
    hazards = tuple(h for h in args.field_hazards.split(",") if h)
    result = run_city(args.city, root, load_constants(), args.cut_hours, args.max_biomass, args.avoid_plan, hazards)
    text = markdown(result)
    print(text)
    shown, to_log, fields = receipts(result)
    if args.write:
        out = root / "data" / "energy"
        out.mkdir(parents=True, exist_ok=True)
        public = {k: v for k, v in result.items() if not k.startswith("_") and k != "field_list"}
        document = {"city": args.city, "name": result["name"], "what": "our model on toolkit grids, see docs/research/energy-sizing.md",
                    "settings": {"cut_hours": args.cut_hours, "max_biomass_mgc_per_ha": args.max_biomass,
                                 "avoid_rehousing_plan": args.avoid_plan, "field_hazards": list(hazards)},
                    "numbers": shown, "fields": fields, "detail": public}
        (out / f"{args.city}.json").write_text(json.dumps(document, indent=1, ensure_ascii=False) + "\n")
        (out / f"{args.city}-fields.geojson").write_text(json.dumps(fields_geojson(result, fields), ensure_ascii=False) + "\n")
        (out / f"{args.city}.md").write_text(text)
        print(f"wrote data/energy/{args.city}.json, {args.city}-fields.geojson and {args.city}.md")
    if args.log:
        sys.path.insert(0, str(root / "tools"))
        import calllog

        used = "; ".join(f"{name}={entry['value']}" for name, entry in result["constants"].items())
        calllog.make_own_record(
            root,
            step="tools/energy.py on the 100 m grids (docs/research/energy-sizing.md): cooling = residents x floor m2 per person "
                 "x cooling degree days x kWh per m2 per degree day / seasonal COP; rooftop = built surface x usable share x kWp per m2 "
                 f"x PVOUT x 365; fields and wind only on open ground clear of the zones {', '.join(hazards)}, not protected, not steep, "
                 f"no trees, biomass <= {args.max_biomass:g} Mg C per ha; battery = smallest that serves cooling through a "
                 f"{args.cut_hours} h grid cut on design hot days with the rooftop solar outside both flood zones. Constants: {used}",
            sources=result["sources"], numbers=to_log, writer="tools/energy.py",
        )
        print(f"logged {len(to_log)} numbers under {args.city}.energy.*")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
