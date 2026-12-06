"""Whole-city shapes for the hand-in (#i95): one shape per 100 m cell of a style's plan, checked.

The organisers re-run the hazard count on the shapes a team saves with `save_shapes`: they sum `residents` over
all shapes ("everyone still housed") and count, per hazard, each shape's `residents` and `built_m2` "scaled by how
much of each district is in the zone" (docs/challenge-brief.md, organiser statements of 17:55 and 18:21). A large
shape smears its residents over its zone share, so the plan is written cell by cell, on the grid it was solved on:

  one feature per cell that holds residents or buildings after the plan   (emptied cells are left out, as ruled)
  id          r<row>c<col> of the city's 100 m export grid
  residents   after the plan (tools/designer.py, the style's solver run)
  built_m2    building footprint after the plan (tools/designer.py built_of_plan: the buildings that stay plus
              the footprint of the style's new blocks, never more than the cell's area)
  floors      storeys of the new blocks, on cells that receive residents; absent elsewhere (not known per cell)
  kind        "new homes", "fewer residents", "unchanged" or "buildings only" (residents = 0, footprint stays)
  zone_share  the cell's share in each worst-case zone, zones with share 0 left out

Checks (`--check`, and tools/test_shapes.py in `make check`) on the written file:
  residents sum to the city's check_city residents; built_m2 sums to the total the file states; no negative value;
  no shape without residents and buildings; every cell of the style's GeoJSON (new homes, emptied land) carries the
  plan's residents, not today's; residents and built m2 per hazard, counted on the shapes, equal results/exposure.csv.

Run:  uv run python tools/shapes.py --city seattle --style compact_sponge --write --log   # data/shapes/, receipts
      uv run python tools/shapes.py --city seattle --style compact_sponge --check          # the checks, with numbers
      uv run python tools/shapes.py --city seattle --style compact_sponge --save-plan runs/shapes   # save_shapes calls
Method, the save step and the ref: tools/README.md, "Shapes hand-in"
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import citybench  # noqa: E402

HAZARDS = list(citybench.ZONE_BANDS)
RESIDENTS_DIGITS, BUILT_DIGITS, SHARE_DIGITS = 3, 1, 4
MAX_FEATURES, MAX_VERTICES = 50, 2000  # per save_shapes call (the tool's own limits)
MAX_RECTANGLES = 120  # per merged feature: about 15 kB of JSON, which an agent can still read and copy whole
ID = re.compile(r"^r(\d+)c(\d+)$")


def cell_id(row: int, col: int) -> str:
    return f"r{int(row)}c{int(col)}"


def cell_ring(transform, row: int, col: int, rows: int = 1, cols: int = 1) -> list:
    """The closed ring of a block of cells, lon/lat rounded to 6 decimals (about 0.1 m)."""
    west, north = transform @ (col, row)
    east, south = transform @ (col + cols, row + rows)
    r = lambda v: round(float(v), 6)  # noqa: E731
    return [[r(west), r(north)], [r(east), r(north)], [r(east), r(south)], [r(west), r(south)], [r(west), r(north)]]


def kind_of(residents: float, today: float, grown: bool) -> str:
    if residents <= 0:
        return "buildings only"
    if grown:
        return "new homes"
    return "fewer residents" if residents < today - 0.5 else "unchanged"


def features(rows, cols, transform, residents, built, today, built_today, floors, grown, shares) -> list[dict]:
    """One feature per cell with residents or buildings after the plan. All arrays run over the city's cells."""
    residents = np.round(residents, RESIDENTS_DIGITS)
    built = np.round(built, BUILT_DIGITS)
    out = []
    for i in np.nonzero((residents > 0) | (built > 0))[0]:
        props = {"cell": cell_id(rows[i], cols[i]), "residents": float(residents[i]), "built_m2": float(built[i])}
        if grown[i]:
            props["floors"] = int(floors[i])
        props["kind"] = kind_of(residents[i], today[i], bool(grown[i]))
        props["residents_today"] = round(float(today[i]), RESIDENTS_DIGITS)
        props["built_m2_today"] = round(float(built_today[i]), BUILT_DIGITS)
        props["zone_share"] = {h: round(float(shares[h][i]), SHARE_DIGITS) for h in HAZARDS if shares[h][i] > 0}
        out.append({"type": "Feature", "id": props["cell"],
                    "geometry": {"type": "Polygon", "coordinates": [cell_ring(transform, rows[i], cols[i])]},
                    "properties": props})
    return out


