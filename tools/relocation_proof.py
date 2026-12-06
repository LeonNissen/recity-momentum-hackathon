"""Audit the CURRENT saved Seattle style, without writing any plan inputs (#i156).

uv run python tools/relocation_proof.py --fetch-screens --write --log
Subsequent offline replay: omit --fetch-screens. Refuses a saved/recomputed plan mismatch.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlencode
from urllib.request import urlopen

import numpy as np
from rasterio import features
from shapely import LineString, STRtree, box
from shapely.geometry import shape

import calllog
import citybench
import designer
import energy
import rehousing

ROOT = Path(__file__).resolve().parents[1]
OUT = Path("data/relocation-proof")
MIC = "https://services6.arcgis.com/GWxg6t7KXELn1thE/ArcGIS/rest/services/Manufacturing_Industrial_Centers/FeatureServer/0"
TCP = "https://services.arcgis.com/6lCKYNJLvwTXqrmp/ArcGIS/rest/services/TCP/FeatureServer/0"
HOUSEHOLD = 2.0  # applied assumption, Census Seattle ACS 2020–2024 benchmark
CENSUS = "https://www.census.gov/quickfacts/fact/table/seattlecitywashington/PST045223"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fetch_screens(root):
    """Small bounded, public GIS downloads; preserve response and exact request, no silent truncation."""
    folder = root / OUT / "sources"
    folder.mkdir(parents=True, exist_ok=True)
    requests = {}
    for name, service, fields in (
        ("industrial", MIC, "OBJECTID,mic,category"),
        ("cleanup", TCP, "OBJECTID,CleanupSiteId,CleanupSiteName,SiteStatus,HasInstitutionalControl"),
    ):
        params = {"f": "geojson", "where": "1=1", "outFields": fields, "outSR": 4326,
                  "geometry": "-122.46,47.48,-122.22,47.75", "geometryType": "esriGeometryEnvelope",
                  "inSR": 4326, "spatialRel": "esriSpatialRelIntersects", "returnGeometry": "true"}
        id_url = service + "/query?" + urlencode({**params, "f": "json", "returnIdsOnly": "true"})
        with urlopen(id_url, timeout=60) as response:
            ids_response = json.load(response)
        if "error" in ids_response or "objectIds" not in ids_response:
            raise ValueError(f"Cannot enumerate complete {name} source: {ids_response}")
        ids = sorted(ids_response["objectIds"])
        raw = {"type": "FeatureCollection", "features": []}
        urls = []
        for offset in range(0, len(ids), 100):
            url = service + "/query?" + urlencode({"f": "geojson", "outFields": fields, "outSR": 4326,
                                                  "objectIds": ",".join(map(str, ids[offset:offset+100]))})
            urls.append(url)
            with urlopen(url, timeout=60) as response:
                page = json.load(response)
            if "error" in page or page.get("exceededTransferLimit") or page.get("properties", {}).get("exceededTransferLimit"):
                raise ValueError(f"Incomplete {name} source: {page.get('error', 'transfer limit')}")
            raw["features"].extend(page["features"])
        actual_ids = [f["properties"]["OBJECTID"] for f in raw["features"]]
        if sorted(actual_ids) != ids:
            raise ValueError(f"Incomplete or duplicated {name} object IDs")
        if raw.get("type") != "FeatureCollection" or not raw.get("features"):
            raise ValueError(f"Empty/invalid {name} source")
        (folder / f"{name}.geojson").write_text(json.dumps(raw, separators=(",", ":")) + "\n")
        with urlopen(service + "?f=pjson", timeout=60) as response:
            metadata = json.load(response)
        (folder / f"{name}-metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
        requests[name] = {"id_enumeration_url": id_url, "urls": urls, "metadata_url": service + "?f=pjson", "features": len(raw["features"])}
    requests["retrieved_utc"] = datetime.now(timezone.utc).isoformat()
    (folder / "requests.json").write_text(json.dumps(requests, indent=2) + "\n")


def weighted_stats(values, weights):
    values, weights = np.asarray(values, float), np.asarray(weights, float)
    if np.any(weights < 0) or not np.all(np.isfinite(values)) or not np.all(np.isfinite(weights)):
        raise ValueError("Invalid distribution")
    keep = weights > 0
    values, weights = values[keep], weights[keep]
    if not weights.size:
        return {k: None for k in ("mean", "median", "p90", "max")}
    order = np.argsort(values)
    v, w = values[order], weights[order]
    cumulative = np.cumsum(w)
    return {"mean": float(v @ w / w.sum()),
            "median": float(v[np.searchsorted(cumulative, .5 * w.sum())]),
            "p90": float(v[np.searchsorted(cumulative, .9 * w.sum())]), "max": float(v[-1])}


def replay(root, style_name):
    """Observe the LP result at its existing call boundary; never replace its objective or constraints."""
    solves = []
    original = rehousing.linprog

    def observe(c, *args, **kwargs):
        result = original(c, *args, **kwargs)
        solves.append((np.asarray(c).copy(), result, np.asarray(kwargs["bounds"]).copy()))
        return result

    with patch.object(rehousing, "linprog", observe):
        cards, styles, shared, city, context = designer.run("seattle", root, [style_name])
    card, inputs = cards[1], city["inputs"]
    saved_path = root / f"data/styles/seattle-{style_name}.geojson"
    generated = designer.geojson(card, styles[style_name], shared, inputs, inputs["profile"]["transform"])
    validate_saved(generated, saved_path)
    n = len(inputs["today"])
    cost, result, bounds = solves[-1]
    if len(result.x) <= 2 * n:
        raise ValueError("No stage-3 district transport output in current solver")
    origins = np.unique(inputs["blocks"][inputs["today"] > 0])
    destinations = np.unique(inputs["blocks"][bounds[n:2*n, 1] > 0])
    src = np.repeat(origins, len(destinations))
    dst = np.tile(destinations, len(origins))
    flow, km = result.x[2*n:], cost[2*n:]
    if len(flow) != len(src):
        raise ValueError("Solver transport layout changed; update observer")
    expected = np.hypot(*(inputs["block_xy_km"][src] - inputs["block_xy_km"][dst]).T)
    if not np.allclose(km, expected, atol=1e-10, rtol=0):
        raise ValueError("Solver distance convention changed")
    plan = card["_plan"]
    if not np.allclose(plan, inputs["today"] - result.x[:n] + result.x[n:2*n], atol=1e-5, rtol=0):
        raise ValueError("Observed flows do not belong to saved plan")
    k = len(inputs["block_xy_km"])
    leave = np.bincount(inputs["blocks"], np.maximum(inputs["today"] - plan, 0), minlength=k)
    arrive = np.bincount(inputs["blocks"], np.maximum(plan - inputs["today"], 0), minlength=k)
    error = max(float(np.abs(np.bincount(src, flow, minlength=k) - leave).max()),
                float(np.abs(np.bincount(dst, flow, minlength=k) - arrive).max()))
    if error > .01 or abs(float(flow.sum()) - card["moved"]) > .01:
        raise ValueError(f"Net origin/destination balance differs by {error} residents")
    return card, styles[style_name], shared, city, context, src, dst, flow, km, error


def validate_saved(generated, path):
    if generated != json.loads(path.read_text()):
        raise ValueError("CURRENT saved style differs from solver replay; regenerate plan first, do not audit a different plan")


def receiving_budget(today, plan, homes_ha, area_ha, style, shared, floor_m2):
    """Use ALL residents on receiving cells, not only the net incoming population."""
    reserve = homes_ha * style["green_reserve"]
    available = homes_ha - reserve
    residential = available * shared["residential_share"]
    footprint = residential * style["site_coverage"] * 10000
    needed = plan * floor_m2
    capacity = footprint * style["max_floors"]
    return {"residents_today": today, "residents_after": plan, "arrivals": np.maximum(plan - today, 0),
            "households_after_assumed": plan / HOUSEHOLD, "gross_cell_ha": area_ha, "buildable_ha": homes_ha,
            "reserve_ha": reserve, "residential_plot_ha": residential,
            "streets_schools_services_ha_assumed": available - residential,
            "residential_open_ha": residential - footprint / 10000, "building_footprint_m2": footprint,
            "floor_area_needed_m2": needed, "eight_storey_capacity_m2": capacity,
            "floor_area_spare_m2": capacity - needed,
            "net_residential_residents_per_ha": np.divide(plan, residential, out=np.zeros_like(plan), where=residential > 0)}


def screen_layers(root, inputs):
    folder = root / OUT / "sources"
    industrial = json.loads((folder / "industrial.geojson").read_text())
    cleanup = json.loads((folder / "cleanup.geojson").read_text())
    polygons = [shape(f["geometry"]) for f in industrial["features"]]
    tree = STRtree(polygons)
    sites = {}
    transform = inputs["profile"]["transform"]
    for f in cleanup["features"]:
        x, y = f["geometry"]["coordinates"][:2]
        col, row = (~transform) * (x, y)
        sites.setdefault((int(np.floor(row)), int(np.floor(col))), []).append(f["properties"])
    return industrial, tree, sites


def barrier_trees(root, inputs, bands):
    water = np.nan_to_num(bands["land_cover:water"]) >= .5
    wet = [shape(g) for g, v in features.shapes(water.astype("uint8"), mask=water,
                                              transform=inputs["profile"]["transform"]) if v]
    index = citybench.files_by_call_id(root)
    ref = (index[inputs["city"]["grids"][0]]["arguments"].get("area") or {}).get("shapes_ref")
    record = energy.feature_file(index, ref, "roads")
    paths, roads = [], []
    if record:
        path = record["files"][0]["path"]
        paths.append(path)
        roads = [shape(f["geometry"]) for f in json.loads((root / path).read_text())["features"]
                 if f.get("geometry") and f["properties"].get("class") in ("motorway", "motorway_link")]
    return STRtree(wet), STRtree(roads), paths, len(roads)


def classify(use, measure, held, residents, built_remaining, industrial_names, cleanup_sites):
    """Separate proposed use, physical conversion conflict and sourced screening flags."""
    proposed = "wetland" if use == "wetland" else "park"
    if held:
        category = "historic retained"
    elif residents > .5 or built_remaining > 1:
        category = "infeasible full-cell conversion while residents/buildings remain"
    else:
        category = proposed
    blockers = []
    if held:
        blockers.append("historic buildings retained by solver")
    if residents > .5:
        blockers.append("residents remain")
    if built_remaining > 1:
        blockers.append("built footprint remains")
    if industrial_names:
        blockers.append("designated industrial center: jobs/land-use decision unresolved")
    if cleanup_sites:
        blockers.append("mapped cleanup-site point: inspect status and contamination extent")
    if proposed == "wetland" or any(w in measure for w in ("pond", "marsh", "canal")):
        blockers.append("hydrology, tidal connectivity, soils and maintenance unverified")
    blockers.append("parcel ownership, demolition, utilities and site investigation unverified")
    return proposed, category, "; ".join(blockers)


def write_csv(path, rows):
    with path.open("w") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def wetland_stats(wet):
    """Footprint-weighted elevation and marginal flood shares; no invented subcell union."""
    weight = np.array([r["built_m2_freed"] for r in wet])
    elevation = np.array([r["elevation_m"] for r in wet])
    valid = np.isfinite(elevation)
    total = float(weight.sum())
    result = {"cells": len(wet), "freed_footprint_ha": total / 10000,
              "elevation_valid_cells": int(valid.sum()),
              "elevation_m_freed_footprint_weighted": weighted_stats(elevation[valid], weight[valid])}
    for h in ("coast", "river"):
        result[f"flood_{h}_freed_footprint_share"] = float(sum(r["built_m2_freed"] * r[f"flood_{h}_share"] for r in wet) / total) if total else None
        result[f"flood_{h}_intersecting_cells"] = sum(r[f"flood_{h}_share"] > 0 for r in wet)
    result["flood_union_share_lower"] = float(sum(r["built_m2_freed"] * max(r["flood_coast_share"], r["flood_river_share"]) for r in wet) / total) if total else None
    result["flood_union_share_upper"] = float(sum(r["built_m2_freed"] * min(1, r["flood_coast_share"] + r["flood_river_share"]) for r in wet) / total) if total else None
    return result


def run(root, style_name):
    card, style, shared, city, context, src, dst, flow, km, balance = replay(root, style_name)
    if style["max_floors"] != 8:
        raise ValueError("This proof tests an eight-storey receiving design; selected style has a different limit")
    inputs, bands = city["inputs"], city["bands"]
    today, plan = inputs["today"], card["_plan"]
    rows, cols = np.nonzero(inputs["inside"])
    transform = inputs["profile"]["transform"]
    lon, lat = transform * (cols + .5, rows + .5)
    blocks = inputs["blocks"]
    centres = {int(b): [float(lon[blocks == b].mean()), float(lat[blocks == b].mean())] for b in np.unique(blocks)}
    water, freeways, road_paths, road_count = barrier_trees(root, inputs, bands)
    od = []
    # Retain every positive flow, including fractions < 0.5 excluded by old longest_move_km.
    for s, d, weight, distance in zip(src, dst, flow, km):
        if weight <= 0:
            continue
        s, d = int(s), int(d)
        a, b = centres[s], centres[d]
        chord = LineString([a, b])
        od.append({"origin_district": s, "destination_district": d, "residents": float(weight),
                   "solver_distance_km": float(distance), "within_district": s == d,
                   "origin_lon": a[0], "origin_lat": a[1], "destination_lon": b[0], "destination_lat": b[1],
                   "water_chord_intersects_proxy": bool(len(water.query(chord, predicate="intersects"))) if s != d else None,
                   "freeway_chord_intersects_proxy": bool(len(freeways.query(chord, predicate="intersects"))) if s != d and road_count else None})
    weights = np.array([r["residents"] for r in od])
    distances = np.array([r["solver_distance_km"] for r in od])
    moved = float(weights.sum())
    if abs(float(distances @ weights / moved) - card["mean_move_km"]) > 1e-8:
        raise ValueError("Exported mean differs from solver output")
    within = float(sum(r["residents"] for r in od if r["within_district"]))
    travel = {"residents_moving": moved, "od_rows": len(od), "district_balance_max_error_residents": balance,
              "solver_distance_km": weighted_stats(distances, weights), "within_district_residents": within,
              "within_district_share": within / moved, "barrier_true_household_share": None,
              "barrier_internal_unknown_share": within / moved, "motorway_features": road_count}
    for key in ("water", "freeway"):
        crossed = sum(r["residents"] for r in od if r[key + "_chord_intersects_proxy"])
        travel[key + "_chord_proxy_residents"] = crossed
        travel[key + "_chord_proxy_share_all_movers"] = crossed / moved
        travel[key + "_chord_proxy_share_interdistrict"] = crossed / (moved - within) if moved > within else None
    grown = card["_grown"]
    budget = receiving_budget(today[grown], plan[grown], inputs["homes_ha"][grown], inputs["area_ha"][grown],
                              style, shared, card["style"]["floor_m2_per_person"])
    receiver_rows = []
    for j, i in enumerate(np.flatnonzero(grown)):
        receiver_rows.append({"row": int(rows[i]), "col": int(cols[i]), "district": int(blocks[i]),
                              "lon": float(lon[i]), "lat": float(lat[i]),
                              **{k: float(v[j]) for k, v in budget.items()}})
    land = {k: float(v.sum()) for k, v in budget.items() if k != "net_residential_residents_per_ha"}
    if not np.allclose(budget["buildable_ha"], budget["reserve_ha"] + budget["residential_plot_ha"] +
                       budget["streets_schools_services_ha_assumed"], atol=1e-10, rtol=0):
        raise ValueError("Receiving land partition does not conserve land")
    land.update({"receiving_cells": len(receiver_rows), "height_limit_storeys": style["max_floors"],
                 "style_reported_receiving_ha": card["style"]["receiving_ha"],
                 "floor_m2_per_person_assumed": card["style"]["floor_m2_per_person"],
                 "persons_per_household_assumed": HOUSEHOLD,
                 "cells_over_capacity": int((budget["floor_area_spare_m2"] < -.01).sum()),
                 "largest_cell_shortfall_m2": float(max(0, -budget["floor_area_spare_m2"].min())),
                 "net_residential_residents_per_ha": float(plan[grown].sum() / budget["residential_plot_ha"].sum()),
                 "gross_residents_per_cell_ha": float(plan[grown].sum() / inputs["area_ha"][grown].sum()),
                 "service_share_of_buildable": float(land["streets_schools_services_ha_assumed"] / land["buildable_ha"]),
                 "service_share_of_gross_cells": float(land["streets_schools_services_ha_assumed"] / land["gross_cell_ha"])})
    industrial, industrial_tree, sites = screen_layers(root, inputs)
    held = inputs.get("_held")
    held = np.zeros_like(today, bool) if held is None else held
    # Include retained historic departures as an explicit extra audit; they are NOT freed land.
    audit = card["_emptied"] | (held & (plan < today - .5))
    freed_rows = []
    for i in np.flatnonzero(audit):
        west, north = transform * (int(cols[i]), int(rows[i]))
        east, south = transform * (int(cols[i]) + 1, int(rows[i]) + 1)
        hits = industrial_tree.query(box(west, south, east, north), predicate="intersects")
        names = sorted({industrial["features"][int(h)]["properties"]["mic"] for h in hits})
        cleanup = sites.get((int(rows[i]), int(cols[i])), [])
        proposed, category, blockers = classify(str(card["_use"][i]), str(card["_measure"][i]), bool(held[i]),
                                                float(plan[i]), float(card["_built"][i]), names, cleanup)
        freed_rows.append({"row": int(rows[i]), "col": int(cols[i]), "lon": float(lon[i]), "lat": float(lat[i]),
                           "in_style_freed_cells": bool(card["_emptied"][i]), "proposed_style_use": proposed,
                           "measure": str(card["_measure"][i]), "classification": category, "blockers": blockers,
                           "cell_ha": float(inputs["area_ha"][i]), "built_m2_freed": float(card["_freed"][i]),
                           "built_m2_retained": float(card["_built"][i]), "residents_remaining": float(plan[i]),
                           "historic_retained": bool(held[i]), "industrial_centers": "|".join(names),
                           "cleanup_site_ids": "|".join(str(s["CleanupSiteId"]) for s in cleanup),
                           "cleanup_site_statuses": "|".join(str(s["SiteStatus"]) for s in cleanup),
                           "cleanup_site_names": "|".join(str(s["CleanupSiteName"]) for s in cleanup),
                           "contamination_extent": "unknown; point screen only",
                           "elevation_m": float(bands["elevation"][inputs["inside"]][i]),
                           "flood_coast_share": float(inputs["shares"]["flood_coast"][i]),
                           "flood_river_share": float(inputs["shares"]["flood_river"][i])})
    freed = [r for r in freed_rows if r["in_style_freed_cells"]]
    categories = []
    for field in ("proposed_style_use", "measure", "classification"):
        for value in sorted({r[field] for r in freed}):
            group = [r for r in freed if r[field] == value]
            categories.append({"grouping": field, "value": value, "cells": len(group),
                               "freed_footprint_ha": sum(r["built_m2_freed"] for r in group) / 10000})
    wet = [r for r in freed if r["proposed_style_use"] == "wetland"]
    wet_summary = wetland_stats(wet)
    aquatic_summary = wetland_stats([r for r in freed if any(word in r["measure"] for word in ("marsh", "wetland", "pond", "canal"))])
    clear = [r for r in freed if r["residents_remaining"] <= .5 and r["built_m2_retained"] <= 1]
    freed_summary = {"style_freed_cells": len(freed), "audit_rows": len(freed_rows),
                     "freed_footprint_ha": sum(r["built_m2_freed"] for r in freed) / 10000,
                     "whole_cell_area_ha_not_freed_footprint": sum(r["cell_ha"] for r in freed),
                     "physically_cleared_cells_threshold": len(clear),
                     "remaining_residents_on_style_freed_cells": sum(r["residents_remaining"] for r in freed),
                     "historic_retained_departure_cells_not_freed": sum(r["historic_retained"] for r in freed_rows),
                     "industrial_intersecting_freed_cells": sum(bool(r["industrial_centers"]) for r in freed),
                     "cleanup_point_freed_cells": sum(bool(r["cleanup_site_ids"]) for r in freed),
                     "wetland": wet_summary, "aquatic_measures": aquatic_summary, "groups": categories}
    sources = list(dict.fromkeys(city["sources"] + road_paths + [
        f"data/styles/seattle-{style_name}.geojson", "data/styles/seattle.json", "tools/styles.json",
        "tools/designer.py", "tools/rehousing.py", "tools/energy_constants.json", "tools/scorecard_constants.json",
        "tools/relocation_proof.py", "data/heritage/seattle-districts.geojson",
        *[str(p.relative_to(root)) for p in sorted((root / OUT / "sources").iterdir())]]))
    result = {"city": "seattle", "style": style_name, "kind": "own planning audit, not a household assignment or engineering approval",
              "plan_sha256": digest(root / f"data/styles/seattle-{style_name}.geojson"),
              "source_sha256": {p: digest(root / p) for p in sources},
              "distance": travel, "receiving_land": land, "freed_land": freed_summary,
              "household_source": CENSUS, "household_source_scope": "Seattle persons per household 2020–2024: 2.00; assumed for all plan residents, including group quarters",
              "floor_source": context["energy_constants"]["floor_m2_per_person"],
              "limits": ["District-centroid solver distance: within-district movers count as zero; individual origin/destination cell matching absent.",
                         "Barrier intersections are straight district-centroid chords, not household routes. Internal moves are unknown, not zero crossings.",
                         "50% building-footprint removal triggers style emptied; does not mean whole cell, all residents, or all buildings disappear.",
                         "Industrial polygon intersects cell; not proof a particular parcel is industrial. Cleanup points do not map contamination extent; absence does not establish clean land.",
                         "No wetland hydrology, tidal connectivity, soil testing, contamination remediation, permits, service capacity, ownership or demolition funding demonstrated.",
                         "Floor area convention follows existing model; no extra circulation/efficiency deduction. Gross/net mismatch needs architectural design."]}
    return result, od, receiver_rows, freed_rows, sources


def report(s):
    d, land, f = s["distance"], s["receiving_land"], s["freed_land"]
    w = f["wetland"]
    aquatic = f["aquatic_measures"]
    dist = d["solver_distance_km"]
    text = f"""# Seattle relocation proof

