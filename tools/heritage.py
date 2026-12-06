"""Heritage rule: which cells of the city are historic districts, and what a plan does to them (#i76).

The toolkit has no historic layer, so the districts are own data: `data/heritage/<city>-districts.geojson` (for
Seattle the city's eight historic and special review districts, source and licence inside the file). This tool lays
them over the city's 100 m grid and reports per district the residents and the built m2 today and in a plan, the
cells whose buildings the plan removes, and the share of the district in each worst-case zone. `kept_cells` is the
mask the solver holds: the buildings stay and no new homes are added; the residents may move to safe ground.

    uv run python tools/heritage.py --city seattle                       # every style, without and with the rule
    uv run python tools/heritage.py --city seattle --write --log         # data/heritage/seattle.json and .md, receipts
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from rasterio import features
from rasterio.transform import Affine

sys.path.insert(0, str(Path(__file__).resolve().parent))
import citybench  # noqa: E402

FINE = 5  # each 100 m cell is sampled on a 5 by 5 raster to get the share a district covers
KEEP_SHARE = 0.2  # a cell belongs to a district when the district covers this share of it or more (our choice)
MEASURE_SHARE = 0.1  # a zone counts for a district's measure when it covers this share of it or more
ZONES = ("flood_river", "flood_coast", "landslide", "liquefaction", "wildfire")


def districts_file(city_key: str, root: Path) -> Path:
    return root / "data" / "heritage" / f"{city_key}-districts.geojson"


def cover(inputs: dict, path: Path) -> list[dict]:
    """Per district its name and the share of every city cell it covers (cells inside the city, flat)."""
    rows, cols = inputs["shape"]
    fine = inputs["profile"]["transform"] * Affine.scale(1 / FINE)
    out = []
    for feature in json.loads(path.read_text())["features"]:
        mask = features.rasterize([feature["geometry"]], out_shape=(rows * FINE, cols * FINE), transform=fine, fill=0, dtype="uint8")
        share = mask.reshape(rows, FINE, cols, FINE).mean(axis=(1, 3))
        out.append({**feature["properties"], "share": share[inputs["inside"]]})
    return out


def kept_cells(inputs: dict, root: Path) -> np.ndarray | None:
    """Cells whose buildings the solver keeps: every cell a historic district covers by KEEP_SHARE or more."""
    path = districts_file(inputs["city"]["key"], root)
    if not path.exists():
        return None
    return np.logical_or.reduce([d["share"] >= KEEP_SHARE for d in cover(inputs, path)])


def report(inputs: dict, districts: list[dict], plan: np.ndarray, built_plan: np.ndarray) -> list[dict]:
    """Per district: residents and built m2 today and in the plan. A cell counts as emptied when the plan removes
    more than half of its built m2: the measure is the buildings, residents may move while the district stands."""
    today, area, built = inputs["today"], inputs["area_ha"], inputs["built"]
    out = []
    for d in districts:
        cells = d["share"] >= KEEP_SHARE
        emptied = cells & (built > 0) & (built_plan < 0.5 * built)
        weight = d["share"] * area
        out.append({
            "name": d["name"], "code": d["code"], "cells": int(cells.sum()), "ha": float(weight.sum()),
            "residents_today": float(today[cells].sum()), "residents_plan": float(plan[cells].sum()),
            "built_m2_today": float(built[cells].sum()), "built_m2_plan": float(built_plan[cells].sum()),
            "cells_emptied": int(emptied.sum()), "built_m2_removed_on_emptied_cells": float((built - built_plan)[emptied].sum()),
            "zone_share": {z: float(weight @ inputs["shares"][z] / weight.sum()) if weight.sum() else 0.0 for z in ZONES},
        })
    return out


def measure(zone_share: dict) -> tuple[str, str]:
    """Keep, raise or move for one district, from the zones that cover it (after the three ways of the Marina
    thesis, docs/research/sea-the-change-thesis.md RQ2). A first sorting: heritage needs a case-by-case look."""
    flood = max(zone_share["flood_river"], zone_share["flood_coast"])
    ground = [name for name, key in (("liquefiable ground", "liquefaction"), ("a landslide slope", "landslide"),
                                     ("the wildfire edge", "wildfire")) if zone_share[key] >= MEASURE_SHARE]
    fixes = [fix for fix, key in (("seismic retrofit and ground improvement", "liquefaction"), ("drainage and retaining of the slope", "landslide"),
                                  ("cleared fuel next to the houses", "wildfire")) if zone_share[key] >= MEASURE_SHARE]
    if flood >= MEASURE_SHARE:
        return "raise", (f"{flood:.0%} of it lies in a flood zone: raise ground floors and entrances above the flood level, "
                         "keep the fronts" + (f"; also on {' and '.join(ground)}: {', '.join(fixes)}" if ground else ""))
    if ground:
        return "keep and retrofit", f"on {' and '.join(ground)}: {', '.join(fixes)}; the buildings stay"
    return "keep", "outside every worst-case zone: stays as it is"


def table(title: str, rows: list[dict]) -> str:
    lines = [title, f"{'district':<48}{'cells':>6}{'today':>9}{'plan':>9}{'emptied':>9}  zones covering 10% or more (residents today and in the plan)"]
    for r in rows:
        zones = ", ".join(f"{z} {s:.0%}" for z, s in r["zone_share"].items() if s >= MEASURE_SHARE) or "none"
        lines.append(f"{r['name']:<48}{r['cells']:>6}{r['residents_today']:>9,.0f}{r['residents_plan']:>9,.0f}{r['cells_emptied']:>9}  {zones}")
    return "\n".join(lines)


def compare(inputs: dict, style: dict, shared: dict, districts: list[dict]) -> dict:
    """One style solved with the districts' buildings kept and without: what the rule saves and what it costs."""
    import designer
    import rehousing

    settings = designer.plan_settings(style, shared, inputs)
    with_rule = rehousing.evaluate(inputs, style["cap"], rules="v2", **settings)
    without = rehousing.evaluate(inputs, style["cap"], rules="v2", **{**settings, "held": None})
    held = inputs["_held"]
    built_with = designer.built_of_plan(inputs, with_rule["_plan"], style, shared)
    built_without = designer.built_of_plan({**inputs, "_held": None}, without["_plan"], style, shared)
    rows_with = report(inputs, districts, with_rule["_plan"], built_with)
    rows_without = report(inputs, districts, without["_plan"], built_without)
    shares = inputs["shares"]
    return {
        "districts": [{**a, "cells_emptied_without_rule": b["cells_emptied"], "residents_plan_without_rule": b["residents_plan"],
                       "built_m2_plan_without_rule": b["built_m2_plan"]} for a, b in zip(rows_with, rows_without)],
        "cells_emptied_without_rule": sum(r["cells_emptied"] for r in rows_without),
        "cells_emptied": sum(r["cells_emptied"] for r in rows_with),
        "residents_held": float(inputs["today"][held].sum()),  # residents who live in the districts today
        "residents_moved_out": float(np.maximum(0.0, inputs["today"] - with_rule["_plan"])[held].sum()),
        "built_m2_kept": float(built_with[held].sum()), "built_m2_kept_without_rule": float(built_without[held].sum()),
        "zones": {z: {"residents": with_rule["hazards"][z]["residents_plan"], "residents_without_rule": without["hazards"][z]["residents_plan"],
                      "built_m2": float(shares[z] @ built_with), "built_m2_without_rule": float(shares[z] @ built_without),
                      "built_m2_today": float(shares[z] @ inputs["built"])}
                  for z in ZONES},
        "moved": with_rule["moved"], "moved_without_rule": without["moved"],
    }


