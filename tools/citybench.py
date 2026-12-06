"""City benchmark, first version (#i10): who lives in a hazard zone today and where is room outside.

For every candidate city, from the toolkit's 100 m grids already in data/toolkit/:
residents and built m2 per hazard zone, residents in the union of all zones, residents and
hectares outside every zone, how much of that ground can take homes, and the density needed
to house everyone there. A cell where a hazard has no data is "not modelled", never "outside".

Run:  uv run python tools/citybench.py                 # table on the screen
      uv run python tools/citybench.py --write         # also data/citybench/cities.json
      uv run python tools/citybench.py --write --log   # also receipts for our own numbers
Method and results: docs/research/city-safe-ground.md
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import rasterio
from rasterio import features

sys.path.insert(0, str(Path(__file__).resolve().parent))
import autocity_registry  # noqa: E402

# The hazards a move inside the city can lower. Heat is city-wide and reported apart;
# quake shaking counts through liquefaction (check_city: comparison "via liquefaction").
ZONE_BANDS = {
    "flood_river": "flood_river:in_zone",
    "flood_coast": "flood_coast",
    "liquefaction": "liquefaction:in_zone",
    "landslide": "landslide:in_zone",
    "wildfire": "wildfire:in_zone",
}
APART_BANDS = {"hot_days": "hot_days:in_zone", "quake_pga": "quake_pga:in_zone"}
TOUCHED = 0.001  # a cell with a larger share in a zone counts as touched by it
SLOPE_LIMIT_DEG = 15.0  # assumption, no source: steeper cells are not counted as buildable
WET_CLASSES = ("water", "wetland", "mangroves")
OPEN_CLASSES = ("grassland", "cropland", "bare", "shrubland", "moss and lichen")

# call_ids of the logged export_grid / export_features / check_city calls per city.
CITIES = [
    {"key": "kochi", "name": "Kōchi", "check_city": "6c2976cefa52c228",
     "grids": ["04bdc27411b7ec2c", "976a2feec34e3c28", "d91ef5339fa92ea0"], "protected": "1d93901bd1270629"},
    {"key": "san_francisco", "name": "San Francisco", "check_city": "8be3bdb7e45f69b1",
     "grids": ["402e63887ce85145", "bed675c8b833e697", "53f87e5f6aebadad"], "protected": "df5c52a85033a01e"},
    {"key": "lisbon", "name": "Lisbon", "check_city": "b8dad2fe8c8d6a78",
     "grids": ["cb6729a7886f1084", "13b32c9946aa3def", "e14acb6c76ce4d7e"], "protected": "f4ac24063c6d8647"},
    {"key": "hamburg", "name": "Hamburg", "check_city": "24a51e0e543a4348",
     "grids": ["c252bb972d12d565", "eddcbec2b2a72c38", "1d829a948c714933"], "protected": "e0301259070f0cb0",
     # The grids are a box. These six population grids, one per piece of the boundary, cut the city out of it.
     "pieces": ["ef7940440fc139e9", "7b439997e5c3e803", "c62af920c6e3db12", "fd688e43a44cf7e2",
                "6e3a3bb25878d540", "e843c1ea899a5971"]},
    {"key": "rotterdam", "name": "Rotterdam", "check_city": "e1d4879133584f73",
     "grids": ["0ad208c5edcbe22e", "938221a6a615a703"], "protected": None},  # 0 protected areas, call 9226a1a20082436c
    {"key": "miami", "name": "Miami", "check_city": "a1810bfd3a82a778",
     "grids": ["f58be55429d6705c", "aea33eab16b4710f"], "protected": "ac3b9bd3e919d3e2"},
    {"key": "new_orleans", "name": "New Orleans", "check_city": "4d5d8a5248f48299",
     "grids": ["537d67de49ee5603", "6fef9d190dbcf8b9"], "protected": "a12e0abcbee6c678"},
    {"key": "charleston", "name": "Charleston", "check_city": "09d365f4d7450b29",
     "grids": ["5ee81e55ce7d5df1", "377e798a7c87e57e"], "protected": "eb41411abefa28f1"},
    {"key": "norfolk", "name": "Norfolk", "check_city": "902b5a54056a6027",
     "grids": ["fd1af09613c83b73", "3368e114c48c808e"], "protected": "695ac3a4022ef0f2"},
    {"key": "honolulu", "name": "Honolulu", "check_city": "1aaf7b267d6b8c23",
     "grids": ["db44dbdd371fc636", "634f2f0f7f06c83f"], "protected": "2b68c132190dbcbd"},
    {"key": "portland", "name": "Portland", "check_city": "f0126a48804d4e6c",
     "grids": ["9d1ce3dfc327a6ce", "147e931a091f0767"], "protected": "dd55108accf15d94"},
    # Worldwide screening (#i2, docs/research/city-screening-global.md); protected areas not exported.
    {"key": "kumamoto", "name": "Kumamoto", "check_city": "e73eabdc48a73968",
     "grids": ["c06050b8bc5b98b2", "d28d8ae27897440d"], "protected": None},
    {"key": "nagoya", "name": "Nagoya", "check_city": "7613c1da46aa390d",
     "grids": ["dd51772ed2052d78", "776d70d9e93e6916"], "protected": None},
    {"key": "valencia", "name": "Valencia", "check_city": "9924905561477caa",
     "grids": ["dba444a548790489", "0f4d2f9f350bf0e1"], "protected": None},
    {"key": "malaga", "name": "Málaga", "check_city": "5554a35cedf62228",
     "grids": ["c81cb427c7124bd8", "e14dced7093f1738"], "protected": None},
    {"key": "wakayama", "name": "Wakayama", "check_city": "b394a8c90d731b9c",
     "grids": ["e3b0b5bc6ee63e18", "d5d8c0ce0d671a77"], "protected": None},
    {"key": "seattle", "name": "Seattle", "check_city": "91365d9e4bb2bf67",
     "grids": ["8057e9fd01d762ba", "708d7abb87db6deb", "9ea99f75ea2cd102", "965543ae744133ee"],
     "protected": "e5c185c075cb8d35"},
    {"key": "maputo", "name": "Maputo", "check_city": "30dc1dda4d5321e1",
     "grids": ["a0ec15e4dbd2444e", "1a615c60833182a1"], "protected": None},
    {"key": "antakya", "name": "Antakya", "check_city": "da45b5e6a5d998af",
     "grids": ["8b907bac37efae1b", "bf91bb681e2e301c"], "protected": None},
    {"key": "vancouver", "name": "Vancouver", "check_city": "30ded74426047f59",
     "grids": ["bab4757b87c6fca9", "7eadb7d95f65c48e"], "protected": None},
]
# Cities added from the autocity website, one file each in data/autocity/ (tools/autocity/README.md).
CITIES += [c for c in autocity_registry.citybench_entries() if c["key"] not in {k["key"] for k in CITIES}]


# --- the count, on plain arrays ------------------------------------------------


def cell_hectares(transform, height: int, width: int) -> np.ndarray:
    """True ground area of each cell of a lon/lat grid, in hectares."""
    res_x, res_y = abs(transform.a), abs(transform.e)
    lats = transform.f - (np.arange(height) + 0.5) * res_y
    metres_y = res_y * 111_132.0
    metres_x = res_x * 111_320.0 * np.cos(np.radians(lats))
    return np.repeat((metres_x * metres_y / 10_000.0)[:, None], width, axis=1)


def bench(bands: dict[str, np.ndarray], area_ha: np.ndarray, protected: np.ndarray | None = None) -> dict:
    """All numbers of one city. Arrays hold NaN where the toolkit gave no value."""
    population = bands["population"]
    inside = ~np.isnan(population)
    people = np.where(inside, population, 0.0)
    built = np.where(inside, np.nan_to_num(bands.get("built_surface", np.zeros_like(people))), 0.0)
    area = np.where(inside, area_ha, 0.0)
    result = {"residents": float(people.sum()), "area_ha": float(area.sum()), "hazards": {}}

    def per_hazard(band_name: str) -> dict:
        share = bands[band_name]
        known = inside & ~np.isnan(share)
        zone = np.where(known, share, 0.0)
        return {
            "residents_in_zone": float((people * zone).sum()),
            "built_m2_in_zone": float((built * zone).sum()),
            "zone_ha": float((area * zone).sum()),
            "not_modelled_ha": float(area[inside & ~known].sum()),
            "not_modelled_residents": float(people[inside & ~known].sum()),
        }

    shares, unknown = [], np.zeros_like(inside)
    for hazard, band_name in ZONE_BANDS.items():
        result["hazards"][hazard] = per_hazard(band_name)
        shares.append(np.where(np.isnan(bands[band_name]), 0.0, bands[band_name]))
        unknown |= inside & np.isnan(bands[band_name])
    result["apart"] = {hazard: per_hazard(band) for hazard, band in APART_BANDS.items() if band in bands}

    largest = np.maximum.reduce(shares)
    touched = inside & (largest > TOUCHED)
    clear = inside & ~touched & ~unknown  # every hazard modelled, none present
    open_question = inside & ~touched & unknown  # no zone seen, but at least one hazard not modelled
    result["union"] = {
        # A resident in two zones counts once. Inside a cell the overlap of two zones is not known:
        "residents_low": float((people * largest).sum()),  # zones overlap as much as they can
        "residents_high": float((people * np.minimum(1.0, np.add.reduce(shares))).sum()),  # as little as they can
        "residents_on_touched_cells": float(people[touched].sum()),
        "touched_ha": float(area[touched].sum()),
    }
    result["not_modelled"] = {
        "residents": float(people[open_question].sum()),
        "ha": float(area[open_question].sum()),
        "any_hazard_ha": float(area[unknown].sum()),
        "any_hazard_residents": float(people[unknown].sum()),
        "hazards": [hazard for hazard, band in ZONE_BANDS.items() if (inside & np.isnan(bands[band])).any()],
    }
    result["not_modelled"].update(ground_split(bands, area, open_question, protected))
    result["clear"] = {"residents": float(people[clear].sum()), "ha": float(area[clear].sum())}
    result["clear"].update(ground_split(bands, area, clear, protected))

    homes_ha = result["clear"]["built_up_ha"] + result["clear"]["open_ha"]
    built_up_all = float((area * np.nan_to_num(bands["land_cover:built-up"])).sum())
    dense = people[people > 0] / area[people > 0]
    result["density"] = {
        "needed_on_buildable": ratio(result["residents"], result["clear"]["buildable_ha"]),
        "needed_without_trees": ratio(result["residents"], homes_ha),
        "needed_on_built_up_only": ratio(result["residents"], result["clear"]["built_up_ha"]),
        "today_on_built_up": ratio(result["residents"], built_up_all),
        "today_p99_cell": float(np.percentile(dense, 99)) if dense.size else None,
    }

    # The same count with the wildfire zone left out: it is the widest zone in most cities.
    four = [(band, share) for (hazard, band), share in zip(ZONE_BANDS.items(), shares) if hazard != "wildfire"]
    largest4 = np.maximum.reduce([share for _, share in four])
    gap4 = np.logical_or.reduce([inside & np.isnan(bands[band]) for band, _ in four])
    clear4 = inside & (largest4 <= TOUCHED) & ~gap4
    split4 = ground_split(bands, area, clear4, protected)
    result["without_wildfire"] = {
        "union_residents_low": float((people * largest4).sum()),
        "clear_residents": float(people[clear4].sum()),
        "clear_ha": float(area[clear4].sum()),
        "clear_built_up_open_ha": split4["built_up_ha"] + split4["open_ha"],
        "needed_without_trees": ratio(result["residents"], split4["built_up_ha"] + split4["open_ha"]),
    }

    result["per_hazard_room"] = {}
    for hazard, band_name in ZONE_BANDS.items():
        outside = inside & ~np.isnan(bands[band_name]) & (bands[band_name] <= TOUCHED)
        split = ground_split(bands, area, outside, protected)
        result["per_hazard_room"][hazard] = {
            "outside_ha": float(area[outside].sum()),
            "buildable_ha": split["buildable_ha"],
            "needed_without_trees": ratio(result["residents"], split["built_up_ha"] + split["open_ha"]),
        }
    return result


def ground_split(bands: dict, area: np.ndarray, where: np.ndarray, protected: np.ndarray | None) -> dict:
    """Split the ground of the chosen cells: what cannot take homes, and what can, by land cover."""
    def cover(classes) -> np.ndarray:
        return np.add.reduce([np.nan_to_num(bands[f"land_cover:{name}"]) for name in classes])

    slope = np.nan_to_num(bands["slope"], nan=90.0)
    steep = where & (slope > SLOPE_LIMIT_DEG)
    in_protected = where & ~steep & (protected if protected is not None else np.zeros_like(where))
    usable = where & ~steep & ~in_protected
    wet = cover(WET_CLASSES)
    return {
        "steep_ha": float(area[steep].sum()),
        "protected_ha": float(area[in_protected].sum()),
        "water_ha": float((area * wet)[usable].sum()),
        "buildable_ha": float((area * (1.0 - wet))[usable].sum()),
        "built_up_ha": float((area * cover(("built-up",)))[usable].sum()),
        "open_ha": float((area * cover(OPEN_CLASSES))[usable].sum()),
        "tree_ha": float((area * cover(("tree cover",)))[usable].sum()),
    }


def ratio(top: float, bottom: float) -> float | None:
    return top / bottom if bottom > 0 else None


# --- reading the toolkit files -------------------------------------------------


def repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def files_by_call_id(root: Path) -> dict[str, dict]:
    """call_id -> the finished record that holds its file (or its payload, for check_city)."""
    index: dict[str, dict] = {}
    for path in sorted((root / "data" / "calls").glob("*.json")):
        record = json.loads(path.read_text())
        call_id = record.get("call_id")
        if record.get("status") != "finished" or not call_id:
            continue
        if record.get("files") or call_id not in index:
            index[call_id] = record
    return index


def read_grid(path: Path) -> tuple[dict[str, np.ndarray], rasterio.Affine, tuple[int, int]]:
    with rasterio.open(path) as src:
        data = src.read(masked=True).astype("float64").filled(np.nan)
        return dict(zip(src.descriptions, data)), src.transform, (src.height, src.width)


def paste_pieces(pieces: list[tuple[np.ndarray, rasterio.Affine]], transform, shape) -> np.ndarray:
    """Population grids of the pieces of a boundary, placed on one bigger grid of the same lattice."""
    out = np.full(shape, np.nan)
    for values, piece_transform in pieces:
        col = round((piece_transform.c - transform.c) / transform.a)
        row = round((transform.f - piece_transform.f) / -transform.e)
        rows = slice(max(row, 0), min(row + values.shape[0], shape[0]))
        cols = slice(max(col, 0), min(col + values.shape[1], shape[1]))
        if rows.start >= rows.stop or cols.start >= cols.stop:
            continue  # a piece outside the grid (Hamburg: the island of Neuwerk)
        part = values[rows.start - row:rows.stop - row, cols.start - col:cols.stop - col]
        target = out[rows, cols]
        out[rows, cols] = np.where(np.isnan(part), target, np.nan_to_num(target) + part)
    return out


def load_city(city: dict, root: Path, index: dict[str, dict]) -> tuple[dict, np.ndarray, np.ndarray | None, list[str], dict]:
    bands: dict[str, np.ndarray] = {}
    sources, transform, shape = [], None, None
    for call_id in city["grids"]:
        path = index[call_id]["files"][0]["path"]
        grid, grid_transform, grid_shape = read_grid(root / path)
        if transform is None:
            transform, shape = grid_transform, grid_shape
        if grid_shape != shape or not grid_transform.almost_equals(transform, precision=1e-9):
            raise ValueError(f"{city['key']}: grid {call_id} does not sit on the same cells as the first one")
        bands.update({name: values for name, values in grid.items() if name not in bands})
        sources.append(path)
    extra = {}
    if city.get("pieces"):
        box_population = bands["population"]
        pieces = []
        for call_id in city["pieces"]:
            path = index[call_id]["files"][0]["path"]
            grid, piece_transform, _ = read_grid(root / path)
            pieces.append((grid["population"], piece_transform))
            sources.append(path)
        bands["population"] = paste_pieces(pieces, transform, shape)
        extra["residents_outside_grid"] = float(sum(np.nansum(p) for p, _ in pieces) - np.nansum(bands["population"]))
        extra["box_residents"] = float(np.nansum(box_population))
    protected = None
    if city.get("protected"):
        path = index[city["protected"]]["files"][0]["path"]
        shapes = [f["geometry"] for f in json.loads((root / path).read_text())["features"] if f.get("geometry")]
        if shapes:
            protected = features.rasterize(shapes, out_shape=shape, transform=transform, fill=0, dtype="uint8").astype(bool)
        sources.append(path)
    return bands, cell_hectares(transform, *shape), protected, sources, extra


def check_city_reference(record: dict) -> dict:
    payload = record["response"]["payload"]
    hazards = {h["layer"]: h for h in payload["hazards"]}
    return {"call_id": record["call_id"], "residents": payload["population_2025"], "hazards": hazards}


def run_all(root: Path) -> list[dict]:
    index = files_by_call_id(root)
    rows = []
    for city in CITIES:
        bands, area_ha, protected, sources, extra = load_city(city, root, index)
        row = {"key": city["key"], "name": city["name"], **bench(bands, area_ha, protected), **extra}
        row["sources"] = sources
        row["grid_call_ids"] = city["grids"] + city.get("pieces", []) + ([city["protected"]] if city.get("protected") else [])
        row["check_city"] = check_city_reference(index[city["check_city"]])
        rows.append(row)
    return rows


# --- output ----------------------------------------------------------------------


def n(value: float | None, digits: int = 0) -> str:
    return "n/a" if value is None else f"{value:,.{digits}f}"


def pct(part: float, whole: float) -> str:
    return f"{100 * part / whole:.0f}%" if whole else "n/a"


def markdown(rows: list[dict]) -> str:
    def table(header: list[str], lines: list[list[str]]) -> str:
        out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
        return "\n".join(out + ["| " + " | ".join(line) + " |" for line in lines])

    hazards = list(ZONE_BANDS) + ["hot_days"]
    per_hazard = []
    for row in rows:
        ref = row["check_city"]
        line = [row["name"], n(ref["residents"])]
        for hazard in hazards:
            h = ref["hazards"][hazard]
            if h["residents_in_zone"] is None:
                line.append("not modelled")
            else:
                gap = h.get("unmodelled_resident_share") or 0
                note = f", {100 * gap:.0f}% of residents not modelled" if gap >= 0.005 else ""
                line.append(f"{n(h['residents_in_zone'])} ({pct(h['residents_in_zone'], ref['residents'])}); "
                            f"{n(h['built_m2_in_zone'] / 1e6, 1)} km² built{note}")
        line.append(ref["call_id"])
        per_hazard.append(line)
    parts = ["### Per hazard, today (check_city, receipts)\n",
             table(["City", "Residents 2025"] + hazards + ["check_city call_id"], per_hazard)]

    union = []
    for row in rows:
        u, c, m, r = row["union"], row["clear"], row["not_modelled"], row["residents"]
        union.append([
            row["name"], f"{n(u['residents_low'])} to {n(u['residents_high'])}",
            f"{pct(u['residents_low'], r)} to {pct(u['residents_high'], r)}",
            f"{n(c['residents'])} ({pct(c['residents'], r)})", f"{n(m['residents'])} ({pct(m['residents'], r)})",
            f"{n(m['built_up_ha'] + m['open_ha'])}",
            f"{pct(m['any_hazard_residents'], r)} of residents, {pct(m['any_hazard_ha'], row['area_ha'])} of the area",
            ", ".join(m["hazards"]) or "none",
        ])
    parts += ["\n### Union of the five zones, today (our count on the 100 m grid)\n",
              table(["City", "Residents in the union", "Share", "Residents on cells clear of all five",
                     "Residents where no zone is seen but a hazard is not modelled",
                     "Built-up + open ha of that ground", "On a cell with any hazard not modelled", "Hazards with gaps"], union)]

    ground = []
    for row in rows:
        c, d = row["clear"], row["density"]
        ground.append([
            row["name"], n(c["ha"]), n(c["steep_ha"]), n(c["protected_ha"]), n(c["water_ha"]),
            n(c["built_up_ha"]), n(c["open_ha"]), n(c["tree_ha"]),
            n(d["needed_without_trees"]), n(d["needed_on_buildable"]), n(d["today_on_built_up"]), n(d["today_p99_cell"]),
        ])
    parts += ["\n### Ground clear of all five zones, and the density to house everyone there\n",
              table(["City", "Clear ha", "Steep", "Protected", "Water", "Built-up", "Open", "Trees",
                     "Needed residents/ha, built-up + open", "Needed, trees included",
                     "Today, residents per built-up ha", "Today, densest 1% of cells"], ground)]

    four = []
    for row in rows:
        w, r = row["without_wildfire"], row["residents"]
        four.append([row["name"], f"{n(w['union_residents_low'])} ({pct(w['union_residents_low'], r)})",
                     f"{n(w['clear_residents'])} ({pct(w['clear_residents'], r)})", n(w["clear_ha"]),
                     n(w["clear_built_up_open_ha"]), n(w["needed_without_trees"])])
    parts += ["\n### The same without the wildfire zone (four zones)\n",
              table(["City", "Residents in the union, at least", "Residents on clear cells", "Clear ha",
                     "Of it built-up + open", "Needed residents/ha there"], four)]

    room = []
    for row in rows:
        line = [row["name"]]
        for hazard in ZONE_BANDS:
            p = row["per_hazard_room"][hazard]
            line.append(f"{n(p['buildable_ha'])} ha, {n(p['needed_without_trees'])}/ha")
        room.append(line)
    parts += ["\n### Hazard by hazard: buildable ground outside that one zone, and the density to house everyone there\n",
              table(["City"] + list(ZONE_BANDS), room)]

    check = []
    for row in rows:
        ref = row["check_city"]
        line = [row["name"], f"{n(row['residents'])} / {n(ref['residents'])}"]
        for hazard in ZONE_BANDS:
            theirs = ref["hazards"][hazard]["residents_in_zone"]
            line.append(f"{n(row['hazards'][hazard]['residents_in_zone'])} / {n(theirs)}")
        check.append(line)
    parts += ["\n### Check: our grid count / check_city\n", table(["City", "Residents"] + list(ZONE_BANDS), check)]
    return "\n".join(parts) + "\n"


def own_numbers(row: dict) -> list[tuple[str, str, str]]:
    key = f"{row['key']}.bench"
    values = [
        ("union_residents_low", row["union"]["residents_low"], "residents"),
        ("union_residents_high", row["union"]["residents_high"], "residents"),
        ("clear_residents", row["clear"]["residents"], "residents"),
        ("clear_ha", row["clear"]["ha"], "ha"),
        ("clear_built_up_ha", row["clear"]["built_up_ha"], "ha"),
        ("clear_open_ha", row["clear"]["open_ha"], "ha"),
        ("clear_tree_ha", row["clear"]["tree_ha"], "ha"),
        ("not_modelled_residents", row["not_modelled"]["residents"], "residents"),
        ("needed_density_without_trees", row["density"]["needed_without_trees"], "residents/ha"),
        ("four_zones_clear_residents", row["without_wildfire"]["clear_residents"], "residents"),
        ("four_zones_clear_built_up_open_ha", row["without_wildfire"]["clear_built_up_open_ha"], "ha"),
    ]
    return [(f"{key}.{name}", json.dumps(round(value, 1)), unit) for name, value, unit in values if value is not None]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--write", action="store_true", help="write data/citybench/cities.json and table.md")
    parser.add_argument("--log", action="store_true", help="log the headline numbers as own numbers (calllog)")
    args = parser.parse_args(argv)
    root = repo_root()
    rows = run_all(root)
    text = markdown(rows)
    print(text)
    if args.write:
        out = root / "data" / "citybench"
        out.mkdir(parents=True, exist_ok=True)
        settings = {"touched_share": TOUCHED, "slope_limit_deg": SLOPE_LIMIT_DEG, "zones": list(ZONE_BANDS)}
        (out / "cities.json").write_text(json.dumps({"settings": settings, "cities": rows}, indent=1, ensure_ascii=False) + "\n")
        (out / "table.md").write_text(text)
    if args.log:
        sys.path.insert(0, str(root / "tools"))
        import calllog

        for row in rows:
            calllog.make_own_record(
                root,
                step="tools/citybench.py on the 100 m grids: population band times each zone's in_zone share; "
                     "union low = largest share per cell, high = sum capped at 1; clear = all five hazards modelled and absent",
                sources=row["sources"], numbers=own_numbers(row), writer="tools/citybench.py",
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
