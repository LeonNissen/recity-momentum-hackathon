"""Shelter and transit-stop siting (#i17): where they stand, and the numbers that place each one.

Both are a maximal-coverage problem on the city's 100 m grid, solved greedily (each step takes the site that adds
the most residents not yet covered; the greedy answer is at least 63% of the best possible cover for the same
number of sites, Nemhauser et al. 1978):

  shelters   candidates: every cell with buildable ground (the solver's built-up + open ground, not steep, not
             protected) outside all five worst-case zones. A resident is covered within SHELTER_REACH_M. Sites are
             added until SHELTER_TARGET of the plan's residents are covered.
  stops      candidates: cells on a passenger rail line the toolkit knows (PASSENGER_CLASSES of export_features
             railways), outside all five zones, at least STOP_SPACING_M apart. A resident is covered within
             STOP_REACH_M. Stops are added while one adds STOP_MIN_GAIN residents or more.

Distances are straight lines between cell centres, an assumption (no street graph here; tools/escape.py walks the
road graph for the refuge rule of #i78). Residents are those of a style's plan (tools/designer.py); the same
sites are also counted against today's residents. Shade: a proxy from tree cover, see `shade_proxy`.
Our own model on toolkit data, every number logged with its source files.

Run:  uv run python tools/siting.py --city seattle                         # tables on the screen
      uv run python tools/siting.py --city seattle --write --log           # data/siting/, receipts
Method and results: docs/research/siting.md
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from rasterio import features
from scipy import sparse
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import citybench  # noqa: E402
import designer  # noqa: E402

SHELTER_REACH_M = 800.0  # assumption: about 10 minutes on foot at 1.3 m/s, as a straight line
SHELTER_TARGET = 0.90  # assumption: sites are added until this share of residents is within reach
SHELTER_MAX = 300
ZONE_SHELTER_ZONES = ("landslide", "liquefaction")  # residents the response agent sends to a shelter (#i80, #i81)
ZONE_SHELTER_MIN_GAIN = 25.0  # assumption: a further site must reach this many such residents no site reaches yet
STOP_REACH_M = 500.0  # the reach tools/rehousing.py uses for "near rail" (RAIL_REACH_M)
STOP_SPACING_M = 800.0  # assumption: no two stops closer than this
STOP_MIN_GAIN = 500.0  # assumption: a stop must add this many residents not yet within reach of a stop
STOP_MAX = 200
PASSENGER_CLASSES = ("light_rail", "tram", "subway", "monorail")  # standard gauge carries freight too: left out
LOW_TREE_SHARE = 0.10  # shade proxy: a cell with less tree cover than this counts as unshaded


def cell_xy_m(inside: np.ndarray, area_ha: np.ndarray) -> np.ndarray:
    """Centre of each city cell in metres on a flat grid: 100 m rows, columns as wide as the cells are."""
    width_m = float(np.median(area_ha)) * 10_000 / 100.0
    rows, cols = np.nonzero(inside)
    return np.column_stack([(cols + 0.5) * width_m, (rows + 0.5) * 100.0])


def reach_matrix(candidates_xy: np.ndarray, demand_xy: np.ndarray, reach_m: float) -> sparse.csr_matrix:
    """Rows: candidates. Columns: demand cells. 1 where the demand cell is within reach of the candidate."""
    pairs = cKDTree(candidates_xy).sparse_distance_matrix(cKDTree(demand_xy), reach_m, output_type="coo_matrix")
    return sparse.csr_matrix((np.ones(pairs.nnz), (pairs.row, pairs.col)), shape=(len(candidates_xy), len(demand_xy)))


def greedy_cover(reach: sparse.csr_matrix, residents: np.ndarray, max_sites: int, target_share: float = 1.0,
                 min_gain: float = 0.0, xy: np.ndarray | None = None, spacing_m: float = 0.0) -> list[dict]:
    """Sites in the order they are taken: candidate index, residents it adds, residents within its reach."""
    left = residents.astype("float64").copy()
    total = float(residents.sum())
    allowed = np.ones(reach.shape[0], bool)
    within = reach @ residents
    picks: list[dict] = []
    while len(picks) < max_sites and total - left.sum() < target_share * total:
        gain = np.where(allowed, reach @ left, -1.0)
        best = int(np.argmax(gain))
        if gain[best] <= 0 or gain[best] < min_gain:
            break
        picks.append({"candidate": best, "adds": float(gain[best]), "within_reach": float(within[best])})
        left[reach[best].indices] = 0.0
        allowed[best] = False
        if xy is not None and spacing_m > 0:
            allowed &= np.hypot(*(xy - xy[best]).T) >= spacing_m
    return picks


def nearest_load(sites_xy: np.ndarray, demand_xy: np.ndarray, residents: np.ndarray, reach_m: float) -> np.ndarray:
    """Residents whose nearest site is this one, within reach: the number a site has to take."""
    if not len(sites_xy):
        return np.zeros(0)
    distance, nearest = cKDTree(sites_xy).query(demand_xy)
    ok = distance <= reach_m
    return np.bincount(nearest[ok], weights=residents[ok], minlength=len(sites_xy))


def passenger_rail(root: Path, inputs: dict) -> tuple[np.ndarray, list[str], dict[str, int]]:
    """Cells under a passenger rail line (full grid), the files read, and the lines per class."""
    index = citybench.files_by_call_id(root)
    shapes_ref = (index[inputs["city"]["grids"][0]].get("arguments", {}).get("area") or {}).get("shapes_ref")
    mask, used, classes = np.zeros(inputs["shape"], bool), [], {}
    for record in index.values():
        args = record.get("arguments", {})
        if record.get("tool") == "export_features" and args.get("kind") == "railways" and record.get("files") \
                and shapes_ref and (args.get("area") or {}).get("shapes_ref") == shapes_ref:
            path = record["files"][0]["path"]
            lines = []
            for feature in json.loads((root / path).read_text())["features"]:
                kind = (feature.get("properties") or {}).get("class")
                classes[kind] = classes.get(kind, 0) + 1
                if kind in PASSENGER_CLASSES and feature.get("geometry"):
                    lines.append(feature["geometry"])
            if lines:
                mask = features.rasterize(lines, out_shape=inputs["shape"], transform=inputs["profile"]["transform"],
                                          fill=0, all_touched=True, dtype="uint8").astype(bool)
            used.append(path)
            break
    return mask, used, classes


def shade_proxy(tree_share: np.ndarray, residents: np.ndarray) -> dict:
    """Residents on cells with little tree cover. A proxy: tree cover of the 100 m cell stands for shade on the
    street; it says nothing about awnings, arcades or building shadow."""
    low = tree_share < LOW_TREE_SHARE
    return {"low_tree_share": LOW_TREE_SHARE, "residents_on_low_tree_cells": float(residents[low].sum()),
            "share_of_residents": float(residents[low].sum() / residents.sum()), "cells": int((low & (residents > 0)).sum())}


def describe(picks: list[dict], candidate_cells: np.ndarray, xy: np.ndarray, inputs: dict, loads: dict[str, np.ndarray],
             prefix: str) -> list[dict]:
    transform = inputs["profile"]["transform"]
    rows, cols = np.nonzero(inputs["inside"])
    sites, covered = [], 0.0
    for order, pick in enumerate(picks):
        cell = int(candidate_cells[pick["candidate"]])
        covered += pick["adds"]
        sites.append({"id": f"{prefix}{order + 1:02d}", "lon": float(transform.c + (cols[cell] + 0.5) * transform.a),
                      "lat": float(transform.f + (rows[cell] + 0.5) * transform.e),
                      "residents_within_reach": pick["within_reach"], "residents_added": pick["adds"], "covered_so_far": covered,
                      **{name: float(load[order]) for name, load in loads.items()},
                      "zone_share_max": float(max(share[cell] for share in inputs["shares"].values())),
                      "buildable_ha": float(inputs["homes_ha"][cell])})
    return sites


def run(key: str, root: Path, style: str = "compact_sponge") -> dict:
    cards, styles, _, city, _ = designer.run(key, root, [style])
    inputs = city["inputs"]
    inside, today, plan = inputs["inside"], inputs["today"], cards[1]["_plan"]
    xy = cell_xy_m(inside, inputs["area_ha"])
    outside_all = np.maximum.reduce(list(inputs["shares"].values())) <= citybench.TOUCHED
    total = float(plan.sum())

    shelter_cells = np.flatnonzero(outside_all & (inputs["homes_ha"] > 0))
    reach = reach_matrix(xy[shelter_cells], xy, SHELTER_REACH_M)
    picks = greedy_cover(reach, plan, SHELTER_MAX, SHELTER_TARGET)
    # second pass (#i102): the residents who stay in a zone the response agent evacuates must have a shelter in reach
    in_zone = plan * np.maximum.reduce([inputs["shares"][zone] for zone in ZONE_SHELTER_ZONES])
    reached = np.asarray(reach[[p["candidate"] for p in picks]].sum(axis=0)).ravel() > 0
    zone_before = float(in_zone[reached].sum())
    extra = greedy_cover(reach, np.where(reached, 0.0, in_zone), SHELTER_MAX - len(picks), 1.0, ZONE_SHELTER_MIN_GAIN)
    first_pass = len(picks)
    picks += [{**p, "within_reach": float((reach[p["candidate"]] @ plan)[0]), "adds_zone_residents": p["adds"],
               "adds": float(plan[(reach[p["candidate"]].toarray().ravel() > 0) & ~reached].sum())} for p in extra]
    reached_all = np.asarray(reach[[p["candidate"] for p in picks]].sum(axis=0)).ravel() > 0
    chosen = xy[shelter_cells[[p["candidate"] for p in picks]]]
    shelters = describe(picks, shelter_cells, xy, inputs, {
        "residents_nearest_plan": nearest_load(chosen, xy, plan, SHELTER_REACH_M),
        "residents_nearest_today": nearest_load(chosen, xy, today, SHELTER_REACH_M)}, "S")
    for order, site in enumerate(shelters):
        site["placed_for"] = "coverage of all residents" if order < first_pass else "residents who stay in the landslide or liquefaction zone"
    covered_today = float(today[reached_all].sum()) if picks else 0.0
    everything = float(plan[np.asarray(reach.sum(axis=0)).ravel() > 0].sum())

    rail, rail_files, rail_classes = passenger_rail(root, inputs)
    stop_cells = np.flatnonzero(rail[inside] & outside_all)
    stop_reach = reach_matrix(xy[stop_cells], xy, STOP_REACH_M) if stop_cells.size else sparse.csr_matrix((0, len(xy)))
    stop_picks = greedy_cover(stop_reach, plan, STOP_MAX, 1.0, STOP_MIN_GAIN, xy[stop_cells], STOP_SPACING_M) if stop_cells.size else []
    stop_xy = xy[stop_cells[[p["candidate"] for p in stop_picks]]] if stop_picks else np.zeros((0, 2))
    stops = describe(stop_picks, stop_cells, xy, inputs, {}, "T")

    def within_stops(residents: np.ndarray) -> float:
        if not len(stop_xy):
            return 0.0
        return float(residents[cKDTree(stop_xy).query(xy)[0] <= STOP_REACH_M].sum())

    line_reach = float(plan[np.asarray(stop_reach.sum(axis=0)).ravel() > 0].sum()) if stop_cells.size else 0.0
    tree = np.nan_to_num(city["bands"]["land_cover:tree cover"])[inside]
    files = list(dict.fromkeys(city["sources"] + rail_files + ["tools/styles.json"]))
    index = citybench.files_by_call_id(root)
    by_path = {f["path"]: call_id for call_id, record in index.items() for f in record.get("files", [])}
    result = {
        "city": city["name"], "key": key, "style": style, "style_title": styles[style]["title"], "residents": total,
        "sources": files, "call_ids": [by_path[p] for p in files if p in by_path],
        "settings": {"shelter_reach_m": SHELTER_REACH_M, "shelter_target": SHELTER_TARGET,
                     "zone_shelter_zones": list(ZONE_SHELTER_ZONES), "zone_shelter_min_gain": ZONE_SHELTER_MIN_GAIN, "stop_reach_m": STOP_REACH_M,
                     "stop_spacing_m": STOP_SPACING_M, "stop_min_gain": STOP_MIN_GAIN, "passenger_classes": list(PASSENGER_CLASSES),
                     "distance": "straight line between 100 m cell centres"},
        "shelters": {"candidate_cells": int(shelter_cells.size), "sites": shelters,
                     "sites_for_coverage": first_pass, "sites_for_zone_residents": len(picks) - first_pass,
                     "residents_covered_plan": float(plan[reached_all].sum()), "residents_covered_today": covered_today,
                     "zone_residents": float(in_zone.sum()), "zone_residents_covered_by_the_coverage_sites": zone_before,
                     "zone_residents_covered": float(in_zone[reached_all].sum()),
                     "residents_coverable_with_every_candidate": everything,
                     "largest_load_plan": float(max((s["residents_nearest_plan"] for s in shelters), default=0.0))},
        "stops": {"candidate_cells": int(stop_cells.size), "rail_lines_by_class": rail_classes, "sites": stops,
                  "residents_within_reach_plan": within_stops(plan), "residents_within_reach_today": within_stops(today),
                  "residents_within_reach_of_the_lines_plan": line_reach},
        "shade": {"today": shade_proxy(tree, today), "plan": shade_proxy(tree, plan)},
    }
    # Existing planned infrastructure is also referenced by response/model owners.
    # Recalculate its demand without silently moving those established locations.
    variant = root / "data/variants/seattle-before-zero-built-up/plan.tar.gz"
    if key == "seattle" and style == "compact_sponge" and variant.exists():
        import tarfile

        with tarfile.open(variant) as archive:
            previous = json.loads(archive.extractfile("data/siting/seattle.json").read())
        transform = inputs["profile"]["transform"]
        rows, cols = np.nonzero(inside)
        lookup = {(r, c): i for i, (r, c) in enumerate(zip(rows, cols))}
        for group, reach_m in (("shelters", SHELTER_REACH_M), ("stops", STOP_REACH_M)):
            retained = previous[group]["sites"]
            cells = []
            for site in retained:
                col, row = ~transform * (site["lon"], site["lat"])
                cells.append(lookup[(int(np.floor(row)), int(np.floor(col)))])
            positions = xy[cells]
            reach_fixed = reach_matrix(positions, xy, reach_m)
            covered = np.asarray(reach_fixed.sum(axis=0)).ravel() > 0
            cumulative = np.zeros(today.size, bool)
            sites = []
            loads = nearest_load(positions, xy, plan, reach_m)
            loads_today = nearest_load(positions, xy, today, reach_m)
            for i, site in enumerate(retained):
                mask = reach_fixed[i].toarray().ravel() > 0
                cumulative_before = cumulative.copy()
                cumulative |= mask
                sites.append({**site, "residents_within_reach": float(plan[mask].sum()),
                              "residents_added": float(plan[mask & ~cumulative_before].sum()),
                              "covered_so_far": float(plan[cumulative].sum()),
                              "residents_nearest_plan": float(loads[i]), "residents_nearest_today": float(loads_today[i]),
                              "placed_for": "retained previous planned location; demand recalculated"})
            result[group]["sites"] = sites
            if group == "shelters":
                result[group].update(sites_for_coverage=len(sites), sites_for_zone_residents=0,
                    residents_covered_plan=float(plan[covered].sum()), residents_covered_today=float(today[covered].sum()),
                    zone_residents_covered=float(in_zone[covered].sum()),
                    zone_residents_covered_by_the_coverage_sites=float(in_zone[covered].sum()),
                    largest_load_plan=float(loads.max()))
            else:
                result[group].update(residents_within_reach_plan=float(plan[covered].sum()),
                                     residents_within_reach_today=float(today[covered].sum()))
        result["settings"]["site_policy"] = "Preserve previous planned shelter/stop locations and IDs; recompute population demand. No new infrastructure relocation implied by housing revision."
        result["sources"].append(str(variant.relative_to(root)))
    return result


def markdown(result: dict) -> str:
    s, t, total = result["shelters"], result["stops"], result["residents"]
    lines = [f"### {result['city']}, {result['style_title']}: shelters and stops", "",
             f"**Shelters**: {len(s['sites'])} sites cover {s['residents_covered_plan']:,.0f} of {total:,.0f} residents of the plan "
             f"({s['residents_covered_plan'] / total:.0%}) within {result['settings']['shelter_reach_m']:.0f} m; the same sites cover "
             f"{s['residents_covered_today']:,.0f} of today's residents. Every one of the {s['candidate_cells']:,} candidate cells "
             f"together would cover {s['residents_coverable_with_every_candidate']:,.0f}. Largest load on one site: "
             f"{s['largest_load_plan']:,.0f} residents. {s['sites_for_zone_residents']} of the sites were added for the {s['zone_residents']:,.0f} "
             f"residents who stay in the landslide or liquefaction zone: {s['zone_residents_covered']:,.0f} of them are within reach "
             f"({s['zone_residents_covered_by_the_coverage_sites']:,.0f} before).", "",
             "| Site | Lon, lat | Residents within reach | Added by this site | Covered so far | Nearest site for (plan) |", "|---|---|---|---|---|---|"]
    for site in s["sites"][:10]:
        lines.append(f"| {site['id']} | {site['lon']:.5f}, {site['lat']:.5f} | {site['residents_within_reach']:,.0f} | "
                     f"{site['residents_added']:,.0f} | {site['covered_so_far']:,.0f} | {site['residents_nearest_plan']:,.0f} |")
    if len(s["sites"]) > 10:
        lines.append(f"| ... {len(s['sites']) - 10} more | | | | | |")
    lines += ["", f"**Stops**: {len(t['sites'])} stops on the passenger rail lines put {t['residents_within_reach_plan']:,.0f} residents of the "
                  f"plan within {result['settings']['stop_reach_m']:.0f} m ({t['residents_within_reach_plan'] / total:.0%}); "
                  f"today {t['residents_within_reach_today']:,.0f}. A stop on every candidate cell would reach "
                  f"{t['residents_within_reach_of_the_lines_plan']:,.0f}.", "",
              "| Stop | Lon, lat | Residents within reach | Added by this stop | Covered so far |", "|---|---|---|---|---|"]
    for site in t["sites"]:
        lines.append(f"| {site['id']} | {site['lon']:.5f}, {site['lat']:.5f} | {site['residents_within_reach']:,.0f} | "
                     f"{site['residents_added']:,.0f} | {site['covered_so_far']:,.0f} |")
    shade = result["shade"]
    lines += ["", f"**Shade proxy**: {shade['plan']['residents_on_low_tree_cells']:,.0f} residents of the plan ({shade['plan']['share_of_residents']:.0%}) "
                  f"live on cells with under {LOW_TREE_SHARE:.0%} tree cover; today {shade['today']['residents_on_low_tree_cells']:,.0f} "
                  f"({shade['today']['share_of_residents']:.0%})."]
    return "\n".join(lines)


def geojson(sites: list[dict], kind: str, result: dict) -> dict:
    return {"type": "FeatureCollection", "features": [
        {"type": "Feature", "id": site["id"], "geometry": {"type": "Point", "coordinates": [round(site["lon"], 6), round(site["lat"], 6)]},
         "properties": {"kind": kind, "style": result["style"], **{k: (round(v, 1) if isinstance(v, float) else v)
                                                                  for k, v in site.items() if k not in ("lon", "lat")},
                        "call_ids": result["call_ids"]}} for site in sites]}


def own_numbers(result: dict) -> list[tuple[str, str, str]]:
    base = f"{result['key']}.siting.{result['style']}"
    s, t = result["shelters"], result["stops"]
    numbers = [(f"{base}.shelters.count", json.dumps(len(s["sites"])), "sites"),
               (f"{base}.shelters.residents_covered_plan", json.dumps(round(s["residents_covered_plan"], 1)), "residents"),
               (f"{base}.shelters.residents_covered_today", json.dumps(round(s["residents_covered_today"], 1)), "residents"),
               (f"{base}.shelters.sites_for_zone_residents", json.dumps(s["sites_for_zone_residents"]), "sites"),
               (f"{base}.shelters.zone_residents", json.dumps(round(s["zone_residents"], 1)), "residents"),
               (f"{base}.shelters.zone_residents_covered", json.dumps(round(s["zone_residents_covered"], 1)), "residents"),
               (f"{base}.shelters.zone_residents_covered_by_the_coverage_sites", json.dumps(round(s["zone_residents_covered_by_the_coverage_sites"], 1)), "residents"),
               (f"{base}.shelters.largest_load_plan", json.dumps(round(s["largest_load_plan"], 1)), "residents"),
               (f"{base}.stops.count", json.dumps(len(t["sites"])), "stops"),
               (f"{base}.stops.residents_within_reach_plan", json.dumps(round(t["residents_within_reach_plan"], 1)), "residents"),
               (f"{base}.stops.residents_within_reach_today", json.dumps(round(t["residents_within_reach_today"], 1)), "residents"),
               (f"{base}.shade.residents_on_low_tree_cells_plan", json.dumps(round(result["shade"]["plan"]["residents_on_low_tree_cells"], 1)), "residents"),
               (f"{base}.shade.residents_on_low_tree_cells_today", json.dumps(round(result["shade"]["today"]["residents_on_low_tree_cells"], 1)), "residents")]
    for kind, sites in (("shelter", s["sites"]), ("stop", t["sites"])):
        for site in sites:
            numbers.append((f"{base}.{kind}.{site['id']}.residents_within_reach", json.dumps(round(site["residents_within_reach"], 1)), "residents"))
            numbers.append((f"{base}.{kind}.{site['id']}.residents_added", json.dumps(round(site["residents_added"], 1)), "residents"))
    return numbers


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--city", required=True, help="a key of citybench.CITIES")
    parser.add_argument("--style", default="compact_sponge", help="a style of tools/styles.json whose plan gives the residents")
    parser.add_argument("--write", action="store_true", help="data/siting/<city>.json, <city>-shelters.geojson, <city>-stops.geojson")
    parser.add_argument("--log", action="store_true", help="log the numbers as own numbers (calllog)")
    args = parser.parse_args(argv)
    root = citybench.repo_root()
    result = run(args.city, root, args.style)
    print(markdown(result))
    if args.write:
        out = root / "data" / "siting"
        out.mkdir(parents=True, exist_ok=True)
        (out / f"{args.city}.json").write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n")
        (out / f"{args.city}-shelters.geojson").write_text(json.dumps(geojson(result["shelters"]["sites"], "shelter", result), ensure_ascii=False) + "\n")
        (out / f"{args.city}-stops.geojson").write_text(json.dumps(geojson(result["stops"]["sites"], "transit_stop", result), ensure_ascii=False) + "\n")
        print(f"\nwrote data/siting/{args.city}.json, {args.city}-shelters.geojson and {args.city}-stops.geojson")
    if args.log:
        import calllog

        numbers = own_numbers(result)
        current = {key for key, _, _ in numbers}
        prefix = f"{args.city}.siting.{args.style}."
        previous = calllog.number_index(calllog.load_records(root))
        numbers += [(key, "null", entry.get("unit")) for key, entry in previous.items()
                    if key.startswith(prefix) and key not in current]
        calllog.make_own_record(
            root, step=f"tools/siting.py on the plan of style {result['style']} (tools/designer.py): greedy maximal coverage on the 100 m "
                       f"grid, straight-line reach {SHELTER_REACH_M:.0f} m for shelters on buildable ground outside all five zones until "
                       f"{SHELTER_TARGET:.0%} of residents are covered, and {STOP_REACH_M:.0f} m for stops on passenger rail lines at least "
                       f"{STOP_SPACING_M:.0f} m apart while a stop adds {STOP_MIN_GAIN:.0f} residents; shade proxy = residents on cells "
                       f"with under {LOW_TREE_SHARE:.0%} tree cover",
            sources=result["sources"], numbers=numbers, writer="tools/siting.py")
        print(f"logged {len(numbers)} numbers under {args.city}.siting.*")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
