"""Why each measure (#i57): the design rationale of a city's plan, per style, for the README and the film.

For each style of tools/styles.json the plan of tools/designer.py is broken into decisions. Each decision says
what we do and why (principle and source), the criterion it scores, its numbers today, in the plan and, where a
rule makes the difference, **without** that rule (the same plan solved again with the rule switched off), a
caption of at most seven words and a camera position for the film.

Output per city and style:
  docs/design/<city>/<style>.md     for people: the README, the pitch
  data/design/<city>/<style>.json   for the film and the twin; every number is {"value", "unit", "receipt"}
                                    and `make check` verifies each receipt against the call log

Run:  uv run python tools/rationale.py                         # Kōchi, all styles, on the screen
      uv run python tools/rationale.py --write --log           # files and receipts
      uv run python tools/rationale.py --styles compact_sponge
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent))
import citybench  # noqa: E402
import designer  # noqa: E402
import protect  # noqa: E402
import rehousing  # noqa: E402
import stress  # noqa: E402

MAX_CAPTION_WORDS = 7
BENCHMARK = {"garden": "Freiburg's Vauban", "sponge": "London's mid-rise", "compact": "Barcelona's Eixample",
             "compact_sponge": "Barcelona's Eixample"}  # short name of the block type each style copies
# Per counted zone: the words the texts use, and the film caption when that zone is the one most residents leave.
ZONE_WORDS = {
    "flood_river": ("the river flood", "flood", "Homes leave the flood zones", "Nobody sleeps where the river comes"),
    "flood_coast": ("the storm-tide flood", "flood", "Homes leave the flood zones", "Nobody sleeps where the sea comes"),
    "liquefaction": ("liquefiable ground", "soft-ground", "Homes leave the ground that liquefies", "Nobody sleeps on ground that liquefies"),
    "landslide": ("the landslide zone", "landslide", "Homes leave the slopes that slide", "Nobody sleeps under a sliding slope"),
    "wildfire": ("the wildfire edge", "wildfire", "Homes leave the wildfire edge", "Nobody sleeps at the fire's edge"),
}
PRECISION = {"residents": 0, "ha": 1, "km": 2, "share": 4, "MWp": 1, "MWh": 1, "GWh/a": 2, "floors": 0, "m2": 0,
             "cells": 0, "residents/ha": 0}


def number(key: str, value: float | None, unit: str) -> dict | None:
    """A number as the film and the twin read it; the key is its receipt in the call log."""
    if value is None:
        return None
    digits = PRECISION.get(unit, 2)
    v = round(float(value), digits)
    return {"value": int(v) if digits == 0 else v, "unit": unit, "receipt": key}


def biggest_cluster(mask_2d: np.ndarray, weight_2d: np.ndarray, transform) -> dict | None:
    """Centre (lon, lat) of the connected group of cells with the most weight: where the camera should look."""
    labels, count = ndimage.label(mask_2d)
    if count == 0:
        return None
    sums = ndimage.sum(weight_2d, labels, index=np.arange(1, count + 1))
    best = int(np.argmax(sums)) + 1
    rows, cols = np.nonzero(labels == best)
    w = weight_2d[rows, cols]
    w = w if w.sum() > 0 else np.ones_like(w)
    r, c = float((rows * w).sum() / w.sum()), float((cols * w).sum() / w.sum())
    lon, lat = transform * (c + 0.5, r + 0.5)
    return {"lon": round(lon, 5), "lat": round(lat, 5), "cells": int(len(rows)), "weight": round(float(sums[best - 1]), 1)}


def counterfactuals(inputs: dict, style: dict, shared: dict) -> dict:
    """The style's plan solved again with one rule switched off at a time."""
    cap = style["cap"]
    settings = designer.plan_settings(style, shared, inputs)
    run = lambda **kw: rehousing.evaluate(inputs, cap, **{"rules": "v2", **settings, **kw})  # noqa: E731
    no_rail, no_built, no_edge = run(rules="v2_no_rail"), run(rules="v2_no_built"), run(edge_m=None)
    no_flood = run(receive_outside=(), empty_hazard_zones=False)

    def largest_built_rise(r):
        return max(v["built_m2_plan"] - v["built_m2_today"] for v in r["hazards"].values())

    return {
        "rail_share_without_rail_rule": no_rail["near_rail_plan"] / inputs["today"].sum(),
        "built_rise_without_built_rule_m2": max(0.0, largest_built_rise(no_built)),
        "far_cells_without_edge_rule": no_edge["receiving_cells_over_300m_from_town"],
        "arrived_in_flood_without_flood_rule": no_flood["arrived_in_flood_zone"],
        "river_flood_without_flood_rule": no_flood["hazards"]["flood_river"]["residents_plan"],
    }


