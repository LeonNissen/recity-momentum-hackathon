"""One citywide order of reservation for Compact Sponge's physical proposal."""

import numpy as np
import shapely as g
import json

from model3d import future_city, future_grove, future_parks, future_routes, queen_anne
from model3d.future_blocks import blocks, render_blocks
from model3d.future_landscape import Drape, planting, terrain_footprint, wetlands, crossings
from model3d.future_network import network, bridges, fit_corridors, ribbons, close_gaps
from model3d.future_ring import Mesh as Timber
from model3d.future_space import Index, Mesh, retained_shapes, shoreline
from model3d.future_walks import frontage, park_walks, sidewalks


def require_clear(label, shapes, index, gap=0):
    count = int((~index.clear(shapes, gap)).sum())
    if count:
        raise ValueError(f"{label}: {count} conflicts")


def draw_paths(drape, mesh, shapes):
    """Keep a tested frontage intact when its street lies beyond the DEM edge."""
    return drape.paving(mesh, shapes, "Paths", 0.14, 0xE6CC9D)


def build(
    t, surface, physical, b, removed, roads, trees, sites, study, shared, today, proposal, review, *, citywide=None
):
    stats = {}
    homes = [c for c in physical if c["kind"] == "new homes"]
    old = retained_shapes(b, removed)
    if citywide is not None:
        citywide = dict(citywide, source=b, removed=removed)
        return rebuilt(
            t,
            surface,
            physical,
            old,
            roads,
            trees,
            sites,
            study,
            shared,
            today,
            proposal,
            review,
            citywide,
            retained_shapes(b, ~removed),
        )
    sea = shoreline(t)
    reserve = [] if not study else [g.Point(study["target"][:2]).buffer(study["radius_m"] + 1)]
    centres = g.get_coordinates(g.point_on_surface(old))
    retired, road, rail, xy, group, width, reachable, converted = network(roads, surface, centres, homes, sites, stats)
    print("Network", stats, flush=True)
    original = roads
    roads = fit_corridors(
        original, retired, old, t, surface, stats, review, converted, g.STRtree(np.r_[rail, sea, reserve])
    )
    strips, xy = ribbons(roads, "road")
    road, xy = strips[~retired], xy[~retired]
    # Mask real removals even where an estimated hazard contour fades out.
    # Keep the analytical surface (and thus siting and drainage) untouched.
    erase = retired.copy()
    erase[roads["eased"]] = True
    erased = np.r_[retained_shapes(b, ~removed), ribbons(original, "road")[0][erase]]
    future_city.streets(original, roads, retired, shared, today, proposal)
    mesh = Mesh()
    bridges(roads, retired, Index(sea), mesh, stats)
    fixed = np.concatenate([old, rail, sea, reserve])
    streets = Index(road[(width < 12) & reachable])
    lines = g.STRtree(g.linestrings(xy[group < 2]))
    barriers = Index(np.r_[fixed, road])
    corridors = wetlands(physical, surface, Index(np.r_[fixed, road[width >= 12], future_grove.dry_land()]), stats)
    beds = crossings(corridors, Index(road[width < 12]), surface.ground, mesh, stats)
    require_clear("Wetland setbacks", beds, barriers, 2.9)
    future_city.terrain(t, surface, shared, today, proposal, erased=erased, beds=beds)
    print("Water", len(beds), flush=True)
    links = close_gaps(
        roads,
        retired,
        {"road": Index(np.r_[fixed, beds]), "rail": Index(np.concatenate([old, sea, reserve, road, beds]))},
        mesh,
        stats,
    )
    fixed = np.concatenate([fixed, links])
    solid = np.r_[fixed, beds, road[width >= 12]]
    excluded = []
    for attempt in range(8):
        reserved = Index(np.concatenate([fixed, road, beds, excluded]))
        plates, owners = blocks(homes, reserved, lines, stats)
        require_clear("Housing versus existing fabric, transport and shoreline", plates, reserved, 1.95)
        i, j = g.STRtree(plates).query(plates, predicate="intersects")
        if np.any(i != j):
            raise ValueError("Intersecting housing plates")
        walks = frontage(plates, streets, Index(solid), stats)
        bad = set(stats["unlinkedPlates"])
        bad.update(np.flatnonzero((g.area(plates) < 50) | g.is_empty(g.buffer(plates, -2.3))))
        print("Housing", len(plates), "plates", len(stats["transfers"]), "transfers", len(bad), "to refit", flush=True)
        if not bad:
            break
        # If a second fit still leaves a sliver, reserve a wider forecourt.
        excluded.extend(plates[i].buffer(min(12, attempt * 4)) for i in sorted(bad))
    else:
        raise ValueError("Could not provide all frontages")
    stats["refittedSites"] = len(excluded)
    render_blocks(mesh, plates, owners, homes, surface.ground, walks)
    walks = sidewalks(plates, walks)
    walks += park_walks(physical, streets, Index(np.r_[solid, plates]), surface, stats)
    require_clear("Walks versus water, rail and retained buildings", walks, Index(solid))
    if streets.clear(walks, 0.001).any():
        raise ValueError("Walk without a street connection")
    stats["unlinkedCells"] = sorted({homes[owners[i]]["id"] for i in stats.pop("unlinkedPlates")})
    print("Walks", len(walks), "unlinked cells", len(stats["unlinkedCells"]), flush=True)
    drape = Drape(t, surface)
    future_parks.banks(drape, mesh, beds)
    grove = future_grove.build(physical, surface.ground, Index(np.r_[solid, road, plates]), proposal)
    stats["crosswalks"] = future_parks.crosswalks(roads, retired, walks, Index(fixed), mesh)
    timber = Timber()
    spans = future_parks.boardwalks(
        beds,
        streets,
        Index(np.r_[fixed, plates, grove, walks]),
        Index(road),
        surface.ground,
        timber,
        stats,
        landings=future_parks.landing_heights(roads, retired, (width < 12) & reachable),
    )
    pads = future_parks.commons(
        walks,
        Index(plates),
        Index(beds),
        Index(np.r_[fixed, road, plates, beds, grove, spans]),
        surface.ground,
        timber,
        stats,
    )
    stats["terrainEdgeWalkPieces"] = draw_paths(drape, mesh, walks + pads)
    timber.emit(proposal, "Park timber")
    mesh.flush(proposal)
    barriers = Index(np.r_[fixed, road, plates, beds, walks, spans, pads])
    print("Public spaces", len(spans), "boardwalks", len(pads), "commons", flush=True)
    planting(physical, surface, barriers, proposal, stats, plates, beds, exclude=Index(grove))
    xyz, h, kind = trees["xyz"][::6], trees["height"][::6], trees["kind"][::6]
    clearance = h * np.where(kind != 3, 0.36, 0.25) * 1.21 + 0.4
    keep = ~surface.changed(xyz[:, :2]) & barriers.clear(g.points(xyz[:, :2]), clearance)
    future_city.canopy(trees, ~keep, shared, today)
    stats["retainedTrees"] = int(keep.sum())
    return stats


