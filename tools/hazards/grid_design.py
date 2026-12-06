"""The grid attacked, today against a design with solar-and-battery microgrids in the big districts (#i24).

Defender's view only: which loss leaves how many residents without power, and how much of that a
design takes away. No attack technique is modelled; a "loss" is a substation switched off.

Data from the toolkit, through grid_outage.study(): substations, power lines, the 100 m population
band, hazard zones; for the sizing, building footprints and solar_pvout. Sourced constants from
tools/energy_constants.json.

Model (ours):
- The outage study of grid_outage.py: nearest connected substation serves each cell, a substation is
  dark when switched off or without a path to a source.
- The design: every district with at least MICROGRID_MIN_SHARE of the residents gets solar on its
  roofs and a battery sized (PyPSA, HiGHS, as in microgrid.py) for its critical load through a
  72 hour cut. When its substation is lost such a district islands itself: its residents are on
  critical supply only, not dark and not fully supplied.
- The attacker is asked twice: the same loss as today, and the worst loss against the design.

Three states per resident in every case: lit, on critical supply only, dark.

Check: with no microgrid the worst single and double loss must equal grid_outage.json; in every
case the three states sum to the city's residents; every battery solve balances.

Run:  uv run --with networkx --with pypsa --with highspy python tools/hazards/grid_design.py --city seattle [--log]
"""

from __future__ import annotations

import argparse
import itertools
import json
import math

import numpy as np
from scipy.spatial import cKDTree

import hazcommon as common
from grid_outage import HAZARD_BANDS, dark_substations, study, to_metres
from microgrid import CRITICAL_SHARE, CUT_STARTS_AT_HOUR, battery_mwh, hourly_profiles

MICROGRID_MIN_SHARE = 0.05  # assumption (ours): a district with this share of the residents or more gets a microgrid
CUT_H = 72


def microgrid_order(served: np.ndarray) -> list[int]:
    """Substations with residents, the largest district first."""
    return [int(i) for i in np.argsort(-served, kind="stable") if served[i] > 0]


def states(dark: set[int], microgrids: set[int], served: np.ndarray) -> dict:
    """Residents dark and on critical supply only, for one set of dark substations and one set of microgrids."""
    island = sorted(dark & microgrids)
    black = sorted(dark - microgrids)
    return {"dark_index": black, "critical_only_index": island,
            "residents_dark": round(float(served[black].sum())),
            "residents_on_critical_supply_only": round(float(served[island].sum()))}


