"""Soil proxy and committed canopy on the unchanged saved plan (#i128).

uv run python tools/landcarbon_commitments.py --city seattle --style compact_sponge --write --log
Reads the #i96 land account; replays its style only to locate exact planting allocations.
Never writes a solver grid, saved shape, biomass comparison or exposure count.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

import calllog
import citybench
import designer
import landcarbon

SOURCE = "data/landcarbon/sources/soil-proxy-source.json"


def soil_account(land: dict, source: dict) -> dict:
    """Area x class stock; change only the sealed and freed footprint hectares of #i96."""
    densities = source["reported_class_t_c_ha"]
    mapping = source["worldcover_to_reported_class"]
    before = {k: 0.0 for k in densities}
    excluded = {}
    for cover, ha in land["city"]["cover_ha"].items():
        group = mapping[cover]  # fail on an unknown class rather than silently omit it
        if group is None:
            excluded[cover] = ha
        else:
            before[group] += ha
    after = before.copy()
    transitions = []
    for cover, ha in land["new_homes"]["built_on_by_class_ha"].items():
        if cover == landcarbon.BUILT or ha == 0:
            continue
        group = mapping[cover]
        after[group] -= ha
        after["artificial"] += ha
        transitions.append({"from": group, "to": "artificial", "ha": ha})
    for use, ha in land["emptied"]["freed_built_by_use_ha"].items():
        group = source["planned_use_to_reported_class"][use]
        after["artificial"] -= ha
        after[group] += ha
        transitions.append({"from": "artificial", "to": group, "ha": ha})
    if any(v < -1e-6 for v in after.values()):
        raise ValueError("land conversion exceeds today's class hectares")
    today = sum(before[k] * v for k, v in densities.items())
    planned = sum(after[k] * v for k, v in densities.items())
    return {"status": source["status"], "source_url": source["url"], "depth_cm": source["depth_cm"],
            "today_t_c": today, "after_t_c": planned, "change_t_c": planned - today,
            "cover_today_ha": before, "cover_after_ha": after, "excluded_ha": excluded,
            "transitions": transitions, "limits": source["limits"]}


def planting_layer(key: str, style: str, card: dict, inputs: dict, reserve: float,
                   canopy: dict, density: float) -> dict:
    """Whole-cell polygons with an exact fractional canopy allocation, never full-cell planted area."""
    rows, cols = np.nonzero(inputs["inside"])
    transform = inputs["profile"]["transform"]
    features = []
    if np.any(card["_grown"] & card["_emptied"]):
        raise ValueError("a planting cell cannot receive both reserve and freed-land credit")
    for i in np.nonzero(card["_grown"] | card["_emptied"])[0]:
        if card["_grown"][i]:
            origin = "reserve in new districts"
            ha = float(inputs["homes_ha"][i] * reserve)
        else:
            origin = str(card["_use"][i])
            ha = float(card["_freed"][i] / 10_000 * canopy[origin]["value"])
        if ha <= 0:
            continue
        features.append({"type": "Feature",
                         "geometry": {"type": "Polygon", "coordinates": designer.cell_polygon(transform, rows[i], cols[i])},
                         "properties": {"kind": "committed planting", "origin": origin, "style": style,
                                        "row": int(rows[i]), "col": int(cols[i]), "canopy_ha": ha,
                                        "biomass_t_c_at_target": ha * density, "target_year": 2050,
                                        "status": "our design commitment; establishment and growth are assumptions"}})
    base = f"{key}.landcarbon_commitments.{style}"
    return {"type": "FeatureCollection",
            "note": "Our assumption: planted, grows by 2050. Whole 100 m planning cells locate the commitment; canopy_ha is the "
                    "allocated part, not the polygon area. Exact tree positions need site design. Not today's trees or biomass.",
            "source": {"park_canopy": canopy["park"]["source"],
                       "park_canopy_url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC9415244/",
                       "reserve": "the shown style's green_reserve; our assumption",
                       "biomass": "city biomass per ha of current tree cover, #i96; our growth assumption"},
            "metadata": {"canopy_ha": {"value": round(sum(f["properties"]["canopy_ha"] for f in features), 1),
                                       "receipt": f"{base}.planting.canopy_ha"},
                         "biomass_t_c": {"value": round(sum(f["properties"]["biomass_t_c_at_target"] for f in features), 1),
                                         "receipt": f"{base}.planting.biomass_t_c"}},
            "features": features}


