"""Designer loop (#i53): run each city style through the re-housing solver and the scorecard, compare, draw.

A style (tools/styles.json) is a set of parameters: density cap, site coverage, height limit, share of new
ground kept as trees, and what the emptied land becomes. For each style:

  1. tools/rehousing.py (rules v2, new homes outside both floods, grow from the edge of today's town)
  2. tools/scorecard.py on the plan: hazard rows, power, roof shading, land given back, green and rail access
  3. building heights per receiving cell: floors = residents x m2 of floor per person
                                                  / (buildable m2 x (1 - green reserve) x residential share x site coverage)
  4. a GeoJSON for the twin: new-home cells with residents, floors and height; emptied cells with their new use

The designer (a person, or Claude) reads the comparison, changes a style or adds one, runs again, and writes
down which style and why. Everything is our own model on toolkit data; the style parameters are labelled
assumptions with the benchmark each comes from.

Run:  uv run python tools/designer.py                        # Kōchi, all styles, table on the screen
      uv run python tools/designer.py --write --maps --log   # data/styles/, docs/research/img/styles-kochi.png, receipts
Method and the comparison: docs/research/styles.md
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import autocity_registry  # noqa: E402
import citybench  # noqa: E402
import energy  # noqa: E402
import heritage  # noqa: E402
import rehousing  # noqa: E402
import scorecard  # noqa: E402

STYLES_FILE = Path(__file__).with_name("styles.json")


def load_styles(path: Path = STYLES_FILE) -> tuple[dict, dict]:
    raw = json.loads(path.read_text())
    shared = {k: v["value"] for k, v in raw.pop("_shared").items()}
    return shared, raw


def floors_needed(residents: np.ndarray, homes_ha: np.ndarray, style: dict, shared: dict, floor_m2: float) -> np.ndarray:
    """Storeys a cell needs to house its residents in the style's blocks; 0 where there is no buildable ground."""
    footprint_m2 = homes_ha * 10_000 * (1.0 - style["green_reserve"]) * shared["residential_share"] * style["site_coverage"]
    with np.errstate(divide="ignore", invalid="ignore"):
        floors = np.where(footprint_m2 > 0, residents * floor_m2 / footprint_m2, 0.0)
    return np.ceil(np.round(floors, 6))


def fit_height_limit(style: dict, shared: dict, floor_m2: float) -> dict:
    """The style with its density cap lowered until the blocks fit its own height limit.

    The caps of styles.json reach their benchmark height at 40 m2 of floor per person (Japan). Where a person has
    more floor (United States 62.4 m2) the same cap needs more storeys than the style allows, so the cap gives way:
    cap <= max_floors x residential share x site coverage x 10,000 m2 / floor m2 per person.
    """
    limit = math.floor(style["max_floors"] * shared["residential_share"] * style["site_coverage"] * 10_000 / floor_m2)
    if limit >= style["cap"]:
        return style
    return dict(style, cap=limit, cap_of_style=style["cap"])


def cell_polygon(transform, row: int, col: int) -> list:
    west, north = transform * (col, row)
    east, south = transform * (col + 1, row + 1)
    r = lambda v: round(float(v), 6)  # noqa: E731
    return [[[r(west), r(north)], [r(east), r(north)], [r(east), r(south)], [r(west), r(south)], [r(west), r(north)]]]


def measures_for(shares: dict[str, np.ndarray], table: dict) -> tuple[np.ndarray, np.ndarray]:
    """Per cell the hazard it would be emptied for and the measure that follows (#i77).

    The hazard is the one with the largest share in the cell, if that share reaches `min_share`; ties go to the
    earlier entry of `order`. Liquefiable ground that the coastal flood also touches gets the water's-edge measure.
    A cell no zone covers that far keeps the style's own use: hazard "", measure "".
    """
    order = table["order"]
    stack = np.vstack([shares[h] for h in order])
    best = np.argmax(stack, axis=0)  # argmax returns the first of equal shares, so `order` breaks ties
    reached = stack.max(axis=0) >= table["min_share"]
    hazard = np.where(reached, np.array(order)[best], "")
    by = table["by_hazard"]
    measure = np.array([by[h]["measure"] if h else "" for h in hazard], dtype=object)
    edge = (hazard == "liquefaction") & (shares["flood_coast"] > 0)
    measure[edge] = by["liquefaction_at_the_water"]["measure"]
    return hazard, measure