def worst(dark_sets: dict[tuple[int, ...], set[int]], microgrids: set[int], served: np.ndarray) -> tuple[tuple[int, ...], float]:
    """The loss that leaves most residents fully dark against a set of microgrids."""
    best, best_dark = (), -1.0
    for removed, dark in dark_sets.items():
        residents = float(served[sorted(dark - microgrids)].sum())
        if residents > best_dark:
            best, best_dark = removed, residents
    return best, best_dark


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--city", required=True)
    parser.add_argument("--log", action="store_true")
    args = parser.parse_args()
    city = common.city_config(args.city)
    folder = common.out_dir(city)
    s = study(city)
    served, total, names = s.served, s.total, s.names
    count = len(names)

    singles = {(i,): set(dark_substations(s.graph, s.sources, count, (i,))) for i in range(count)}
    pairs = {pair: set(dark_substations(s.graph, s.sources, count, pair)) for pair in itertools.combinations(range(count), 2)}
    hazard_sets = {}
    for hazard, band in HAZARD_BANDS.items():
        in_zone = np.nan_to_num(s.grid.sample(band, s.sub_lon, s.sub_lat)) >= 0.5
        removed = tuple(int(i) for i in np.flatnonzero(in_zone))
        hazard_sets[hazard] = (removed, set(dark_substations(s.graph, s.sources, count, removed)))
    zones = {i: [h for h, (removed, _) in hazard_sets.items() if i in removed] for i in range(count)}

    order = microgrid_order(served)
    chosen = [i for i in order if served[i] / total >= MICROGRID_MIN_SHARE]
    design = set(chosen)

    # Sizing of every district: roofs by the same nearest-substation rule, critical load through the cut.
    constants = json.loads((common.ROOT / "tools" / "energy_constants.json").read_text())
    kwh_per_capita = constants["electricity_kwh_per_capita"]["value"][city["country"]]
    roof_share = constants["roof_usable_share"]["value"]
    kwp_per_m2 = constants["pv_kwp_per_m2"]["value"]
    round_trip = constants["battery_round_trip"]["value"]
    lat0 = float(np.mean(s.sub_lat))
    suppliers = np.array(order)
    buildings = common.building_points(city)
    _, pick = cKDTree(to_metres(s.sub_lon[suppliers], s.sub_lat[suppliers], lat0)).query(to_metres(buildings["lon"], buildings["lat"], lat0))
    owner = suppliers[pick]
    pvout = common.read_grid(city["grid_100m_solar"]).sample("solar_pvout", buildings["lon"], buildings["lat"])

    districts = {}
    for i in order:
        mine = owner == i
        roof_m2 = float(buildings["footprint_m2"][mine].sum())
        solar_mwp = roof_m2 * roof_share * kwp_per_m2 / 1000
        pvout_mean = float(np.nanmean(pvout[mine])) if mine.any() else 0.0
        critical_mw = float(served[i]) * kwh_per_capita / 8760 / 1000 * CRITICAL_SHARE
        load, solar = hourly_profiles(critical_mw, solar_mwp, pvout_mean, CUT_H, CUT_STARTS_AT_HOUR)
        solve = battery_mwh(load, solar, round_trip)
        districts[i] = {
            "index": i, "name": names[i], "residents": round(float(served[i])), "share": round(float(served[i]) / total, 4),
            "zones": zones[i], "buildings": int(mine.sum()), "roof_m2": round(roof_m2), "solar_mwp_on_roofs": round(solar_mwp, 1),
            "solar_pvout_kwh_per_kwp_day": round(pvout_mean, 3), "critical_load_mw": round(critical_mw, 1),
            "battery_mwh": solve["battery_mwh"], "battery_mwh_without_solar": round(float(load.sum()) / math.sqrt(round_trip), 1),
            "balance_error_mwh": solve["balance_error_mwh"],
        }

    # The curve: one more microgrid at a time, the attacker answers with the worst loss left.
    curve = []
    for m in range(len(order) + 1):
        have = set(order[:m])
        one, one_dark = worst(singles, have, served)
        two, two_dark = worst(pairs, have, served)
        curve.append({
            "microgrids": m, "added": None if m == 0 else names[order[m - 1]],
            "residents_in_microgrid_districts": round(float(served[order[:m]].sum())),
            "worst_single_loss": [names[i] for i in one], "worst_single_loss_residents_dark": round(one_dark),
            "worst_double_loss": [names[i] for i in two], "worst_double_loss_residents_dark": round(two_dark),
            "battery_mwh_total": round(sum(districts[i]["battery_mwh"] for i in order[:m]), 1),
            "solar_mwp_total": round(sum(districts[i]["solar_mwp_on_roofs"] for i in order[:m]), 1),
        })

    def case(label: str, kind: str, removed: tuple[int, ...], dark: set[int]) -> dict:
        today, after = states(dark, set(), served), states(dark, design, served)
        out = {"case": label, "kind": kind, "off": [names[i] for i in removed], "off_index": list(removed),
               "today": today, "design": after,
               "residents_no_longer_dark": today["residents_dark"] - after["residents_dark"]}
        if s.served_plan is not None:
            out["today_with_plan_residents_dark"] = states(dark, set(), s.served_plan)["residents_dark"]
            out["design_with_plan_residents_dark"] = states(dark, design, s.served_plan)["residents_dark"]
        return out

    one_today, _ = worst(singles, set(), served)
    two_today, _ = worst(pairs, set(), served)
    one_design, _ = worst(singles, design, served)
    two_design, _ = worst(pairs, design, served)
    cases = [
        case("worst single loss of today", "the same loss, today against the design", one_today, singles[one_today]),
        case("worst double loss of today", "the same loss, today against the design", two_today, pairs[two_today]),
        case("worst single loss against the design", "the attacker picks again", one_design, singles[one_design]),
        case("worst double loss against the design", "the attacker picks again", two_design, pairs[two_design]),
        *[case(f"all substations in the {hazard} zone lost", "hazard takes the grid with it", removed, dark)
          for hazard, (removed, dark) in hazard_sets.items() if removed],
    ]

    outage = json.loads((folder / "grid_outage.json").read_text())
    states_sum_ok = all(
        abs(c[k]["residents_dark"] + c[k]["residents_on_critical_supply_only"]
            + round(float(served[sorted(set(range(count)) - set(c[k]["dark_index"]) - set(c[k]["critical_only_index"]))].sum())) - round(total)) <= count
        for c in cases for k in ("today", "design"))
    check = {
        "no_microgrid_worst_single_loss": curve[0]["worst_single_loss_residents_dark"],
        "grid_outage_json_worst_single_loss": outage["n1_worst"][0]["residents_dark"],
        "no_microgrid_worst_double_loss": curve[0]["worst_double_loss_residents_dark"],
        "grid_outage_json_worst_double_loss": outage["n2_worst"][0]["residents_dark"],
        "states_sum_to_the_residents_in_every_case": states_sum_ok,
        "largest_battery_balance_error_mwh": max(abs(d["balance_error_mwh"]) for d in districts.values()),
        "pairs_tried": len(pairs), "singles_tried": len(singles),
        "pairs_that_darken_more_than_their_two_singles": sum(1 for (a, b), dark in pairs.items() if dark - singles[(a,)] - singles[(b,)]),
    }
    plants = common.load_features(city["power_plants"]) if city.get("power_plants") else []

    _picture(folder / "img" / "grid_design.png", s, cases[1], cases[3], design, city["name"])

    result = {
        "city": city["key"], "scenario": "the grid attacked: today against a design with microgrids",
        "kind": "own model (networkx outage study, PyPSA sizing) on toolkit features and sourced constants",
        "inputs": {"substations": city["substations"], "power_lines": city["power_lines"], "power_plants": city.get("power_plants"),
                   "grid_100m": city["grid_100m_hazards"], "solar_grid_100m": city["grid_100m_solar"], "buildings": city["buildings"],
                   "constants": "tools/energy_constants.json", "grid_outage": "grid_outage.json"},
        "timestep": "outage: none (static connectivity); sizing: 1 hour",
        "residents": round(total),
        "design": {
            "rule": f"a microgrid in every district with {MICROGRID_MIN_SHARE:.0%} of the residents or more",
            "microgrid_index": chosen, "microgrids": [names[i] for i in chosen],
            "residents_in_microgrid_districts": round(float(served[chosen].sum())),
            "share_of_residents": round(float(served[chosen].sum()) / total, 4),
            "cut_hours": CUT_H, "load_carried": f"critical load only, {CRITICAL_SHARE:.0%} of all load",
            "battery_mwh_total": round(sum(districts[i]["battery_mwh"] for i in chosen), 1),
            "solar_mwp_total": round(sum(districts[i]["solar_mwp_on_roofs"] for i in chosen), 1),
            "microgrids_on_hazard_ground": [names[i] for i in chosen if zones[i]],
        },
        "districts": [districts[i] for i in order],
        "cases": cases, "curve": curve,
        "cells_file": "grid_outage_cells.json",
        "cells_note": "Per 100 m cell its residents and substation_index. In a case a cell is dark when its substation_index is in "
                      "dark_index, on critical supply only when it is in critical_only_index, lit otherwise.",
        "power_plants_in_the_boundary": [{"name": f["properties"].get("name"), "mw": f["properties"].get("capacity_mw"),
                                          "fuel": f["properties"].get("primary_fuel")} for f in plants],
        "check": check,
        "constants": {"electricity_kwh_per_capita": kwh_per_capita, "roof_usable_share": roof_share,
                      "pv_kwp_per_m2": kwp_per_m2, "battery_round_trip": round_trip},
        "assumptions": [
            *outage["assumptions"],
            f"The design rule ({MICROGRID_MIN_SHARE:.0%} of the residents) is ours; the curve gives every other choice.",
            f"A microgrid carries the critical load only ({CRITICAL_SHARE:.0%} of all load) for {CUT_H} hours: its residents are neither dark nor fully supplied.",
            "solar_mwp_on_roofs is what the usable roof share of a district can carry; the critical load uses only part of it.",
            "A microgrid always islands and is never lost itself: an attack on it, or a quake under it, is not modelled. Microgrids whose "
            "substation stands on hazard ground are listed.",
            "Sizing as in microgrid.py: national electricity use per person, solar at the long-term mean yield on the usable roof share, "
            f"cut from {CUT_STARTS_AT_HOUR}:00, one bus per district. A December cut needs more battery and is not modelled.",
            "Power plants inside the boundary are listed and not used as sources: power enters on the lines that leave the boundary "
            "and at the top-voltage substations.",
        ],
        "use": "Scenario for the twin and the film: districts going dark, microgrid districts staying on critical supply. Residents per "
               "district are sums of the toolkit's population band; which cells a substation serves, and the design, are ours.",
    }
    if args.log:
        key = f"{city['key']}.sim.grid_design"
        numbers = {
            f"{key}.microgrids": (len(chosen), "districts"),
            f"{key}.residents_in_microgrid_districts": (result["design"]["residents_in_microgrid_districts"], "residents"),
            f"{key}.battery_mwh_total": (result["design"]["battery_mwh_total"], "MWh"),
            f"{key}.solar_mwp_total": (result["design"]["solar_mwp_total"], "MWp"),
        }
        for tag, c in (("n1_today", cases[0]), ("n2_today", cases[1]), ("n1_against_design", cases[2]), ("n2_against_design", cases[3])):
            numbers[f"{key}.{tag}.today.residents_dark"] = (c["today"]["residents_dark"], "residents")
            numbers[f"{key}.{tag}.design.residents_dark"] = (c["design"]["residents_dark"], "residents")
            numbers[f"{key}.{tag}.design.residents_on_critical_supply_only"] = (c["design"]["residents_on_critical_supply_only"], "residents")
        sources = s.grid.sources + [common.rel(common.file_of(city[k])) for k in ("substations", "power_lines", "grid_100m_solar")]
        sources += [common.rel(common.file_of(c)) for c in city["buildings"]] + ["tools/energy_constants.json"]
        result["receipt_record"] = common.log_own(
            "tools/hazards/grid_design.py: outage study of grid_outage.py (population band summed over the cells of dark "
            f"substations); districts with {MICROGRID_MIN_SHARE:.0%} of the residents or more count as on critical supply instead of "
            f"dark; battery per district by PyPSA and HiGHS for {CRITICAL_SHARE:.0%} of the load through {CUT_H} h with roof solar",
            sources, numbers)
    path = common.write_result(city, "grid_design", result)
    print(json.dumps(result["design"]))
    for c in cases:
        print(f"{c['case']:48} {c['off']}: dark {c['today']['residents_dark']:,} -> {c['design']['residents_dark']:,}, "
              f"critical only {c['design']['residents_on_critical_supply_only']:,}")
    for row in curve[:10]:
        print(row["microgrids"], row["worst_single_loss_residents_dark"], row["worst_double_loss_residents_dark"], row["battery_mwh_total"])
    print("check", json.dumps(check))
    print("wrote", common.rel(path))
    return 0


