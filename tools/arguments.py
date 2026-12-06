"""Derived numbers behind the README's grader guide (#i215): each one a formula over already-receipted inputs.

    uv run python tools/arguments.py                  # print the numbers
    uv run python tools/arguments.py --write --log    # data/arguments/seattle-compact_sponge.json and an own record

Every output carries its formula and the receipt keys of its inputs, so a reviewer can redo the arithmetic.
Nothing here changes the plan or a scored count; these are arguments, not new measurements. Standard library only.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import calllog

ROOT = Path(__file__).resolve().parent.parent
CITY, STYLE = "seattle", "compact_sponge"
NUMBERS = "results/numbers.json"
ENERGY = "data/energy/seattle.json"
PHASING = "data/phasing/seattle.json"
OUT = f"data/arguments/{CITY}-{STYLE}.json"
PREFIX = f"{CITY}.arguments.{STYLE}"


def flat(numbers: dict) -> dict[str, dict]:
    """Receipt key -> {value, unit} for every number in results/numbers.json."""
    out: dict[str, dict] = {}

    def walk(node):
        if isinstance(node, dict):
            if "value" in node and "receipt" in node:
                out[node["receipt"]] = node
                return
            for child in node.values():
                walk(child)
        elif isinstance(node, list):
            for child in node:
                walk(child)

    walk(numbers)
    return out


def derive(root: Path = ROOT) -> dict:
    r = flat(json.loads((root / NUMBERS).read_text()))
    energy = json.loads((root / ENERGY).read_text())["numbers"]
    phasing = json.loads((root / PHASING).read_text())["phases"]

    def v(key: str) -> float:
        return float(r[key]["value"])

    def e(name: str) -> tuple[float, str]:
        return float(energy[name]["value"]), energy[name]["receipt"]

    mwp_key = f"{CITY}.why.{STYLE}.dry_rooftop_mwp.plan"
    pvout, pvout_key = e("rooftop_pvout")
    elec, elec_key = e("electricity_today_gwh")
    cool_key, peak_key = "seattle.energy.cooling_gwh", "seattle.energy.peak_cooling_mw"
    movers_key = f"{CITY}.smart_capacity.{STYLE}.transport.movers"
    res_key = "seattle.residents_2025"
    cap_key = f"{CITY}.smart_capacity.{STYLE}.shelters.capacity_all_sites"
    river_key = "seattle.flood_river.residents"

    solar_gwh = v(mwp_key) * pvout * 365 / 1000
    built = next(p for p in phasing if p["phase"] == "receivers built")
    last = phasing[-1]
    move_years = last["year"] - built["year"]
    first_move = next(p for p in phasing if p["phase"] == "move")
    today = phasing[0]

    items = [
        ("solar_plan_gwh", round(solar_gwh, 1), "GWh per year",
         f"{mwp_key} x {pvout_key} x 365 / 1000", "Panels installed on every dry roof of the plan, at the solar atlas's mean rooftop yield"),
        ("solar_plan_share_of_electricity_today", round(solar_gwh / elec, 3), "share",
         f"solar_plan_gwh / {elec_key}", "Against all of today's electricity, not only homes"),
        ("solar_plan_over_cooling", round(solar_gwh / v(cool_key), 2), "times",
         f"solar_plan_gwh / {cool_key}", "Against the 2041-2060 high-emissions cooling demand of homes"),
        ("solar_plan_mwp_over_peak_cooling", round(v(mwp_key) / v(peak_key), 2), "times",
         f"{mwp_key} / {peak_key}", "Peak panel output against the peak cooling load; both peak on clear summer afternoons"),
        ("move_years", move_years, "years",
         f"{PHASING} last phase year - year receivers are built", "The phasing model's move window"),
        ("moves_per_year", round(v(movers_key) / move_years), "residents per year",
         f"{movers_key} / move_years", "Even spread over the move window"),
        ("moves_per_year_share_of_city", round(v(movers_key) / move_years / v(res_key), 4), "share per year",
         f"moves_per_year / {res_key}", "Share of the city moving in a year"),
        ("movers_share_of_city", round(v(movers_key) / v(res_key), 3), "share",
         f"{movers_key} / {res_key}", "Residents who live in a block built after 2030 once the plan is complete"),
        ("shelter_places_over_river_flood_today", round(v(cap_key) / v(river_key), 2), "times",
         f"{cap_key} / {river_key}", "Estimated shelter places against today's river-flood residents"),
        (f"river_flood_cut_by_{first_move['year']}", round(1 - first_move["flood_river"] / today["flood_river"], 3), "share",
         f"{PHASING} flood_river {today['year']} vs {first_move['year']}", "Worst-exposed districts move first"),
        (f"landslide_cut_by_{first_move['year']}", round(1 - first_move["landslide"] / today["landslide"], 3), "share",
         f"{PHASING} landslide {today['year']} vs {first_move['year']}", "Same ordering rule, largest zone"),
    ]
    return {
        "city": CITY,
        "style": STYLE,
        "what": "Derived arguments for the README grader guide (#i215): arithmetic over receipted inputs, no new measurement",
        "sources": [NUMBERS, ENERGY, PHASING],
        "numbers": {
            name: {"value": value, "unit": unit, "receipt": f"{PREFIX}.{name}", "formula": formula, "meaning": meaning}
            for name, value, unit, formula, meaning in items
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--write", action="store_true", help=f"write {OUT}")
    parser.add_argument("--log", action="store_true", help="log an own record in data/calls/")
    args = parser.parse_args(argv)
    data = derive()
    for name, n in data["numbers"].items():
        print(f"{name:42} {n['value']:>12} {n['unit']}")
    if args.write:
        (ROOT / OUT).parent.mkdir(parents=True, exist_ok=True)
        (ROOT / OUT).write_text(json.dumps(data, indent=2) + "\n")
        print(f"wrote {OUT}")
    if args.log:
        step = ("tools/arguments.py: README grader-guide arguments (#i215); each number's formula over receipted inputs "
                f"is in {OUT}. Arithmetic only: installed rooftop solar at the mean atlas yield, an even move rate over the "
                "phasing window, shelter places per today's river-flood resident, phasing reductions")
        numbers = [(n["receipt"], json.dumps(n["value"]), n["unit"]) for n in data["numbers"].values()]
        record = calllog.make_own_record(ROOT, step=step, sources=data["sources"], numbers=numbers, writer="tools/arguments.py")
        print(f"logged {record['id']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
