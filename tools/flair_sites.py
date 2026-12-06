"""Hazard check of the Flair building sites (docs/research/flair-buildings.md).

Each candidate site of data/flair/<city>-sites.json is turned into cells of the city's 100 m grid and read
against the five worst-case zones and the plan of a style (tools/designer.py):

  touches     the zones whose share is above citybench.TOUCHED on any of the site's cells
  residents   today and in the plan, on the site's cells, total and inside each touched zone
  clear       the site's cells where no zone the design does not answer ("answers") is touched
  verdict     pass when every cell is clear, new homes touch no flood zone (the plan's rule: no new homes in
              either flood zone), and open ground (park, marsh) keeps no residents of the plan. An aerial line is
              only reported: its stations are checked as sites of their own. A pass says the design fits its
              ground; it does not take anybody out of the exposure count
  nearest     for a failing point: the nearest cell outside all five zones, and how far it is

Uses: homes (new homes), kept_homes (homes that stay, e.g. heritage), occupied, workplace, open, and the reported
uses aerial (a line over the city) and retrofit (a measure on buildings wherever they stand), checked by no rule.
"empty_only": true keeps only cells with no building and no resident today (water for floating sites).

A site is a point (its cell), a line (the cells it crosses), a polygon (the cells it touches), a heritage district
(data/heritage) or a set of cells derived from the plan:

  receiving_cells      the plan's new-home cells
  emptied_cells        cells the plan empties, inside the site's bbox, in a flood or the liquefaction zone (the valley floor)
  shelter_sites        the cells of data/siting/<city>-shelters.geojson
  kept_built_in_flood  cells in either flood zone, inside the bbox, that keep built m2 and have no residents in the plan
  built_in_zone        cells in the site's zone that keep built m2 in the plan

Our own model on toolkit data: hand-drawn outlines are approximate, a cell is touched by any part of a site.

Run:  uv run python tools/flair_sites.py --city seattle                  # table on the screen
      uv run python tools/flair_sites.py --city seattle --write --log    # data/flair/<city>.json and .md, receipts
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from rasterio import features

sys.path.insert(0, str(Path(__file__).resolve().parent))
import citybench  # noqa: E402
import designer  # noqa: E402

ZONES = ("flood_river", "flood_coast", "liquefaction", "landslide", "wildfire")
FLOOD = ("flood_river", "flood_coast")
REPORTED = ("aerial", "retrofit")  # uses that are reported, not judged
OPEN_RESIDENTS_MAX = 0.5  # open ground passes with fewer plan residents than this (rounding of the solver)


def full_mask(geometry: dict, inputs: dict) -> np.ndarray:
    """Grid cells (full grid) that any part of the geometry touches."""
    return features.rasterize([geometry], out_shape=inputs["shape"], transform=inputs["profile"]["transform"],
                              fill=0, all_touched=True, dtype="uint8").astype(bool)


def in_bbox(inputs: dict, bbox: list[float]) -> np.ndarray:
    """City cells (inside order) whose centre lies in bbox = [west, south, east, north]."""
    transform = inputs["profile"]["transform"]
    rows, cols = np.nonzero(inputs["inside"])
    lon = transform.c + (cols + 0.5) * transform.a
    lat = transform.f + (rows + 0.5) * transform.e
    return (lon >= bbox[0]) & (lon <= bbox[2]) & (lat >= bbox[1]) & (lat <= bbox[3])


def site_cells(site: dict, inputs: dict, card: dict, root: Path, key: str) -> np.ndarray:
    """Boolean over the city's cells (inside order)."""
    mask = _cells(site, inputs, card, root, key)
    if site.get("empty_only"):
        mask &= (inputs["built"] <= 0) & (inputs["today"] <= 0)
    return mask


