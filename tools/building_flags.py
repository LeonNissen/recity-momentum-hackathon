"""Exposure per building (#i48): every footprint in or out of each worst-case zone, from finer zone rasters.

tools/exposure.py counts a building by the zone share of its 100 m cell, an expected count. This tool tests each
footprint itself, so one building has one answer per hazard that anyone can re-check against one footprint:

  flood_river, flood_coast, wildfire   zone bands of export_grid at FINE[city]["cell_m"] (Seattle: 10 m, the finest
                                       the toolkit offers; the source rasters are 90 m, 30 m and 10 m). The footprint
                                       is drawn on that grid, every cell it touches counted:
                                         touch     at least one of its cells is in the zone
                                         majority  half or more of its cells are in the zone
  liquefaction, landslide              source 1 km, a finer export adds nothing: the building is in when the zone
                                       holds half or more of the 100 m cell under its centre (both columns)

Residents per building are those of tools/exposure.py: each 100 m cell's residents split over its footprints by
floor area. Our own count on toolkit data; the server's count stays check_city (residents) and it gives none for
buildings.

Run:  uv run python tools/building_flags.py --city seattle
      uv run python tools/building_flags.py --city seattle --write --log   # data/exposure/seattle-buildings.json,
                                                                           # seattle-building-flags.csv, receipts
Method and results: docs/research/exposure-counter.md
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np
import rasterio
from rasterio import features as rio_features

sys.path.insert(0, str(Path(__file__).resolve().parent))
import citybench  # noqa: E402
import exposure  # noqa: E402

# call_ids of the logged export_grid calls that tile the city at the fine cell size (bbox strips, north to south)
FINE = {
    "seattle": {"cell_m": 10, "call_ids": ["5b2cb42ea1e9f727", "b35eb402f9a18571", "05475587ecd4ea15", "b2df7a4115d09095",
                                           "9f89983dba92f204", "cace55295cfca1f9", "9c4ed1b953cb7e1f", "f474146659378f8b"]},
}
FINE_BANDS = {"flood_river": "flood_river:in_zone", "flood_coast": "flood_coast", "wildfire": "wildfire:in_zone"}
COARSE_BANDS = {"liquefaction": "liquefaction:in_zone", "landslide": "landslide:in_zone"}
HAZARDS = ["flood_river", "flood_coast", "liquefaction", "landslide", "wildfire"]  # the order of exposure.HAZARDS
MAJORITY = 0.5


def mosaic(paths: list[Path], bands: dict[str, str]) -> tuple[dict[str, np.ndarray], rasterio.Affine]:
    """The tiles on one grid: per hazard a boolean array, True where the cell is in the zone (unknown = outside).
    Tiles of one export lattice may overlap by a row; an overlapping cell holds the same value in both."""
    tiles = []
    for path in paths:
        with rasterio.open(path) as src:
            names = list(src.descriptions)
            data = {hazard: np.nan_to_num(src.read(names.index(band) + 1, masked=True).astype("float32").filled(np.nan)) > 0
                    for hazard, band in bands.items()}
            tiles.append((data, src.transform, src.height, src.width))
    first = tiles[0][1]
    west = min(t[1].c for t in tiles)
    north = max(t[1].f for t in tiles)
    placed = []
    for data, transform, height, width in tiles:
        if abs(transform.a - first.a) > 1e-12 or abs(transform.e - first.e) > 1e-12:
            raise SystemExit("fine zone tiles are not on one lattice")
        placed.append((data, round((north - transform.f) / -first.e), round((transform.c - west) / first.a), height, width))
    shape = (max(p[1] + p[3] for p in placed), max(p[2] + p[4] for p in placed))
    out = {hazard: np.zeros(shape, bool) for hazard in bands}
    for data, row, col, height, width in placed:
        for hazard in bands:
            out[hazard][row:row + height, col:col + width] |= data[hazard]
    return out, rasterio.Affine(first.a, 0.0, west, 0.0, first.e, north)


def footprint_cells(geometries: list[dict], zones: dict[str, np.ndarray], transform) -> dict:
    """Per footprint: the number of fine cells it touches and, per hazard, how many of them are in the zone.
    Each footprint is drawn on its own (a cell under two footprints counts for both); one that lies off the
    grid touches no cell and is in no zone."""
    shape = next(iter(zones.values())).shape
    cells = np.zeros(len(geometries), "int64")
    in_zone = {hazard: np.zeros(len(geometries), "int64") for hazard in zones}
    for i, geometry in enumerate(geometries):
        polygons = [geometry["coordinates"]] if geometry["type"] == "Polygon" else geometry["coordinates"]
        corners = np.concatenate([np.asarray(rings[0], dtype="float64")[:, :2] for rings in polygons if rings])
        col0 = max(int(np.floor((corners[:, 0].min() - transform.c) / transform.a)), 0)
        col1 = min(int(np.floor((corners[:, 0].max() - transform.c) / transform.a)) + 1, shape[1])
        row0 = max(int(np.floor((transform.f - corners[:, 1].max()) / -transform.e)), 0)
        row1 = min(int(np.floor((transform.f - corners[:, 1].min()) / -transform.e)) + 1, shape[0])
        if col1 <= col0 or row1 <= row0:
            continue
        drawn = rio_features.rasterize([geometry], out_shape=(row1 - row0, col1 - col0), all_touched=True, dtype="uint8",
                                       transform=transform * rasterio.Affine.translation(col0, row0)).astype(bool)
        cells[i] = drawn.sum()
        for hazard, zone in zones.items():
            in_zone[hazard][i] = (zone[row0:row1, col0:col1] & drawn).sum()
    return {"cells": cells, "in_zone": in_zone}


def flags(cells: np.ndarray, in_zone: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(touch, majority) of one hazard."""
    share = in_zone / np.maximum(cells, 1)
    return in_zone > 0, (cells > 0) & (share >= MAJORITY)