def tally(feats: list[dict], share_of: dict[str, dict[str, float]]) -> dict:
    """Residents and built m2 over the shapes, in total and per hazard (value times the cell's share in the zone).
    share_of: per hazard the share by cell id, read from the grids and not from the file."""
    total = {"shapes": len(feats), "residents": 0.0, "built_m2": 0.0,
             "hazards": {h: {"residents": 0.0, "built_m2": 0.0} for h in HAZARDS}}
    for f in feats:
        p = f["properties"]
        total["residents"] += p["residents"]
        total["built_m2"] += p["built_m2"]
        for h in HAZARDS:
            share = share_of[h].get(p["cell"], 0.0)
            if share:
                total["hazards"][h]["residents"] += p["residents"] * share
                total["hazards"][h]["built_m2"] += p["built_m2"] * share
    return total


def build(city: str, style: str, root: Path) -> dict:
    """Run the style's plan and return the shapes file as a dict."""
    import designer

    cards, styles, shared, data, _ = designer.run(city, root, [style])
    card, inputs = cards[1], data["inputs"]
    rows, cols = np.nonzero(inputs["inside"])
    built = card["_built"]
    feats = features(rows, cols, inputs["profile"]["transform"], card["_plan"], built, inputs["today"], inputs["built"],
                     card["_floors"], card["_grown"], inputs["shares"])
    counts = {k: sum(1 for f in feats if f["properties"]["kind"] == k)
              for k in ("new homes", "fewer residents", "unchanged", "buildings only")}
    return {"type": "FeatureCollection",
            "metadata": {
                "city": city, "design": style, "made_by": "tools/shapes.py",
                "what": "The whole city after the plan, one shape per 100 m cell that holds residents or buildings. "
                        "Emptied cells are left out. residents and built_m2 (footprint) are our own model on toolkit "
                        "grids; the cell id is row and column of the city's 100 m export grid.",
                "sources": data["sources"] + ["tools/styles.json"],
                "shapes": len(feats), "kinds": counts,
                "cells_in_city": int(inputs["inside"].sum()),
                "residents": round(sum(f["properties"]["residents"] for f in feats), RESIDENTS_DIGITS),
                "built_m2": round(sum(f["properties"]["built_m2"] for f in feats), BUILT_DIGITS),
                "residents_today": round(float(inputs["today"].sum()), RESIDENTS_DIGITS),
                "built_m2_today": round(float(inputs["built"].sum()), BUILT_DIGITS),
                "shapes_ref": None},
            "features": feats}


# --- checks on a written file ----------------------------------------------------------


def grid_view(city: str, root: Path) -> dict:
    """What the checks need from the grids: transform, shares by cell id, cell area by cell id."""
    import rehousing

    inputs = rehousing.city_inputs(city, root)
    rows, cols = np.nonzero(inputs["inside"])
    ids = [cell_id(r, c) for r, c in zip(rows, cols)]
    return {"transform": inputs["profile"]["transform"], "ids": set(ids),
            "share_of": {h: {ids[i]: float(inputs["shares"][h][i]) for i in np.nonzero(inputs["shares"][h] > 0)[0]}
                         for h in HAZARDS},
            "area_m2": dict(zip(ids, (inputs["area_ha"] * 10_000).tolist())),
            "today": dict(zip(ids, inputs["today"].tolist()))}


def cell_of_ring(transform, ring: list) -> str:
    """The cell id of a 100 m cell polygon written by designer.cell_polygon (first vertex: west, north)."""
    col, row = ~transform @ (ring[0][0], ring[0][1])
    return cell_id(round(row), round(col))


