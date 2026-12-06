"""Every hazard scenario on today's city against the shown new city, as one table (#i110).

Reads the result files the simulations wrote (data/hazards/<city>/*.json) and the scored zone counts
(results/exposure.csv). Computes nothing new: it lines the numbers up as scenario | today | new city | change
and says per row what is toolkit data and what is our own model.

"New city" is the plan raster named in tools/hazards/cities.json (`plan`, written by shown_plan.py from the shown
style). The scored numbers stay the zone counts; the simulations are evidence, not score.

Run:  uv run python tools/hazards/compare.py --city seattle [--log]
Writes data/hazards/<city>/compare.json and compare.md.
"""

from __future__ import annotations

import argparse
import csv
import json

import hazcommon as common

ZONES = [("flood_river", "River flood zone, 1 in 500 years"), ("flood_coast", "Coastal flood zone, storm tide 2100"),
         ("liquefaction", "Liquefaction zone"), ("landslide", "Landslide zone"), ("wildfire", "Wildfire edge")]
TOOLKIT_ZONE = "Scored count. Today: toolkit zone and population (check_city). New city: our plan on the toolkit's 100 m zone shares"
BUILDINGS_RULE = "buildings of today still standing after the plan (our rule); new buildings are not placed, so not counted"


def rows_of(city: dict, folder, root) -> list[dict]:
    def load(name: str) -> dict:
        return json.loads((folder / f"{name}.json").read_text())

    rows: list[dict] = []

    def add(key, group, scenario, measure, today, plan, unit, basis, source):
        rows.append({"key": key, "group": group, "scenario": scenario, "measure": measure, "today": today, "new_city": plan,
                     "unit": unit, "basis": basis, "source": source})

    river = load("river_flood")
    for step in river["design"]["steps"]:
        years = {"rp10": 10, "rp100": 100, "rp500": 500}[step["key"]]
        basis = "Water: toolkit depth map (JRC, 90 m source), no model of ours. Residents: toolkit population on 20 m cells; new city: our plan"
        add(f"river.{step['key']}.residents", "River flood", f"River flood, 1 in {years} years", "residents in water",
            step["residents_in_water_today"], step["residents_in_water_plan"], "residents", basis, "river_flood.json")
        add(f"river.{step['key']}.buildings", "River flood", f"River flood, 1 in {years} years", "buildings in water",
            step["buildings_in_water_today"], step["buildings_in_water_plan"], "buildings",
            "Water: toolkit depth map. Buildings: toolkit footprints, depth at the centre; new city: " + BUILDINGS_RULE, "river_flood.json")

    coast = load("coast_flood")
    names = {s["level_m"]: s["is"] for s in coast["steps"]}
    for step in coast["design"]["steps"]:
        if names[step["level_m"]] == "in between":
            continue
        label = "sea-level rise 2100" if "plus" not in names[step["level_m"]] else "sea-level rise 2100 plus 1-in-1000-year storm tide"
        scenario = f"Coastal flood, +{step['level_m']} m ({label})"
        tag = f"coast.level{int(round(step['level_m'] * 100)):03d}cm"
        basis = ("Water: our bathtub model on toolkit elevation (still water; floods more than the toolkit's zone, overlap "
                 f"{coast['check']['overlap_at_top_level']} at the top level). Level: toolkit (check_city)")
        add(f"{tag}.residents", "Coastal flood", scenario, "residents in water", step["residents_in_water_today"],
            step["residents_in_water_plan"], "residents", basis, "coast_flood.json")
        add(f"{tag}.buildings", "Coastal flood", scenario, "buildings in water", step["buildings_in_water_today"],
            step["buildings_in_water_plan"], "buildings", basis + ". New city: " + BUILDINGS_RULE, "coast_flood.json")

    for kind in ("river", "coast"):
        name = f"physical_{kind}"
        if not (folder / f"{name}.json").exists():
            continue
        physical = load(name)["summary"]
        basis = "Our conservative shallow-water scenario, not toolkit score or a validated prediction; closed-locks boundary for coast. Peak cohorts may occur at different times"
        for side_field, measure, unit in (("residents_in_water", "peak residents in water", "residents"),
                                           ("buildings_in_water", "buildings in water at 12 hours", "buildings")):
            today_frame = physical["peak_today"] if unit == "residents" else physical["final"]
            plan_frame = physical["peak_plan"] if unit == "residents" else physical["final"]
            add(f"{name}.{side_field}", "Physical water scenario", f"Physical {kind}, 12-hour forcing", measure,
                today_frame[side_field + "_today"], plan_frame[side_field + "_plan"], unit, basis, name + ".json")

    if (folder / "landslide_runout.json").exists():
        runout = load("landslide_runout")
        for site in runout["sites"]:
            last = site["variants"][runout["display_variant"]]["frames"][-1]
            for field, unit in (("residents_reached", "residents"), ("buildings_reached", "buildings")):
                add(f"runout.{site['cell']}.{field}", "Physical runout scenario", f"Runout {site['cell']}, {runout['display_variant']} mobility",
                    field.replace("_", " "), last[field + "_today"], last[field + "_plan"], unit,
                    "Our local Voellmy scenario with assumed release/friction; not a failure forecast or score. Retained building equivalents only; new buildings not located", "landslide_runout.json")

    burst = load("cloudburst")
    d, rain = burst["design"], burst["rain"]
    scenario = f"Cloudburst, {rain['mm']:g} mm in {rain['hours']:g} h, one {burst['grid']['cells'] * burst['grid']['cell_m'] ** 2 / 1e6:.0f} km² box"
    basis = ("Water: our model (landlab OverlandFlow) on toolkit elevation; rain from a cited source, not toolkit data; no drains. "
             "The plan does not change the ground here, so the water is the same on both sides")
    add("cloudburst.residents", "Cloudburst", scenario, f"residents in cells over 30 cm after {d['at_minute']} min",
        d["residents_in_cells_over_30cm_today"], d["residents_in_cells_over_30cm_plan"], "residents", basis, "cloudburst.json")
    add("cloudburst.buildings", "Cloudburst", scenario, f"buildings in cells over 30 cm after {d['at_minute']} min",
        d["buildings_in_cells_over_30cm_today"], d["buildings_in_cells_over_30cm_plan"], "buildings",
        basis + ". New city: " + BUILDINGS_RULE, "cloudburst.json")
    add("cloudburst.residents_in_box", "Cloudburst", scenario, "residents living in the box", d["residents_in_box_today"],
        d["residents_in_box_plan"], "residents", "Toolkit population; new city: our plan", "cloudburst.json")

    evac = load("evacuation")
    e = evac["design"]
    scenario = "Evacuation of the river flood zone, densest box"
    add("evacuation.residents", "Evacuation", scenario, "residents to evacuate", e["residents_in_zone_in_box_today"],
        e["residents_in_zone_in_box_plan"], "residents", "Toolkit zone and population; new city: our plan", "evacuation.json")
    add("evacuation.cars", "Evacuation", scenario, "cars on the road", evac["demand"]["cars_needed"], e["cars_needed_plan"], "cars",
        f"Our assumption: {evac['demand']['residents_per_car']} residents per car, everyone drives", "evacuation.json")
    for run in evac["runs"]:
        add(f"evacuation.shelters{run['shelters']}.minutes95", "Evacuation", scenario,
            f"minutes until 95% have arrived, {run['shelters']} shelters", run["minutes_until_95_percent_arrived"],
            None if e["cars_needed_plan"] == 0 else "not run", "minutes",
            "Our model (SUMO, car by car) on toolkit roads; shelter sites assumed. New city: nobody is left to evacuate, so no run",
            "evacuation.json")

    design = load("grid_design")
    outage = load("grid_outage")
    unassigned = outage["design"]["residents_in_cells_empty_today_not_assigned"]
    basis = ("Our model (graph of the toolkit's substations and lines; nearest connected substation serves a cell). New city: the "
             f"same grid, residents where the plan puts them; {unassigned:,} residents on cells empty today are hung on no substation "
             "and can never go dark here, so the new-city side is a lower bound")
    for case in design["cases"]:
        if "against the design" in case["case"]:
            continue
        tag = case["case"].replace("all substations in the ", "").replace(" zone lost", "_zone").replace(" of today", "").replace(" ", "_")
        scenario = "Grid loss: " + case["case"].replace(" of today", "") + f" ({len(case['off'])} off)"
        add(f"grid.{tag}.dark", "Grid loss", scenario, "residents dark", case["today"]["residents_dark"],
            case["today_with_plan_residents_dark"], "residents", basis, "grid_design.json")
        add(f"grid.{tag}.dark_microgrids", "Grid loss", scenario, "residents dark, with microgrids in seven districts",
            case["design"]["residents_dark"], case["design_with_plan_residents_dark"], "residents",
            basis + ". Microgrids: our design (PyPSA sizing), critical load only", "grid_design.json")

    with (root / "results" / "exposure.csv").open() as handle:
        table = {r["hazard"]: r for r in csv.DictReader(handle) if r["city"] == city["key"] and r["design"] == city.get("plan_style")}
    for hazard, label in ZONES:
        if hazard not in table:
            continue
        r = table[hazard]
        add(f"zone.{hazard}.residents", "Zone read-out (scored)", label, "residents in the zone", round(float(r["residents_today"])),
            round(float(r["residents_after"])), "residents", TOOLKIT_ZONE, "results/exposure.csv")
        add(f"zone.{hazard}.buildings", "Zone read-out (scored)", label, "buildings in the zone", round(float(r["buildings_today"])),
            round(float(r["buildings_after"])), "buildings",
            "Our count on toolkit footprints by the zone's share of the cell (the toolkit counts no buildings)", "results/exposure.csv")
    return rows