def markdown(city_name: str, city_key: str, source: dict, results: dict, titles: dict) -> str:
    first = next(iter(results.values()))
    lines = [f"# Heritage rule: {city_name}'s historic districts stay standing, residents in a zone move", "",
             f"Made by `tools/heritage.py` (#i76). The toolkit has no historic layer, so the districts are own data: {source['name']}, "
             f"[source]({source['url']}), {source['licence']}. {source['note']}", "",
             f"A 100 m cell belongs to a district when the district covers {KEEP_SHARE:.0%} of it or more (our choice). **The buildings "
             "stay, the residents move:** the solver keeps every building of those cells and adds no new homes there, and it re-houses "
             "the residents who live in a worst-case zone like everyone else in that zone. Vacated buildings in scored zones are "
             "nonoccupied preservation assets under the #i134 planning rule, pending site assessment. No regular shop, workplace or "
             "public use is authorised there; workers and visitors are not measured by the resident grid. Without the rule the plan "
             "removes the buildings with their residents, because the landslide and liquefaction zones come from 1 km maps and take in "
             "whole districts. A cell counts as emptied when the plan removes more than half of its built m².", "",
             "| District | Cells | Residents | Zones covering 10% or more | Measure | Why |", "|---|---|---|---|---|---|"]
    for d in first["districts"]:
        zones = ", ".join(f"{z.replace('_', ' ')} {s:.0%}" for z, s in d["zone_share"].items() if s >= MEASURE_SHARE) or "none"
        what, why = measure(d["zone_share"])
        lines.append(f"| {d['name']} | {d['cells']} | {d['residents_today']:,.0f} | {zones} | **{what}** | {why} |")
    lines += ["", "No district is demolished: none lies mostly in a flood zone. The measure says what happens to the buildings; it is a "
              "first sorting by zone, a real decision is made building by building. Zone shares are the toolkit's worst-case zones on "
              "our 100 m grid.", "",
              "Checked against sources ([EVID-1]): Pioneer Square stands on filled tideflats (the city's industrial-lands environmental "
              "statement describes artificial fill over tideflat deposits; [Cascade PBS, 2014](https://www.cascadepbs.org/politics/2014/12/will-bertha-crack-open-pioneer-squares-urban-renew/)). "
              "For Pike Place Market we found no source that it stands on fill; the toolkit puts it in the liquefaction zone, "
              "and that layer is a 1 km map, so the 100% is one coarse class and not a finding about the Market's ground.", "",
              "## What the rule saves and what it costs, per style", "",
              "Residents:", "",
              "| Style | Residents in the districts today | Of them moved out | Landslide zone, residents: without the rule | with | "
              "Liquefaction: without | with | River flood: without | with | Residents moved: without | with |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
    for name, r in results.items():
        z = r["zones"]
        lines.append(f"| {titles[name]} | {r['residents_held']:,.0f} | {r['residents_moved_out']:,.0f} | "
                     f"{z['landslide']['residents_without_rule']:,.0f} | {z['landslide']['residents']:,.0f} | "
                     f"{z['liquefaction']['residents_without_rule']:,.0f} | {z['liquefaction']['residents']:,.0f} | "
                     f"{z['flood_river']['residents_without_rule']:,.0f} | {z['flood_river']['residents']:,.0f} | "
                     f"{r['moved_without_rule']:,.0f} | {r['moved']:,.0f} |")
    lines += ["", "Buildings (built m², footprint):", "",
              "| Style | District cells emptied without the rule | With it | Built m² kept in the districts: without | with | "
              "Landslide zone, built m²: today | without | with | Liquefaction: today | without | with | River flood: today | without | with |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for name, r in results.items():
        z = r["zones"]
        lines.append(f"| {titles[name]} | {r['cells_emptied_without_rule']} | {r['cells_emptied']} | "
                     f"{r['built_m2_kept_without_rule']:,.0f} | {r['built_m2_kept']:,.0f} | "
                     + " | ".join(f"{z[h]['built_m2_today']:,.0f} | {z[h]['built_m2_without_rule']:,.0f} | {z[h]['built_m2']:,.0f}"
                                  for h in ("landslide", "liquefaction", "flood_river")) + " |")
    lines += ["", "The cost is honest and it is in the buildings rows: the districts' built m² stays in the zones it stands in and counts "
              "there. In-place measures (retrofit, raised entrances) do not change the toolkit's maps. The residents rows are close to "
              "the plan without the rule; they differ because the districts take no new homes.", "",
              f"Numbers per district and style: `data/heritage/{city_key}.json`.", ""]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    import designer

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--city", default="seattle")
    parser.add_argument("--styles", default="", help="comma-separated style names; default all")
    parser.add_argument("--write", action="store_true", help="data/heritage/<city>.json and docs/design/<city>/heritage.md")
    parser.add_argument("--log", action="store_true", help="log the numbers as own numbers (calllog)")
    args = parser.parse_args(argv)
    root = citybench.repo_root()
    cards, styles, shared, city, _ = designer.run(args.city, root, [s for s in args.styles.split(",") if s] or None)
    inputs = city["inputs"]
    path = districts_file(args.city, root)
    districts = cover(inputs, path)
    results = {card["design"]: compare(inputs, styles[card["design"]], shared, districts) for card in cards[1:]}
    for name, r in results.items():
        print(table(f"{city['name']}, {styles[name]['title']}: {r['cells_emptied_without_rule']} district cells emptied without the rule, "
                    f"{r['cells_emptied']} with it", r["districts"]), end="\n\n")
    source = json.loads(path.read_text())["source"]
    if args.write:
        out = root / "data" / "heritage" / f"{args.city}.json"
        out.write_text(json.dumps({"city": args.city, "source": source, "keep_share": KEEP_SHARE,
                                   "measures": {d["code"]: dict(zip(("measure", "why"), measure(d["zone_share"])))
                                                for d in next(iter(results.values()))["districts"]},
                                   "styles": results}, indent=1, ensure_ascii=False) + "\n")
        doc = root / "docs" / "design" / args.city / "heritage.md"
        doc.write_text(markdown(city["name"], args.city, source, results, {n: styles[n]["title"] for n in results}))
        print(f"wrote {out.relative_to(root)} and {doc.relative_to(root)}")
    if args.log:
        import calllog

        for name, r in results.items():
            k = f"{args.city}.heritage.{name}"
            numbers = [(f"{k}.cells_emptied", str(r["cells_emptied"]), "cells"),
                       (f"{k}.cells_emptied_without_rule", str(r["cells_emptied_without_rule"]), "cells"),
                       (f"{k}.residents_held", f"{r['residents_held']:.0f}", "residents"),
                       (f"{k}.residents_moved_out", f"{r['residents_moved_out']:.0f}", "residents"),
                       (f"{k}.built_m2_kept", f"{r['built_m2_kept']:.0f}", "m2"),
                       (f"{k}.built_m2_kept_without_rule", f"{r['built_m2_kept_without_rule']:.0f}", "m2")]
            for z, v in r["zones"].items():
                numbers += [(f"{k}.{z}.residents", f"{v['residents']:.0f}", "residents"),
                            (f"{k}.{z}.residents_without_rule", f"{v['residents_without_rule']:.0f}", "residents"),
                            (f"{k}.{z}.built_m2", f"{v['built_m2']:.0f}", "m2"),
                            (f"{k}.{z}.built_m2_without_rule", f"{v['built_m2_without_rule']:.0f}", "m2")]
            calllog.make_own_record(
                root, step=f"tools/heritage.py style {name}: the style solved with the buildings of the historic districts kept "
                           "(no new homes there, residents may move) and again without the rule; a cell is in a district at 20% cover, "
                           "emptied when more than half of its built m2 is removed",
                sources=city["sources"] + [str(path.relative_to(root)), "tools/styles.json"], numbers=numbers, writer="tools/heritage.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