def run(root: Path, key: str, style: str) -> tuple[dict, dict, list[str]]:
    source = json.loads((root / SOURCE).read_text())
    land_path = f"data/landcarbon/{key}.json"
    saved = json.loads((root / land_path).read_text())
    land = saved["styles"][style]
    cards, styles, shared, city, _ = designer.run(key, root, [style])
    card, inputs = cards[1], city["inputs"]
    layer = planting_layer(key, style, card, inputs, styles[style]["green_reserve"], saved["canopy_share"],
                           land["biomass"]["mgc_per_ha_of_tree_cover_today"])
    # Refuse a replay of a different plan, even when the resulting planting total happens to match.
    saved_features = json.loads((root / f"data/styles/{key}-{style}.geojson").read_text())["features"]
    actual = designer.geojson(card, styles[style], shared, inputs, inputs["profile"]["transform"])["features"]
    if actual != saved_features:
        raise ValueError("style replay differs from the saved plan; do not change the shown plan in this ticket")
    expected = land["tree_cover"]["planted_potential_ha"]
    total = sum(f["properties"]["canopy_ha"] for f in layer["features"])
    if abs(total - expected) > 1e-6:
        raise ValueError(f"mapped planting {total} differs from existing commitment {expected}")
    summary = {"city": key, "style": style, "soil": soil_account(land, source),
               "planting": {"canopy_ha": total, "biomass_t_c": total * land["biomass"]["mgc_per_ha_of_tree_cover_today"],
                            "cells": len(layer["features"]), "target_year": 2050,
                            "status": "our design commitment; establishment and growth are assumptions",
                            "layer": f"data/landcarbon/{key}-{style}-planting.geojson"}}
    sources = [SOURCE, land_path, f"data/styles/{key}-{style}.geojson", "tools/landcarbon_commitments.py",
               "tools/designer.py", "tools/rehousing.py", "tools/landcarbon.py", *saved["sources"]]
    return summary, layer, list(dict.fromkeys(sources))


def own_numbers(summary: dict) -> list[tuple[str, str, str]]:
    base = f"{summary['city']}.landcarbon_commitments.{summary['style']}"
    values = [(f"soil.{k}", summary["soil"][k], "t C") for k in ("today_t_c", "after_t_c", "change_t_c")]
    values += [(f"planting.{k}", summary["planting"][k], unit)
               for k, unit in (("canopy_ha", "ha"), ("biomass_t_c", "t C"), ("cells", "cells"), ("target_year", "year"))]
    return [(f"{base}.{k}", json.dumps(round(v, 1)), unit) for k, v, unit in values]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--city", default="seattle")
    parser.add_argument("--style", default="compact_sponge")
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--log", action="store_true")
    args = parser.parse_args()
    if args.log and not args.write:
        parser.error("--log needs --write so the receipt hashes the mapped layer")
    root = citybench.repo_root()
    summary, layer, sources = run(root, args.city, args.style)
    print(json.dumps(summary, indent=2))
    if args.write:
        summary_path = f"data/landcarbon/commitments/{args.city}-{args.style}.json"
        (root / summary_path).parent.mkdir(parents=True, exist_ok=True)
        (root / summary_path).write_text(json.dumps(summary, indent=2) + "\n")
        (root / summary["planting"]["layer"]).write_text(json.dumps(layer, separators=(",", ":")) + "\n")
        if args.log:
            receipt = calllog.make_own_record(
                root, step="tools/landcarbon_commitments.py: our assumed UNCCD Figure 6 Global 0–30 cm class stocks x current "
                "WorldCover hectares; seal the existing open built-on hectares, unseal freed built footprint into grass/park and "
                "wetland. After is a stock scenario, no date/rate; no extra reserve/canopy soil credit. Replay saved style unchanged; "
                "map reserve + freed park x 30% canopy per cell, zero wetland trees; committed planting grows by 2050 (our assumed "
                "target, not a growth model), biomass at existing city tree-cover density, separate from current biomass after.",
                sources=sources + [summary_path, summary["planting"]["layer"]], numbers=own_numbers(summary),
                writer="Codex: soil carbon and canopy")
            print(f"receipt {receipt['id']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
