"""Buildings per zone after the plan of a style (#i99): which of today's buildings leave, which stay, what is new.

tools/exposure.py counts buildings after a plan only for a residents grid, and the only such count on file is the
plain plan at cap 150. This tool counts for the plan of a style (tools/designer.py), per hazard, two ways:

  cell share   a building counts with the zone's share of its 100 m cell (the column `buildings_today` of
               tools/exposure.py and of the results page)
  touch        a building counts when its own footprint touches the zone (tools/building_flags.py, #i48)

Rules, all ours (the toolkit counts no buildings):
  leave        a cell that loses a share of its residents loses the same share of its buildings; not in historic
               districts (tools/heritage.py), whose buildings all stay
  stay, lived  retained buildings on cells with residents after the plan
  stay, empty  retained buildings on cells without residents after the plan, including vacated heritage
               buildings. Original uses are unknown; tools/building_uses.py states planning-only uses
  new          the plan's new footprint per cell (built m2 after the plan less what stays), counted in buildings
               of today's mean footprint, an assumption; new buildings are not placed inside their cell, so both
               columns count them by cell share

Run:  uv run python tools/buildings_after.py --city seattle --style compact_sponge
      uv run python tools/buildings_after.py --city seattle --style compact_sponge --write --log
Method and results: docs/research/exposure-counter.md, "After the plan of a style"
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import building_flags  # noqa: E402
import citybench  # noqa: E402
import designer  # noqa: E402
import exposure  # noqa: E402
import rehousing  # noqa: E402

HAZARDS = building_flags.HAZARDS
PARTS = ("today", "leave", "stay_lived", "stay_empty", "new", "after")


def count(flag: np.ndarray, kept: np.ndarray, lived: np.ndarray, new_share: float) -> dict:
    """One hazard, one column. flag: per building, its weight in the zone (0/1 for touch, the cell's zone share
    otherwise). kept: physical share retained. lived: its cell has residents after the plan.
    new_share: new buildings times the zone share of their cells, summed."""
    flag = flag.astype(float)
    out = {"today": float(flag.sum()), "leave": float((flag * (1.0 - kept)).sum()),
           "stay_lived": float((flag * kept * lived).sum()), "stay_empty": float((flag * kept * ~lived).sum()), "new": float(new_share)}
    out["after"] = out["stay_lived"] + out["stay_empty"] + out["new"]
    return out


def kept_share(today: np.ndarray, plan: np.ndarray) -> np.ndarray:
    """Share of a cell's residents that stay; 1 where nobody lives today."""
    return np.where(today > 0, np.minimum(1.0, plan / np.where(today > 0, today, 1.0)), 1.0)


def account(cell: np.ndarray, touch: dict[str, np.ndarray], shares: dict[str, np.ndarray], today: np.ndarray, plan: np.ndarray,
            built_today: np.ndarray, built_after: np.ndarray, footprint_m2: np.ndarray, held: np.ndarray | None = None) -> dict:
    """cell: per building, the index of its cell (buildings outside the city are left out by the caller).
    touch: hazard -> per building, footprint touches the zone. shares: hazard -> per cell, share of the cell in the zone.
    today, plan, built_today, built_after: per cell. footprint_m2: per building.
    held: per cell, the buildings stay whatever the residents do (historic districts, tools/heritage.py); they count
    as retained, with occupancy classified from the plan."""
    kept = kept_share(today, plan)
    if held is not None:
        kept = np.where(held, 1.0, kept)
    mean_footprint = float(footprint_m2.mean()) if footprint_m2.size else 0.0
    new_m2 = np.maximum(0.0, built_after - built_today * kept)
    new_buildings = new_m2 / mean_footprint if mean_footprint else np.zeros_like(new_m2)
    lived = plan[cell] > 1e-6
    rows = {}
    for hazard in touch:
        share = np.nan_to_num(shares[hazard])
        new_in_zone = float((new_buildings * share).sum())
        rows[hazard] = {"cell_share": count(share[cell], kept[cell], lived, new_in_zone),
                        "touch": count(touch[hazard], kept[cell], lived, new_in_zone)}
    everywhere = count(np.ones(cell.size), kept[cell], lived, float(new_buildings.sum()))
    return {"rows": rows, "city": everywhere, "mean_footprint_m2": mean_footprint, "new_footprint_m2": float(new_m2.sum()),
            "cells_with_new_footprint": int((new_m2 > 0).sum())}


def run(key: str, style: str, root: Path) -> dict:
    flagged = building_flags.run(key, root)
    f = flagged["_flags"]
    buildings = f["buildings"]
    cards, styles, shared, city, context = designer.run(key, root, [style])
    card, inputs = cards[1], city["inputs"]
    inside = inputs["inside"]

    def full(flat: np.ndarray) -> np.ndarray:
        grid = np.zeros(inside.shape)
        grid[inside] = np.nan_to_num(flat)
        return grid.ravel()

    built_after = card["_built"] if "_built" in card else rehousing.built_after(inputs["today"], card["_plan"], inputs["built"], "v2")
    # building_flags bins footprints on the same grid; a footprint outside the boundary has no flag and is left out
    data = exposure.load(key, root)
    index = exposure.cells_of_buildings(data, buildings)["index"]
    if data["inside"].shape != inside.shape or not (data["inside"] == inside).all():
        raise SystemExit("the buildings and the plan are not on the same grid")
    on_city = index >= 0
    result = account(index[on_city], {h: f["touch"][h][on_city] for h in HAZARDS}, {h: full(inputs["shares"][h]) for h in HAZARDS},
                     full(inputs["today"]), full(card["_plan"]), full(inputs["built"]), full(built_after),
                     np.asarray(buildings["area_m2"])[on_city],
                     held=full(inputs["_held"]).astype(bool) if inputs.get("_held") is not None else None)
    result.update({"city_name": city["name"], "key": key, "style": style, "title": styles[style]["title"],
                   "buildings_inside_boundary": int(on_city.sum()),
                   "built_rule": "designer card" if "_built" in card else "rehousing.built_after v2",
                   "held_cells": int(inputs["_held"].sum()) if inputs.get("_held") is not None else 0,
                   "sources": list(dict.fromkeys(flagged["sources"] + city["sources"] + ["tools/styles.json", "tools/buildings_after.py"]))})
    return result