def run(key: str, root: Path) -> dict:
    if key not in FINE:
        raise SystemExit(f"no fine zone grids logged for '{key}' (see FINE in tools/building_flags.py)")
    data = exposure.load(key, root)
    if not data["building_paths"]:
        raise SystemExit(f"no whole-city footprints logged for '{key}'")
    index_of_calls = citybench.files_by_call_id(root)
    fine_paths = [root / index_of_calls[call_id]["files"][0]["path"] for call_id in FINE[key]["call_ids"]]
    buildings = exposure.read_buildings(data["building_paths"])
    cells = exposure.cells_of_buildings(data, buildings)
    inside = cells["index"] >= 0
    geometries = [feature["geometry"] for feature in buildings["features"]]
    zones, transform = mosaic(fine_paths, FINE_BANDS)
    drawn = footprint_cells(geometries, zones, transform)

    touch, majority = {}, {}
    for hazard in FINE_BANDS:
        touch[hazard], majority[hazard] = flags(drawn["cells"], drawn["in_zone"][hazard])
    safe = np.where(inside, cells["index"], 0)
    for hazard, band in COARSE_BANDS.items():
        share = np.nan_to_num(data["bands"][band]).ravel()[safe]
        touch[hazard] = majority[hazard] = share >= MAJORITY
    for hazard in HAZARDS:
        touch[hazard] = touch[hazard] & inside
        majority[hazard] = majority[hazard] & inside

    cell_share = {line["hazard"]: line for line in exposure.run(data)["lines"]}
    residents = cells["residents"]
    rows = []
    for hazard in HAZARDS:
        line = cell_share[hazard]
        rows.append({"hazard": hazard, "label": line["label"], "rule": "footprint on the fine grid" if hazard in FINE_BANDS else "100 m cell under the centre",
                     "buildings_touch": int(touch[hazard].sum()), "buildings_majority": int(majority[hazard].sum()),
                     "buildings_cell_share": line["buildings_today"],
                     "residents_touch": float(residents[touch[hazard]].sum()), "residents_majority": float(residents[majority[hazard]].sum()),
                     "residents_check_city": line["residents_today"]})
    any_touch = np.logical_or.reduce([touch[h] for h in HAZARDS])
    any_majority = np.logical_or.reduce([majority[h] for h in HAZARDS])
    return {"city": data["city"]["name"], "key": key, "cell_m": FINE[key]["cell_m"], "fine_call_ids": FINE[key]["call_ids"],
            "buildings_call_ids": data["building_call_ids"],
            "sources": [str(p.relative_to(root)) for p in fine_paths + data["building_paths"]] + data["sources"],
            "settings": {"majority": MAJORITY, "floor_height_m": exposure.FLOOR_HEIGHT_M},
            "buildings_inside_boundary": int(inside.sum()), "buildings_in_file": int(inside.size),
            "footprints_off_the_fine_grid": int(((drawn["cells"] == 0) & inside).sum()), "residents_in_buildings": float(residents.sum()),
            "any_zone": {"buildings_touch": int(any_touch.sum()), "buildings_majority": int(any_majority.sum()),
                         "residents_touch": float(residents[any_touch].sum()), "residents_majority": float(residents[any_majority].sum())},
            "rows": rows,
            "_flags": {"touch": touch, "majority": majority, "any_touch": any_touch, "buildings": buildings, "residents": residents}}