def close(a: float, b: float, absolute: float, relative: float = 0.0) -> bool:
    return abs(a - b) <= max(absolute, relative * abs(b))


def verify(shapes: dict, grid: dict, style_cells: dict, exposure_rows: list[dict], city_residents: float) -> tuple[list[str], list[str]]:
    """The checks of #i95 on a shapes file. Returns (lines with the numbers, failures)."""
    feats, meta = shapes["features"], shapes["metadata"]
    lines, bad = [], []

    def check(ok: bool, text: str) -> None:
        lines.append(("ok    " if ok else "FAIL  ") + text)
        if not ok:
            bad.append(text)

    ids = [f["properties"]["cell"] for f in feats]
    check(len(set(ids)) == len(ids) and all(f["id"] == f["properties"]["cell"] and ID.match(f["id"]) for f in feats),
          f"{len(feats):,} shapes, each id once ({len(set(ids)):,} distinct)")
    outside = [i for i in ids if i not in grid["ids"]]
    check(not outside, f"every shape is a cell of the city grid ({len(outside)} are not)")
    counted = tally(feats, grid["share_of"])
    check(close(counted["residents"], city_residents, 1.0),
          f"residents sum to {counted['residents']:,.1f}; check_city residents {city_residents:,.1f}")
    check(close(counted["built_m2"], meta["built_m2"], 1.0),
          f"built_m2 sums to {counted['built_m2']:,.1f}; the plan's total in the file {meta['built_m2']:,.1f} "
          f"(today {meta['built_m2_today']:,.1f})")
    negative = sum(1 for f in feats if f["properties"]["residents"] < 0 or f["properties"]["built_m2"] < 0)
    check(negative == 0, f"{negative} shapes with a negative residents or built_m2")
    empty = sum(1 for f in feats if f["properties"]["residents"] <= 0 and f["properties"]["built_m2"] <= 0)
    check(empty == 0, f"{empty} shapes with neither residents nor buildings")

    residents = {f["properties"]["cell"]: f["properties"]["residents"] for f in feats}
    stale = old = 0
    for cell, (kind, plan_residents) in style_cells.items():
        have = residents.get(cell, 0.0)
        if not close(have, plan_residents, 0.051):  # the style's GeoJSON rounds to 0.1
            stale += 1
            if kind != "new homes" and have > plan_residents:
                old += 1
    emptied = sum(1 for kind, _ in style_cells.values() if kind != "new homes")
    check(stale == 0, f"{len(style_cells):,} cells of the style's GeoJSON carry the plan's residents ({stale} differ)")
    check(old == 0, f"{emptied:,} emptied cells, {old} of them with old residents")

    by_hazard = {r["hazard"]: r for r in exposure_rows if r["scored"] == "yes"}
    for h in HAZARDS:
        if h not in by_hazard:
            continue
        row, mine = by_hazard[h], counted["hazards"][h]
        for field, unit, tolerance in (("residents", "residents", 0.5), ("built_m2", "m2", 50.0)):
            ours, today = float(row[f"{field}_after"]), float(row[f"{field}_today"])
            check(close(mine[field], ours, tolerance, 1e-4),
                  f"{h} {unit}: shapes {mine[field]:,.1f}; results/exposure.csv {ours:,.1f}; today {today:,.1f}")
            check(mine[field] <= today + 0.5, f"{h} {unit} does not rise against today")
    over = sum(1 for f in feats if f["properties"]["built_m2"] > max(grid["area_m2"].get(f["properties"]["cell"], np.inf),
                                                                 f["properties"]["built_m2_today"]) + 1.0)
    check(over == 0, f"{over:,} shapes with a built_m2 larger than their cell's area and than today's")
    return lines, bad


