"""The submission page: results files and the README's first screen, built from logged numbers only (#i37).

Every number here is looked up in the call log by its receipt key (`data/calls/`), never computed again, so the
page cannot drift from the log. A key that is not in the log stops the run.

    uv run python tools/results.py --city seattle --style compact_sponge            # print the README block
    uv run python tools/results.py --city seattle --style compact_sponge --write    # results/ and README.md

Writes `results/exposure.csv` (one row per hazard), `results/numbers.json` (every number as {value, unit, receipt}),
`results/projects.geojson` (the plan's cells: new homes, parks, wetland) and the block between the two
`results` markers in `README.md`. Rerun after the plan, the style or the log changed. Standard library only.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import calllog  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
START = "<!-- results:start (written by tools/results.py, do not edit by hand) -->"
END = "<!-- results:end -->"
SCORED = [("flood_river", "River flood, 1 in 500 years"), ("flood_coast", "Coastal flood, storm tide 2100"),
          ("landslide", "Landslide"), ("liquefaction", "Liquefaction"), ("wildfire", "Wildfire edge")]
CITY_WIDE = [("hot_days", "Heat, days of 35 °C or more"), ("quake_pga", "Shaking, 0.1 g or more")]
CSV_FIELDS = ["city", "design", "hazard", "scored", "residents_today", "residents_after", "built_m2_today", "built_m2_after",
              "buildings_today", "buildings_after", "buildings_after_on_cells_without_residents", "call_id_today", "receipt_residents_today", "receipt_residents_after",
              "receipt_built_m2_today", "receipt_built_m2_after", "receipt_buildings_today", "receipt_buildings_after", "after_is"]


class Log:
    def __init__(self, root: Path):
        self.records = calllog.load_records(root)
        self.index = calllog.number_index(self.records)

    def get(self, key: str, unit: str | None = None) -> dict:
        if key not in self.index:
            raise SystemExit(f"receipt '{key}' is not in the call log: run the tool that logs it, then this one again")
        entry = self.index[key]
        return {"value": entry["value"], "unit": entry.get("unit") or unit, "receipt": key,
                "call_id": entry.get("call_id"), "ours": entry.get("kind") != "toolkit"}

    def boundary(self, call_id: str | None) -> dict | None:
        ref = next((r.get("arguments", {}).get("boundary_ref") for r in self.records
                    if r.get("tool") == "check_city" and r.get("call_id") == call_id and r.get("arguments", {}).get("boundary_ref")), None)
        if not ref:
            return None
        for r in self.records:
            if r.get("tool") != "find_place" or r.get("status") != "finished":
                continue
            cands = r.get("response", {}).get("payload", {}).get("candidates", [])
            if any(c.get("ref") == ref and isinstance(c.get("preview"), dict) for c in cands):
                return {"ref": ref, "call_id": r.get("call_id"), "file": f"data/calls/{r['id']}.json"}
        return {"ref": ref, "call_id": None, "file": None}


def collect(city: str, style: str, root: Path) -> dict:
    log = Log(root)
    plan = f"{city}.styles.{style}"
    why = f"{city}.why.{style}"
    hazards = []
    for key, label in SCORED + CITY_WIDE:
        scored = (key, label) in SCORED
        row = {"hazard": key, "label": label, "scored": scored,
               "residents_today": log.get(f"{city}.{key}.residents", "residents"),
               "built_m2_today": log.get(f"{city}.{key}.built_m2", "m2"),
               "buildings_today": log.get(f"{city}.exposure.{key}.buildings_today", "buildings"),
               "residents_after": log.get(f"{plan}.{key}.residents") if scored else None,
               "built_m2_after": log.get(f"{plan}.{key}.built_m2") if scored else None,
               # buildings after the plan, by cell share like buildings_today (tools/buildings_after.py, #i99)
               "buildings_after": log.get(f"{city}.exposure.{style}.{key}.buildings_after") if scored else None,
               "buildings_stay_empty": log.get(f"{city}.exposure.{style}.{key}.buildings_stay_empty") if scored else None}
        hazards.append(row)
    n = lambda key: log.get(f"{why}.{key}")  # noqa: E731
    e = lambda key: log.get(f"{city}.energy.{key}")  # noqa: E731
    s = lambda key: log.get(f"{city}.sim.{key}")  # noqa: E731
    lc = lambda key: log.get(f"{city}.landcarbon.{style}.{key}")  # noqa: E731
    commitment = lambda key: log.get(f"{city}.landcarbon_commitments.{style}.{key}")  # noqa: E731
    si = lambda key: log.get(f"{city}.siting.{style}.{key}")  # noqa: E731
    sc = lambda key: log.get(f"{city}.smart_capacity.{style}.{key}")  # noqa: E731
    shapes_source = f"data/shapes/{city}-{style}.geojson"
    shapes_meta = json.loads((root / shapes_source).read_text())["metadata"]
    staying = n("stay_ground.plan")
    check_shelter_cohort(hazards, staying)
    for land, design in (("new_homes.built_on_ha", "new_ground_ha.plan"), ("emptied.freed_built_ha", "freed_ha.plan")):
        if abs(lc(land)["value"] - n(design)["value"]) > 0.11:  # both are logged to one decimal
            raise SystemExit(f"the land account is of another plan ({land} {lc(land)['value']}, {design} {n(design)['value']}): "
                             f"run tools/landcarbon.py --city {city} --write --log, then this one again")
    uses_path = root / "data/building-uses" / f"{city}-{style}.json"
    uses = None
    if uses_path.exists():
        classes = json.loads(uses_path.read_text())["planning_use_class_unique_counts"]
        prefix = f"{city}.building_uses.{style}"
        uses = {"unique": log.get(f"{prefix}.unique_retained_footprints"),
                "classes": {c: log.get(f"{prefix}.{c}.unique_footprints") for c in classes},
                "resident_cell_touch_excluded": {h: log.get(f"{prefix}.{h}.occupied_cell_touch_excluded") for h, _ in SCORED}}
    return {
        "city": city, "style": style, "boundary": log.boundary(hazards[0]["residents_today"]["call_id"]), "hazards": hazards,
        "shapes": {"ref": shapes_meta["shapes_ref"], "source": shapes_source},
        "sponge": {mode: s(f"sponge_{mode}.residents_over_30cm_plan") for mode in ("control", "storage", "full")},

        "building_uses": uses,
        "residents": log.get(f"{city}.residents_2025", "residents"),
        "moved": n("moved.plan"), "mean_move_km": n("mean_move_km.plan"), "within_3km": n("within_3km.plan"),
        "floors": n("floors.plan"), "density_cap": n("density_cap.plan"), "new_ground_ha": n("new_ground_ha.plan"),
        "freed_ha": n("freed_ha.plan"), "freed_in_flood_ha": n("freed_in_flood_ha.plan"), "trees_ha": n("trees_ha.plan"),
        "arrived_in_flood": n("arrived_in_flood.plan"), "largest_rise": n("largest_rise.plan"),
        "power": {"rooftop_mwp_today": n("dry_rooftop_mwp.today"), "rooftop_mwp_plan": n("dry_rooftop_mwp.plan"),
                  "battery_mwh": n("battery_mwh.plan"), "peak_cooling_mw": e("peak_cooling_mw"), "cooling_gwh": e("cooling_gwh"),
                  "substations": e("substations"), "substations_in_flood": e("substations_on_a_flood_zone_cell"),
                  "microgrids": s("grid_design.microgrids"), "microgrid_residents": s("grid_design.residents_in_microgrid_districts"),
                  "n1_dark_today": s("grid_design.n1_today.today.residents_dark"),
                  "n1_dark_plan": log.get(f"{city}.compare.grid.worst_single_loss.dark.new_city"),
                  "n1_dark_design": s("grid_design.n1_today.design.residents_dark"),
                  "n1_reselected_dark": s("grid_design.n1_against_design.design.residents_dark"),
                  "n1_critical_only": s("grid_design.n1_today.design.residents_on_critical_supply_only")},
        "transport": {"rail_today": n("rail_500m.today"), "rail_plan": n("rail_500m.plan"), "rail_without_rule": n("rail_500m.without"),
                      "stops": si("stops.count"), "stops_reach_plan": si("stops.residents_within_reach_plan"),
                      "stops_reach_today": si("stops.residents_within_reach_today"),
                      "movers": sc("transport.movers"), "movers_near_old": sc("transport.old_home_near_existing"),
                      "movers_near_new": sc("transport.new_home_near_existing_plus_sited"),
                      "mover_share_old": sc("transport.share_old"), "mover_share_new": sc("transport.share_new")},
        "shade": {"green_today": n("green_300m.today"), "green_plan": n("green_300m.plan"),
                  "panel_shade_gwh_today": n("shade_gwh.today"), "panel_shade_gwh_plan": n("shade_gwh.plan")},
        "shelters": {"stay": staying, "stay_today": n("stay_ground.today"),
                     "in_reach": n("stay_in_reach.plan") if n("stay_ground.plan")["value"] else None,
                     "in_reach_today": n("stay_in_reach.today"), "evac_95_3": s("evacuation.shelters3.minutes_95_percent"),
                     "evac_95_8": s("evacuation.shelters8.minutes_95_percent"), "evac_cars": s("evacuation.cars_simulated"),
                     "sites": si("shelters.count"), "sites_for_zone": si("shelters.sites_for_zone_residents"),
                     "covered_plan": si("shelters.residents_covered_plan"), "covered_today": si("shelters.residents_covered_today"),
                     "zone_covered": si("shelters.zone_residents_covered"),
                     "capacity_all": sc("shelters.capacity_all_sites"), "capacity_near_zone": sc("shelters.capacity_within_800m_of_zone"),
                     "places_per_zone_resident": sc("shelters.places_per_zone_resident") if n("stay_ground.plan")["value"] else None,
                     "empty_sites": sc("shelters.empty_sites"),
                     "zone_with_capacity": sc("shelters.zone_residents_with_nonzero_capacity_in_reach")},
        "sustainable": {"biomass_today": log.get(f"{city}.biomass_carbon_t", "t C"), "biomass_after": lc("biomass.after_mgc"),
                        "biomass_lost": lc("biomass.lost_upper_bound_mgc"), "biomass_planting": lc("biomass.planting_potential_mgc"),
                        "biomass_grown": lc("biomass.with_planting_at_maturity_mgc"),
                        "biomass_per_tree_ha": lc("biomass.mgc_per_ha_of_tree_cover_today"),
                        "tree_today_ha": lc("tree_cover.today_ha"), "tree_after_ha": lc("tree_cover.after_ha"),
                        "tree_cleared_ha": lc("tree_cover.cleared_ha"), "tree_planted_ha": lc("tree_cover.planted_potential_ha"),
                        "tree_grown_ha": lc("tree_cover.with_planting_at_maturity_ha"),
                        "tree_in_new_cells_ha": lc("new_homes.tree_cover_inside_cells_ha"),
                        "tree_in_emptied_cells_ha": lc("emptied.tree_cover_inside_cells_ha"),
                        "built_on_ha": lc("new_homes.built_on_ha"), "built_on_built_up_ha": lc("new_homes.built_on.built-up_ha"),
                        "built_on_open_ha": lc("new_homes.built_on_open_ha"), "reserve_ha": lc("new_homes.reserved_for_trees_ha"),
                        "freed_ha": lc("emptied.freed_built_ha"), "park_ha": lc("emptied.becomes.park_ha"),
                        "wetland_ha": lc("emptied.becomes.wetland_ha"),
                        "sealed_ha": lc("soil.newly_sealed_ha"), "unsealed_ha": lc("soil.unsealed_ha"),
                        "soil_today": commitment("soil.today_t_c"), "soil_after": commitment("soil.after_t_c"),
                        "soil_change": commitment("soil.change_t_c"),
                        "planted_ha": commitment("planting.canopy_ha"), "planted_biomass": commitment("planting.biomass_t_c"),
                        "planted_cells": commitment("planting.cells"), "planting_year": commitment("planting.target_year"),
                        "wind_mw": e("wind_mw"), "wind_median_ms": e("wind_median_ms"),
                        "wind_open_ha": e("wind_open_ground_windy_enough_ha"), "wind_eligible_ha": e("wind_eligible_windy_ha"),
                        "clean_gwh": e("clean_gwh"), "clean_share": e("clean_share_of_electricity")},
        "stress": {"flood_margin_today": n("stress_flood_margin_all.today"), "flood_margin_plan": n("stress_flood_margin_all.plan"),
                   "arriving_in_flood_margin": n("stress_flood_margin.plan")},
    }


def check_shelter_cohort(hazards: list[dict], staying: dict) -> None:
    """Four zero ground-zone counts imply a zero maximum-share shelter cohort."""
    ground = {"flood_river", "flood_coast", "landslide", "liquefaction"}
    counts = [h["residents_after"]["value"] for h in hazards if h["hazard"] in ground]
    if len(counts) == len(ground) and not any(counts) and staying["value"] != 0:
        raise SystemExit("zero planned ground-zone exposure contradicts the shelter receipt: "
                         "rerun tools/rationale.py --city seattle --write --log, then tools/results.py --write")


def exposure_csv(data: dict) -> str:
    out = io.StringIO()
    writer = csv.DictWriter(out, CSV_FIELDS, lineterminator="\n")
    writer.writeheader()
    for h in data["hazards"]:
        after = h["residents_after"]
        writer.writerow({
            "city": data["city"], "design": data["style"], "hazard": h["hazard"], "scored": "yes" if h["scored"] else "no",
            "residents_today": h["residents_today"]["value"], "residents_after": after["value"] if after else "",
            "built_m2_today": h["built_m2_today"]["value"], "built_m2_after": h["built_m2_after"]["value"] if after else "",
            "buildings_today": h["buildings_today"]["value"], "buildings_after": h["buildings_after"]["value"] if after else "",
            "buildings_after_on_cells_without_residents": h["buildings_stay_empty"]["value"] if after else "",
            "receipt_buildings_after": h["buildings_after"]["receipt"] if after else "",
            "call_id_today": h["residents_today"]["call_id"], "receipt_residents_today": h["residents_today"]["receipt"],
            "receipt_residents_after": after["receipt"] if after else "",
            "receipt_built_m2_today": h["built_m2_today"]["receipt"],
            "receipt_built_m2_after": h["built_m2_after"]["receipt"] if after else "",
            "receipt_buildings_today": h["buildings_today"]["receipt"],
            "after_is": "our model on toolkit grids (tools/designer.py)" if after else "city-wide row, not counted, no after value"})
    return out.getvalue()


def projects(data: dict, root: Path) -> dict:
    source = f"data/styles/{data['city']}-{data['style']}.geojson"
    cells = json.loads((root / source).read_text())
    return {"type": "FeatureCollection",
            "metadata": {"city": data["city"], "design": data["style"], "source": source, "made_by": "tools/designer.py, copied by tools/results.py",
                         "what": "The plan as 100 m cells. kind 'new homes': residents after the plan, storeys and height; "
                                 "other kinds: built land emptied by the plan and what it becomes. Our model on toolkit grids, "
                                 "not a toolkit output.",
                         "counts": {kind: sum(1 for f in cells["features"] if f["properties"]["kind"] == kind)
                                    for kind in sorted({f["properties"]["kind"] for f in cells["features"]})}},
            "features": cells["features"]}


def fmt(number: dict | None, digits: int = 0) -> str:
    return "" if number is None else f"{number['value']:,.{digits}f}"


def pct(number: dict, digits: int = 1) -> str:
    return "not applicable" if number is None or number["value"] is None else f"{number['value']:.{digits}%}"


def change(today: dict, after: dict | None) -> str:
    if after is None:
        return "not counted"
    if not today["value"]:
        return "0"
    tenths = int((after["value"] - today["value"]) / today["value"] * 1000)  # cut, not rounded: 11,079 to 3 is not -100%
    return f"{tenths / 10:+.1f}%"


def readme_block(data: dict, kinds: dict) -> str:
    finds = json.loads((ROOT / "bonus_model/results/seattle/finds.json").read_text())["finds"]
    built = sum(f["class"] == "built" for f in finds)
    green = sum(f["class"] == "green" for f in finds)
    review = json.loads((ROOT / "bonus_model/results/seattle/codex-blind-score-20261206.json").read_text())
    outcomes = review["protocol_counts"]["all"]
    uncertain = ", ".join(sorted(case["find_id"].removeprefix("seattle-") for case in review["uncertain_cases"]))
    landuse = json.loads((ROOT / "bonus_model/landuse/results/parallel/final/metrics.json").read_text())["test_metrics"]
    city, style = data["city"].title(), data["style"].replace("_", " ")
    p, t, sh, se, su, st = data["power"], data["transport"], data["shade"], data["shelters"], data["sustainable"], data["stress"]
    shelter_reach = (f"{pct(se['in_reach'])} of them are within 400 m, straight line, of ground outside all four zones "
                     f"(today {pct(se['in_reach_today'])}). " if se["stay"]["value"] else
                     "Reach and places-per-resident ratios for this empty cohort are not applicable. ")
    capacity_ratio = (f"{fmt(se['places_per_zone_resident'], 2)} places per residual-zone resident. "
                      if se["places_per_zone_resident"] else "")
    call_id = data["hazards"][0]["residents_today"]["call_id"]
    b = data.get("boundary")
    shapes_ref = data["shapes"]["ref"]
    exposure_status = "Revised exposure comes from the local grid model"
    if shapes_ref:
        exposure_status += f"; saved shapes `{shapes_ref}` await the organisers' rerun"
    else:
        exposure_status += "; **shapes need a new save, old ref 100a3899a9ca918e is now stale**"
    if b and b.get("file"):
        b_text = f"; `find_place` boundary ref [`{b['ref']}`]({b['file']}), receipt `{b['call_id']}`"
    elif b:
        b_text = f"; `find_place` boundary ref `{b['ref']}`"
    else:
        b_text = ""
    lines = [START, "",
             f"## {city}, redesigned: the numbers a reviewer scores", "",
             f"The city is **{city}** ({fmt(data['residents'])} residents{b_text}). The plan shown is the **{style} city** style: "
             f"{fmt(data['moved'])} residents move out of the worst-case zones into blocks of {fmt(data['floors'])} storeys on "
             f"{fmt(data['new_ground_ha'], 1)} ha next to today's town, {fmt(data['mean_move_km'], 2)} km on average, "
             f"{pct(data['within_3km'])} of them within 3 km in the solver's district-distance approximation "
             "(moves within a 2 km district count as zero distance, so this is not a household travel-distance guarantee). "
             f"{fmt(data['freed_ha'], 1)} ha of built land are given back as park "
             "and wetland. It is the style the team shows ([why](docs/research/seattle-design.md), [decision](docs/decisions.md)). New homes stand "
             "outside all five worst-case zones and one nominal 100 m grid cell away from the flood and wildfire zones; the buildings of the eight historic "
             "districts stay, and their residents who live in a zone move with everyone else ([heritage](docs/design/seattle/heritage.md)). "
             "3D twin (`make dev`): Autocity home [`twin/index.html`](twin/index.html), map explorer [`twin/explorer.html`](twin/explorer.html) and before/after Seattle 2080 view "
             "[`twin/future.html`](twin/future.html) (`http://localhost:5273/future.html`; [twin/README.md](twin/README.md)).", "",
             "![The four styles of the plan on the map](docs/research/img/styles-seattle.png)", "",
             "### Hazard-proof: who and what stands in each worst-case zone", "",
             "| Hazard | Residents today | After | Change | Built m² today | After | Change | Buildings today | After | Change |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for h in data["hazards"]:
        label = h["label"] + ("" if h["scored"] else " *")
        lines.append(f"| {label} | {fmt(h['residents_today'])} | {fmt(h['residents_after'])} | {change(h['residents_today'], h['residents_after'])} | "
                     f"{fmt(h['built_m2_today'])} | {fmt(h['built_m2_after'])} | {change(h['built_m2_today'], h['built_m2_after'])} | "
                     f"{fmt(h['buildings_today'])} | {fmt(h['buildings_after'])} | {change(h['buildings_today'], h['buildings_after'])} |")
    lines += [
        "",
        f"- **Today's residents and built m²** are the toolkit's `check_city` (receipt `{call_id}`). **After** is our own model on the toolkit's exported "
        "100 m grids: residents per cell after the plan times the share of the cell in the zone (`tools/designer.py`). "
        "Buildings today and after are our weighted counts from the exported footprints, each with the zone's share of its 100 m cell. After the plan: a cell that "
        "loses a share of its residents loses that share of its buildings; the buildings of historic districts all stay (`tools/buildings_after.py`)",
        "- **Buildings left in a zone that stand on cells without residents**: " +
        ", ".join(f"{h['label'].split(',')[0].lower()} {fmt(h['buildings_stay_empty'])} of {fmt(h['buildings_after'])}" for h in data["hazards"] if h["scored"]) +
        ". These are cells without residents after the plan, including vacated heritage buildings. Source footprints do not identify "
        "existing uses. The planning-only ledger assigns nonoccupied preservation, flood-tolerant nonoccupied storage or restricted assets; "
        "mapped exposed school/hospital functions are planned to relocate, with destinations unassigned and no measured relocation credit. "
        "All retained physical buildings remain exposed "
        f"([per footprint and by part](data/exposure/{data['city']}--{data['style']}-buildings.md))",
        "- \\* Heat and shaking cover the whole city or none of it at this resolution: heat is one 28 km cell with no resident "
        "over the threshold, shaking is everywhere. A move inside the city cannot change them, so they are shown and not counted",
        f"- No hazard row rises: the largest rise of any row is {fmt(data['largest_rise'])} m², and "
        f"{fmt(data['arrived_in_flood'])} new residents arrive in a flood zone ([why each measure](docs/design/seattle/{data['style']}.md))",
        "- The toolkit's 20-location `read_sites` check belongs to the previous plan; it is historical evidence, "
        "not a fresh check of this revision ([server check](docs/design/seattle/server-check.md))",
        f"- Spatial buffer check (one nominal 100 m grid cell around the flood zones, not a higher flood return period): {fmt(st['flood_margin_today'])} residents today, "
        f"{fmt(st['flood_margin_plan'])} in the plan, {fmt(st['arriving_in_flood_margin'])} of them new arrivals: "
        "new homes keep one cell away from the flood and wildfire zones ([stress test](docs/design/README.md))",
        "",
        "### Infrastructure studies", "",
        "Regenerated for the adopted plan; facilities remain planning estimates with the limits below", "",
        "Shelter places below are a proxy from existing building floors, not a post-redevelopment room allocation. "
        "The latitude/plan-use follow-up is #i160; shelter space in rebuilt sites awaits a modelling choice. Future planting carbon uses the whole-city "
        "biomass/tree-cover-area proxy, with the claimed #i161 correction also pending; it is excluded from today's biomass comparison", "",
        "| System | What the plan does | Numbers |",
        "|---|---|---|",
        f"| Power | Solar on roofs outside both flood zones, a battery for cooling through a 72-hour grid cut, microgrids by district | "
        f"{fmt(p['rooftop_mwp_plan'], 1)} MWp on dry roofs ({fmt(p['rooftop_mwp_today'], 1)} MWp on today's roofs); battery {fmt(p['battery_mwh'], 1)} MWh; "
        f"peak cooling {fmt(p['peak_cooling_mw'], 1)} MW. {fmt(p['substations_in_flood'])} of {fmt(p['substations'])} substations stand on a flood-zone cell. "
        f"Today's worst single loss leaves {fmt(p['n1_dark_today'])} residents dark today and {fmt(p['n1_dark_plan'])} in the shown plan on the same grid. "
        f"{fmt(p['microgrids'])} microgrids cover {fmt(p['microgrid_residents'])} of today's residents: for that same loss, "
        f"{fmt(p['n1_dark_design'])} are fully dark and {fmt(p['n1_critical_only'])} keep critical supply only. "
        f"Choosing a different substation after the microgrids are added still leaves {fmt(p['n1_reselected_dark'])} dark with today's residents "
        "([full today/plan cases](docs/research/seattle-simulations.md), our simulation) |",
        f"| Transport | New homes keep the share of residents near rail; passenger stops sited on light rail, tram and monorail | "
        f"{pct(t['rail_plan'])} of residents within 500 m of a railway (today {pct(t['rail_today'])}; {pct(t['rail_without_rule'])} without the rail rule). "
        f"{fmt(t['stops'])} sited stops ([`data/siting/{data['city']}-stops.geojson`](data/siting/{data['city']}-stops.geojson)) reach "
        f"{fmt(t['stops_reach_plan'])} residents within 500 m (today {fmt(t['stops_reach_today'])}). "
        f"**Movers' station access:** of the {fmt(t['movers'])} movers, {fmt(t['movers_near_old'])} ({pct(t['mover_share_old'])}) "
        f"are within 500 m of existing GTFS rail boarding points at their old home; {fmt(t['movers_near_new'])} ({pct(t['mover_share_new'])}) "
        "at their new home with existing stations plus the sited stops. Straight-line cell-centre estimate, not service capacity |",
        f"| Shade | Emptied land becomes park and wetland, trees are kept inside new districts, panels shade roofs | "
        f"{pct(sh['green_plan'])} of residents within 300 m of green (today {pct(sh['green_today'])}); {fmt(data['trees_ha'], 1)} ha reserved for trees on new ground; "
        f"panels save {fmt(sh['panel_shade_gwh_plan'], 2)} GWh of cooling a year (today's roofs {fmt(sh['panel_shade_gwh_today'], 2)}) |",
        f"| Shelters | Safe ground in walking reach and sited shelter locations outside all five zones | {fmt(se['stay'])} residents stay in a flood, landslide or "
        f"liquefaction zone by the dominant-zone proxy (today {fmt(se['stay_today'])}; a lower bound, not a union count). {shelter_reach}"
        f"{fmt(se['sites'])} retained planned shelter sites ([`data/siting/{data['city']}-shelters.geojson`](data/siting/{data['city']}-shelters.geojson), "
        f"including {fmt(se['sites_for_zone'])} added for landslide/liquefaction zones) cover {fmt(se['covered_plan'])} residents within 800 m "
        f"(today {fmt(se['covered_today'])}; {fmt(se['zone_covered'])} of the zone residents). "
        f"**Building-space capacity estimate:** {fmt(se['capacity_all'])} places across the fixed sites; "
        f"{fmt(se['capacity_near_zone'])} distinct places within 800 m of any residual-zone resident cell. "
        f"{capacity_ratio}{fmt(se['empty_sites'])} sites have no building and count 0. "
        f"{fmt(se['zone_with_capacity'])} residual-zone residents have a nonzero-capacity site within reach. "
        "Footprint × floors × assumed 50% usable / 4.5 m²/person (Sphere); availability and local allocation unverified. "
        f"Evacuating {fmt(se['evac_cars'])} cars from the river flood zone: 95% arrive in "
        f"{fmt(se['evac_95_3'], 1)} min with 3 shelters, {fmt(se['evac_95_8'], 1)} min with 8 (our simulation) |",
        "",
        "Sizing and method: [energy](docs/research/energy-sizing.md), [grid attack and microgrids](docs/research/seattle-simulations.md), "
        "[siting](docs/research/siting.md), [those who stay](docs/design/README.md).", "",
        "### Sustainable: against today", "",
        "| Measure | Today | After | Reason |",
        "|---|---|---|---|",
        f"| Land the new homes are built on | | {fmt(su['built_on_ha'], 1)} ha | {fmt(su['built_on_built_up_ha'], 1)} ha of it are built-up today, "
        f"{fmt(su['built_on_open_ha'], 1)} ha grassland and cropland, the rest bare ground; 0 ha tree cover, water or wetland, because the solver only offers a cell's "
        "permitted share (Seattle revision: built-up only; ESA WorldCover 2021 class shares per 100 m cell). Mixed cells retain their other covers |",
        f"| Built land given back | | {fmt(su['freed_ha'], 1)} ha | {fmt(su['park_ha'], 1)} ha become park, {fmt(su['wetland_ha'], 1)} ha wetland (cells at least half in a flood zone) |",
        f"| Tree cover | {fmt(su['tree_today_ha'], 1)} ha | {fmt(su['tree_after_ha'], 1)} ha | Cleared: {fmt(su['tree_cleared_ha'], 1)} ha, by the same rule; it is a rule at 100 m, "
        f"not checked tree by tree: {fmt(su['tree_in_new_cells_ha'], 1)} ha of canopy stand inside the new-home cells and {fmt(su['tree_in_emptied_cells_ha'], 1)} ha inside the emptied cells. "
        "No solar field is sited, all panels are on roofs |",
        f"| Biomass carbon | {fmt(su['biomass_today'])} t C | {fmt(su['biomass_after'])} t C | Today is the toolkit's `check_city`. Lost: {fmt(su['biomass_lost'])} t C on the "
        f"{fmt(su['built_on_open_ha'], 1)} ha of grassland and cropland built on, an upper bound (each cell's biomass spread evenly over its vegetated ground, trees included) |",
        f"| Planted, grows by 2050 | separate from today's comparison | +{fmt(su['planted_ha'], 1)} ha canopy, +{fmt(su['planted_biomass'])} t C | "
        f"Committed [mapped design layer](data/landcarbon/{data['city']}-{data['style']}-planting.geojson), {fmt(su['planted_cells'])} cells. "
        "**Our assumption**, target growth by 2050 requires early planting; no survival or growth model: "
        f"the {fmt(su['reserve_ha'], 1)} ha reserved for trees in the new districts plus 30% canopy on the new parks (3-30-300), none on wetland, at the city's own "
        f"{fmt(su['biomass_per_tree_ha'], 1)} t C per ha of tree cover today. "
        "Source: [Konijnendijk's 3-30-300 rule](https://pmc.ncbi.nlm.nih.gov/articles/PMC9415244/); applying it to park area and filling the reserve are our assumptions. "
        f"Grown, that is {fmt(su['tree_grown_ha'], 1)} ha and {fmt(su['biomass_grown'])} t C; none counted in biomass after above |",
        f"| Rooftop solar potential, today's roofs | {fmt(su['clean_gwh'], 1)} GWh a year, {pct(su['clean_share'])} of today's electricity | Not the plan's generation | Includes today's roofs in flood zones; the plan's dry-roof capacity is in the Smart row above. This is potential, not installed generation |",
        f"| Wind | | {fmt(su['wind_mw'], 1)} MW | Addressed, not built: city median {fmt(su['wind_median_ms'], 2)} m/s at 100 m; {fmt(su['wind_open_ha'], 1)} ha of open ground have "
        f"enough wind and {fmt(su['wind_eligible_ha'], 1)} ha of it pass the ground rules (hazard zones, slope, trees, water) |",
        f"| Soil organic carbon, 0–30 cm — our assumption | {fmt(su['soil_today'])} t C | {fmt(su['soil_after'])} t C "
        f"(change +{fmt(su['soil_change'])} t C) | **Our proxy assumption**, not toolkit output: "
        "[UNCCD 2023, Figure 6 Global](https://www.unccd.int/sites/default/files/2024-01/cric2-SO1-amended.pdf#page=39), "
        "77.7/81.9/98.7/108.6 t C/ha for built-up/park-grass/tree/wetland. "
        f"{fmt(su['sealed_ha'], 1)} ha newly sealed; {fmt(su['unsealed_ha'], 1)} ha unsealed into the park/wetland above. "
        "Class-stock scenario, no attainment date or measured sequestration; no stripping, methane or extra future-canopy soil credit. "
        "Toolkit soil carbon remains unavailable; [full mapping and limits](docs/research/land-carbon.md#soil-carbon-our-sourced-proxy) |",
        "",
        "Land cover per style, rules and limits: [docs/research/land-carbon.md](docs/research/land-carbon.md).",
        "",
        "### Supporting studies", "",
        "Phasing follows the revised plan. Earlier simulations and service studies retain their original population assumptions.", "",
        "| What | Where | Check |",
        "|---|---|---|",
        "| Hazard simulations on Seattle's real layers (flood, cloudburst, grid cut, evacuation, ground) | [docs/research/seattle-simulations.md](docs/research/seattle-simulations.md) | Each with inputs, assumptions and a stated check (water balance, overlap with the toolkit's zone, totals equal to `check_city`) |",
        "| Every hazard scenario on today's city against the new city, one table (floods, cloudburst, evacuation, grid loss) | [data/hazards/seattle/compare.md](data/hazards/seattle/compare.md) | Per row what is toolkit data and what is our model; receipts `seattle.compare.*`. The scored counts stay the zone rows above |",
        f"| Sponge streets, rain courts and basins in the cloudburst district | [docs/research/seattle-sponge-streets.md](docs/research/seattle-sponge-streets.md) | Our fixed two-hour test: {fmt(data['sponge']['control'])} residents in cells over 30 cm with relocation alone, {fmt(data['sponge']['storage'])} with empty finite storage and no infiltration credited; full stores leave {fmt(data['sponge']['full'])}. Dimensions are assumptions, not surveyed capacity; scored exposure unchanged |",
        "| Phasing the unchanged plan, receiving blocks first, then districts by exposure | [docs/research/seattle-phasing.md](docs/research/seattle-phasing.md) | Population conserved at every phase; final hazard rows checked against results/exposure.csv. Construction by 2030 and moves through 2080 are assumed milestones, not a financed programme |",
        "| Presentation review for the revised plan | [Owner review copies and analytical context](data/presentation/seattle-caption-inputs.json) | The pitch scoreboard reads committed results dynamically. Source shots, cameras and film assets are unchanged by this integration; the named owners review the new plan/model payload and labels |",
        "| Response agent (tide gauge, surge forecast, orders) | [response_agent/README.md](response_agent/README.md) | Replayed hour by hour on storms the forecast has not seen |",
        f"| Scored satellite bonus: U-Net on Seattle | [{len(finds)} finds](bonus_model/results/seattle/finds.md), [model card](bonus_model/MODEL_CARD.md) | {built} built, {green} green; [city/footprint/canopy screen](data/bonus/seattle-finds-check.md). Review and class limits below |",
        "| Disaster ML benchmarks | [hazard_ml/README.md](hazard_ml/README.md) | Frozen held-out comparisons per use, negative results included |",
        "",
        "### Bonus: scored Seattle finds (U-Net)", "",
        f"The scored bonus find list is **[the {len(finds)} U-Net finds](bonus_model/results/seattle/finds.md): {built} built, {green} green**. "
        f"One [AI reviewer](bonus_model/README.md#returned-review-ai-reviewer-codex-not-a-human-i42) of the original 69-find list agreed on {outcomes['agree']}, "
        f"was uncertain on {outcomes['uncertain']} ({uncertain}); **zero human reviews** so far "
        "([outside review kit](docs/bonus-review/README.md)). The four uncertain finds are excluded under Felix’s instruction to commit and merge all changes; the original 69-case AI review is preserved.", "",
        "The U-Net predicts green / built / bare / water; only built and green are reported as finds. "
        "Against the brief's buildings / building sites / parks / liveable areas: **built is built-up area, not single buildings; "
        "green includes forest and fields, not only parks; building sites fail (bare IoU 0.025); liveable areas are not covered**.", "",
        "### Land use classifier: our step toward the brief's four named classes, tested on fMoW, not run on Seattle", "",
        f"Separate [ConvNeXt-Tiny crop classifier](bonus_model/landuse/README.md): **{landuse['accuracy']:.1%} accuracy on "
        f"{landuse['samples']} fresh fMoW sites**, using source annotation boxes. Buildings/facilities, construction, parks and residential "
        "(our proxy for liveable areas), plus other. It produces no Seattle finds; target-city validation "
        "[#i52 remains open](docs/issue-board.md#i52--validate-functional-category-inference-on-target-city-imagery-high).", "",
        "**Neither satellite model feeds the plan**. Their outputs serve only the twin map layer, the find list, "
        "[`/satellite.html`](twin/satellite.html) and [`/landuse.html`](twin/landuse.html).", "",
        "### Where the data ends, and what we did about it", "",
        "| Limit | What we did |",
        "|---|---|",
        f"| {exposure_status} | The previous server submission and its sampled sites describe the earlier plan. See the [current shapes](data/shapes/seattle-compact_sponge.geojson). |",
        "| Liquefaction and landslide come from 1 km maps, a 100 m cell inherits a 1 km class | Stated; the stress test counts the next class down |",
        "| Liquefaction is not modelled for part of the city | Residents on unmodelled ground are listed apart in `data/exposure/seattle.csv`, never counted as safe |",
        "| Heat is one 28 km cell | Shown, not counted; cooling demand sized from degree days instead |",
        "| In-place measures (walls, fuel breaks, refuges) change no toolkit map | Described and measured, never subtracted from a hazard row |",
        "",
        "### How to check", "",
        "```bash",
        "make check                    # lint, tests, and the call log: every shown number against its receipt",
        f"uv run python tools/results.py --city {data['city']} --style {data['style']} --write   # rebuild this section and results/",
        "make dev                      # the twin on http://localhost:5273 (Autocity at /, map explorer at /explorer.html)",
        "```", "",
        "- [`results/exposure.csv`](results/exposure.csv): the table above, one row per hazard, with the `call_id` and a receipt key per number",
        f"- [`results/projects.geojson`](results/projects.geojson): the plan as 100 m cells ({', '.join(f'{count:,} {kind}' for kind, count in kinds.items())})",
        "- [`results/numbers.json`](results/numbers.json): every number of this section as `{value, unit, receipt}`; a test compares each with the log",
        "- A receipt key resolves in `data/calls/`: a toolkit call carries the server's `call_id`, an own number carries the step and its source files ([tools/README.md](tools/README.md))",
        "- The twin: [twin/README.md](twin/README.md) ([`twin/index.html`](twin/index.html) Autocity, [`twin/explorer.html`](twin/explorer.html) explorer, [`twin/future.html`](twin/future.html) before/after 3D view). The film: [docs/film-storyboard.md](docs/film-storyboard.md)",
        "",
        "Data: PangeAI toolkit exports (layers and their licences as the server states them: shaking GEM 2023 CC BY-NC-SA, liquefaction ODbL, "
        "buildings and roads ODbL from OpenStreetMap and Overture; several layers are marked \"terms not read\" by PangeAI). "
        "Details in [docs/research/pangeai-mcp.md](docs/research/pangeai-mcp.md).",
        "", END]
    if data.get("building_uses"):
        index = lines.index("### Where the data ends, and what we did about it")
        lines[index:index] = ["| Retained resident-free buildings: stated planning uses | Count / rule |", "|---|---|",
            f"| {fmt(data['building_uses']['unique'])} distinct source footprints touching scored cells/zones | "
            "[Per-hazard/class counts and rules](data/building-uses/seattle-compact_sponge.md), "
            "[per-footprint ledger](data/building-uses/seattle-compact_sponge.csv) and "
            "[mapped school/hospital/port function rules](data/building-uses/seattle-compact_sponge.json). "
            "Planning rules only; original footprint uses, workers and visitors are unmeasured. "
            "No physical-building exposure credit; no school/care relocation completed or destination assigned |", ""]
        lines[index + 4:index + 4] = ["Separate footprint-touch counts retain buildings on cells with after-plan residents: " +
            ", ".join(f"{h} {fmt(v)}" for h, v in data["building_uses"]["resident_cell_touch_excluded"].items()) +
            ". Those buildings are outside the resident-free ledger and receive no nonoccupation label; zero scored grid residents is not a building-occupancy safety claim", ""]
    return "\n".join(lines)


def with_block(readme: str, block: str) -> str:
    if START in readme and END in readme:
        return readme[:readme.index(START)] + block + readme[readme.index(END) + len(END):]
    marker = "\n## Deadlines\n"
    if marker not in readme:
        raise SystemExit("README.md has neither the results markers nor a '## Deadlines' heading to place the block before")
    return readme.replace(marker, "\n" + block + "\n" + marker, 1)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--city", default="seattle")
    parser.add_argument("--style", default="compact_sponge")
    parser.add_argument("--write", action="store_true", help="results/ and the block in README.md")
    args = parser.parse_args(argv)
    data = collect(args.city, args.style, ROOT)
    plan = projects(data, ROOT)
    block = readme_block(data, plan["metadata"]["counts"])
    if not args.write:
        print(block)
        return 0
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    (out / "exposure.csv").write_text(exposure_csv(data))
    (out / "numbers.json").write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
    (out / "projects.geojson").write_text(json.dumps(plan, separators=(",", ":")) + "\n")
    readme = ROOT / "README.md"
    readme.write_text(with_block(readme.read_text(), block))
    print(f"wrote results/exposure.csv ({len(data['hazards'])} rows), results/numbers.json, results/projects.geojson "
          f"({len(plan['features']):,} cells) and the results block of README.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