def plan_settings(style: dict, shared: dict, inputs: dict) -> dict:
    """The solver settings of a style beyond its cap: the edge rule, the trees kept, if switched on in
    styles.json the margin around the flood and wildfire zones, and the historic districts held still when the
    city has a file of them (tools/heritage.py). rationale.py and stress.py solve with the same."""
    cells = int(shared.get("margin_cells", 0))
    if "_held" not in inputs:
        inputs["_held"] = heritage.kept_cells(inputs, citybench.repo_root())
    return {"receive_outside": tuple(shared.get("receive_outside", rehousing.DEFAULT_RECEIVE_OUTSIDE)),
            "empty_hazard_zones": style.get("empty_hazard_zones", False),
            "exclude_grassland": style.get("exclude_grassland", False),
            "edge_m": shared["edge_m"], "green_reserve": style["green_reserve"],
            "tolerance": style.get("tolerance", rehousing.TOLERANCE),
            "also_barred": rehousing.edge_margin(inputs, cells) if cells else None, "held": inputs["_held"]}


def rules_of_city(shared: dict, key: str) -> dict:
    """The shared settings with the city's own values laid over them (`by_city` in styles.json): a rule the team
    switched on for one city leaves the plans of the others as they are."""
    return {**{k: v for k, v in shared.items() if k != "by_city"}, **shared.get("by_city", {}).get(key, {})}


def city_style(name: str, style: dict, shared: dict, floor_m2: float) -> dict:
    overrides = shared.get("style_rules", {}).get(name, {})
    return fit_height_limit({**style, **overrides}, shared, floor_m2)


def built_of_plan(inputs: dict, plan: np.ndarray, style: dict, shared: dict) -> np.ndarray:
    """Built m2 (footprint) per cell after the plan, kept physical (#i98).

    The solver's own figure (rehousing.built_after) is an upper estimate that keeps its "no built m2 row rises"
    rule safe: every arriving resident brings the larger of the city's mean built m2 per resident and the receiving
    cell's own. On a cell with few residents and much built surface today that is many times the cell's area.
    Here the buildings that stay are counted as the solver counts them, and the new homes add at most the footprint
    of the style's blocks on that cell, the same ground floors_needed() stacks the storeys on:
        buildable m2 x (1 - green reserve) x residential share x site coverage
    and a cell never carries more footprint than its own area, or than it carries today if that is more.
    Cell by cell this is at most the solver's figure, so no hazard row can rise because of it.
    Held cells (historic districts, tools/heritage.py) keep all their built m2: the buildings stay, the residents move."""
    today, built, held = inputs["today"], inputs["built"], inputs.get("_held")
    solver = rehousing.built_after(today, plan, built, "v2", held)
    stays = built * np.where(today > 0, np.minimum(1.0, plan / np.where(today > 0, today, 1.0)), 1.0)
    if held is not None:
        stays = np.where(held, built, stays)
    blocks = inputs["homes_ha"] * 10_000 * (1.0 - style["green_reserve"]) * shared["residential_share"] * style["site_coverage"]
    new_homes = np.minimum(np.maximum(0.0, solver - stays), blocks)
    return np.minimum(stays + new_homes, np.maximum(built, inputs["area_ha"] * 10_000))