def load_checks(city: str, style: str, root: Path) -> tuple[dict, dict, dict, list[dict], float]:
    import calllog

    shapes = json.loads(shapes_path(city, style, root).read_text())
    grid = grid_view(city, root)
    style_file = json.loads((root / "data" / "styles" / f"{city}-{style}.geojson").read_text())
    style_cells = {cell_of_ring(grid["transform"], f["geometry"]["coordinates"][0]):
                   (f["properties"]["kind"], f["properties"]["residents"]) for f in style_file["features"]}
    with (root / "results" / "exposure.csv").open() as handle:
        rows = [r for r in csv.DictReader(handle) if r["city"] == city and r["design"] == style]
    if not rows:
        raise SystemExit(f"results/exposure.csv has no rows for {city}, {style}: run tools/results.py for this style first")
    index = calllog.number_index(calllog.load_records(root))
    return shapes, grid, style_cells, rows, float(index[f"{city}.residents_2025"]["value"])


def shapes_path(city: str, style: str, root: Path) -> Path:
    return root / "data" / "shapes" / f"{city}-{style}.geojson"


# --- the save_shapes calls ---------------------------------------------------------------


def rectangles(cells: list[tuple[int, int]]) -> list[tuple[int, int, int, int]]:
    """Cover a set of (row, col) cells with rectangles (row, col, rows, cols): runs along a row, then runs of
    equal extent stacked down the rows."""
    runs: list[list[int]] = []
    for row, col in sorted(cells):
        if runs and runs[-1][0] == row and runs[-1][1] + runs[-1][2] == col:
            runs[-1][2] += 1
        else:
            runs.append([row, col, 1])
    out: list[list[int]] = []
    open_at: dict[tuple[int, int], list[int]] = {}
    for row, col, width in sorted(runs, key=lambda r: (r[1], r[2], r[0])):
        last = open_at.get((col, width))
        if last and last[0] + last[2] == row:
            last[2] += 1
        else:
            last = [row, col, 1, width]
            out.append(last)
            open_at[(col, width)] = last
    return [tuple(r) for r in out]