def _cells(site: dict, inputs: dict, card: dict, root: Path, key: str) -> np.ndarray:
    inside = inputs["inside"]
    if "point" in site:
        return full_mask({"type": "Point", "coordinates": site["point"]}, inputs)[inside]
    if "line" in site:
        return full_mask({"type": "LineString", "coordinates": site["line"]}, inputs)[inside]
    if "polygon" in site:
        return full_mask({"type": "Polygon", "coordinates": [site["polygon"]]}, inputs)[inside]
    if "heritage" in site:
        districts = json.loads((root / "data" / "heritage" / f"{key}-districts.geojson").read_text())["features"]
        shape = next(f["geometry"] for f in districts if (f.get("properties") or {}).get("name") == site["heritage"])
        return full_mask(shape, inputs)[inside]
    plan, built = card["_plan"], card["_built"]
    shares = inputs["shares"]
    derive = site["derive"]
    if derive == "receiving_cells":
        return card["_grown"].copy()
    if derive == "emptied_cells":
        floor = np.maximum.reduce([shares[z] for z in FLOOD + ("liquefaction",)]) > citybench.TOUCHED
        return card["_emptied"] & floor & in_bbox(inputs, site["bbox"])
    if derive == "shelter_sites":
        points = json.loads((root / "data" / "siting" / f"{key}-shelters.geojson").read_text())["features"]
        mask = np.zeros(inputs["shape"], bool)
        for f in points:
            mask |= full_mask(f["geometry"], inputs)
        return mask[inside]
    if derive == "kept_built_in_flood":
        flood = np.maximum.reduce([shares[z] for z in FLOOD]) > citybench.TOUCHED
        return flood & (built > 0) & (plan < OPEN_RESIDENTS_MAX) & in_bbox(inputs, site["bbox"])
    if derive == "built_in_zone":
        return (shares[site["zone"]] > citybench.TOUCHED) & (built > 0)
    raise ValueError(f"unknown derive: {derive}")


def check(site: dict, cells: np.ndarray, shares: dict[str, np.ndarray], today: np.ndarray, plan: np.ndarray,
          built: np.ndarray) -> dict:
    """The numbers and the verdict for one site."""
    touches = [z for z in ZONES if cells.any() and float(shares[z][cells].max()) > citybench.TOUCHED]
    answered = set(site.get("answers", []))
    unanswered = [z for z in touches if z not in answered]
    blocked = np.logical_or.reduce([shares[z] > citybench.TOUCHED for z in unanswered]) & cells if unanswered else np.zeros_like(cells)
    reported = site["use"] in REPORTED
    reasons = [] if reported else [
        f"{int((shares[z] > citybench.TOUCHED)[cells].sum()):,} of {int(cells.sum()):,} cells in {z}, which the design does not answer"
        for z in unanswered]
    if site["use"] == "homes" and any(z in FLOOD for z in touches):
        reasons.append("homes in a flood zone break the plan's rule")
    plan_res = float(plan[cells].sum())
    if site["use"] == "open" and plan_res >= OPEN_RESIDENTS_MAX:
        reasons.append(f"open ground keeps {plan_res:,.0f} residents")
    if not cells.any():
        reasons.append("no cell: outside the city boundary, or no empty cell at 100 m")
    return {
        "id": site["id"], "concept": site["concept"], "use": site["use"], "answers": sorted(answered),
        "cells": int(cells.sum()), "touches": touches,
        "zone_share_mean": {z: float(shares[z][cells].mean()) if cells.any() else 0.0 for z in ZONES},
        "residents_today": float(today[cells].sum()), "residents_plan": plan_res,
        "residents_plan_in_zone": {z: float((plan * shares[z])[cells].sum()) for z in touches},
        "built_m2_plan": float(built[cells].sum()),
        "cells_clear": int((cells & ~blocked).sum()), "residents_plan_on_blocked_cells": float(plan[blocked].sum()),
        "verdict": "pass" if not reasons else "fail", "reasons": reasons,
    }


def nearest_clear(cells: np.ndarray, inputs: dict) -> dict | None:
    """The nearest cell outside all five zones to the first cell of the site, by straight line."""
    clear = np.maximum.reduce([inputs["shares"][z] for z in ZONES]) <= citybench.TOUCHED
    if not cells.any() or not clear.any():
        return None
    transform = inputs["profile"]["transform"]
    rows, cols = np.nonzero(inputs["inside"])
    lon = transform.c + (cols + 0.5) * transform.a
    lat = transform.f + (rows + 0.5) * transform.e
    at = int(np.flatnonzero(cells)[0])
    dx = (lon - lon[at]) * 111_320 * np.cos(np.radians(lat[at]))
    dy = (lat - lat[at]) * 110_540
    dist = np.where(clear, np.hypot(dx, dy), np.inf)
    best = int(np.argmin(dist))
    return {"lon": round(float(lon[best]), 5), "lat": round(float(lat[best]), 5), "distance_m": round(float(dist[best]))}