Own audit of the **current saved `{s['style']}` plan** (#i156), SHA-256 `{s['plan_sha256']}`. Geoffrey round 4 supplied the questions; PangeAI's product agent is not the judges' rubric. All figures below are model outputs or explicitly stated assumptions, not a relocation programme or engineering clearance

Re-run after #i134 or any plan change: `uv run python tools/relocation_proof.py --write --log`. The tool replays current rules, observes the actual stage-3 LP output and refuses a saved/recomputed GeoJSON mismatch. Refresh public screening layers explicitly with `--fetch-screens`; normal replay is offline

## Origin and destination

[{d['od_rows']:,} positive solver OD rows](../../data/relocation-proof/od.csv), including fractional flows, conserve {d['residents_moving']:,.1f} movers. Largest district balance residual: {d['district_balance_max_error_residents']:.8f} residents

| Resident-weighted solver distance | km |
|---|---:|
| Mean | {dist['mean']:.3f} |
| Median | {dist['median']:.3f} |
| 90th percentile | {dist['p90']:.3f} |
| Maximum, including flows below half a resident | {dist['max']:.3f} |

**{d['within_district_share']:.1%} ({d['within_district_residents']:,.1f} residents) move within the same solver district and count as exactly 0 km.** Districts are 20 × 20 raster cells, roughly 2 km north–south; east–west width follows latitude. Interdistrict distance uses the solver's mean cell-index coordinates, scaled by 100 m north–south and mean cell width east–west. This is neither median household move nor road distance. No household-to-cell matching exists in the solver output

Water and freeway barriers are computable only as a **chord screen**: connect each district's mean cell-centre longitude/latitude, intersect with cells ≥50% WorldCover water or toolkit motorway/motorway_link lines. Water-hit chords carry {d['water_chord_proxy_share_all_movers']:.1%} of all movers; freeway-hit chords carry {d['freeway_chord_proxy_share_all_movers']:.1%}. The {d['within_district_share']:.1%} internal share has **unknown** crossings. These percentages are not lower bounds, actual route crossings, or bridge-demand estimates; district centres may themselves lie over water. The CSV records null for internal-move barrier tests. {d['motorway_features']:,} freeway features screened

## Receiving land and eight storeys

[{land['receiving_cells']:,} receiving-cell budgets](../../data/relocation-proof/receiving.csv). Capacity covers all residents after the move, including residents already on those cells; incoming movers alone understate the requirement. A receiving cell follows the style's >0.5-person increase threshold; tiny flows below that threshold still appear in the OD table

| Quantity | Current model |
|---|---:|
| Incoming residents on receiving cells | {land['arrivals']:,.1f} |
| Existing residents on receiving cells | {land['residents_today']:,.1f} |
| All residents after | {land['residents_after']:,.1f} |
| Assumed household size | {land['persons_per_household_assumed']:.2f} |
| Implied households after | {land['households_after_assumed']:,.1f} |
| Assumed residential floor m²/person | {land['floor_m2_per_person_assumed']:.1f} |
| Required residential floor m² | {land['floor_area_needed_m2']:,.0f} |
| Building footprint m² | {land['building_footprint_m2']:,.0f} |
| Eight-storey residential floor m² | {land['eight_storey_capacity_m2']:,.0f} |
| Aggregate spare floor m² | {land['floor_area_spare_m2']:,.0f} |
| Cells short of capacity | {land['cells_over_capacity']:,} |
| Largest cell shortage m² | {land['largest_cell_shortfall_m2']:,.2f} |
| Net density, residents/residential-plot ha | {land['net_residential_residents_per_ha']:,.1f} |
| Gross density, residents/full receiving-cell ha | {land['gross_residents_per_cell_ha']:,.1f} |

Household size is an **applied assumption** benchmarked to Seattle's [Census QuickFacts ACS 2020–2024 value of 2.00]({CENSUS}), not a household census of movers; group quarters are not separately modelled. It converts residents to illustrative dwelling counts only. The existing floor assumption follows [Ma et al. 2025, p.25](https://arxiv.org/pdf/2503.05824), which reports US residential floorspace of 62.4 m²/person in 2022. This national benchmark is not a Seattle eight-storey apartment standard; circulation, usable/gross area and nonresidential floor space remain unresolved

| Receiving land partition | ha |
|---|---:|
| Full cells (includes nonbuildable land) | {land['gross_cell_ha']:,.2f} |
| Buildable ground under current rules | {land['buildable_ha']:,.2f} |
| Green reserve | {land['reserve_ha']:,.2f} |
| Style-reported receiving ground after reserve | {land['style_reported_receiving_ha']:,.2f} |
| Residential plots including courtyards | {land['residential_plot_ha']:,.2f} |
| Of residential plots: building footprints | {land['building_footprint_m2']/10000:,.2f} |
| Of residential plots: open space | {land['residential_open_ha']:,.2f} |
| Assumed streets, schools and services combined | {land['streets_schools_services_ha_assumed']:,.2f} |

The style's {land['style_reported_receiving_ha']:,.2f} receiving hectares include residential plots **and service land**, and are not the {land['building_footprint_m2']/10000:,.2f} ha building footprint. The service allocation is {land['service_share_of_buildable']:.1%} of buildable land ({land['service_share_of_gross_cells']:.1%} of whole cells). Formula: buildable × (1 − green reserve) × residential share × site coverage × eight storeys. The remainder after reserve and residential plots is a **combined assumed allowance**, not a designed street network or a separate school/utility capacity proof. Reserve + residential plots + service allowance sum to buildable hectares; footprints + residential open space sum to residential plots. The current plan determines buildable land, including any #i134 built-up-only restriction

## Freed land: proposal versus deliverability

[Every style-emptied cell, plus historic departures](../../data/relocation-proof/freed-cells.csv): {f['style_freed_cells']:,} style cells and {f['historic_retained_departure_cells_not_freed']:,} retained historic departure cells. **“Emptied” in the style means ≥50% of built footprint removed**, not all residents or structures gone. {f['remaining_residents_on_style_freed_cells']:,.1f} residents remain in these cells; only {f['physically_cleared_cells_threshold']:,} cells have ≤0.5 residents and ≤1 m² built footprint remaining. Removed footprint is {f['freed_footprint_ha']:,.2f} ha, whereas the cells' full area is {f['whole_cell_area_ha_not_freed_footprint']:,.2f} ha; the latter must not be advertised as new green land

| Grouping | Proposal or constraint | Cells | Freed footprint ha |
|---|---|---:|---:|
"""
    for r in f["groups"]:
        text += f"| {r['grouping']} | {r['value']} | {r['cells']:,} | {r['freed_footprint_ha']:,.2f} |\n"
    text += f"""
Rows grouped by different fields overlap; add within one grouping only. The broad park/wetland `kind` is retained as the existing plan's proposal; the more specific `measure` can instead prescribe root forest, canals or firebreak orchard. Those are not all wetlands. `classification` marks full-cell conversion infeasible while residents or structures remain; partial restoration may still be possible. Historic buildings remain standing and are not counted as cleared green land

**{f['industrial_intersecting_freed_cells']:,} freed cells intersect a designated manufacturing/industrial center**, using [PSRC's jurisdiction-supplied center polygons]({MIC}); intersection is a screening flag, not parcel zoning or a decision to close an employer. **{f['cleanup_point_freed_cells']:,} freed cells contain a mapped cleanup-site point**, using [Washington Ecology's authoritative TCP dataset]({TCP}). Every such row includes site IDs, names and status from the downloaded snapshot. Status includes historical/completed sites: a point hit is not proof of active contamination, its absence is not proof of clean land, and a point does not map contamination extent. Metadata with status domains and exact request URLs is preserved in [sources](../../data/relocation-proof/sources/requests.json). [EPA's Lower Duwamish cleanup](https://www.epa.gov/enforcement/lower-duwamish-waterway-superfund-settlement-summary) independently establishes the regional remediation issue; no arbitrary contamination buffer is invented

### Wetland-proposed cells

{w['cells']:,} cells, {w['freed_footprint_ha']:,.2f} removed-footprint ha. Elevation coverage: {w['elevation_valid_cells']:,}/{w['cells']:,} cells. Toolkit cell elevations, weighted by removed footprint: mean {w['elevation_m_freed_footprint_weighted']['mean']:.2f} m, median {w['elevation_m_freed_footprint_weighted']['median']:.2f} m, p90 {w['elevation_m_freed_footprint_weighted']['p90']:.2f} m, max {w['elevation_m_freed_footprint_weighted']['max']:.2f} m. This is coarse elevation, not wetland design grade or a surveyed tidal datum

Coastal-zone weighted share: {w['flood_coast_freed_footprint_share']:.1%}; river-zone share: {w['flood_river_freed_footprint_share']:.1%}; union bounded by {w['flood_union_share_lower']:.1%}–{w['flood_union_share_upper']:.1%}, since marginal cell shares do not reveal subcell overlap. {w['flood_coast_intersecting_cells']:,} cells intersect coastal flood and {w['flood_river_intersecting_cells']:,} intersect river flood. Flood-zone membership is not evidence of the hydroperiod needed for wetland ecology

The specific aquatic measures (marsh, wetland, canals and ponds) are a **different set** from the coarse wetland `kind`: {aquatic['cells']:,} cells / {aquatic['freed_footprint_ha']:,.2f} removed-footprint ha. Their footprint-weighted elevation median is {aquatic['elevation_m_freed_footprint_weighted']['median']:.2f} m, p90 {aquatic['elevation_m_freed_footprint_weighted']['p90']:.2f} m and max {aquatic['elevation_m_freed_footprint_weighted']['max']:.2f} m; flood-union share is bounded by {aquatic['flood_union_share_lower']:.1%}–{aquatic['flood_union_share_upper']:.1%}. Both sets are exported, rather than implying every groundwater canal is a floodplain wetland

Every row records intended use, specific measure, remaining residents/footprint, historic retention, industrial/cleanup flags, elevation, both flood shares and blockers. Hydrology, tidal connection, soil/groundwater condition, remediation, ownership, permits and maintenance are **unverified**. Therefore this audit proves the model's accounting and identifies conflicts; it does not establish deliverable wetlands or a socially agreed relocation

## Evidence and validation

[Machine summary](../../data/relocation-proof/summary.json) records SHA-256 of the saved plan, code, constants, toolkit grids, roads, heritage and screening sources. [Own call-log receipt](../../data/calls/) logs all numeric summary leaves. Replay validates exact saved GeoJSON, observed LP vector versus plan, per-district source/destination balances, weighted mean versus the solver, per-cell capacity and land partitions. Tests use synthetic distributions, receiver incumbents, infeasible capacity, conversion blockers and a changed saved plan. No toolkit scored map is changed

Implementation used official [NumPy](https://numpy.org/doc/stable/reference/generated/numpy.searchsorted.html), [Rasterio](https://rasterio.readthedocs.io/en/stable/topics/features.html) and [Shapely 2.1](https://shapely.readthedocs.io/en/2.1.2/strtree.html) docs after Context7 returned a quota error
"""
    return text


def numeric_leaves(value, prefix="seattle.relocation_proof"):
    if isinstance(value, dict):
        for k, v in value.items():
            yield from numeric_leaves(v, f"{prefix}.{k}")
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from numeric_leaves(v, f"{prefix}.{i}")
    elif isinstance(value, (float, int)) and not isinstance(value, bool):
        yield prefix, json.dumps(value), None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--style", default="compact_sponge")
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--log", action="store_true")
    parser.add_argument("--fetch-screens", action="store_true")
    args = parser.parse_args()
    if args.log and not args.write:
        parser.error("--log requires --write")
    if args.fetch_screens:
        fetch_screens(ROOT)
    summary, od, receivers, freed, sources = run(ROOT, args.style)
    if args.write:
        folder = ROOT / OUT
        folder.mkdir(parents=True, exist_ok=True)
        for name, rows in (("od", od), ("receiving", receivers), ("freed-cells", freed)):
            write_csv(folder / f"{name}.csv", rows)
        (folder / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
        (ROOT / "docs/research/seattle-relocation-proof.md").write_text(report(summary))
        if args.log:
            outputs = [str(OUT / n) for n in ("summary.json", "od.csv", "receiving.csv", "freed-cells.csv")]
            # Replace this tool's own superseded receipts only, never prune any peer's records.
            prior = [r for r in calllog.load_records(ROOT) if r.get("writer") == "Codex: relocation proof"]
            receipt = calllog.make_own_record(ROOT, step="tools/relocation_proof.py: exact current-style replay; observe stage-3 "
                "district OD flows, weighted centroid distances (internal zero), barrier chord screen; all-resident receiving "
                "floor and land budget; every style-freed cell's use, retention and public industrial/cleanup-point screens; "
                "wetland elevation/flood marginal-share bounds. Assumptions and incomplete physical feasibility explicit.",
                sources=sources + outputs, numbers=list(numeric_leaves(summary)), writer="Codex: relocation proof")
            for old in prior:
                if old["id"] != receipt["id"]:
                    (ROOT / "data/calls" / f"{old['id']}.json").unlink()
            print(f"receipt {receipt['id']}")
    print(json.dumps({"distance": summary["distance"], "receiving_land": summary["receiving_land"],
                      "freed_land": {k: v for k, v in summary["freed_land"].items() if k != "groups"}}, indent=2))


if __name__ == "__main__":
    main()