def save_plan(shapes: dict, grid: dict, per_cell: bool = False) -> list[list[dict]]:
    """The file as `features` arguments of save_shapes calls, each within the tool's limits.

    Default: a cell with a zone share strictly between 0 and 1 is one feature; cells whose share is exactly 0 or 1
    in every zone are merged, per combination of zones, into MultiPolygons of rectangles. A merged shape lies
    wholly in or wholly out of each zone, so "residents scaled by the share in the zone" is the same sum as cell
    by cell. per_cell: every cell its own feature, about nine times as many calls.
    """
    single, merged = [], {}
    for f in shapes["features"]:
        p = f["properties"]
        shares = [grid["share_of"][h].get(p["cell"], 0.0) for h in HAZARDS]
        if per_cell or any(0 < s < 1 for s in shares):
            keep = {k: p[k] for k in ("cell", "residents", "built_m2", "floors", "kind") if k in p}
            single.append({"type": "Feature", "id": f["id"], "geometry": f["geometry"], "properties": keep})
        else:
            merged.setdefault("".join("1" if s >= 1 else "0" for s in shares), []).append(p)
    calls = [single[i:i + MAX_FEATURES] for i in range(0, len(single), MAX_FEATURES)]
    per_feature = min(MAX_VERTICES // 5, MAX_RECTANGLES)
    for key, cells in sorted(merged.items()):
        zones = [h for h, bit in zip(HAZARDS, key) if bit == "1"]
        where = {p["cell"]: p for p in cells}
        rects = rectangles([tuple(int(v) for v in ID.match(c).groups()) for c in where])
        for n in range(0, len(rects), per_feature):
            part = rects[n:n + per_feature]
            inside = [where[cell_id(r + dr, c + dc)] for r, c, h, w in part for dr in range(h) for dc in range(w)]
            calls.append([{
                "type": "Feature", "id": f"zones-{key}-{n // per_feature + 1}",
                "geometry": {"type": "MultiPolygon",
                             "coordinates": [[cell_ring(grid["transform"], r, c, h, w)] for r, c, h, w in part]},
                "properties": {"residents": round(sum(p["residents"] for p in inside), RESIDENTS_DIGITS),
                               "built_m2": round(sum(p["built_m2"] for p in inside), BUILT_DIGITS),
                               "cells": len(inside), "wholly_in_zones": zones,
                               "kind": "merged cells, each wholly in or wholly out of every zone"}}])
    return calls


# --- command line -----------------------------------------------------------------------


def own_numbers(city: str, style: str, shapes: dict, counted: dict) -> list[tuple[str, str, str]]:
    base = f"{city}.shapes.{style}"
    values = [("shapes", shapes["metadata"]["shapes"], "shapes"), ("residents", round(counted["residents"], 1), "residents"),
              ("built_m2", round(counted["built_m2"], 1), "m2")]
    values += [(f"{h}.{field}", round(v[field], 1), unit) for h, v in counted["hazards"].items()
               for field, unit in (("residents", "residents"), ("built_m2", "m2"))]
    return [(f"{base}.{name}", json.dumps(value), unit) for name, value, unit in values]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--city", default="seattle")
    parser.add_argument("--style", default="compact_sponge")
    parser.add_argument("--write", action="store_true", help="solve the style and write data/shapes/<city>-<style>.geojson")
    parser.add_argument("--log", action="store_true", help="log the file's totals as own numbers (calllog)")
    parser.add_argument("--check", action="store_true", help="run the checks on the written file; exit 1 on a failure")
    parser.add_argument("--save-plan", metavar="DIR", help="write the save_shapes calls as DIR/<city>-<style>/call-NNN.json")
    parser.add_argument("--per-cell", action="store_true", help="with --save-plan: one feature per cell, nothing merged")
    parser.add_argument("--ref", help="record the ref save_shapes returned for this file in its metadata")
    args = parser.parse_args(argv)
    root = citybench.repo_root()
    path = shapes_path(args.city, args.style, root)

    if args.write:
        shapes = build(args.city, args.style, root)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(shapes, separators=(",", ":")) + "\n")
        meta = shapes["metadata"]
        print(f"wrote {path.relative_to(root)}: {meta['shapes']:,} shapes of {meta['cells_in_city']:,} cells, "
              f"{meta['residents']:,.1f} residents, {meta['built_m2']:,.1f} m2 built; {meta['kinds']}")
    if args.ref:
        shapes = json.loads(path.read_text())
        shapes["metadata"]["shapes_ref"] = args.ref
        path.write_text(json.dumps(shapes, separators=(",", ":")) + "\n")
        print(f"recorded shapes_ref {args.ref} in {path.relative_to(root)}")
    if not (args.check or args.log or args.save_plan):
        return 0

    shapes, grid, style_cells, rows, city_residents = load_checks(args.city, args.style, root)
    lines, bad = verify(shapes, grid, style_cells, rows, city_residents)
    print("\n".join(lines))
    print(f"shapes check: {len(lines) - len(bad)} passed, {len(bad)} failed")
    if bad:
        return 1
    if args.log:
        import calllog

        calllog.make_own_record(
            root, step=f"tools/shapes.py: the plan of style {args.style} (tools/designer.py, rehousing.py rules v2) written as "
                       "one shape per 100 m cell; residents and built m2 summed over the shapes, per hazard times the "
                       "cell's share in the zone",
            sources=shapes["metadata"]["sources"] + [str(path.relative_to(root))],
            numbers=own_numbers(args.city, args.style, shapes, tally(shapes["features"], grid["share_of"])),
            writer="tools/shapes.py")
    if args.save_plan:
        calls = save_plan(shapes, grid, args.per_cell)
        out = Path(args.save_plan) / f"{args.city}-{args.style}"
        out.mkdir(parents=True, exist_ok=True)
        for n, feats in enumerate(calls, 1):
            (out / f"call-{n:03d}.json").write_text(json.dumps(feats, separators=(",", ":")) + "\n")
        total = sum(len(c) for c in calls)
        print(f"wrote {len(calls)} save_shapes calls ({total:,} features) to {out}: send call-001 first, "
              "then each next one with append_to = the ref the call before returned")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
