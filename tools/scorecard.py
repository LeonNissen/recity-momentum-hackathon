"""Design scorecard (#i51): one table per design across Hazard-proof, Smart, Sustainable and quality of life.

A design is today's city or a re-housing plan of tools/rehousing.py (density cap, zones kept free of new
homes). For each design, on the toolkit's 100 m grids:

  Hazard-proof     residents and built m2 in each worst-case zone (rehousing.py's count, equal to check_city today)
  Smart, power     the energy sizing of tools/energy.py run on the design's population and built surface:
                   cooling demand, rooftop solar, rooftop solar outside the flood zones, battery for a grid cut
  Smart, shade     cooling saved by rooftop panels shading the roof (Dominguez et al. 2011, see the constants)
  Sustainable      built land given back where residents left (parks, wetland), biomass and tree cover
  Quality of life  residents moved; share of residents within 300 m of green and within 500 m of a railway line

Every number is our own model on toolkit data. Constants: tools/scorecard_constants.json and
tools/energy_constants.json, each with its source or the label "assumption".

Run:  uv run python tools/scorecard.py                     # Kōchi: today and the plan at caps 100 to 300
      uv run python tools/scorecard.py --write --log       # data/scorecard/<city>.json and .md, receipts
Method and results: docs/research/scorecard.md
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import citybench  # noqa: E402
import energy  # noqa: E402
import rehousing  # noqa: E402
from rehousing import distance_m  # noqa: E402,F401  (tests import it from here)

CONSTANTS_FILE = Path(__file__).with_name("scorecard_constants.json")
CAPS = (100.0, 150.0, 200.0, 300.0)


def load_constants(path: Path = CONSTANTS_FILE) -> dict:
    return {name: entry["value"] for name, entry in json.loads(path.read_text()).items()}


def share_within(people: np.ndarray, distance: np.ndarray, metres: float) -> float:
    return float(people[distance <= metres].sum() / people.sum()) if people.sum() else 0.0


def roof_shading(usable_roof_m2: float, cooling_gwh: float, c: dict, cop: float) -> dict:
    """Cooling electricity saved because rooftop panels shade the roofs they stand on."""
    thermal_gwh = usable_roof_m2 * c["pv_roof_cooling_saved_kwh_th_per_m2"] / 1e6
    electric_gwh = thermal_gwh / cop
    return {"covered_roof_m2": usable_roof_m2, "thermal_gwh_per_year": thermal_gwh, "electricity_gwh_per_year": electric_gwh,
            "share_of_cooling_electricity": electric_gwh / cooling_gwh if cooling_gwh else None}


def score(design: str, bands: dict, plan: np.ndarray, built_plan: np.ndarray, context: dict, moves: dict | None = None) -> dict:
    """All numbers of one design. plan and built_plan are full grids (NaN outside the city)."""
    inside = context["inside"]
    today = np.where(inside, bands["population"], 0.0)
    built_today = np.where(inside, np.nan_to_num(bands["built_surface"]), 0.0)
    people = np.where(inside, plan, 0.0)
    built = np.where(inside, built_plan, 0.0)
    area_ha = context["area_ha"]

    hazards = {}
    for hazard, band in citybench.ZONE_BANDS.items():
        share = np.where(inside, np.nan_to_num(bands[band]), 0.0)
        hazards[hazard] = {"residents_today": float((share * today).sum()), "residents": float((share * people).sum()),
                           "built_m2_today": float((share * built_today).sum()), "built_m2": float((share * built).sum())}

    design_bands = dict(bands, population=np.where(inside, plan, np.nan), built_surface=np.where(inside, built_plan, np.nan))
    sized = energy.size_city(design_bands, area_ha, context["transform"], context["protected"], context["energy_constants"],
                             context["country"], context["substations"])
    cop = energy.value(context["energy_constants"], "ac_seasonal_cop", context["country"])
    shade = roof_shading(sized["rooftop"]["usable_roof_m2"], sized["demand"]["cooling_electricity_gwh_per_year"],
                         context["constants"], cop)

    freed_m2 = np.maximum(0.0, built_today - built)
    flood = np.maximum(np.nan_to_num(bands["flood_river:in_zone"]), np.nan_to_num(bands["flood_coast"]))
    tree = np.nan_to_num(bands["land_cover:tree cover"])
    c = context["constants"]
    # Green within reach: tree cover today, plus cells where the design frees most of the built land (new parks).
    new_park = inside & (built_today > 0) & (freed_m2 >= c["park_if_built_freed_share"] * built_today)
    green = inside & ((tree >= c["green_cell_tree_share"]) | new_park)
    to_green = distance_m(green, area_ha)
    to_rail = distance_m(context["rail"], area_ha)

    moved = float(np.maximum(0.0, today - people).sum())
    return {
        "design": design,
        "residents": float(people.sum()),
        "moved": moved,
        "mean_move_km": (moves or {}).get("mean_move_km"),
        "share_moved_within_3km": (moves or {}).get("share_moved_within_3km"),
        "hazards": hazards,
        "power": {
            "cooling_electricity_gwh_per_year": sized["demand"]["cooling_electricity_gwh_per_year"],
            "peak_cooling_mw": sized["demand"]["peak_cooling_mw"],
            "rooftop_mwp": sized["rooftop"]["mwp"],
            "rooftop_gwh_per_year": sized["rooftop"]["gwh_per_year"],
            "rooftop_mwp_outside_flood_zones": sized["rooftop"]["mwp_outside_flood_zones"],
            "rooftop_gwh_outside_flood_zones": sized["rooftop"]["gwh_per_year_outside_flood_zones"],
            "clean_over_cooling": sized["balance"]["clean_over_cooling"],
            "battery_mwh_for_cut": sized["storage"].get("energy_mwh"),
            "cooling_served_in_cut_without_battery": sized["storage"].get("served_share_without_battery"),
        },
        "shade": shade,
        "green": {
            "built_land_freed_ha": float(freed_m2.sum() / 10_000),
            "of_it_in_a_flood_zone_ha": float((freed_m2 * flood).sum() / 10_000),
            "new_park_cells": int(new_park.sum()),
            "biomass_mgc": sized["green"]["biomass_after_mgc"],
            "tree_cover_ha": sized["green"]["tree_cover_after_ha"],
        },
        "life": {
            "share_within_300m_of_green": share_within(people, to_green, 300.0),
            "share_within_500m_of_rail": share_within(people, to_rail, 500.0),
        },
    }


def city_context(key: str, root: Path) -> tuple[dict, dict]:
    city = next(c for c in citybench.CITIES if c["key"] == key)
    index = citybench.files_by_call_id(root)
    bands, area_ha, protected, sources, _ = citybench.load_city(city, root, index)
    inputs = rehousing.city_inputs(key, root)
    shapes_ref = (index[city["grids"][0]].get("arguments", {}).get("area") or {}).get("shapes_ref")
    substations = None
    record = energy.feature_file(index, shapes_ref, "substations")
    if record:
        substations = energy.points_of(root / record["files"][0]["path"])
        sources.append(record["files"][0]["path"])
    sources += [s for s in inputs["sources"] if s not in sources]  # the railways rehousing.py read
    rail = inputs["rail_full"]
    context = {"inside": inputs["inside"], "area_ha": area_ha, "transform": inputs["profile"]["transform"],
               "protected": protected, "substations": substations, "rail": rail, "country": energy.COUNTRY[key],
               "energy_constants": energy.load_constants(), "constants": load_constants()}
    return {"bands": bands, "inputs": inputs, "sources": sources, "name": city["name"]}, context


def full(inputs: dict, flat: np.ndarray) -> np.ndarray:
    grid = np.full(inputs["shape"], np.nan)
    grid[inputs["inside"]] = flat
    return grid


def run(key: str, root: Path, caps=CAPS, receive_outside=rehousing.DEFAULT_RECEIVE_OUTSIDE, rules: str = "v2") -> tuple[list[dict], dict]:
    city, context = city_context(key, root)
    bands, inputs = city["bands"], city["inputs"]
    designs = [score("today", bands, bands["population"], np.nan_to_num(bands["built_surface"]), context)]
    for cap in caps:
        result = rehousing.evaluate(inputs, cap, receive_outside, rules)
        plan = result["_plan"]
        built_plan = full(inputs, rehousing.built_after(inputs["today"], plan, inputs["built"], rules))
        designs.append(score(f"cap{cap:.0f}", bands, full(inputs, plan), np.nan_to_num(built_plan), context, result))
    return designs, {"name": city["name"], "sources": city["sources"], "receive_outside": list(receive_outside), "rules": rules}


# --- output ----------------------------------------------------------------------------


def pct(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.0%}"


def change(now: float, before: float) -> str:
    return f"{now:,.0f} ({(now - before) / before:+.0%})" if before else f"{now:,.0f}"


def markdown(designs: list[dict], meta: dict) -> str:
    head = ["Today"] + [f"Plan, cap {d['design'][3:]}/ha" if d["design"].startswith("cap") else d["design"] for d in designs[1:]]
    rows: list[tuple[str, list[str]]] = []
    t = designs[0]
    rows.append(("Residents moved", [f"{d['moved']:,.0f}" for d in designs]))
    rows.append(("Mean move, km (moves inside a 2 km block count 0)",
                 ["n/a" if d["mean_move_km"] is None else f"{d['mean_move_km']:.1f}" for d in designs]))
    rows.append(("Of the movers, within 3 km",
                 ["n/a" if d["share_moved_within_3km"] is None else pct(d["share_moved_within_3km"]) for d in designs]))
    for h in citybench.ZONE_BANDS:
        rows.append((f"Hazard-proof: residents in {h}", [change(d["hazards"][h]["residents"], t["hazards"][h]["residents"]) for d in designs]))
    for h in citybench.ZONE_BANDS:
        rows.append((f"Hazard-proof: built km² in {h}", [f"{d['hazards'][h]['built_m2'] / 1e6:,.1f}" for d in designs]))
    p = lambda k, f="{:,.1f}": [f.format(d["power"][k]) if d["power"][k] is not None else "n/a" for d in designs]  # noqa: E731
    rows += [
        ("Smart: cooling electricity, GWh a year", p("cooling_electricity_gwh_per_year")),
        ("Smart: peak cooling load, MW", p("peak_cooling_mw")),
        ("Smart: rooftop solar, MWp", p("rooftop_mwp")),
        ("Smart: rooftop solar outside both flood zones, MWp", p("rooftop_mwp_outside_flood_zones")),
        ("Smart: battery for a 72 h grid cut, MWh", p("battery_mwh_for_cut", "{:,.0f}")),
        ("Smart: cooling saved by panels shading roofs, GWh a year", [f"{d['shade']['electricity_gwh_per_year']:,.1f}" for d in designs]),
        ("Smart: the same, share of cooling electricity", [pct(d["shade"]["share_of_cooling_electricity"]) for d in designs]),
        ("Sustainable: built land given back, ha", [f"{d['green']['built_land_freed_ha']:,.0f}" for d in designs]),
        ("Sustainable: of it in a flood zone, ha", [f"{d['green']['of_it_in_a_flood_zone_ha']:,.0f}" for d in designs]),
        ("Sustainable: tree cover, ha", [f"{d['green']['tree_cover_ha']:,.0f}" for d in designs]),
        ("Sustainable: biomass, Mg C", [f"{d['green']['biomass_mgc']:,.0f}" for d in designs]),
        ("Life: residents within 300 m of green", [pct(d["life"]["share_within_300m_of_green"]) for d in designs]),
        ("Life: residents within 500 m of a railway line", [pct(d["life"]["share_within_500m_of_rail"]) for d in designs]),
    ]
    lines = [f"# Scorecard: {meta['name']}", "",
             f"Solver rules {meta['rules']}. New homes only outside: {', '.join(meta['receive_outside']) or 'no zone'}. Our own model on toolkit data "
             "(`tools/scorecard.py`); method and limits in `docs/research/scorecard.md`.", "",
             "| | " + " | ".join(head) + " |", "|---|" + "---|" * len(head)]
    lines += [f"| {label} | " + " | ".join(cells) + " |" for label, cells in rows]
    return "\n".join(lines) + "\n"


def own_numbers(key: str, d: dict, rules: str = "v2") -> list[tuple[str, str, str]]:
    base = f"{key}.scorecard.{d['design']}" if rules == "v1" else f"{key}.scorecard.{rules}.{d['design']}"  # v1: #i51's keys
    values = [("moved", d["moved"], "residents"),
              ("cooling_gwh", d["power"]["cooling_electricity_gwh_per_year"], "GWh/a"),
              ("rooftop_mwp", d["power"]["rooftop_mwp"], "MWp"),
              ("rooftop_mwp_outside_flood", d["power"]["rooftop_mwp_outside_flood_zones"], "MWp"),
              ("battery_mwh", d["power"]["battery_mwh_for_cut"], "MWh"),
              ("shade_saved_gwh", d["shade"]["electricity_gwh_per_year"], "GWh/a"),
              ("built_land_freed_ha", d["green"]["built_land_freed_ha"], "ha"),
              ("within_300m_green", d["life"]["share_within_300m_of_green"], "share"),
              ("within_500m_rail", d["life"]["share_within_500m_of_rail"], "share"),
              ("mean_move_km", d["mean_move_km"], "km"),
              ("moved_within_3km", d["share_moved_within_3km"], "share")]
    values += [(f"{h}.residents", v["residents"], "residents") for h, v in d["hazards"].items()]
    return [(f"{base}.{name}", json.dumps(round(v, 4 if unit == "share" else 1)), unit) for name, v, unit in values if v is not None]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--city", default="kochi")
    parser.add_argument("--receive-outside", default=",".join(rehousing.DEFAULT_RECEIVE_OUTSIDE))
    parser.add_argument("--rules", choices=sorted(rehousing.RULES), default="v2")
    parser.add_argument("--style", help="score the shown designer style instead of the bare cap sweep")
    parser.add_argument("--write", action="store_true", help="write data/scorecard/<city>.json and .md")
    parser.add_argument("--log", action="store_true", help="log the numbers as own numbers (calllog)")
    args = parser.parse_args(argv)
    root = citybench.repo_root()
    receive_outside = tuple(h for h in args.receive_outside.split(",") if h)
    if args.style:
        import designer

        cards, _, shared, city, _ = designer.run(args.city, root, [args.style])
        designs = [{k: v for k, v in c.items() if not k.startswith("_")} for c in cards]
        meta = {"name": city["name"], "key": args.city, "rules": args.rules,
                "receive_outside": shared["receive_outside"], "sources": city["sources"] + ["tools/styles.json"]}
    else:
        designs, meta = run(args.city, root, CAPS, receive_outside, args.rules)
    text = markdown(designs, meta)
    print(text)
    if args.write:
        out = root / "data" / "scorecard"
        out.mkdir(parents=True, exist_ok=True)
        stem = f"{args.city}-{args.style}" if args.style else args.city if args.rules == "v1" else f"{args.city}-{args.rules}"
        (out / f"{stem}.json").write_text(json.dumps({**meta, "designs": designs}, indent=1, ensure_ascii=False) + "\n")
        (out / f"{stem}.md").write_text(text)
    if args.log:
        import calllog

        for d in designs:
            calllog.make_own_record(
                root, step=f"tools/scorecard.py rules {args.rules}, design {d['design']} (new homes outside {', '.join(receive_outside) or 'no zone'}): "
                           "rehousing.py plan, energy.py sizing on the plan's population and built surface, roof shading "
                           "and access as in docs/research/scorecard.md",
                sources=meta["sources"] + ["tools/scorecard_constants.json", "tools/energy_constants.json"],
                numbers=own_numbers(args.city, d, args.rules), writer="tools/scorecard.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