def design(name: str, style: dict, shared: dict, city: dict, context: dict, floor_m2: float) -> dict:
    inputs, bands = city["inputs"], city["bands"]
    result = rehousing.evaluate(inputs, style["cap"], rules="v2", **plan_settings(style, shared, inputs))
    plan = result["_plan"]
    built = built_of_plan(inputs, plan, style, shared)
    card = scorecard.score(name, bands, scorecard.full(inputs, plan), np.nan_to_num(scorecard.full(inputs, built)), context, result)

    today = inputs["today"]
    grown = plan > today + 0.5
    floors = floors_needed(plan, inputs["homes_ha"], style, shared, floor_m2)
    freed = np.maximum(0.0, inputs["built"] - built)
    emptied = (inputs["built"] > 0) & (freed >= context["constants"]["park_if_built_freed_share"] * inputs["built"])
    flood = np.maximum(inputs["shares"]["flood_river"], inputs["shares"]["flood_coast"])
    new_floors = floors[grown]
    card["style"] = {
        "title": style["title"], "cap": style["cap"], "max_floors": style["max_floors"],
        "floor_m2_per_person": floor_m2,
        "receiving_cells": int(grown.sum()),
        "receiving_ha": float((inputs["homes_ha"][grown] * (1.0 - style["green_reserve"])).sum()),
        "trees_kept_on_new_ground_ha": float((inputs["homes_ha"][grown] * style["green_reserve"]).sum()),
        "floors_median": float(np.median(new_floors)) if new_floors.size else 0.0,
        "floors_max": float(new_floors.max()) if new_floors.size else 0.0,
        "cells_over_height_limit": int((new_floors > style["max_floors"]).sum()),
        "freed_cells": int(emptied.sum()),
        "freed_land_becomes": style["freed_land_becomes"],
        "freed_dry_land_becomes": style["freed_dry_land_becomes"],
        "freed_built_ha": float(freed[emptied].sum() / 10_000),
        "freed_built_ha_in_flood_zone": float((freed * flood)[emptied].sum() / 10_000),
    }
    card["_plan"], card["_floors"], card["_grown"], card["_emptied"], card["_freed"] = plan, floors, grown, emptied, freed
    card["_built"] = built
    card["_use"] = np.where(flood >= 0.5, style["freed_land_becomes"], style["freed_dry_land_becomes"])
    hazard, measure = measures_for(inputs["shares"], shared["measures"])
    card["_emptied_for"], card["_measure"] = hazard, np.where(measure == "", card["_use"], measure)
    card["style"]["measures"] = [
        {"measure": str(m), "emptied_for": sorted({str(h) for h in hazard[emptied & (card["_measure"] == m)] if h}),
         "cells": int((emptied & (card["_measure"] == m)).sum()),
         "freed_built_ha": float(freed[emptied & (card["_measure"] == m)].sum() / 10_000)}
        for m in sorted(set(card["_measure"][emptied].tolist()), key=lambda m: -freed[emptied & (card["_measure"] == m)].sum())]
    return card


def geojson(card: dict, style: dict, shared: dict, inputs: dict, transform) -> dict:
    rows, cols = np.nonzero(inputs["inside"])
    feats = []
    for i in np.nonzero(card["_grown"])[0]:
        f = int(card["_floors"][i])
        feats.append({"type": "Feature", "geometry": {"type": "Polygon", "coordinates": cell_polygon(transform, rows[i], cols[i])},
                      "properties": {"kind": "new homes", "style": card["design"], "residents": round(float(card["_plan"][i]), 1),
                                     "residents_today": round(float(inputs["today"][i]), 1), "floors": f,
                                     "height_m": round(f * shared["storey_m"], 1)}})
    for i in np.nonzero(card["_emptied"])[0]:
        feats.append({"type": "Feature", "geometry": {"type": "Polygon", "coordinates": cell_polygon(transform, rows[i], cols[i])},
                      "properties": {"kind": str(card["_use"][i]), "style": card["design"],
                                     "residents": round(float(card["_plan"][i]), 1), "residents_today": round(float(inputs["today"][i]), 1),
                                     "measure": str(card["_measure"][i]), "emptied_for": str(card["_emptied_for"][i]) or None,
                                     "built_m2_freed": round(float(card["_freed"][i]), 0),
                                     "flood_share": round(float(max(inputs["shares"]["flood_river"][i], inputs["shares"]["flood_coast"][i])), 3)}})
    return {"type": "FeatureCollection",
            "note": "Our own model (tools/designer.py) on toolkit data; 100 m cells; style parameters are assumptions, see docs/research/styles.md",
            "features": feats}