def rebuilt(t, surface, physical, old, roads, trees, sites, study, shared, today, proposal, review, citywide, erased):
    """Coordinate new citywide massing with the same transport/landscape order.

    Source-derived parcels inherit an unverified frontage rather than inventing
    surveyed doors. New infill must have an explicit tested entrance walk. The
    source mapping keeps inherited alignment ambiguity separate from new errors.
    """
    architecture = citywide["architecture"]
    records = [dict(zip(architecture["fields"], row, strict=True)) for row in architecture["buildings"]]
    plates = np.asarray([tiers[0][0] for tiers, *_ in citywide["buildings"]], dtype=object)
    if len(records) != len(plates):
        raise ValueError("Citywide architecture and footprint records differ")
    infill = np.asarray([r["source"] is None for r in records])
    stats = {
        "citywide": True,
        "transfers": [],
        "inheritedParcels": int((~infill).sum()),
        "infillParcels": int(infill.sum()),
    }
    coast = getattr(surface, "coast", None)
    sea = coast.sea if coast else shoreline(t)
    reserve = [] if not study else [g.Point(study["target"][:2]).buffer(study["radius_m"] + 1)]
    occupied = np.r_[old, plates]
    centres = g.get_coordinates(g.point_on_surface(occupied))
    homes = [c for c in physical if c["kind"] == "new homes"]
    retired, _, rail, _, _, _, _, converted = network(roads, surface, centres, homes, sites, stats)
    original = roads
    # Actual occupied plates constrain width tapering and all new placement.
    # fit_corridors retains source centre lines and logs inherited ambiguity.
    roads = fit_corridors(
        original, retired, occupied, t, surface, stats, review, converted, g.STRtree(np.r_[rail, sea, reserve])
    )
    routes = future_routes.plan(roads, retired, occupied, sea, reserve, surface, stats)
    road, width, rail = routes["road"], routes["width"], routes["rail"]
    # The review file records the input conflicts, before rebuilding the surface.
    source_index = g.STRtree(plates[~infill])
    source_records = np.asarray(records, dtype=object)[~infill]
    for point, properties in review:
        matches = source_index.query(g.Point(point), predicate="intersects")
        if len(matches):
            properties["buildingFabric"] = "Rebuilt source parcel"
            properties["sourceFootprints"] = [source_records[i]["source"] for i in matches]
        else:
            properties["buildingFabric"] = "Retained heritage or outside-grid context"
        properties["interpretation"] = "Inherited alignment before surface fitting"
    active = np.zeros(len(retired), bool)
    ids = routes["source"]
    active[ids[ids >= 0]] = True
    erase = ~active
    erase[roads["eased"]] = True
    erased = np.r_[erased, ribbons(original, "road")[0][erase], ribbons(original, "rail")[0][roads["rail_tunnel"]]]
    mesh = Mesh()
    bridges(roads, ~active, Index(sea), mesh, stats)
    fixed = np.concatenate([old, rail, sea, reserve])
    streets = Index(road[(width < 12) & ~routes["deck"] & ~routes["patch"]])
    require_clear("New infill versus retained fabric, rail, shoreline and court study", plates[infill], Index(fixed))
    require_clear("New infill versus active streets", plates[infill], Index(road))
    require_clear("New infill versus rebuilt source parcels", plates[infill], Index(plates[~infill]))
    corridors = wetlands(
        physical, surface, Index(np.r_[fixed, plates, road[width >= 12], future_grove.dry_land()]), stats
    )
    beds = crossings(corridors, Index(road[width < 12]), surface.ground, Mesh(), stats)
    require_clear("Wetland setbacks", beds, Index(np.r_[fixed, plates, road]), 2.9)
    # Roads and parcels can straddle the elevation grid. Drape clips paving
    # there, so route to an on-grid frontage before widening walks or adding pads.
    terrain = terrain_footprint(t["xy"])
    extent = g.box(*g.total_bounds(np.r_[road, plates])).buffer(300)
    off_grid = extent.difference(terrain)
    solid = np.r_[fixed, plates[~infill], beds, road[width >= 12], off_grid]
    new_plates = plates[infill]
    walks = frontage(new_plates, streets, Index(solid), stats)
    if stats["unlinkedPlates"]:
        from model3d.future_plan import ROOT

        missing = []
        blockers = {
            "outsideTerrain": Index([off_grid]),
            "shoreline": Index(sea),
            "rail": Index(rail),
            "retained": Index(old),
            "rebuiltSource": Index(plates[~infill]),
            "wetland": Index(beds),
            "majorRoad": Index(road[width >= 12]),
        }
        road_index = g.STRtree(road)
        for i in stats["unlinkedPlates"]:
            plate = new_plates[i]
            record = np.asarray(records, dtype=object)[infill][i]
            nearest = streets.shapes[streets.tree.nearest(plate)]
            direct = g.shortest_line(plate, nearest)
            raw = int(road_index.nearest(plate))
            missing.append(
                {
                    **record,
                    "footprint": [list(r.coords) for r in [plate.exterior, *plate.interiors]],
                    "eligibleStreetM": round(float(plate.distance(nearest)), 2),
                    "nearestRoadM": round(float(plate.distance(road[raw])), 2),
                    "nearestRoadWidthM": float(width[raw]),
                    "nearestRoadGroup": (0 if width[raw] >= 12 else 1) if routes["motor"][raw] else 2,
                    "directBlockedBy": [kind for kind, index in blockers.items() if not index.clear([direct], 1.08)[0]],
                }
            )
        target = ROOT / "runs/sync/spatial-access-failures.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(missing, indent=2))
        missing = [r["cell"] for r in missing]
        raise ValueError(f"New infill without tested street access: {missing}")
    aprons = sidewalks(new_plates, walks)
    # The original sidewalk fitter only knows the newly placed wings. Keep its
    # direct entrance where an inherited tight parcel prevents a full apron.
    clear = Index(solid).clear(aprons, 0.002)
    walks = [apron if ok else walk for apron, walk, ok in zip(aprons, walks, clear, strict=True)]
    # Fit transport and entrances with their original reservations. The local
    # design must accommodate those decisions, including any repaired street.
    site = queen_anne.footprint(physical)
    local = park_walks(physical, streets, Index(np.r_[solid, new_plates]), surface, stats)
    # Keep the initial candidates and their order for seeded citywide planting.
    # Changing the random sequence moves trees and can reroute distant SkyTrain spans.
    original_walks, original_beds, survey = walks + local, beds, surface
    local = [p for p in local if not site.intersects(p)]
    stats["parkWalks"] = len(local)
    walks += local
    blocked = Index(np.r_[fixed, plates])
    corridors = queen_anne.waterways(site, corridors, Index(np.r_[fixed, plates, road[width >= 12], walks]))
    surface, delta = queen_anne.grade(t, surface, site, Index(np.r_[fixed, plates, road, walks]))
    # Both wetland passes use the fitted network, which already includes new links.
    beds = crossings(corridors, Index(road[width < 12]), surface.ground, mesh, stats)
    require_clear("Park water", beds, Index(np.r_[fixed, plates, road]), 2.9)
    stats["drainageCorridors"] = len(corridors)
    future_city.terrain(t, surface, shared, today, proposal, erased=erased, beds=beds, park=(site, delta))
    solid = np.r_[fixed, plates[~infill], beds, road[width >= 12]]
    require_clear("Walks versus water, rail and occupied source parcels", walks, Index(solid))
    if streets.clear(walks, 0.001).any():
        raise ValueError("Walk without a street connection")
    stats.pop("unlinkedPlates")
    stats.update(
        unlinkedCells=[],
        refittedSites=0,
        sourceAccess="Surface network fitted around occupied parcels. Inherited doors are not surveyed.",
    )
    drape = Drape(dict(t, z=t["z"] + delta), surface)
    future_routes.render(original, roads, routes, drape, mesh, today, proposal, Index(sea))
    future_parks.banks(drape, mesh, beds)
    grove = future_grove.build(physical, surface.ground, Index(np.r_[solid, road, plates]), proposal)
    stats["crosswalks"] = future_parks.crosswalks(roads, ~active, walks, Index(fixed), mesh, routes=routes, surface=surface)
    timber = Timber()
    trails, park_routes = queen_anne.trails(site, streets, blocked, road, beds, surface.ground, drape, mesh, timber, stats)
    trails += queen_anne.amenities(
        park_routes, site, Index(np.r_[fixed, plates, road, beds, walks]), surface.ground, timber, stats
    )
    timber.emit(proposal, "Queen Anne timber")
    timber = Timber()
    spans = future_parks.boardwalks(
        original_beds,
        streets,
        Index(np.r_[fixed, plates, grove, original_walks]),
        Index(road),
        survey.ground,
        timber,
        stats,
        replace=site,
        landings=lambda ends: future_routes.terrain_height(surface, np.asarray(ends)) + 0.16,
    )
    pads = future_parks.commons(
        original_walks,
        Index(plates),
        Index(original_beds),
        Index(np.r_[fixed, road, plates, original_beds, grove, spans, off_grid]),
        survey.ground,
        timber,
        stats,
        replace=site,
    )
    original_barriers = Index(np.r_[fixed, road, plates, original_beds, original_walks, spans, pads])

    def outside(key, shapes):
        keep = [i for i, p in enumerate(shapes) if not site.intersects(p)]
        stats[key] = [stats[key][i] for i in keep]
        return [shapes[i] for i in keep]

    spans = outside("boardwalks", spans)
    pads = outside("commons", pads)
    g.prepare(terrain)
    if not g.covers(terrain, walks + pads).all():
        raise ValueError("Paving extends beyond the rendered terrain")
    stats["terrainEdgeWalkPieces"] = draw_paths(drape, mesh, walks + pads)
    timber.emit(proposal, "Park timber")
    mesh.flush(proposal)
    barriers = Index(np.r_[fixed, road, plates, beds, walks, spans, pads, trails])
    # The path bends inland around ports and obstacles, sometimes beyond
    # the reserve. Clear its full width for both new and inherited crowns.
    shore_paths = []
    if coast:
        shore_paths = coast.landscape(
            drape, barriers, np.r_[old, rail, plates, beds, reserve], road[~routes["deck"]], proposal
        )
    planting(
        physical,
        survey,
        original_barriers,
        proposal,
        stats,
        plates,
        original_beds,
        exclude=Index([*grove, site, *shore_paths, *(coast.belt_tiles if coast else [])]),
    )
    if coast:
        coast.foundations(citywide["source"], citywide["removed"], citywide["buildings"], drape, proposal)
    habitat = Timber()
    if coast:
        # The inland detour around Smith Cove crosses the western edge of
        # Queen Anne. Its separate planting pass must also respect the path.
        barriers = Index(np.r_[barriers.near(site, 50), Index(shore_paths).near(site, 50)])
    queen_anne.plant(site, beds, barriers, surface.ground, proposal, habitat, mesh, stats, drape)
    habitat.emit(proposal, "Park habitat")
    mesh.flush(proposal)
    xyz, h, kind = trees["xyz"][::6], trees["height"][::6], trees["kind"][::6]
    clearance = h * np.where(kind != 3, 0.36, 0.25) * 1.21 + 0.4
    keep = (
        ~surface.changed(xyz[:, :2])
        & original_barriers.clear(g.points(xyz[:, :2]), clearance)
        & Index([site]).clear(g.points(xyz[:, :2]), clearance)
    )
    if coast:
        keep &= ~g.contains_xy(coast.reserve, *xyz[:, :2].T)
        keep &= Index(shore_paths).clear(g.points(xyz[:, :2]), clearance)
    future_city.canopy(trees, ~keep, shared, today)
    stats["retainedTrees"] = int(keep.sum())
    print(
        "Citywide spatial plan",
        {
            **{k: v for k, v in stats.items() if k not in {"drains", "transfers"}},
            "drainConnections": len(stats["drains"]),
        },
        flush=True,
    )
    return stats
