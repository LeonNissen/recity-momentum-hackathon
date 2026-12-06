"""Land carbon against today (#i96): what land cover the plan's new homes replace, what the emptied land
becomes, and tree cover and biomass as a net figure with the rule behind each number.

Per style of tools/styles.json, on the city's logged 100 m grids (land cover: ESA WorldCover 2021 class shares;
biomass: above-ground carbon 2010, a 300 m source summed per cell):

  1. New-home cells (residents rise): land cover today per class, the buildable ground of the solver (built-up
     and open classes, never tree cover, water or wetland), the part built on and the part reserved for trees.
  2. Emptied cells (the plan frees at least the scorecard's share of the built surface): land cover today, and
     the freed built surface by what it becomes (park, wetland, forest).
  3. Tree cover: cleared by the plan (0 by the solver's rule, the canopy inside the touched cells is reported),
     and planted (the reserve, and a canopy share of the freed land: an assumption, a potential at maturity).
  4. Biomass: lost where open ground is built on, an upper bound (the cell's biomass spread evenly over its
     vegetated ground, trees included); gained at maturity where canopy is planted (the city's own biomass per
     hectare of tree cover today): a potential, not counted in the "after" figure.
  5. Soil carbon: not computed, the toolkit layer is not live. The ground newly sealed and unsealed is reported.

Run:  uv run python tools/landcarbon.py --city seattle                 # table on the screen
      uv run python tools/landcarbon.py --city seattle --write --log   # data/landcarbon/, receipts
Method, limits and the table: docs/research/land-carbon.md
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import citybench  # noqa: E402
import designer  # noqa: E402

BUILT = "built-up"
TREES = "tree cover"
NO_VEGETATION = (BUILT, "water", "bare", "snow and ice")  # classes that carry no above-ground biomass in our rule
# Canopy share of freed built land once the new use is grown. Assumptions; a potential, never part of "after".
CANOPY_SHARE = {
    "park": {"value": 0.30, "status": "assumption",
             "source": "3-30-300 rule, 30% canopy per neighbourhood (docs/research/city-design-principles.md, S7)"},
    "forest": {"value": 1.0, "status": "assumption", "source": "a forest is closed canopy; no source"},
    "wetland": {"value": 0.0, "status": "assumption", "source": "no trees counted on wetland and water squares; no source"},
}
BIOMASS_TOLERANCE = 0.001  # our sum of the biomass band may differ from check_city's by this share


def account(area_ha: np.ndarray, cover: dict[str, np.ndarray], biomass: np.ndarray, homes_ha: np.ndarray,
            grown: np.ndarray, emptied: np.ndarray, freed_m2: np.ndarray, use: np.ndarray, green_reserve: float,
            canopy_share: dict[str, float], receiving_classes: tuple[str, ...] | None = None) -> dict:
    """The land account of one plan. All arrays are flat, one value per cell of the city.

    cover: share of each cell per land-cover class. biomass: Mg C per cell, NaN where the layer has no value.
    homes_ha: the solver's buildable ground per cell. grown / emptied: cells that gain residents / are emptied.
    freed_m2: built surface the plan frees per cell. use: what a freed cell becomes.
    """
    classes = list(cover)
    ha = {k: area_ha * cover[k] for k in classes}
    buildable_classes = receiving_classes if receiving_classes is not None else (BUILT,) + citybench.OPEN_CLASSES
    buildable_share = np.add.reduce([cover[k] for k in buildable_classes if k in cover])
    # The solver gives buildable ground as one figure per cell; we split it by class in proportion to the cell's shares.
    with np.errstate(divide="ignore", invalid="ignore"):
        per_share = np.where(buildable_share > 0, homes_ha / np.where(buildable_share > 0, buildable_share, 1.0), 0.0)
    buildable = {k: per_share * cover[k] if k in buildable_classes else np.zeros_like(area_ha)
                 for k in (BUILT,) + citybench.OPEN_CLASSES if k in cover}
    built_on = {k: v * (1.0 - green_reserve) for k, v in buildable.items()}

    total = lambda values, mask: float(values[mask].sum())  # noqa: E731
    tree_today = float(ha[TREES].sum())
    known = ~np.isnan(biomass)
    biomass_today = float(np.nansum(biomass))

    vegetated_ha = area_ha * (1.0 - np.add.reduce([cover[k] for k in NO_VEGETATION if k in cover]))
    open_built_on = np.add.reduce([v for k, v in built_on.items() if k not in NO_VEGETATION] or [np.zeros_like(area_ha)])
    with np.errstate(divide="ignore", invalid="ignore"):
        taken = np.where(vegetated_ha > 0, np.minimum(1.0, open_built_on / np.where(vegetated_ha > 0, vegetated_ha, 1.0)), 0.0)
    lost = float((np.nan_to_num(biomass) * taken)[grown].sum())

    freed_ha = freed_m2 / 10_000.0
    uses = sorted({str(u) for u in use[emptied]})
    freed_by_use = {u: total(freed_ha, emptied & (use == u)) for u in uses}
    reserve_ha = total(homes_ha, grown) * green_reserve
    planted = {u: freed_by_use[u] * canopy_share[u] for u in uses}
    planted_ha = reserve_ha + sum(planted.values())
    with_tree_and_value = known & (ha[TREES] > 0)
    tree_ha_with_value = float(ha[TREES][with_tree_and_value].sum())
    density = float(biomass[with_tree_and_value].sum() / tree_ha_with_value) if tree_ha_with_value > 0 else 0.0

    return {
        "city": {"area_ha": float(area_ha.sum()), "cover_ha": {k: float(ha[k].sum()) for k in classes}},
        "new_homes": {
            "cells": int(grown.sum()), "area_ha": total(area_ha, grown),
            "cover_today_ha": {k: total(ha[k], grown) for k in classes},
            "buildable_ha": total(homes_ha, grown),
            "buildable_by_class_ha": {k: total(v, grown) for k, v in buildable.items()},
            "built_on_ha": total(homes_ha, grown) * (1.0 - green_reserve),
            "built_on_by_class_ha": {k: total(v, grown) for k, v in built_on.items()},
            "reserved_for_trees_ha": reserve_ha,
            "tree_cover_inside_cells_ha": total(ha[TREES], grown),
        },
        "emptied": {
            "cells": int(emptied.sum()), "area_ha": total(area_ha, emptied),
            "cover_today_ha": {k: total(ha[k], emptied) for k in classes},
            "freed_built_ha": total(freed_ha, emptied), "freed_built_by_use_ha": freed_by_use,
            "tree_cover_inside_cells_ha": total(ha[TREES], emptied),
        },
        "tree_cover": {
            "today_ha": tree_today, "cleared_ha": 0.0, "after_ha": tree_today,
            "planted_potential_ha": planted_ha, "planted_by_source_ha": {"reserve in new districts": reserve_ha, **planted},
            "with_planting_at_maturity_ha": tree_today + planted_ha,
        },
        "biomass": {
            "today_mgc": biomass_today, "lost_upper_bound_mgc": lost, "after_mgc": biomass_today - lost,
            "open_ground_built_on_ha": total(open_built_on, grown),
            "open_ground_built_on_without_biomass_value_ha": total(open_built_on, grown & ~known),
            "city_cells_without_value": int((~known).sum()),
            "land_cells_without_value": int((~known & (cover.get("water", np.zeros_like(area_ha)) < 0.5)).sum()),
            "mgc_per_ha_of_tree_cover_today": density, "cells_with_tree_cover_and_value": int(with_tree_and_value.sum()),
            "planting_potential_mgc": planted_ha * density,
            "with_planting_at_maturity_mgc": biomass_today - lost + planted_ha * density,
        },
        "soil": {
            "carbon": None,
            "newly_sealed_ha": sum(total(v, grown) for k, v in built_on.items() if k != BUILT),  # bare ground included
            "unsealed_ha": total(freed_ha, emptied),
            "built_on_already_built_up_ha": total(built_on.get(BUILT, np.zeros_like(area_ha)), grown),
        },
    }


def run(key: str, root: Path, names: list[str] | None = None) -> tuple[dict, dict]:
    cards, styles, shared, city, context = designer.run(key, root, names)
    inputs, bands = city["inputs"], city["bands"]
    inside = inputs["inside"]
    cover = {b.split(":", 1)[1]: np.nan_to_num(bands[b])[inside] for b in bands if b.startswith("land_cover:")}
    area_ha, biomass = context["area_ha"][inside], bands["biomass"][inside]
    out = {}
    for card in cards[1:]:
        name = card["design"]
        style = styles[name]
        out[name] = account(area_ha, cover, biomass, inputs["homes_ha"], card["_grown"], card["_emptied"], card["_freed"],
                            card["_use"], style["green_reserve"], {u: c["value"] for u, c in CANOPY_SHARE.items()},
                            inputs.get("receiving_classes"))
        out[name]["title"] = style["title"]
        # The account must describe the plan the other tools report, not a drifted copy of it.
        assert abs(out[name]["new_homes"]["built_on_ha"] - card["style"]["receiving_ha"]) < 1e-6
        assert abs(out[name]["emptied"]["freed_built_ha"] - card["style"]["freed_built_ha"]) < 1e-6
    toolkit = toolkit_today(key, root)
    first = next(iter(out.values()))
    if toolkit["biomass_carbon_t"] is not None:
        off = abs(first["biomass"]["today_mgc"] - toolkit["biomass_carbon_t"]) / toolkit["biomass_carbon_t"]
        if off > BIOMASS_TOLERANCE:
            raise SystemExit(f"biomass today: our sum {first['biomass']['today_mgc']:,.0f} Mg C is {off:.2%} off check_city's "
                             f"{toolkit['biomass_carbon_t']:,.0f}")
    meta = {"city": city["name"], "key": key, "toolkit_today": toolkit, "canopy_share": CANOPY_SHARE,
            "sources": city["sources"] + ["tools/styles.json", "tools/scorecard_constants.json", "tools/energy_constants.json"]}
    return out, meta


def toolkit_today(key: str, root: Path) -> dict:
    """What check_city itself says about land today: biomass carbon, green land, and soil carbon (null while not live)."""
    city = next(c for c in citybench.CITIES if c["key"] == key)
    record = citybench.files_by_call_id(root)[city["check_city"]]
    land = record["response"]["payload"]["land_today"]
    return {"call_id": city["check_city"], "biomass_carbon_t": land.get("biomass_carbon_t"), "green_ha": land.get("green_ha"),
            "soil_carbon_t": land.get("soil_carbon_t")}


# --- output ---------------------------------------------------------------------------


def n(value: float, digits: int = 1) -> str:
    return f"{value:,.{digits}f}"


def markdown(out: dict, meta: dict) -> str:
    names = list(out)
    head = "| | " + " | ".join(out[s]["title"] for s in names) + " |"
    rule = "|---|" + "---|" * len(names)
    classes = [k for k in next(iter(out.values()))["city"]["cover_ha"]
               if any(out[s]["new_homes"]["cover_today_ha"][k] + out[s]["emptied"]["cover_today_ha"][k] >= 0.05 for s in names)]
    row = lambda label, pick, digits=1: f"| {label} | " + " | ".join(n(pick(out[s]), digits) for s in names) + " |"  # noqa: E731
    city = next(iter(out.values()))["city"]
    tk = meta["toolkit_today"]
    lines = [f"# {meta['city']}: land cover and land carbon of each style against today", "",
             "Written by `tools/landcarbon.py`; method and limits in [docs/research/land-carbon.md](../../docs/research/land-carbon.md). "
             "Our own model on toolkit grids. Hectares unless a row says otherwise.", "",
             f"The city today: {n(city['area_ha'])} ha, of it " +
             ", ".join(f"{k} {n(v)}" for k, v in city["cover_ha"].items() if v >= 0.05) +
             f". `check_city` ({tk['call_id']}): biomass {n(tk['biomass_carbon_t'], 0)} t C, green land {n(tk['green_ha'])} ha, "
             f"soil carbon {'not served' if tk['soil_carbon_t'] is None else n(tk['soil_carbon_t'], 0)}.", "",
             "## New-home cells: what is there today, and what the homes are built on", "", head, rule,
             row("Cells", lambda d: d["new_homes"]["cells"], 0), row("Area of those cells", lambda d: d["new_homes"]["area_ha"])]
    lines += [row(f"Today: {k}", lambda d, k=k: d["new_homes"]["cover_today_ha"][k]) for k in classes]
    lines += [row("Buildable ground (built-up and open classes)", lambda d: d["new_homes"]["buildable_ha"]),
              row("**Built on**", lambda d: d["new_homes"]["built_on_ha"])]
    lines += [row(f"Built on: {k}", lambda d, k=k: d["new_homes"]["built_on_by_class_ha"][k])
              for k in next(iter(out.values()))["new_homes"]["built_on_by_class_ha"]
              if any(out[s]["new_homes"]["built_on_by_class_ha"][k] >= 0.05 for s in names)]
    lines += [row("Built on: tree cover, water, wetland", lambda d: 0.0),
              row("Reserved for trees inside the new districts", lambda d: d["new_homes"]["reserved_for_trees_ha"]),
              "", "## Emptied cells: what is there today, and what the freed built land becomes", "", head, rule,
              row("Cells", lambda d: d["emptied"]["cells"], 0), row("Area of those cells", lambda d: d["emptied"]["area_ha"])]
    lines += [row(f"Today: {k}", lambda d, k=k: d["emptied"]["cover_today_ha"][k]) for k in classes]
    lines += [row("**Built surface freed**", lambda d: d["emptied"]["freed_built_ha"])]
    for u in sorted({u for s in names for u in out[s]["emptied"]["freed_built_by_use_ha"]}):
        lines.append(row(f"Becomes {u}", lambda d, u=u: d["emptied"]["freed_built_by_use_ha"].get(u, 0.0)))
    lines += ["", "## Tree cover and biomass, net", "", head, rule,
              row("Tree cover today", lambda d: d["tree_cover"]["today_ha"]),
              row("Cleared by the plan (rule: no home on tree cover)", lambda d: d["tree_cover"]["cleared_ha"]),
              row("**Tree cover after**", lambda d: d["tree_cover"]["after_ha"]),
              row("Planted, potential at maturity (assumption)", lambda d: d["tree_cover"]["planted_potential_ha"]),
              row("Tree cover with the planting grown", lambda d: d["tree_cover"]["with_planting_at_maturity_ha"]),
              row("Biomass today, Mg C", lambda d: d["biomass"]["today_mgc"], 0),
              row("Vegetated open ground built on", lambda d: d["biomass"]["open_ground_built_on_ha"]),
              row("Lost on that ground, upper bound, Mg C", lambda d: d["biomass"]["lost_upper_bound_mgc"], 0),
              row("**Biomass after, Mg C**", lambda d: d["biomass"]["after_mgc"], 0),
              row("Planting, potential at maturity (assumption), Mg C", lambda d: d["biomass"]["planting_potential_mgc"], 0),
              row("Biomass with the planting grown, Mg C", lambda d: d["biomass"]["with_planting_at_maturity_mgc"], 0),
              "", "## Soil", "", head, rule,
              "| Soil carbon | " + " | ".join("not computed" for _ in names) + " |",
              row("Open ground newly sealed (grassland, cropland, bare)", lambda d: d["soil"]["newly_sealed_ha"]),
              row("Built on ground that is built-up already", lambda d: d["soil"]["built_on_already_built_up_ha"]),
              row("Built surface unsealed", lambda d: d["soil"]["unsealed_ha"]), ""]
    return "\n".join(lines)


def own_numbers(key: str, name: str, d: dict) -> list[tuple[str, str, str]]:
    base = f"{key}.landcarbon.{name}"
    nh, em, tc, bm, so = d["new_homes"], d["emptied"], d["tree_cover"], d["biomass"], d["soil"]
    values = [("new_homes.cells", nh["cells"], "cells"), ("new_homes.area_ha", nh["area_ha"], "ha"),
              ("new_homes.buildable_ha", nh["buildable_ha"], "ha"), ("new_homes.built_on_ha", nh["built_on_ha"], "ha"),
              ("new_homes.reserved_for_trees_ha", nh["reserved_for_trees_ha"], "ha"),
              ("new_homes.tree_cover_inside_cells_ha", nh["tree_cover_inside_cells_ha"], "ha"),
              ("new_homes.built_on_open_ha", bm["open_ground_built_on_ha"], "ha"),
              ("emptied.cells", em["cells"], "cells"), ("emptied.area_ha", em["area_ha"], "ha"),
              ("emptied.freed_built_ha", em["freed_built_ha"], "ha"),
              ("emptied.tree_cover_inside_cells_ha", em["tree_cover_inside_cells_ha"], "ha"),
              ("tree_cover.today_ha", tc["today_ha"], "ha"), ("tree_cover.cleared_ha", tc["cleared_ha"], "ha"),
              ("tree_cover.after_ha", tc["after_ha"], "ha"), ("tree_cover.planted_potential_ha", tc["planted_potential_ha"], "ha"),
              ("tree_cover.with_planting_at_maturity_ha", tc["with_planting_at_maturity_ha"], "ha"),
              ("biomass.today_mgc", bm["today_mgc"], "Mg C"), ("biomass.lost_upper_bound_mgc", bm["lost_upper_bound_mgc"], "Mg C"),
              ("biomass.after_mgc", bm["after_mgc"], "Mg C"), ("biomass.planting_potential_mgc", bm["planting_potential_mgc"], "Mg C"),
              ("biomass.with_planting_at_maturity_mgc", bm["with_planting_at_maturity_mgc"], "Mg C"),
              ("biomass.mgc_per_ha_of_tree_cover_today", bm["mgc_per_ha_of_tree_cover_today"], "Mg C per ha"),
              ("soil.newly_sealed_ha", so["newly_sealed_ha"], "ha"), ("soil.unsealed_ha", so["unsealed_ha"], "ha"),
              ("soil.built_on_already_built_up_ha", so["built_on_already_built_up_ha"], "ha")]
    values += [(f"new_homes.built_on.{k.replace(' ', '_')}_ha", v, "ha") for k, v in nh["built_on_by_class_ha"].items()]
    values += [(f"emptied.becomes.{u}_ha", v, "ha") for u, v in em["freed_built_by_use_ha"].items()]
    return [(f"{base}.{k}", json.dumps(round(v, 1) if u != "cells" else int(v)), u) for k, v, u in values]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--city", default="seattle")
    parser.add_argument("--styles", default="", help="comma-separated style names; default all in tools/styles.json")
    parser.add_argument("--write", action="store_true", help="data/landcarbon/<city>.json and .md")
    parser.add_argument("--log", action="store_true", help="log the numbers as own numbers (calllog)")
    args = parser.parse_args(argv)
    root = citybench.repo_root()
    out, meta = run(args.city, root, [s for s in args.styles.split(",") if s] or None)
    text = markdown(out, meta)
    print(text)
    if args.write:
        folder = root / "data" / "landcarbon"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{args.city}.json").write_text(json.dumps({**meta, "styles": out}, indent=1, ensure_ascii=False) + "\n")
        (folder / f"{args.city}.md").write_text(text)
        print(f"wrote data/landcarbon/{args.city}.json and .md")
    if args.log:
        import calllog

        for name, d in out.items():
            calllog.make_own_record(
                root, step=f"tools/landcarbon.py style {name}: the plan of tools/designer.py on the 100 m grids; land cover of the "
                           "new-home and emptied cells from the land_cover class shares; buildable ground split by class in proportion; "
                           "tree cover cleared 0 by the solver's rule; biomass lost = cell biomass x open ground built on / vegetated "
                           "ground of the cell (upper bound); planting potential = reserve + canopy share of freed land (assumption) x "
                           "biomass only in cells with positive tree cover and a known biomass value / tree hectares in those same cells",
                sources=meta["sources"] + ["tools/landcarbon.py"], numbers=own_numbers(args.city, name, d), writer="tools/landcarbon.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