def decisions(city_key: str, name: str, card: dict, today: dict, style: dict, shared: dict, plan_result: dict,
              cf: dict, inputs: dict, stay_today: dict, stay: dict, tiers: dict | None = None) -> list[dict]:
    """The decisions of one style's plan, in the order the film tells them."""
    k = f"{city_key}.why.{name}"
    st = card["style"]
    tr = inputs["profile"]["transform"]
    shape, inside = inputs["shape"], inputs["inside"]

    def grid(flat):
        g = np.zeros(shape)
        g[inside] = flat
        return g

    h = card["hazards"]
    left = {z: v["residents_today"] - v["residents"] for z, v in h.items()}  # residents who leave each zone
    lead = max(left, key=left.get)  # the zone most residents leave: it names the first decision and sets its camera
    lead_words, lead_short, lead_title, lead_caption = ZONE_WORDS[lead]
    flood = np.maximum(inputs["shares"]["flood_river"], inputs["shares"]["flood_coast"])
    lead_share = flood if lead_short == "flood" else inputs["shares"][lead]
    emptied_lead = grid(card["_emptied"] & (lead_share >= 0.5)) > 0
    camera_empty = biggest_cluster(emptied_lead, grid(inputs["today"]), tr)
    camera_new = biggest_cluster(grid(card["_grown"]) > 0, grid(card["_plan"]), tr)
    camera_rail = biggest_cluster(grid(card["_grown"] & inputs["near_rail"]) > 0, grid(card["_plan"]), tr)
    pop = inputs["today"].sum()
    out = []

    def add(did, title, criterion, what, why, sources, caption, numbers, camera=None, honest=None):
        out.append({"id": did, "title": title, "criterion": criterion, "what": what, "why": why, "sources": sources,
                    "caption": caption, "numbers": [n for n in numbers if n["today"] or n["plan"] or n["without"]],
                    "camera": camera, "honest": honest})

    def row(metric, label, unit, t=None, p=None, w=None, without_label=None):
        return {"metric": metric, "label": label, "without_label": without_label,
                "today": number(f"{k}.{metric}.today", t, unit), "plan": number(f"{k}.{metric}.plan", p, unit),
                "without": number(f"{k}.{metric}.without", w, unit)}

    leaving = [ZONE_WORDS[z][0] for z in sorted(left, key=left.get, reverse=True) if left[z] >= 0.5]
    add("leave_floods", lead_title, "Hazard-proof",
        f"{card['moved']:,.0f} residents move out of the worst-case zones ({', '.join(leaving)}) to dry, firm ground inside the city.",
        "The score counts people and buildings in each worst-case zone, hazard by hazard, against today. Moving homes is the "
        "only measure the toolkit's maps count: a wall does not change the flood map. Christchurch did the same after 2011.",
        ["docs/challenge-brief.md (Scoring)", "docs/research/city-adaptation.md (Christchurch)", "docs/research/rehousing-solver.md"],
        lead_caption,
        [row("flood_river", "Residents in the 1-in-500-year river flood", "residents", h["flood_river"]["residents_today"], h["flood_river"]["residents"]),
         row("flood_coast", "Residents in the 2100 storm-tide flood", "residents", h["flood_coast"]["residents_today"], h["flood_coast"]["residents"]),
         row("liquefaction", "Residents on liquefiable ground", "residents", h["liquefaction"]["residents_today"], h["liquefaction"]["residents"]),
         row("landslide", "Residents in the landslide zone", "residents", h["landslide"]["residents_today"], h["landslide"]["residents"]),
         row("moved", "Residents who move", "residents", None, card["moved"])],
        camera={**camera_empty, "look_at": f"the largest emptied {lead_short} district"} if camera_empty else None)

    use = style["freed_land_becomes"]
    mostly_flood = st["freed_built_ha_in_flood_zone"] >= 0.5 * st["freed_built_ha"]
    use_there = use if lead_short == "flood" else style["freed_dry_land_becomes"]
    emptied_title = f"Where the water came, now {use}" if mostly_flood else f"Where homes stood, now {use_there}"
    add("emptied_land", emptied_title, "Sustainable, Flair",
        f"{st['freed_built_ha']:,.0f} ha of built land are given back, {st['freed_built_ha_in_flood_zone']:,.0f} ha of it in a flood zone; "
        f"flood land becomes {use}, dry land {style['freed_dry_land_becomes']}.",
        "Land the water will reach is better as wetland or park that can flood than as homes: Rotterdam's water squares, "
        "Copenhagen's cloudburst parks, Nijmegen's room for the river, Christchurch's river corridor. It brings green within "
        "reach of most residents, and in the worst case the water fills it while the homes stay dry.",
        ["docs/research/city-adaptation.md (precedents)", "docs/research/city-design-principles.md (S7, 3-30-300)"],
        f"Where water came, now {use}" if mostly_flood else emptied_title,
        [row("freed_ha", "Built land given back", "ha", None, st["freed_built_ha"]),
         row("freed_in_flood_ha", "Of it in a flood zone", "ha", None, st["freed_built_ha_in_flood_zone"]),
         row("green_300m", "Residents within 300 m of green", "share", today["life"]["share_within_300m_of_green"], card["life"]["share_within_300m_of_green"])],
        camera={**camera_empty, "look_at": f"the same district as {use_there}, with the worst-case {lead_short} zone switched on"} if camera_empty else None,
        honest="New parks count as green by our own rule (a cell that loses half its buildings); trees kept inside new blocks do not count.")

    table = shared["measures"]
    by_measure = {e["measure"]: e for e in table["by_hazard"].values()}
    placed = [m for m in st["measures"] if m["measure"] in by_measure and m["freed_built_ha"] >= 0.05]
    if placed:
        top = placed[0]
        add("measures", f"Each emptied zone gets its own cure: {top['measure']} first", "Sustainable, Flair",
            "Emptied land is not one park. Each cell gets the measure of the hazard it was emptied for: "
            + "; ".join(f"{m['freed_built_ha']:,.0f} ha {m['measure']}" for m in placed) + ".",
            "A measure that fits the ground does work a lawn does not: a marsh takes the storm tide and its waves, a pond chain "
            "holds the river's flood, open canals keep groundwater down in old fill, roots hold a slope, low watered planting "
            "stops a fire short of the homes. The placement follows Anna Hinge's Marina thesis and the lessons of 24 cities.",
            sorted({s.strip() for m in placed for s in by_measure[m["measure"]]["source"].split(";")}),
            f"{top['freed_built_ha']:,.0f} ha become {top['measure']}",
            [row(f"measure_{m['measure'].replace(' ', '_')}_ha", f"Built land that becomes {m['measure']}", "ha", None, m["freed_built_ha"])
             for m in placed],
            camera={**camera_empty, "look_at": f"the emptied {lead_short} district, drawn as its measure"} if camera_empty else None,
            honest="The measure follows the hazard with the largest share in the 100 m cell, a rule of ours. The thesis places canals and "
                   "ponds by groundwater depth; the toolkit has no groundwater layer, so liquefiable ground stands in for it. No hazard "
                   "row changes with the measure: the toolkit's maps do not count a marsh or a forest.")

    add("grow_from_town", "New homes grow from the old town", "Flair (quality of life)",
        f"Every new block lies within {shared['edge_m']:.0f} m of today's town; residents move {card['mean_move_km']:.1f} km on average, "
        f"{card['share_moved_within_3km']:.0%} of them within 3 km.",
        "Relocation works when it is short and in groups: neighbours stay neighbours, schools and work stay in reach. A new "
        "district far from today's town would be a commute and a loss of community. The solver minimises resident-kilometres.",
        ["docs/research/rehousing-verification.md (rules 1 and 2: move short, relocate as groups)"],
        "New homes grow from the old town",
        [row("far_cells", "New-home cells more than 300 m from today's town", "cells", None,
             plan_result["receiving_cells_over_300m_from_town"], cf["far_cells_without_edge_rule"], "without the edge rule"),
         row("mean_move_km", "Mean move", "km", None, card["mean_move_km"]),
         row("within_3km", "Movers who stay within 3 km", "share", None, card["share_moved_within_3km"])],
        camera={**camera_new, "look_at": "the largest new district, at the edge of the old town"} if camera_new else None,
        honest="Moves inside one 2 km block count 0 km, so the mean is a floor.")

    rail_today = today["life"]["share_within_500m_of_rail"]
    add("rail", "Rail access keeps its city-wide share", "Smart (transit where people live)",
        "The share of residents within 500 m of a railway line does not fall.",
        "The brief asks for transit where people actually live. Without this rule the solver is free to put new homes "
        "away from the lines, and fewer people could reach a train on foot.",
        ["docs/challenge-brief.md (Smart)", "docs/research/scorecard.md"],
        "Rail access keeps its city-wide share",
        [row("rail_500m", "Residents within 500 m of a railway line", "share", rail_today, card["life"]["share_within_500m_of_rail"],
             cf["rail_share_without_rail_rule"], "without the rail rule")],
        camera={**camera_rail, "look_at": "new blocks along the railway"} if camera_rail else None,
        honest="Railway lines, not stations: the toolkit has no stations.")

    add("blocks", f"{st['floors_median']:.0f} storeys, like {BENCHMARK.get(name, style['title'])}", "Flair",
        f"New blocks of {st['floors_median']:.0f} storeys (limit {style['max_floors']}) at up to {style['cap']:.0f} residents per hectare "
        f"on {st['receiving_ha']:,.0f} ha.",
        "Admired cities house many people in mid-rise blocks, not towers: Barcelona's Eixample and Paris reach 20,000 to 40,000 "
        "people per km² with 6 to 8 storeys, Freiburg's Vauban about 130 per hectare in four. Dense enough to fit everyone on "
        "safe ground at the edge of today's town, low enough to stay a street.",
        ["docs/research/city-design-principles.md (R1, density benchmarks)"] + style["sources"],
        f"{st['floors_median']:.0f} storeys, like {BENCHMARK.get(name, style['title'])}",
        [row("floors", "Storeys of the new blocks (median)", "floors", None, st["floors_median"]),
         row("density_cap", "Residents per hectare of new homes ground, at most", "residents/ha", None, style["cap"]),
         row("new_ground_ha", "New homes ground", "ha", None, st["receiving_ha"])],
        camera={**camera_new, "look_at": "the new blocks rising"} if camera_new else None,
        honest=f"Heights are per 100 m cell, from {st['floor_m2_per_person']:g} m² of floor per person (an assumption) "
               "and the style's site coverage.")

    pw, tw = card["power"], today["power"]
    add("roofs", "Roofs that power and cool homes", "Smart (power), Sustainable",
        f"Solar on the usable roofs; {pw['rooftop_mwp_outside_flood_zones']:,.0f} MWp of it on roofs outside both flood zones, "
        f"and a battery that keeps cooling on through a 72-hour grid cut.",
        "The grid must be sized for the hottest projected cooling demand. Roofs on dry ground keep producing when the flood "
        "comes. Battery size depends on the roofs retained and where cooling demand moves; a redesign can need more storage. Panels also "
        "shade the roofs they stand on, which cuts the heat coming in.",
        ["docs/research/energy-sizing.md", "docs/research/scorecard.md (roof shading, Dominguez et al. 2011)"],
        "Roofs that power and cool homes",
        [row("dry_rooftop_mwp", "Rooftop solar outside both flood zones", "MWp", tw["rooftop_mwp_outside_flood_zones"], pw["rooftop_mwp_outside_flood_zones"]),
         row("battery_mwh", "Battery for a 72 h grid cut", "MWh", tw["battery_mwh_for_cut"], pw["battery_mwh_for_cut"]),
         row("shade_gwh", "Cooling saved because panels shade roofs, a year", "GWh/a", today["shade"]["electricity_gwh_per_year"], card["shade"]["electricity_gwh_per_year"])],
        camera={**camera_new, "look_at": "roofs of the new blocks"} if camera_new else None,
        honest="The shading figure is one measured building in San Diego (5.91 kWh per m² of roof a year); the authors say it may not be generally applicable.")

    largest = max(max(v["residents"] - today["hazards"][hz]["residents"], v["built_m2"] - today["hazards"][hz]["built_m2"])
                  for hz, v in card["hazards"].items())
    checked = citybench.repo_root() / "data" / "server-check" / f"{city_key}-{name}.json"
    server = json.loads(checked.read_text()) if checked.exists() else None
    add("no_new_danger", "No one moved into new danger", "Hazard-proof",
        "No hazard row rises against today, for residents or for buildings, and no new home stands in a flood zone.",
        "Moving people out of one zone into another is not an improvement: the score compares each hazard on its own, and "
        "PangeAI's agent said a move into another zone \"should not count as full improvement\". The flood rule keeps new "
        "homes out of flood cells that are free of the other hazards.",
        ["docs/challenge-brief.md (hazard by hazard)", "docs/research/pangeai-mcp-playground.md (no transfer)",
         "docs/research/rehousing-solver.md (the 8 m flood found by read_sites)"]
        + ([f"docs/design/{city_key}/server-check.md (the toolkit's `read_sites` on {server['cells_checked']} new-home cells of "
            f"this style: {server['cells_in_any_zone']} in a flood, landslide, liquefaction or wildfire zone)"] if server else []),
        "No one moved into new danger",
        [row("largest_rise", "Largest rise of any hazard row, residents or built m²", "m2", None, max(0.0, largest),
             cf["built_rise_without_built_rule_m2"], "built m² rise without the buildings rule"),
         row("arrived_in_flood", "New residents arriving in a flood zone", "residents", None, plan_result["arrived_in_flood_zone"],
             cf["arrived_in_flood_without_flood_rule"], "without the flood rule")],
        honest=(f"The rows above are our own model on exported grids. The server itself was asked for {server['cells_checked']} "
                f"new-home cells (the largest and a seeded random draw), not for all of them: docs/design/{city_key}/server-check.md."
                + (" Limits the server named: " + "; ".join(server["limits"]).replace("`", "") + "." if server["limits"] else ""))
        if server else None)

    if tiers:  # tools/stress.py: the plan counted one tier beyond each counted zone
        edge = tiers["flood_margin"]["arriving"] + tiers["wildfire_margin"]["arriving"]
        dry = edge < 0.5
        add("stress", "Still safe one step beyond the worst case" if dry else "One step beyond: where the plan is thin",
            "Hazard-proof (limits count toward proof)",
            ("No new home stands within 100 m of a flood or wildfire zone." if dry else
             f"{tiers['flood_margin']['arriving']:,.0f} arriving residents live within 100 m of the flood edge and "
             f"{tiers['wildfire_margin']['arriving']:,.0f} within 100 m of the wildfire edge; a margin rule "
             "(`margin_cells` in tools/styles.json) takes both to 0.")
            + f" One class lower on the liquefaction and landslide maps, {tiers['liquefaction_lower']['arriving']:,.0f} and "
              f"{tiers['landslide_lower']['arriving']:,.0f} of the arriving residents are on that ground.",
            "The worst case is a line on a 100 m grid, and the next flood can be larger than the map. A design that holds one "
            "tier beyond its worst case is robust; where it does not, saying so is part of the proof. The next class down of "
            "the liquefaction and landslide maps covers most of the city, so no plan inside the boundary avoids it.",
            ["docs/design/README.md (stress test, tools/stress.py)", "docs/research/pangeai-mcp.md (how each zone is drawn)"],
            "Still dry at the next level" if dry else "Next: a margin around the water",
            [row("stress_flood_margin", "Arriving residents within 100 m of the flood edge", "residents", None, tiers["flood_margin"]["arriving"]),
             row("stress_wildfire_margin", "Arriving residents within 100 m of the wildfire edge", "residents", None, tiers["wildfire_margin"]["arriving"]),
             row("stress_flood_margin_all", "All residents within 100 m of the flood edge", "residents",
                 tiers["flood_margin"]["residents_today"], tiers["flood_margin"]["residents_plan"]),
             row("stress_liquefaction_lower", "Residents on liquefiable ground, one class lower", "residents",
                 tiers["liquefaction_lower"]["residents_today"], tiers["liquefaction_lower"]["residents_plan"]),
             row("stress_landslide_lower", "Residents in the landslide zone, one class lower", "residents",
                 tiers["landslide_lower"]["residents_today"], tiers["landslide_lower"]["residents_plan"])],
            honest="The tiers are our own widening of the toolkit's zones (one cell; one class), not a second hazard map.")

    if style["green_reserve"] > 0:
        add("trees_kept", f"{style['green_reserve']:.0%} of new ground reserved for trees", "Sustainable, Flair (quality of life)",
            f"{st['trees_kept_on_new_ground_ha']:,.0f} ha of buildable ground inside the new districts are reserved for trees; this is an allocation, not measured existing canopy.",
            "Shade where the heat lands, and green on the doorstep: the 3-30-300 rule asks for 30% canopy in every district.",
            ["docs/research/city-design-principles.md (S7)"],
            f"{style['green_reserve']:.0%} of new ground reserved for trees",
            [row("trees_ha", "Ground reserved for trees inside new districts", "ha", None, st["trees_kept_on_new_ground_ha"])])

    staying = [f"{ZONE_WORDS[z][0]} {v['residents']:,.0f}" for z, v in h.items()
               if v["residents_today"] > 0 and v["residents"] >= 0.01 * v["residents_today"]]
    wildfire_stays = h["wildfire"]["residents_today"] > 0 and h["wildfire"]["residents"] >= 0.9 * h["wildfire"]["residents_today"]
    kept_file = citybench.repo_root() / "data" / "heritage" / f"{city_key}.json"
    kept = json.loads(kept_file.read_text())["styles"].get(name) if kept_file.exists() else None
    if kept:
        measures = json.loads(kept_file.read_text())["measures"]
        count = {m: sum(1 for v in measures.values() if v["measure"] == m) for m in ("keep", "keep and retrofit", "raise")}
        zl, zq, zf = kept["zones"]["landslide"], kept["zones"]["liquefaction"], kept["zones"]["flood_river"]
        add("heritage", "Historic districts stay standing", "Flair (identity), Hazard-proof (named cost)",
            f"The buildings of {len(measures)} historic districts stay and no new blocks are added there. Of the "
            f"{kept['residents_held']:,.0f} people who live in them, {kept.get('residents_moved_out', 0.0):,.0f} live in a worst-case zone "
            f"and move to safe ground like everyone else; vacated buildings in scored zones become nonoccupied preservation assets "
            f"under the #i134 planning rule, pending site assessment; no regular work, shop or public occupancy is authorised. {count['keep']} "
            f"districts stay as they are, {count['keep and retrofit']} are kept and retrofitted, {count['raise']} get raised entrances "
            "and ground floors.",
            "A city that demolishes its market and its oldest square to lower a count has lost what it was protecting. The zones that "
            "take in these districts come from 1 km maps, too coarse to condemn a district. So the people leave the zone and the "
            "buildings are kept, transformed or raised, case by case; their built m² stays in the hazard rows, and we say so.",
            [f"docs/design/{city_key}/heritage.md (districts, source, measure per district)",
             "docs/research/sea-the-change-thesis.md (RQ2: move, transform, raise)", "docs/research/city-lessons.md"],
            "The old city stays standing",
            [row("heritage_cells_emptied", "Cells of historic districts whose buildings the plan removes", "cells", None, kept["cells_emptied"],
                 kept["cells_emptied_without_rule"], "without the heritage rule"),
             row("heritage_landslide", "Residents in the landslide zone", "residents", h["landslide"]["residents_today"],
                 zl["residents"], zl["residents_without_rule"], "without the heritage rule"),
             row("heritage_liquefaction", "Residents on liquefiable ground", "residents", h["liquefaction"]["residents_today"],
                 zq["residents"], zq["residents_without_rule"], "without the heritage rule"),
             row("heritage_flood_river", "Residents in the river flood zone", "residents", h["flood_river"]["residents_today"],
                 zf["residents"], zf["residents_without_rule"], "without the heritage rule"),
             row("heritage_built_landslide", "Built m² in the landslide zone", "m2", zl.get("built_m2_today"),
                 zl.get("built_m2"), zl.get("built_m2_without_rule"), "without the heritage rule"),
             row("heritage_built_liquefaction", "Built m² on liquefiable ground", "m2", zq.get("built_m2_today"),
                 zq.get("built_m2"), zq.get("built_m2_without_rule"), "without the heritage rule")],
            honest="The rule costs building reduction: the districts' built m² stays in the zones and counts in the buildings rows. "
                   "That the emptied homes become workplaces, shops and culture is our assumption; the toolkit counts residents at "
                   "home, so people at work there are not in any row. Retrofit and raised entrances do not change the toolkit's maps. "
                   "The measure per district is a first sorting by zone, not a survey of buildings; a cell is in a district when the "
                   "district covers 20% of it.")

    held, held_today, ring = stay["reach"]["any_ground_zone"], stay_today["reach"]["any_ground_zone"], stay["wildfire"]
    worst = max((z for z in protect.GROUND_ZONES if stay["reach"][z]["residents"] >= 1), key=lambda z: stay["reach"][z]["residents"],
                default=None)
    if held["residents"] >= 1:
        near = held["share_within_reach"]
        add("protect_stay", "Those who stay: safe ground in reach", "Hazard-proof (in place), Smart (shelter siting)",
            f"{held['residents']:,.0f} residents still live in a flood, landslide or liquefaction zone (largest group: "
            f"{ZONE_WORDS[worst][0]}). {near:.0%} of them are within {stay['refuge_m']:.0f} m of ground outside all four zones"
            + (f"; the farthest settled cell in {ZONE_WORDS[worst][0]} is {stay['reach'][worst]['farthest_m']:,.0f} m away. " if worst else ". ")
            + (f"At the wildfire edge, a fuel break and defensible space along {ring['ring_ha']:,.0f} ha of wild vegetation stand "
               f"beside {ring['residents_beside_ring']:,.0f} of the {ring['residents']:,.0f} residents left in that zone."
               if ring["residents"] >= 100 else ""),
            "A plan that cannot move everyone owes the rest a way out: a marked route to firm, dry ground they can walk in minutes, "
            "and a refuge building where that ground is too far. In Tōhoku 2011 the mean evacuation walk was about 450 m. "
            "Wildfire is answered where houses meet vegetation, by clearing fuel next to them.",
            ["docs/research/city-design-principles.md (shelters: walk to safety in time, Tōhoku 450 m)",
             "docs/research/city-safe-ground.md (wildfire answered in place)", "tools/protect.py (the measure)"],
            f"Safe ground within {stay['refuge_m']:.0f} m for {near:.0%}" if near >= 0.9
            else f"{1 - near:.0%} still need a refuge nearby",
            [row("stay_ground", "Residents in a flood, landslide or liquefaction zone", "residents", held_today["residents"], held["residents"]),
             row("stay_in_reach", f"Of them within {stay['refuge_m']:.0f} m of ground outside the four zones", "share",
                 held_today["share_within_reach"], near),
             row("fire_ring_ha", "Wild vegetation touching settled wildfire-zone cells", "ha", stay_today["wildfire"]["ring_ha"], ring["ring_ha"]),
             row("fire_beside_ring", "Wildfire-zone residents beside that ring", "residents",
                 stay_today["wildfire"]["residents_beside_ring"], ring["residents_beside_ring"])],
            honest="The toolkit's maps do not count in-place measures: none of this changes a hazard row. Distances are straight lines "
                   "between 100 m cell centres, a floor of the walk; a refuge here is any land cell outside the four zones, not a "
                   "sited shelter (#i17). Residents are counted in the zone covering most of their cell, a floor of the union. "
                   "The 400 m reach is the ticket's choice and the one-cell ring is ours; a real fuel break is narrower than 100 m.")

    else:
        add("protect_stay", "No residents remain in the scored ground zones", "Hazard-proof, Smart (shelter siting)",
            "The revised plan clears residents from all scored ground-zone cells. Shelter coverage remains a city-wide "
            "planning service; a ratio per residual-zone resident is not applicable when that cohort is empty.",
            "Felix's 6 December 01:20 PT decision removes the optimiser concession in the shown Seattle plan.",
            ["docs/decisions.md", "tools/protect.py"], "Nobody remains in scored zones",
            [row("stay_ground", "Residents in a flood, landslide or liquefaction zone", "residents", held_today["residents"], 0.),
             row("stay_in_reach", "Of them within reach of safe ground (undefined for empty cohort)", "share",
                 held_today["share_within_reach"], None),
             row("fire_ring_ha", "Wild vegetation touching settled wildfire-zone cells", "ha", stay_today["wildfire"]["ring_ha"], ring["ring_ha"]),
             row("fire_beside_ring", "Wildfire-zone residents beside that ring", "residents",
                 stay_today["wildfire"]["residents_beside_ring"], ring["residents_beside_ring"])])

    if shared.get("receiving_classes") == ["built-up"]:
        add("built_up_only", "Rebuild built-up land and keep open land unbuilt", "Sustainable, Hazard-proof",
            "Receiving ground uses only the built-up share of each cell. Grassland, cropland, bare ground, trees, water "
            "and wetland are not offered. Mixed cells keep those shares. The shown compact sponge solve uses zero "
            "tolerance; eight floors, reserve, heritage, rail, town-edge and hazard margins remain in force.",
            "Felix's 6 December 01:20 PT decision keeps grassland unbuilt and eliminates scored residual residents.",
            ["docs/decisions.md", "tools/styles.json", "tools/landcarbon.py"], "Homes on already built-up ground",
            [row("receiving_open_ground", "Open hectares offered for receiving homes", "ha", None, 0.)],
            honest="This allocates land-cover shares at 100 m, not surveyed footprints. No construction-carbon "
                   "claim follows. The solver minimises movers then district travel; it does not prove minimum parcels or dollars.")

    remaining = ("Every cell touching a scored zone has zero planned residents. " if style.get("empty_hazard_zones") else
                 f"Residents who stay in a zone: {'; '.join(staying) or 'under 1% of today in every zone'}. ")
    add("not_solved", "What the plan does not solve", "Hazard-proof (limits count toward proof)",
        remaining + "Heat is one 28 km cell for the whole city.",
        ("Liquefaction and landslide inherit 1 km classes. Exposure outside mapped areas is uncertain. "
         if style.get("empty_hazard_zones") else
         "The ground outside the floods is almost all wildland edge, so no move leaves the wildfire zone; it has to be answered in place "
         "(fuel breaks, building rules), which the toolkit does not count. " if wildfire_stays else
         ("The shown Seattle revision uses zero tolerance and requires zero scored-zone residents; no optimiser "
          "concession is claimed as safety. " if style.get("tolerance") == 0 else
          "A cell partly in a zone can keep residents, and this comparison style may give up 1% of its gain to move fewer people. ")
         + "Liquefaction and landslide come from 1 km maps: a 100 m cell inherits a 1 km class. ")
        + "The brief says naming where the data ends counts toward proof.",
        ["docs/research/city-safe-ground.md", "docs/research/rehousing-solver.md (Limits)", "docs/challenge-brief.md (limits)"],
        "Wildfire: still to answer in place" if wildfire_stays else "Where our maps end",
        [row("wildfire", "Residents in the wildfire zone", "residents", h["wildfire"]["residents_today"], h["wildfire"]["residents"])])
    for d in out:
        words = len(d["caption"].split())
        if words > MAX_CAPTION_WORDS:
            raise ValueError(f"caption of '{d['id']}' has {words} words: {d['caption']}")
    del pop
    return out


