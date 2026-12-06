"""Solar and battery for the district that goes dark in the worst single substation loss (#i26, #i24).

Reads the result of grid_outage.py, takes the district of the worst N-1 case and sizes, with PyPSA
and HiGHS, the smallest battery that carries it through a grid cut with solar on its own roofs.

Data from the toolkit: residents of the district (population band), roof area (building footprints),
solar yield (solar_pvout, Global Solar Atlas, long-term daily mean). Sourced constants from
tools/energy_constants.json: electricity per person, usable roof share, module power, battery round trip.

Assumptions, labelled in the output: the hourly shape of load and of solar, the share of load that
is critical, and that the cut falls on an average day. The toolkit has no monthly solar: a winter
cut is worse than this and is not modelled.

Check: energy balance of every solve (solar used plus battery discharge equals load served), and the
no-solar case against the hand sum (battery = load of the cut divided by the discharge efficiency).

Run:  uv run --with pypsa --with highspy --with networkx python tools/hazards/microgrid.py --city seattle [--log]
"""

from __future__ import annotations

import argparse
import json
import math

import numpy as np
from scipy.spatial import cKDTree

import hazcommon as common
from grid_outage import to_metres

CUTS_H = (24, 72)
CRITICAL_SHARE = 0.2  # assumption: hospitals, water, communications, shelters, refrigeration
CUT_STARTS_AT_HOUR = 18  # assumption: the cut begins at dusk, the worst start for solar
LOAD_SHAPE = 0.8 + 0.2 * np.sin((np.arange(24) - 12) / 24 * 2 * np.pi)  # assumption: flat with an evening rise, mean 0.8..1


def hourly_profiles(mean_load_mw: float, solar_mwp: float, pvout_kwh_per_kwp_day: float, hours: int, start_hour: int):
    """Load and solar in MW for each hour of the cut. Solar: half sine from 6 to 18 h scaled to the daily yield."""
    clock = (start_hour + np.arange(hours)) % 24
    shape = LOAD_SHAPE / LOAD_SHAPE.mean()
    sun = np.clip(np.sin((np.arange(24) - 6) / 12 * np.pi), 0, None)
    sun = sun / sun.sum() * pvout_kwh_per_kwp_day  # kW per kWp in each hour
    return mean_load_mw * shape[clock], solar_mwp * sun[clock]


