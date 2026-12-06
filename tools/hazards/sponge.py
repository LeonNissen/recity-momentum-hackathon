"""Finite local storage for the existing cloudburst model (#i119).

All dimensions and rates below are planning assumptions, not measured soil or street data.
Storage is separate from the inhabited surface; capture has no inlet-rate limit. No routing
to distant parks is invented. No infiltration is credited in the main experiment.
"""
from __future__ import annotations

import hashlib
import json

import numpy as np

import hazcommon as common

ASSUMPTIONS = {
    "street_share_of_receiving_cell": .20,
    "street_reservoir_depth_m": .15,
    "street_void_fraction": .30,
    "court_share_of_receiving_cell": .10,
    "court_ponding_depth_m": .30,
    "basin_share_of_freed_footprint": .30,
    "basin_ponding_depth_m": .50,
    "basin_max_slope_degrees": 5.,
    "main_infiltration_mm_h": 0.,
    "sensitivity_infiltration_mm_h": 5.,
}


def dimensions(kind, cell_m2, freed_m2=0):
    """Return non-overlapping facility capacities and infiltrating area / whole-cell area."""
    a = ASSUMPTIONS
    if kind == "new homes":
        street = cell_m2 * a["street_share_of_receiving_cell"] * a["street_reservoir_depth_m"] * a["street_void_fraction"]
        court = cell_m2 * a["court_share_of_receiving_cell"] * a["court_ponding_depth_m"]
        return street, court, 0., a["street_share_of_receiving_cell"] + a["court_share_of_receiving_cell"]
    basin = min(cell_m2, max(0., freed_m2)) * a["basin_share_of_freed_footprint"] * a["basin_ponding_depth_m"]
    # Basins are lined in this experiment: no assumed recharge in liquefiable/filled ground.
    return 0., 0., basin, 0.


def prepare(city, plan):
    """Locate measures only on the shown receiving/restored cells; return coarse effective depths."""
    source = common.ROOT / f"data/styles/{city['key']}-compact_sponge.geojson"
    geo = json.loads(source.read_text())
    land = common.read_grid(city["grid_100m_land"])
    slope = land.onto(plan, "slope")
    settings_path = common.ROOT / f"data/styles/{city['key']}.json"
    settings = json.loads(settings_path.read_text())
    built_up_only = settings["shared"].get("receiving_classes") == ["built-up"]
    reserve = settings["styles"]["compact_sponge"]["green_reserve"]
    receiving_share = land.onto(plan, "land_cover:built-up") * (1 - reserve) if built_up_only else np.ones(plan.shape)
    capacities = {k: np.zeros(plan.shape) for k in ("street", "court", "basin", "infiltration_area")}
    features = []
    for feature in geo["features"]:
        p, ring = feature["properties"], feature["geometry"]["coordinates"][0]
        lon = sum(v[0] for v in ring[:-1]) / (len(ring) - 1)
        lat = sum(v[1] for v in ring[:-1]) / (len(ring) - 1)
        col, row = ~plan.transform * (lon, lat)
        row, col = int(np.floor(row)), int(np.floor(col))
        if abs(plan["population_plan"][row, col] - p["residents"]) > .11:
            raise ValueError("Hazard raster differs from shown plan")
        if p["kind"] != "new homes":
            if p["kind"] not in ("park", "wetland") or p["residents"] > .1:
                continue
            if p.get("emptied_for") in ("landslide", "wildfire") or not np.isfinite(slope[row, col]) or slope[row, col] > ASSUMPTIONS["basin_max_slope_degrees"]:
                continue
        # Source coordinates rounded to 6 decimals; this area approximation matches existing hazard helpers.
        area = common.ring_area_m2(np.asarray(ring))
        facility_ground = area * float(np.clip(receiving_share[row, col], 0, 1)) if p["kind"] == "new homes" else area
        street, court, basin, infiltrating = dimensions(p["kind"], facility_ground, p.get("built_m2_freed", 0))
        infiltrating *= facility_ground / area
        for key, volume in zip(("street", "court", "basin"), (street, court, basin)):
            capacities[key][row, col] = volume / area
        capacities["infiltration_area"][row, col] = infiltrating
        features.append({"type": "Feature", "geometry": feature["geometry"], "properties": {
            "row": row, "col": col, "kind": p["kind"], "measure": p.get("measure", "permeable street and rain court"),
            "facility_allocation_ground_m2": round(facility_ground, 3),
            "street_m3": round(street, 3), "court_m3": round(court, 3), "basin_m3": round(basin, 3),
            "capacity_m3": round(street + court + basin, 3), "source": str(source.relative_to(common.ROOT)),
        }})
    connection = []
    agent_source = common.ROOT / "agentic/runs/seattle-20261205-230256/state.json"
    rows, cols = np.nonzero(np.isfinite(plan["population_today"]))
    for project in json.loads(agent_source.read_text())["projects"]:
        if project["kind"] != "park":
            continue
        row, col = int(rows[project["cell"]]), int(cols[project["cell"]])
        lon, lat = plan.transform * (col + .5, row + .5)
        connection.append({"id": project["id"], "cell": project["cell"], "row": row, "col": col,
                           "lon": lon, "lat": lat, "already_on_storage_cell": bool(sum(capacities[k][row, col] for k in ("street", "court", "basin")) > 0),
                           "proposal_source": str(agent_source.relative_to(common.ROOT))})
    ledger = {"type": "FeatureCollection", "kind": "own storage allocation model, assumptions not engineered designs",
              "receiving_allocation_basis": "permitted built-up receiving ground after reserve" if built_up_only else "whole receiving cell (historical rule)",
              "shown_plan_sha256": hashlib.sha256(source.read_bytes()).hexdigest(), "assumptions": ASSUMPTIONS,
              "agent_park_connections": connection, "features": features}
    sources = [common.rel(source), *land.sources, common.rel(agent_source), common.rel(settings_path),
               "tools/hazards/sponge.py", "tools/hazards/cloudburst.py"]
    return common.Grid(capacities, plan.transform, sources), ledger


def capture(depth, stored, capacity, rate_m_s, dt, floor=1e-5):
    """Infiltrate held water then local surface water, then fill finite storage. Arrays mutate in place."""
    budget = np.maximum(0., rate_m_s * dt)
    from_store = np.minimum(stored, budget)
    stored -= from_store
    from_surface = np.minimum(np.maximum(0., depth - floor), budget - from_store)
    depth -= from_surface
    captured = np.minimum(np.maximum(0., depth - floor), np.maximum(0., capacity - stored))
    depth -= captured
    stored += captured
    return float((from_store + from_surface).sum())