# --- output ---------------------------------------------------------------------------

LABELS = {"flood_river": "River flood, 1 in 500 years", "flood_coast": "Coastal flood, storm tide 2100", "liquefaction": "Liquefaction",
          "landslide": "Landslide", "wildfire": "Wildfire edge"}


def n(value: float) -> str:
    return f"{value:,.0f}"


def markdown(r: dict) -> str:
    lines = [f"# {r['city_name']}, {r['title']}: buildings in each worst-case zone after the plan", "",
             "Written by `tools/buildings_after.py`; rules in [docs/research/exposure-counter.md](../../docs/research/exposure-counter.md). "
             "Our own count on toolkit data: the toolkit counts no buildings.", ""]
    for column, title in (("cell_share", "By the zone's share of the building's 100 m cell (the count the results page shows)"),
                          ("touch", "By footprint: the building itself touches the zone (#i48)")):
        lines += [f"## {title}", "", "| Hazard | Today | Leave with their residents | Stay, lived in | Stay, no residents | New | **After** |",
                  "|---|---|---|---|---|---|---|"]
        lines += [f"| {LABELS[h]} | " + " | ".join(n(r["rows"][h][column][p]) for p in PARTS[:-1]) + f" | **{n(r['rows'][h][column]['after'])}** |"
                  for h in r["rows"]]
        lines.append("")
    c = r["city"]
    lines += [f"Whole city: {n(c['today'])} buildings today, {n(c['leave'])} leave, {n(c['stay_lived'])} stay lived in, "
              f"{n(c['stay_empty'])} stay on cells without residents, {n(c['new'])} new (the plan's {r['new_footprint_m2'] / 1e4:,.1f} ha of new "
              f"footprint on {r['cells_with_new_footprint']:,} cells, in buildings of today's mean footprint of {r['mean_footprint_m2']:,.0f} m², "
              f"an assumption), {n(c['after'])} after. Built m² after the plan: {r.get('built_rule', '')}.", ""]
    if r.get("held_cells"):
        lines += [f"The buildings on the {r['held_cells']:,} cells of historic districts all stay, whether or not their residents move "
                  "(heritage rule, `tools/heritage.py`); \"Stay, lived in\" versus \"Stay, no residents\" follows the after-plan population. "
                  "These labels describe residential census cells, not measured workers or visitors. Proposed uses are separate planning rules in `data/building-uses/`.", ""]
    return "\n".join(lines)


def own_numbers(r: dict) -> list[tuple[str, str, str]]:
    base = f"{r['key']}.exposure.{r['style']}"
    numbers = []
    for hazard, row in r["rows"].items():
        for part in PARTS[1:]:
            numbers.append((f"{base}.{hazard}.buildings_{part}", json.dumps(round(row["cell_share"][part], 1)), "buildings"))
            numbers.append((f"{base}.{hazard}.buildings_touch_{part}", json.dumps(round(row["touch"][part], 1)), "buildings"))
        numbers.append((f"{base}.{hazard}.buildings_touch_today", json.dumps(round(row["touch"]["today"], 1)), "buildings"))
    numbers += [(f"{base}.city.buildings_{part}", json.dumps(round(r["city"][part], 1)), "buildings") for part in PARTS]
    numbers.append((f"{base}.city.new_footprint_m2", json.dumps(round(r["new_footprint_m2"], 1)), "m2"))
    numbers.append((f"{base}.city.mean_footprint_m2", json.dumps(round(r["mean_footprint_m2"], 1)), "m2"))
    return numbers


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--city", default="seattle")
    parser.add_argument("--style", default="compact_sponge")
    parser.add_argument("--write", action="store_true", help="data/exposure/<city>--<style>-buildings.json and .md")
    parser.add_argument("--log", action="store_true", help="log the numbers as own numbers (calllog)")
    args = parser.parse_args(argv)
    root = citybench.repo_root()
    r = run(args.city, args.style, root)
    text = markdown(r)
    print(text)
    if args.write:
        out = root / "data" / "exposure"
        (out / f"{args.city}--{args.style}-buildings.json").write_text(json.dumps(r, indent=1, ensure_ascii=False) + "\n")
        (out / f"{args.city}--{args.style}-buildings.md").write_text(text)
        print(f"wrote data/exposure/{args.city}--{args.style}-buildings.json and .md")
    if args.log:
        import calllog

        calllog.make_own_record(
            root, step=f"tools/buildings_after.py style {args.style}: each footprint with its zone flag (tools/building_flags.py) and the zone "
                       "share of its 100 m cell; a cell that loses a share of its residents loses that share of its buildings, buildings on "
                       "cells without residents stay, new footprint of the plan counted in buildings of today's mean footprint by cell share",
            sources=r["sources"], numbers=own_numbers(r), writer="tools/buildings_after.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