def run(key: str, root: Path, style: str = "compact_sponge") -> dict:
    cards, styles, _, city, _ = designer.run(key, root, [style])
    inputs, card = city["inputs"], cards[1]
    spec_path = root / "data" / "flair" / f"{key}-sites.json"
    spec = json.loads(spec_path.read_text())
    rows = []
    for site in spec["sites"]:
        cells = site_cells(site, inputs, card, root, key)
        row = check(site, cells, inputs["shares"], inputs["today"], card["_plan"], card["_built"])
        if "point" in site and row["verdict"] == "fail":
            row["nearest_clear"] = nearest_clear(cells, inputs)
        rows.append(row)
    extra = [f"data/flair/{key}-sites.json", f"data/siting/{key}-shelters.geojson", f"data/heritage/{key}-districts.geojson",
             "tools/styles.json"]
    files = list(dict.fromkeys(city["sources"] + extra))
    index = citybench.files_by_call_id(root)
    by_path = {f["path"]: call_id for call_id, record in index.items() for f in record.get("files", [])}
    return {"city": city["name"], "key": key, "style": style, "style_title": styles[style]["title"], "sites": rows,
            "sources": files, "call_ids": [by_path[p] for p in files if p in by_path]}


def markdown(result: dict) -> str:
    lines = [f"### {result['city']}, {result['style_title']}: Flair building sites against the five worst-case zones", "",
             "| Site | Concept | Use | Cells (clear) | Zones touched | Residents today | Residents in the plan | of them on cells not clear | Verdict |",
             "|---|---|---|---|---|---|---|---|---|"]
    for r in result["sites"]:
        verdict = ("reported" if r["use"] in REPORTED else "pass") if r["verdict"] == "pass" else "**fail**: " + "; ".join(r["reasons"])
        if r.get("nearest_clear"):
            n = r["nearest_clear"]
            verdict += f"; nearest clear cell {n['lon']}, {n['lat']}, {n['distance_m']:,} m away"
        lines.append(f"| {r['id']} | {r['concept']} | {r['use']} | {r['cells']:,} ({r['cells_clear']:,}) | {', '.join(r['touches']) or 'none'} | "
                     f"{r['residents_today']:,.0f} | {r['residents_plan']:,.0f} | {r['residents_plan_on_blocked_cells']:,.0f} | {verdict} |")
    return "\n".join(lines)


def own_numbers(result: dict) -> list[tuple[str, str, str]]:
    base = f"{result['key']}.flair_sites.{result['style']}"
    numbers = []
    for r in result["sites"]:
        p = f"{base}.{r['id']}"
        numbers += [(f"{p}.cells", json.dumps(r["cells"]), "cells"),
                    (f"{p}.residents_today", json.dumps(round(r["residents_today"], 1)), "residents"),
                    (f"{p}.residents_plan", json.dumps(round(r["residents_plan"], 1)), "residents"),
                    (f"{p}.cells_clear", json.dumps(r["cells_clear"]), "cells"),
                    (f"{p}.residents_plan_on_blocked_cells", json.dumps(round(r["residents_plan_on_blocked_cells"], 1)), "residents"),
                    (f"{p}.verdict", json.dumps(r["verdict"]), None)]
        numbers += [(f"{p}.residents_plan_in.{z}", json.dumps(round(v, 1)), "residents") for z, v in r["residents_plan_in_zone"].items()]
    return numbers


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--city", required=True, help="a key of citybench.CITIES with data/flair/<city>-sites.json")
    parser.add_argument("--style", default="compact_sponge", help="a style of tools/styles.json whose plan gives the residents")
    parser.add_argument("--write", action="store_true", help="data/flair/<city>.json and <city>.md")
    parser.add_argument("--log", action="store_true", help="log the numbers as own numbers (calllog)")
    args = parser.parse_args(argv)
    root = citybench.repo_root()
    result = run(args.city, root, args.style)
    text = markdown(result)
    print(text)
    if args.write:
        out = root / "data" / "flair"
        (out / f"{args.city}.json").write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n")
        (out / f"{args.city}.md").write_text(text + "\n")
        print(f"\nwrote data/flair/{args.city}.json and {args.city}.md")
    if args.log:
        import calllog

        numbers = own_numbers(result)
        calllog.make_own_record(
            root, step=f"tools/flair_sites.py: each site of data/flair/{args.city}-sites.json rasterised onto the 100 m grid "
                       f"(any touch counts), zones touched = share above {citybench.TOUCHED} on any cell of the five worst-case "
                       f"zones, residents today and in the plan of style {result['style']} (tools/designer.py) summed over the cells",
            sources=result["sources"], numbers=numbers, writer="tools/flair_sites.py")
        print(f"logged {len(numbers)} numbers under {args.city}.flair_sites.*")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