def markdown(city: str, name: str, style: dict, items: list[dict]) -> str:
    def fmt(n):
        if n is None:
            return ""
        v, u = n["value"], n["unit"]
        if u == "share":
            return f"{v:.0%}"
        u = {"m2": "m²", "residents/ha": "per ha"}.get(u, u)
        return f"{v:,.0f} {u}" if isinstance(v, int) or abs(v) >= 100 else f"{v:,.1f} {u}"

    lines = [f"# Why this plan: {city}, {style['title']}", "",
             f"Generated by `tools/rationale.py` from the plan of `tools/designer.py` (style `{name}` of `tools/styles.json`). "
             "Every number is our own model on toolkit data; its receipt key is in the JSON next to this file "
             f"(`data/design/{city_slug(city)}/{name}.json`) and `make check` verifies it. **Without** = the same plan solved again "
             "with that one rule switched off.", "",
             f"_{style['idea']}_", "", "| # | Caption for the film | Scores |", "|---|---|---|"]
    lines += [f"| {i} | {d['caption']} | {d['criterion']} |" for i, d in enumerate(items, 1)]
    for i, d in enumerate(items, 1):
        lines += ["", f"## {i}. {d['title']}", "", f"**What.** {d['what']}", "", f"**Why.** {d['why']}", ""]
        if d["numbers"]:
            lines += ["| | Today | Plan | Without the rule |", "|---|---|---|---|"]
            for n in d["numbers"]:
                lines.append(f"| {n['label']} | {fmt(n['today'])} | {fmt(n['plan'])} | {fmt(n['without'])} |")
            lines.append("")
        if d["camera"]:
            lines.append(f"**Film.** Caption \"{d['caption']}\"; camera on {d['camera']['look_at']} at "
                         f"{d['camera']['lat']}, {d['camera']['lon']}.")
        else:
            lines.append(f"**Film.** Caption \"{d['caption']}\" on a title card.")
        if d["honest"]:
            lines += ["", f"**Limit.** {d['honest']}"]
        lines += ["", "Sources: " + "; ".join(d["sources"])]
    return "\n".join(line.rstrip() for line in lines) + "\n"