def markdown(result: dict) -> str:
    lines = [f"### {result['city']}: buildings in each zone, footprint by footprint", "",
             f"{result['buildings_inside_boundary']:,} footprints inside the boundary, zone grids of {result['cell_m']} m. "
             "Touch: at least one cell of the footprint is in the zone. Majority: half or more. "
             "Cell share: the expected count of `tools/exposure.py` on the 100 m grid.", "",
             "| Hazard | Buildings, touch | Buildings, majority | Buildings, cell share | Residents, touch | Residents, majority | Residents, check_city |",
             "|---|---|---|---|---|---|---|"]
    for row in result["rows"]:
        lines.append(f"| {row['label']} | {row['buildings_touch']:,} | {row['buildings_majority']:,} | {row['buildings_cell_share']:,.0f} | "
                     f"{row['residents_touch']:,.0f} | {row['residents_majority']:,.0f} | {row['residents_check_city']:,.0f} |")
    a = result["any_zone"]
    lines.append(f"| Any of the five | {a['buildings_touch']:,} | {a['buildings_majority']:,} | | {a['residents_touch']:,.0f} | {a['residents_majority']:,.0f} | |")
    return "\n".join(lines)


def write_flags(result: dict, path: Path) -> int:
    """One row per building that touches at least one zone; a building not listed is outside all five."""
    f = result["_flags"]
    listed = np.flatnonzero(f["any_touch"])
    with path.open("w", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["id", "lon", "lat", "residents"] + [f"{h}_touch" for h in HAZARDS] + [f"{h}_majority" for h in HAZARDS])
        for i in listed:
            feature = f["buildings"]["features"][i]
            writer.writerow([feature.get("id") or (feature.get("properties") or {}).get("id"),
                             f"{f['buildings']['lon'][i]:.6f}", f"{f['buildings']['lat'][i]:.6f}", f"{f['residents'][i]:.2f}"]
                            + [int(f["touch"][h][i]) for h in HAZARDS] + [int(f["majority"][h][i]) for h in HAZARDS])
    return int(listed.size)


def own_numbers(result: dict) -> list[tuple[str, str, str]]:
    numbers = []
    base = f"{result['key']}.exposure.per_building"
    for row in result["rows"]:
        for what, unit in (("buildings_touch", "buildings"), ("buildings_majority", "buildings"),
                           ("residents_touch", "residents"), ("residents_majority", "residents")):
            numbers.append((f"{base}.{row['hazard']}.{what}", json.dumps(round(row[what], 1)), unit))
    for what, value in result["any_zone"].items():
        numbers.append((f"{base}.any_zone.{what}", json.dumps(round(value, 1)), what.split("_")[0]))
    return numbers


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--city", required=True, help="a key of FINE")
    parser.add_argument("--write", action="store_true", help="data/exposure/<city>-buildings.json and <city>-building-flags.csv")
    parser.add_argument("--log", action="store_true", help="log the numbers as own numbers (calllog)")
    args = parser.parse_args(argv)
    root = citybench.repo_root()
    result = run(args.city, root)
    print(markdown(result))
    if args.write:
        out = root / "data" / "exposure"
        out.mkdir(parents=True, exist_ok=True)
        listed = write_flags(result, out / f"{args.city}-building-flags.csv")
        summary = {k: v for k, v in result.items() if not k.startswith("_")}
        summary["flags_file"] = {"path": f"data/exposure/{args.city}-building-flags.csv", "rows": listed,
                                 "rule": "one row per building that touches at least one zone; a building not listed is outside all five"}
        (out / f"{args.city}-buildings.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False) + "\n")
        print(f"\nwrote data/exposure/{args.city}-buildings.json and {args.city}-building-flags.csv ({listed:,} rows)")
    if args.log:
        import calllog

        numbers = own_numbers(result)
        calllog.make_own_record(
            root, step=f"tools/building_flags.py: each footprint of export_features drawn on the {result['cell_m']} m zone grids of "
                       "export_grid (every cell it touches); touch = at least one cell in the zone, majority = half or more; "
                       "liquefaction and landslide by the 100 m cell under the centre (in_zone share of 0.5 or more); residents "
                       "per building = the 100 m cell's residents split over its footprints by floor area",
            sources=result["sources"], numbers=numbers, writer="tools/building_flags.py")
        print(f"logged {len(numbers)} numbers under {args.city}.exposure.per_building.*")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