def change(today, plan) -> str:
    if not isinstance(plan, (int, float)) or not isinstance(today, (int, float)):
        return "nobody left to evacuate" if plan is None else str(plan)
    diff = plan - today
    if today == 0:
        return f"{diff:+,.0f}" if diff else "0"
    return f"{diff:+,.0f} ({diff / today:+.1%})"


def markdown(city: dict, rows: list[dict], plan: str) -> str:
    def show(value) -> str:
        return "none" if value is None else f"{value:,}" if isinstance(value, (int, float)) else str(value)

    lines = [f"# {city['name']}: every hazard scenario on today's city against the new city", "",
             f"Written by `tools/hazards/compare.py` from the simulation result files in this folder (#i110). New city: `{plan}`, "
             "the shown plan (our own model). **The scored numbers are the zone read-out at the bottom; every simulation above it "
             "is evidence, not score.** Receipts: keys `" + city["key"] + ".compare.*` in `data/calls/`, checked with "
             "`calllog check --used data/hazards/" + city["key"] + "/compare.json`.", "",
             "| Scenario | Measure | Today | New city | Change |", "|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['scenario']} | {r['measure']} | {show(r['today'])} | {show(r['new_city'])} | {change(r['today'], r['new_city'])} |")
    lines += ["", "## What is toolkit data and what is our own model, per row", "", "| Scenario | Measure | Basis | File |", "|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['scenario']} | {r['measure']} | {r['basis']} | `{r['source']}` |")
    lines += ["", "## How to read it", "",
              "- **Floods.** The plan moves homes out of the toolkit's zones and keeps 100 m distance. Water of the toolkit's own river "
              "maps therefore meets almost no residents. Our coastal bathtub floods more land than the toolkit's coastal zone, so it "
              "still reaches residents in the new city; that is the model being wider than the zone, not the plan failing the zone.",
              "- **Buildings in water fall less than residents** because cells without residents (port, industry) and the historic "
              "districts keep their buildings.",
              "- **Cloudburst.** The plan does not move people out of hollows where rain ponds, and no sponge measure is modelled in "
              "the water run. The fall comes from the box losing residents.",
              "- **Grid loss can get worse.** The plan concentrates residents; where they move into the district of the substation "
              "that is lost, more go dark than today. The microgrid design is what answers this, not the re-housing.",
              "- Scored earthquake shaking, liquefaction, landslide and wildfire remain map read-outs. Separate runout, "
              "conditional earthquake loss and wildfire scenarios use our assumptions and do not replace the scored maps (`tools/hazards/README.md`).", ""]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--city", required=True)
    parser.add_argument("--log", action="store_true")
    args = parser.parse_args()
    city = common.city_config(args.city)
    folder = common.out_dir(city)
    rows = rows_of(city, folder, common.ROOT)
    for name in ("river_flood", "coast_flood", "cloudburst", "evacuation", "grid_design", "grid_outage"):
        used = (json.loads((folder / f"{name}.json").read_text()).get("design") or {}).get("plan", city["plan"])
        if name != "grid_design" and used != city["plan"]:
            raise SystemExit(f"{name}.json was run on {used}, not on {city['plan']}: run it again")
    result = {"city": city["key"], "plan": city["plan"], "plan_style": city.get("plan_style"),
              "note": "Lined up from the result files; nothing is computed here. Scored numbers: group 'Zone read-out (scored)'.",
              "rows": rows}
    if args.log:
        numbers, sources = {}, {city["plan"]}
        for r in rows:
            sources.add(r["source"] if "/" in r["source"] else common.rel(folder / r["source"]))
            for side in ("today", "new_city"):
                if isinstance(r[side], (int, float)):
                    key = f"{city['key']}.compare.{r['key']}.{side}"
                    numbers[key] = (r[side], r["unit"])
                    r[side + "_receipt"] = common.receipt(key, r[side], r["unit"])
        result["receipt_record"] = common.log_own(
            "tools/hazards/compare.py: numbers read from the simulation result files of tools/hazards/ and from "
            "results/exposure.csv, lined up as today against the plan raster named in tools/hazards/cities.json; no arithmetic",
            sorted(sources), numbers)
    path = common.write_result(city, "compare", result)
    (folder / "compare.md").write_text(markdown(city, rows, city["plan"]))
    print(markdown(city, rows, city["plan"]).split("## What is")[0])
    print("wrote", common.rel(path), "and compare.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