def run(key: str, root: Path, names: list[str] | None = None, rules: dict | None = None) -> tuple[list[dict], dict, dict, dict, dict]:
    """`rules`: solver settings to try instead of the city's accepted autocity rules file (tools/autocity/README.md)."""
    shared, styles = load_styles()
    shared = rules_of_city(shared, key)
    shared, styles, rules_file = autocity_registry.overlay(key, shared, styles, root, rules)
    city, context = scorecard.city_context(key, root)
    if shared.get("receiving_classes") is not None:
        inputs = city["inputs"]
        inputs["receiving_classes"] = tuple(shared["receiving_classes"])
        inputs["homes_ha"] = np.add.reduce([inputs["homes_ha_by_class"][c] for c in inputs["receiving_classes"]])
    if rules_file is not None:
        city["sources"] = city["sources"] + [str(rules_file.relative_to(root))]
    floor_m2 = energy.value(context["energy_constants"], "floor_m2_per_person", context["country"])
    today = scorecard.score("today", city["bands"], city["bands"]["population"], np.nan_to_num(city["bands"]["built_surface"]), context)
    styles = {n: city_style(n, style, shared, floor_m2) for n, style in styles.items()}
    styles = {n: dict(style, tolerance=0.) if n in shared.get("require_zero_residual_styles", []) else style
              for n, style in styles.items()}
    cards = [today] + [design(n, styles[n], shared, city, context, floor_m2) for n in (names or list(styles))]
    for card in cards[1:]:
        if card["design"] in shared.get("require_zero_residual_styles", []):
            residual = sum(v["residents"] for v in card["hazards"].values())
            if residual > 1e-5:
                raise ValueError(f"Required zero-zone plan infeasible: {residual} weighted residents remain")
            if card["style"]["cells_over_height_limit"]:
                raise ValueError("Required zero-zone plan exceeds the style height limit")
    return cards, styles, shared, city, context


# --- output ---------------------------------------------------------------------------


def pct(v):
    return "n/a" if v is None else f"{v:.0%}"


def markdown(cards: list[dict], styles: dict, name: str, shared: dict | None = None) -> str:
    today, rest = cards[0], cards[1:]
    outside = tuple((shared or {}).get("receive_outside", rehousing.DEFAULT_RECEIVE_OUTSIDE))
    margin = int((shared or {}).get("margin_cells", 0))
    where = "outside both floods" if outside == rehousing.DEFAULT_RECEIVE_OUTSIDE else f"outside {len(outside)} worst-case zones ({', '.join(outside)})"
    if margin:
        where += f", {margin * 100} m away from the flood and wildfire zones"
    if (shared or {}).get("receiving_classes"):
        where += ", receiving ground restricted to " + ", ".join(shared["receiving_classes"])
    head = ["Today"] + [styles[c["design"]]["title"] for c in rest]
    rows = []

    def row(label, f_today, f):
        rows.append(f"| {label} | {f_today} | " + " | ".join(f(c) for c in rest) + " |")

    row("Density cap, residents per ha of new homes ground", "", lambda c: f"{c['style']['cap']:.0f}")
    row("Floors of the new blocks, median (max; limit)", "", lambda c: f"{c['style']['floors_median']:.0f} ({c['style']['floors_max']:.0f}; {c['style']['max_floors']})")
    row("New homes ground, ha (trees kept on it, ha)", "", lambda c: f"{c['style']['receiving_ha']:,.0f} ({c['style']['trees_kept_on_new_ground_ha']:,.0f})")
    row("Residents moved", "0", lambda c: f"{c['moved']:,.0f}")
    row("Mean move, km; of the movers within 3 km", "", lambda c: f"{c['mean_move_km']:.1f}; {pct(c['share_moved_within_3km'])}")
    for h in citybench.ZONE_BANDS:
        t = today["hazards"][h]["residents"]
        row(f"Residents in {h}", f"{t:,.0f}", lambda c, h=h, t=t: f"{c['hazards'][h]['residents']:,.0f} ({(c['hazards'][h]['residents'] - t) / t:+.0%})")
    row("Largest rise of any hazard row, residents or built m²", "", lambda c: f"{max(max(v['residents'] - today['hazards'][h]['residents'], v['built_m2'] - today['hazards'][h]['built_m2']) for h, v in c['hazards'].items()):,.1f}")
    row("Rooftop solar outside both flood zones, MWp", f"{today['power']['rooftop_mwp_outside_flood_zones']:,.0f}", lambda c: f"{c['power']['rooftop_mwp_outside_flood_zones']:,.0f}")
    row("Battery for a 72 h grid cut, MWh", f"{today['power']['battery_mwh_for_cut']:,.0f}", lambda c: f"{c['power']['battery_mwh_for_cut']:,.0f}")
    row("Cooling saved by panels shading roofs, GWh a year", f"{today['shade']['electricity_gwh_per_year']:,.1f}", lambda c: f"{c['shade']['electricity_gwh_per_year']:,.1f}")
    row("Built land given back, ha (of it in a flood zone)", "", lambda c: f"{c['style']['freed_built_ha']:,.0f} ({c['style']['freed_built_ha_in_flood_zone']:,.0f})")
    row("What emptied land becomes: flood land; dry land", "", lambda c: f"{c['style']['freed_land_becomes']}; {c['style']['freed_dry_land_becomes']}")
    row("Measure per emptied cell by its hazard, ha of built land (#i77)", "",
        lambda c: "; ".join(f"{m['measure']} {m['freed_built_ha']:,.0f}" for m in c["style"]["measures"]))
    row("Residents within 300 m of green", pct(today["life"]["share_within_300m_of_green"]), lambda c: pct(c["life"]["share_within_300m_of_green"]))
    row("Residents within 500 m of a railway line", pct(today["life"]["share_within_500m_of_rail"]), lambda c: pct(c["life"]["share_within_500m_of_rail"]))
    return "\n".join([f"# Styles compared: {name}", "",
                      f"Rules v2, new homes {where} and within 300 m of today's town; a style's density cap is lowered "
                      "where the city's floor area per person would push the blocks over the style's height limit. Our own model on toolkit data "
                      "(`tools/designer.py`); method and assumptions in `docs/research/styles.md`.", "",
                      "| | " + " | ".join(head) + " |", "|---|" + "---|" * len(head)] + rows) + "\n"