def _picture(path, s, same_loss: dict, new_loss: dict, design: set[int], name: str) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    west, south, east, north = s.grid.bounds
    aspect = 1 / np.cos(np.radians((south + north) / 2))
    people, rows, cols = s.people, s.rows, s.cols
    level = np.clip(np.log1p(people[rows, cols]) / np.log1p(people.max()), 0.15, 1)
    panels = ((same_loss, "today", "Today"), (same_loss, "design", "Design, the same loss"), (new_loss, "design", "Design, the worst loss left"))
    fig, axes = plt.subplots(1, 3, figsize=(17, 7.6))
    for ax, (case, key, title) in zip(axes, panels):
        dark = np.isin(s.nearest, case[key]["dark_index"])
        island = np.isin(s.nearest, case[key]["critical_only_index"])
        img = np.full(people.shape + (3,), 0.07)
        colours = np.column_stack([level, level * 0.85, level * 0.35])
        colours[dark] = np.column_stack([level * 0.25, level * 0.25, level * 0.5])[dark]
        colours[island] = np.column_stack([level * 0.2, level * 0.8, level * 0.55])[island]
        img[rows, cols] = colours
        ax.imshow(img, extent=[west, east, south, north], aspect=aspect)
        for xy in s.line_lonlat:
            ax.plot(xy[:, 0], xy[:, 1], color="#7fd3ff", lw=0.5, alpha=0.7)
        index = np.arange(len(s.sub_lon))
        off = np.isin(index, case["off_index"])
        micro = np.isin(index, sorted(design)) if key == "design" else np.zeros(len(index), dtype=bool)
        ax.scatter(s.sub_lon[~off & ~micro], s.sub_lat[~off & ~micro], s=22, color="white", edgecolor="black", zorder=5)
        ax.scatter(s.sub_lon[micro & ~off], s.sub_lat[micro & ~off], s=44, marker="s", color="#34d399", edgecolor="black", zorder=6)
        ax.scatter(s.sub_lon[off], s.sub_lat[off], s=80, marker="X", color="#ff3b30", edgecolor="black", zorder=7)
        ax.set_xlim(west, east)
        ax.set_ylim(south, north)
        ax.set_axis_off()
        ax.set_title(f"{title}: {', '.join(case['off'])} lost\n{case[key]['residents_dark']:,} dark, "
                     f"{case[key]['residents_on_critical_supply_only']:,} on critical supply only", fontsize=9)
    fig.suptitle(f"{name}: the grid attacked. Yellow lit, green on its microgrid (critical load), blue-grey dark, X switched off, "
                 "square = microgrid. Own model on toolkit substations and lines", fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


if __name__ == "__main__":
    raise SystemExit(main())