def battery_mwh(load: np.ndarray, solar: np.ndarray, round_trip: float) -> dict:
    """Smallest battery that serves the load through the cut, charged from the grid before it (PyPSA, HiGHS)."""
    import pandas as pd
    import pypsa

    hours = len(load) + 1  # hour 0: the grid is still there and fills the battery
    eff = math.sqrt(round_trip)
    n = pypsa.Network()
    n.set_snapshots(pd.date_range("2026-01-01", periods=hours, freq="h"))
    n.add("Bus", "district")
    n.add("Bus", "battery")
    n.add("Load", "demand", bus="district", p_set=np.concatenate([[0.0], load]))
    n.add("Generator", "roofs", bus="district", p_nom=1.0, p_max_pu=np.concatenate([[0.0], solar]))
    grid = np.zeros(hours)
    grid[0] = 1.0
    n.add("Generator", "grid", bus="district", p_nom=1e7, p_max_pu=grid)
    n.add("Store", "cells", bus="battery", e_nom_extendable=True, e_cyclic=False, e_initial=0.0, capital_cost=1.0)
    n.add("Link", "charge", bus0="district", bus1="battery", p_nom=1e7, efficiency=eff, marginal_cost=1e-6)
    n.add("Link", "discharge", bus0="battery", bus1="district", p_nom=1e7, efficiency=eff, marginal_cost=1e-6)
    status = n.optimize(solver_name="highs", log_to_console=False)
    if status[0] != "ok":
        raise RuntimeError(f"PyPSA did not solve: {status}")
    solar_used = float(n.generators_t.p["roofs"].to_numpy()[1:].sum())
    discharged = float(-n.links_t.p1["discharge"].to_numpy()[1:].sum())
    charged = float(n.links_t.p0["charge"].to_numpy()[1:].sum())
    return {
        "battery_mwh": round(float(n.stores.e_nom_opt["cells"]), 1),
        "load_mwh": round(float(load.sum()), 1), "solar_available_mwh": round(float(solar.sum()), 1),
        "solar_used_mwh": round(solar_used, 1),
        "balance_error_mwh": round(solar_used + discharged - charged - float(load.sum()), 3),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--city", required=True)
    parser.add_argument("--log", action="store_true")
    args = parser.parse_args()
    city = common.city_config(args.city)
    folder = common.out_dir(city)
    outage = json.loads((folder / "grid_outage.json").read_text())
    worst = outage["n1_worst"][0]
    table = outage["substations_table"]
    district = set(worst["dark_index"])
    residents = worst["residents_dark"]

    constants = json.loads((common.ROOT / "tools" / "energy_constants.json").read_text())
    kwh_per_capita = constants["electricity_kwh_per_capita"]["value"][city["country"]]
    roof_share = constants["roof_usable_share"]["value"]
    kwp_per_m2 = constants["pv_kwp_per_m2"]["value"]
    round_trip = constants["battery_round_trip"]["value"]

    # Buildings of the district: nearest supplying substation, the same rule as the outage study.
    suppliers = [row for row in table if row["residents_served"] > 0]
    lat0 = float(np.mean([row["lat"] for row in table]))
    tree = cKDTree(to_metres([r["lon"] for r in suppliers], [r["lat"] for r in suppliers], lat0))
    buildings = common.building_points(city)
    _, pick = tree.query(to_metres(buildings["lon"], buildings["lat"], lat0))
    mine = np.isin(np.array([r["index"] for r in suppliers])[pick], list(district))
    roof_m2 = float(buildings["footprint_m2"][mine].sum())
    solar_mwp = roof_m2 * roof_share * kwp_per_m2 / 1000

    solar_grid = common.read_grid(city["grid_100m_solar"])
    pvout = solar_grid.sample("solar_pvout", buildings["lon"][mine], buildings["lat"][mine])
    pvout_mean = float(np.nanmean(pvout))
    mean_load_mw = residents * kwh_per_capita / 8760 / 1000

    cases = []
    for hours in CUTS_H:
        for label, share in (("all load", 1.0), ("critical load only", CRITICAL_SHARE)):
            load, solar = hourly_profiles(mean_load_mw * share, solar_mwp, pvout_mean, hours, CUT_STARTS_AT_HOUR)
            with_solar = battery_mwh(load, solar, round_trip)
            without = battery_mwh(load, np.zeros(hours), round_trip)
            by_hand = float(load.sum()) / math.sqrt(round_trip)
            cases.append({
                "cut_hours": hours, "load": label, "load_share": share, **with_solar,
                "battery_mwh_without_solar": without["battery_mwh"],
                "check_no_solar_by_hand_mwh": round(by_hand, 1),
                "check_no_solar_deviation": round(without["battery_mwh"] / by_hand - 1, 5),
                "solar_share_of_load_in_cut": round(with_solar["solar_used_mwh"] / with_solar["load_mwh"], 3),
                "battery_kwh_per_resident": round(with_solar["battery_mwh"] * 1000 / residents, 2),
            })

    result = {
        "city": city["key"], "scenario": "a district islands itself when its substation is lost",
        "kind": "own model (PyPSA 1 bus, HiGHS) on toolkit data and sourced constants",
        "inputs": {"grid_outage": "grid_outage.json", "buildings": city["buildings"], "solar_grid_100m": city["grid_100m_solar"],
                   "constants": "tools/energy_constants.json"},
        "timestep": "1 hour",
        "district": {"lost_substation": worst["off"], "residents": residents, "buildings": int(mine.sum()),
                     "roof_m2": round(roof_m2), "solar_mwp_on_roofs": round(solar_mwp, 1),
                     "solar_pvout_kwh_per_kwp_day": round(pvout_mean, 3), "mean_load_mw": round(mean_load_mw, 1)},
        "constants": {"electricity_kwh_per_capita": kwh_per_capita, "roof_usable_share": roof_share,
                      "pv_kwp_per_m2": kwp_per_m2, "battery_round_trip": round_trip},
        "cases": cases,
        "assumptions": [
            "Load per resident is the national electricity use per person (all sectors), spread over the year; the district's real load is not in the data.",
            "Hourly load shape: flat with an evening rise of 20%. Hourly solar shape: half sine from 6 to 18 h.",
            f"The cut starts at {CUT_STARTS_AT_HOUR}:00 on a day with the long-term mean solar yield. The toolkit has no monthly solar, so a December cut, when Seattle's yield is far below the mean, is not modelled.",
            f"Critical load is {CRITICAL_SHARE:.0%} of all load.",
            "One bus: no wires, no losses inside the district, every roof feeds every home.",
            "The roof area is the footprint of every building in the district times the usable share; shading and roof shape are in that share only.",
        ],
        "use": "Order of magnitude for the storage a district needs. Not an exposure count and not a cost.",
    }
    if args.log:
        numbers = {f"{city['key']}.sim.microgrid.district_residents": (residents, "residents"),
                   f"{city['key']}.sim.microgrid.solar_mwp_on_roofs": (round(solar_mwp, 1), "MWp")}
        for case in cases:
            tag = "all" if case["load_share"] == 1.0 else "critical"
            numbers[f"{city['key']}.sim.microgrid.cut{case['cut_hours']}h.{tag}.battery_mwh"] = (case["battery_mwh"], "MWh")
        sources = [common.rel(folder / "grid_outage.json"), common.rel(common.file_of(city["grid_100m_solar"])),
                   "tools/energy_constants.json", *[common.rel(common.file_of(c)) for c in city["buildings"]]]
        result["receipt_record"] = common.log_own(
            "tools/hazards/microgrid.py: smallest battery (PyPSA, HiGHS, hourly) that serves the district of the worst single "
            "substation loss through the cut, with solar on the usable roof share at the toolkit's mean solar_pvout", sources, numbers)
    path = common.write_result(city, "microgrid", result)
    print(json.dumps(result["district"]))
    for case in cases:
        print(f"cut {case['cut_hours']:2} h, {case['load']:18}: battery {case['battery_mwh']:9,.1f} MWh (no solar {case['battery_mwh_without_solar']:9,.1f}), "
              f"solar {case['solar_share_of_load_in_cut']:.0%} of load, balance error {case['balance_error_mwh']}, check {case['check_no_solar_deviation']:+.5f}")
    print("wrote", common.rel(path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