def draw_maps(cards: list[dict], styles: dict, city: dict, context: dict, root: Path, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import rasterio
    from matplotlib.colors import ListedColormap
    from rasterio.warp import Resampling, reproject

    inputs = city["inputs"]
    tr = inputs["profile"]["transform"]
    shape = inputs["shape"]
    scene = json.loads((root / "data" / "scenes" / f"{inputs['city']['key']}.json").read_text())
    west, south, east, north = scene["bbox"]
    fine = 3
    dst_tr = rasterio.Affine(tr.a / fine, 0, west, 0, tr.e / fine, north)
    rows, cols = int((north - south) / -tr.e * fine), int((east - west) / tr.a * fine)
    rgb = np.zeros((3, rows, cols), np.uint8)
    with rasterio.open(root / "data" / "scenes" / f"{inputs['city']['key']}.tif") as sc:
        for b in range(3):
            reproject(rasterio.band(sc, b + 1), rgb[b], dst_transform=dst_tr, dst_crs="EPSG:4326", resampling=Resampling.bilinear)
    gray = rgb.mean(0) / 255.0
    lo, hi = np.percentile(gray, 2), np.percentile(gray, 98)
    gray = np.clip((gray - lo) / (hi - lo), 0, 1) * 0.7 + 0.15
    extent = [tr.c, tr.c + tr.a * shape[1], tr.f + tr.e * shape[0], tr.f]
    flood = np.zeros(shape)
    flood[inputs["inside"]] = inputs["shares"]["flood_river"]
    use_colour = {"forest": "#1b7837", "wetland": "#2c7fb8", "park": "#7fbc41"}

    rest = cards[1:]
    fig, axes = plt.subplots(1, len(rest), figsize=(7.5 * len(rest), 7.2), constrained_layout=True)
    for ax, c in zip(np.atleast_1d(axes), rest):
        st = c["style"]
        ax.imshow(gray, cmap="gray", extent=[west, east, south, north], vmin=0, vmax=1)
        for use, colour in use_colour.items():
            emptied = np.full(shape, np.nan)
            emptied[inputs["inside"]] = np.where(c["_emptied"] & (c["_use"] == use), 1.0, np.nan)
            ax.imshow(emptied, cmap=ListedColormap([colour]), extent=extent, alpha=0.75, interpolation="nearest")
        floors = np.full(shape, np.nan)
        floors[inputs["inside"]] = np.where(c["_grown"], c["_floors"], np.nan)
        im = ax.imshow(floors, cmap="YlOrRd", vmin=1, vmax=8, extent=extent, interpolation="nearest")
        ax.imshow(np.where(inputs["rail_full"], 1.0, np.nan), cmap=ListedColormap(["#111111"]), extent=extent, interpolation="nearest")
        ax.contour(np.linspace(extent[0], extent[1], shape[1]), np.linspace(extent[3], extent[2], shape[0]), flood,
                   levels=[0.5], colors="#00d5ff", linewidths=0.6)
        ax.set_xlim(west, east)
        ax.set_ylim(south, north)
        ax.set_aspect(1 / math.cos(math.radians((south + north) / 2)))
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_title(f"{styles[c['design']]['title']}: {st['cap']:.0f}/ha, {st['floors_median']:.0f} floors, "
                     f"emptied: flood land → {st['freed_land_becomes']}, dry → {st['freed_dry_land_becomes']}\n{c['moved']:,.0f} move; river flood "
                     f"{(c['hazards']['flood_river']['residents'] / cards[0]['hazards']['flood_river']['residents'] - 1):+.0%}, "
                     f"green ≤300 m {c['life']['share_within_300m_of_green']:.0%}", fontsize=11)
    fig.colorbar(im, ax=axes, shrink=0.6, label="floors of the new blocks")
    fig.suptitle(f"{city['name']}: three styles, same locks (everyone stays, no hazard row up, rail access kept). Black: railways; "
                 "cyan: 1-in-500-year river flood; emptied land: dark green forest, blue wetland, light green park. Our model, tools/designer.py",
                 fontsize=11)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=100)
    plt.close(fig)