def city_slug(name: str) -> str:
    return next((c["key"] for c in citybench.CITIES if c["name"] == name), name.lower())


def own_numbers(items: list[dict]) -> list[tuple[str, str, str]]:
    out = []
    for d in items:
        for n in d["numbers"]:
            for which in ("today", "plan", "without"):
                if n[which]:
                    out.append((n[which]["receipt"], json.dumps(n[which]["value"]), n[which]["unit"]))
            if n["plan"] is None and n["today"] and "undefined for empty cohort" in n["label"]:
                out.append((n["today"]["receipt"].removesuffix(".today") + ".plan", "null", n["today"]["unit"]))
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--city", default="kochi")
    parser.add_argument("--styles", default="", help="comma-separated style names; default all")
    parser.add_argument("--write", action="store_true", help="docs/design/<city>/<style>.md and data/design/<city>/<style>.json")
    parser.add_argument("--log", action="store_true", help="log every number as an own number (calllog)")
    args = parser.parse_args(argv)
    root = citybench.repo_root()
    names = [s for s in args.styles.split(",") if s] or None
    cards, styles, shared, city, context = designer.run(args.city, root, names)
    inputs = city["inputs"]
    wild = protect.wild_share(inputs, root)
    stay_today = protect.measure(inputs, inputs["today"], wild)
    for card in cards[1:]:
        name, style = card["design"], styles[card["design"]]
        plan_result = rehousing.evaluate(inputs, style["cap"], rules="v2", **designer.plan_settings(style, shared, inputs))
        cf = counterfactuals(inputs, style, shared)
        tiers = stress.check(inputs["today"], card["_plan"], stress.tier_shares(city["bands"], inputs["inside"]))
        items = decisions(args.city, name, card, cards[0], style, shared, plan_result, cf, inputs, stay_today,
                          protect.measure(inputs, card["_plan"], wild), tiers)
        text = markdown(city["name"], name, style, items)
        print(text if names else f"{style['title']}: {len(items)} decisions")
        if args.write:
            doc = root / "docs" / "design" / args.city / f"{name}.md"
            data = root / "data" / "design" / args.city / f"{name}.json"
            doc.parent.mkdir(parents=True, exist_ok=True)
            data.parent.mkdir(parents=True, exist_ok=True)
            doc.write_text(text)
            data.write_text(json.dumps({"city": city["name"], "style": name, "title": style["title"], "idea": style["idea"],
                                        "doc": str(doc.relative_to(root)), "decisions": items}, indent=1, ensure_ascii=False) + "\n")
        if args.log:
            import calllog

            calllog.make_own_record(
                root, step=f"tools/rationale.py style {name}: designer.py plan, scorecard numbers, and counterfactual plans "
                           "with one rule switched off each (rail, buildings, edge, flood); tools/protect.py for refuge reach and the wildfire ring",
                sources=city["sources"] + ["tools/styles.json", "tools/scorecard_constants.json", "tools/energy_constants.json"],
                numbers=own_numbers(items), writer="tools/rationale.py")
    if args.write:
        print(f"wrote docs/design/{args.city}/ and data/design/{args.city}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
