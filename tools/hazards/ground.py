"""Earthquake, liquefaction, landslide and wildfire: who and what stands on the mapped ground (#i26).

None of the seven kept tools simulates ground shaking, ground failure or a slide. What the toolkit
gives is a map per hazard, so this script only reads those maps: residents per class, buildings,
substations and road length inside each zone. It moves nothing and predicts no damage.

Data: the 100 m grid by boundary ref (quake_pga, liquefaction and landslide class shares, wildfire,
their in_zone bands, population), building footprints, substations and roads.

Check: residents per zone against check_city, which must match (same counting rule).

Run:  uv run python tools/hazards/ground.py --city seattle [--log]
"""

from __future__ import annotations

import argparse
import json

import numpy as np

import hazcommon as common

ZONES = {"liquefaction": "liquefaction:in_zone", "landslide": "landslide:in_zone", "wildfire": "wildfire:in_zone",
         "flood_river": "flood_river:in_zone", "flood_coast": "flood_coast"}
CLASS_LAYERS = ("liquefaction", "landslide")
CLASSES = ("very low", "low", "moderate", "high", "very high")
POINT_IN_ZONE = 0.5  # a building or substation counts as in a zone when half or more of its 100 m cell is


def line_km_in_zone(features: list[dict], grid: common.Grid, band: str) -> tuple[float, float]:
    """Road length in km, total and inside a zone, each segment counted by its midpoint."""
    total = inside = 0.0
    for feature in features:
        geometry = feature["geometry"]
        parts = [geometry["coordinates"]] if geometry["type"] == "LineString" else geometry["coordinates"]
        for part in parts:
            xy = np.asarray(part, dtype="float64")[:, :2]
            if len(xy) < 2:
                continue
            mid = (xy[1:] + xy[:-1]) / 2
            step = xy[1:] - xy[:-1]
            km = np.hypot(step[:, 0] * 111.32 * np.cos(np.radians(mid[:, 1])), step[:, 1] * 110.57)
            share = np.nan_to_num(grid.sample(band, mid[:, 0], mid[:, 1]))
            total += float(km.sum())
            inside += float((km * (share >= POINT_IN_ZONE)).sum())
    return total, inside


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--city", required=True)
    parser.add_argument("--log", action="store_true")
    args = parser.parse_args()
    city = common.city_config(args.city)
    grid = common.read_grid(city["grid_100m_hazards"])
    people = grid.zero("population")
    total = float(people.sum())

    classes = {}
    for layer in CLASS_LAYERS:
        rows = [{"class": name, "residents": round(float((people * grid.zero(f"{layer}:{name}")).sum()))} for name in CLASSES]
        mapped = sum(row["residents"] for row in rows)
        classes[layer] = {"by_class": rows, "residents_without_class": round(total - mapped)}

    pga = grid["quake_pga"]
    known = np.isfinite(pga) & (people > 0)
    quake = {
        "pga_g_min": round(float(np.nanmin(pga)), 3), "pga_g_max": round(float(np.nanmax(pga)), 3),
        "pga_g_resident_weighted_mean": round(float((pga[known] * people[known]).sum() / people[known].sum()), 3),
        "residents_at_0_1_g_or_more": round(float((people * grid.zero("quake_pga:in_zone")).sum())),
        "note": "475-year peak ground acceleration on rock, 5 km cells (GEM 2023): the city covers a handful of cells, "
                "so shaking is one number for the city, not a street map. Site amplification is not in the data.",
    }

    buildings = common.building_points(city)
    substations = common.load_features(city["substations"])
    sub_lon = np.array([f["geometry"]["coordinates"][0] for f in substations])
    sub_lat = np.array([f["geometry"]["coordinates"][1] for f in substations])
    roads = common.load_features(city["roads"])

    zones, check = {}, {}
    for layer, band in ZONES.items():
        residents = float((people * grid.zero(band)).sum())
        in_zone = np.nan_to_num(grid.sample(band, buildings["lon"], buildings["lat"])) >= POINT_IN_ZONE
        heights = buildings["height_m"][in_zone]
        subs_in = np.nan_to_num(grid.sample(band, sub_lon, sub_lat)) >= POINT_IN_ZONE
        road_total, road_in = line_km_in_zone(roads, grid, band)
        zones[layer] = {
            "residents": round(residents), "share_of_residents": round(residents / total, 4),
            "buildings": int(in_zone.sum()), "buildings_with_height": int(np.isfinite(heights).sum()),
            "buildings_over_20_m": int((heights > 20).sum()),
            "substations": int(subs_in.sum()),
            "substation_names": [substations[i]["properties"].get("name") or f"unnamed {substations[i]['id']}" for i in np.flatnonzero(subs_in)],
            "road_km": round(road_in, 1), "road_km_share": round(road_in / road_total, 4),
        }
        official = common.zone_residents(city, layer)
        check[layer] = {"check_city": round(official, 1), "ours": round(residents, 1), "deviation": round(residents / official - 1, 5)}

    result = {
        "city": city["key"], "hazards": ["quake_pga", "liquefaction", "landslide", "wildfire"],
        "kind": "toolkit maps read out, no simulation",
        "inputs": {"grid_100m": city["grid_100m_hazards"], "buildings": city["buildings"], "substations": city["substations"],
                   "roads": city["roads"], "check_city": city["check_city"], "files": grid.sources},
        "residents": round(total), "buildings_total": int(len(buildings["id"])), "substations_total": len(substations),
        "quake": quake, "classes": classes, "zones": zones, "check": check,
        "assumptions": [
            f"A building, a substation or a road segment is in a zone when {POINT_IN_ZONE:.0%} or more of its 100 m cell is.",
            "Liquefaction and landslide are 1 km susceptibility classes: they say where the ground is prone, not what fails in a given quake or storm.",
        ],
        "cannot_show": [
            "Ground shaking per street or per building (no site amplification, 5 km cells).",
            "Damage per building: needs a fragility curve by construction type; the building data has footprint and height only.",
            "Where a slide runs out, how deep liquefied ground settles, or which pipes and bridges break.",
            "Fire spread: wildfire is a map of where homes meet vegetation, not a burn model.",
        ],
    }
    if args.log:
        numbers = {}
        for layer, zone in zones.items():
            for field, unit in (("buildings", "buildings"), ("substations", "substations"), ("road_km", "km")):
                numbers[f"{city['key']}.sim.ground.{layer}.{field}"] = (zone[field], unit)
        for layer in CLASS_LAYERS:
            for row in classes[layer]["by_class"]:
                numbers[f"{city['key']}.sim.ground.{layer}.class.{row['class'].replace(' ', '_')}.residents"] = (row["residents"], "residents")
        sources = grid.sources + [common.rel(common.file_of(c)) for c in [*city["buildings"], city["substations"], city["roads"]]]
        result["receipt_record"] = common.log_own(
            "tools/hazards/ground.py: population band times class share, summed; buildings (centre), substations and road "
            "segments (midpoint) counted where the 100 m in_zone band is 0.5 or more", sources, numbers)
    path = common.write_result(city, "ground", result)
    print(json.dumps({"quake": quake, "classes": classes}, indent=1))
    for layer, zone in zones.items():
        print(f"{layer:13} {zone['residents']:8,} residents  {zone['buildings']:7,} buildings  {zone['substations']:2} substations  "
              f"{zone['road_km']:7.1f} road km  check {check[layer]['deviation']:+.5f}")
    print("wrote", common.rel(path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