def own_numbers(key: str, c: dict) -> list[tuple[str, str, str]]:
    base = f"{key}.styles.{c['design']}"
    st = c["style"]
    values = [("moved", c["moved"], "residents"), ("mean_move_km", c["mean_move_km"], "km"),
              ("floors_median", st["floors_median"], "floors"), ("receiving_ha", st["receiving_ha"], "ha"),
              ("freed_built_ha", st["freed_built_ha"], "ha"),
              ("rooftop_mwp_outside_flood", c["power"]["rooftop_mwp_outside_flood_zones"], "MWp"),
              ("battery_mwh", c["power"]["battery_mwh_for_cut"], "MWh"),
              ("within_300m_green", c["life"]["share_within_300m_of_green"], "share"),
              ("within_500m_rail", c["life"]["share_within_500m_of_rail"], "share")]
    values += [(f"measure.{m['measure'].replace(' ', '_')}.freed_built_ha", m["freed_built_ha"], "ha") for m in st["measures"]]
    values += [(f"{h}.residents", v["residents"], "residents") for h, v in c["hazards"].items()]
    values += [(f"{h}.built_m2", v["built_m2"], "m2") for h, v in c["hazards"].items()]
    return [(f"{base}.{n}", json.dumps(round(v, 4 if u == "share" else 1)), u) for n, v, u in values if v is not None]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--city", default="kochi")
    parser.add_argument("--styles", default="", help="comma-separated style names; default all in tools/styles.json")
    parser.add_argument("--write", action="store_true", help="data/styles/<city>.json, .md and one GeoJSON per style")
    parser.add_argument("--maps", action="store_true", help="docs/research/img/styles-<city>.png")
    parser.add_argument("--log", action="store_true", help="log the numbers as own numbers (calllog)")
    args = parser.parse_args(argv)
    root = citybench.repo_root()
    cards, styles, shared, city, context = run(args.city, root, [s for s in args.styles.split(",") if s] or None)
    text = markdown(cards, styles, city["name"], shared)
    print(text)
    clean = [{k: v for k, v in c.items() if not k.startswith("_")} for c in cards]
    if args.write:
        out = root / "data" / "styles"
        out.mkdir(parents=True, exist_ok=True)
        (out / f"{args.city}.json").write_text(json.dumps({"city": city["name"], "shared": shared, "styles": styles,
                                                           "designs": clean}, indent=1, ensure_ascii=False) + "\n")
        (out / f"{args.city}.md").write_text(text)
        for c in cards[1:]:
            gj = geojson(c, styles[c["design"]], shared, city["inputs"], city["inputs"]["profile"]["transform"])
            (out / f"{args.city}-{c['design']}.geojson").write_text(json.dumps(gj, separators=(",", ":")) + "\n")
        print(f"wrote data/styles/{args.city}.json, .md and {len(cards) - 1} GeoJSON files")
    if args.maps:
        path = root / "docs" / "research" / "img" / f"styles-{args.city}.png"
        draw_maps(cards, styles, city, context, root, path)
        print(f"wrote {path.relative_to(root)}")
    if args.log:
        import calllog

        for c in cards[1:]:
            calllog.make_own_record(
                root, step=f"tools/designer.py style {c['design']} (tools/styles.json): rehousing.py rules v2 with the style's cap, "
                           "green reserve and the 300 m edge rule, then scorecard.py on the plan; floors from residents, floor m2 "
                           "per person, residential share and site coverage",
                sources=city["sources"] + ["tools/styles.json", "tools/scorecard_constants.json", "tools/energy_constants.json"],
                numbers=own_numbers(args.city, c), writer="tools/designer.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
