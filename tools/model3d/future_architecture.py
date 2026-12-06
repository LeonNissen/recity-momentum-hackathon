"""Illustrative whole-city rebuild, independent of the scored planning quantities.

Existing street-facing parcels guide placement, never the solver lattice. Heights
respond to each cell's population ratio. Neither this geometry nor its quantities
are written back to the solver, land-carbon account or scorecard.
"""

from collections import Counter

import mapbox_earcut
import numpy as np
import shapely
from shapely import Polygon, STRtree
from shapely.geometry.polygon import orient

from model3d import future_palette

FAMILIES = (
    "Timber row",
    "Stepped midrise",
    "Terraced slab",
    "Courtyard block",
    "Mixed-use podium",
    "Point tower",
    "Sky garden",
)
FIELDS = ["source", "cell", "type", "height", "area", "x", "y", "base", "levels"]
# Known illustrative geometry gap (#i114): r59c154 has no mapped source building
# and none of its four free components (1,839 m2 in total) is reachable by a
# 2 m walk to the mapped network. Its ~1.7 planned residents stay in the plan
# unchanged; the model shows them in the nearest new housing and lists them in
# summary["hostedNearby"]. Any other cell without access still fails.
ACCESS_EXEMPT_CELLS = frozenset({"r59c154"})


def hosted_nearby(cells, built):
    """Split occupied cells without new buildings into failures and a hosting ledger.

    `built` holds the ids of cells that received new buildings. Only cells in
    ACCESS_EXEMPT_CELLS may be hosted by the nearest built cell; every other
    occupied cell without a building is returned as missing.
    """
    unbuilt = [c for c in cells if not c["held"] and not c.get("grassland") and c["after"] > 0 and c["built"] > 0 and c["id"] not in built]
    missing = [c["id"] for c in unbuilt if c["id"] not in ACCESS_EXEMPT_CELLS]
    hosts = [c for c in cells if c["id"] in built]
    ledger = []
    for c in unbuilt:
        if c["id"] not in ACCESS_EXEMPT_CELLS or not hosts:
            continue
        metres, host = min((float(np.hypot(h["x"] - c["x"], h["y"] - c["y"])), h["id"]) for h in hosts)
        ledger.append(dict(cell=c["id"], residents=round(float(c["after"]), 1), host=host, metres=round(metres, 1)))
    if not hosts:
        missing += [c["id"] for c in unbuilt if c["id"] in ACCESS_EXEMPT_CELLS]
    return missing, ledger


def height_for(cell, old_height):
    """Design assumption: 14% taller + one storey, modulated by cell population.

    Arrivals raise the ratio; losses reduce the uplift without shrinking the city
    back into today's stock. This is illustrative height, not the plan's floors.
    """
    ratio = (cell["after"] + 8) / (cell["before"] + 8)
    return float(np.clip((old_height * 1.14 + 3.2) * np.clip(ratio, 1, 7) ** 0.38, 6.4, 390))


def parts(geometry):
    if geometry.geom_type == "Polygon":
        return [geometry] if geometry.area > 0.01 else []
    return [p for g in getattr(geometry, "geoms", []) for p in parts(g)]


def inset(poly, distance):
    result = poly.buffer(-distance, join_style="mitre")
    return max(parts(result), key=lambda p: p.area) if parts(result) else poly


def massing(poly, height, family):
    """Nested occupied tiers (polygon, bottom, top), with real courtyards and setbacks."""
    if family == "Courtyard block" and poly.area > 550:
        width = min(np.ptp(np.asarray(poly.minimum_rotated_rectangle.exterior.coords)[:-1], axis=0))
        hole = poly.buffer(-min(10, max(4, width * 0.22)), join_style="mitre")
        court = poly.difference(hole)
        if parts(court):
            poly = max(parts(court), key=lambda p: p.area)
    if family in ("Timber row", "Courtyard block"):
        return [(poly, 0, height)]
    rect = np.asarray(poly.minimum_rotated_rectangle.exterior.coords)[:4]
    narrow = np.linalg.norm(np.roll(rect, -1, axis=0) - rect, axis=1).min()
    if family == "Point tower":
        cuts = [(0, 0.12, 0), (0.12, 0.68, narrow * 0.11), (0.68, 0.88, narrow * 0.18), (0.88, 1, narrow * 0.27)]
    elif family == "Sky garden":
        if height < 80:
            # A handful of open crescent courts inherit the earlier station
            # courtyard study, fitted inside actual street-facing parcels.
            centre = rect.mean(0)
            e = (rect[1] - rect[0]) / 2
            n = (rect[3] - rect[0]) / 2
            theta = np.linspace(-0.95, 4.05, 25)
            outer = centre + np.cos(theta)[:, None] * e * 0.94 + np.sin(theta)[:, None] * n * 0.94
            inner = centre + np.cos(theta[::-1])[:, None] * e * 0.48 + np.sin(theta[::-1])[:, None] * n * 0.48
            shapes = parts(poly.intersection(Polygon(np.vstack([outer, inner]))))
            if shapes:
                poly = max(shapes, key=lambda p: p.area)
        cuts = [
            (0, 0.18, 0),
            (0.18, 0.56, min(1.8, narrow * 0.07)),
            (0.56, 0.84, min(3.1, narrow * 0.12)),
            (0.84, 1, min(4.8, narrow * 0.18)),
        ]
    elif family == "Mixed-use podium":
        cuts = [(0, 0.28, 0), (0.28, 1, 3.5)]
    elif family == "Terraced slab":
        cuts = [(0, 0.55, 0), (0.55, 0.8, 1.4), (0.8, 1, 2.7)]
    else:
        cuts = [(0, 0.7, 0), (0.7, 1, 1.4)]
    return [(inset(poly, d), a * height, b * height) for a, b, d in cuts]


def family_for(poly, height, seed, cell):
    rect = np.asarray(poly.minimum_rotated_rectangle.exterior.coords)[:4]
    side = np.linalg.norm(np.roll(rect, -1, axis=0) - rect, axis=1)
    elongated = side.max() / max(side.min(), 1)
    if height > 75:
        return "Sky garden" if seed % 17 == 0 else "Point tower"
    if height > 24 and poly.area > 750 and seed % 23 == 0:
        return "Sky garden"
    if poly.area < 210 and height < 20:
        return "Timber row" if seed % 3 else "Stepped midrise"
    if elongated > 2.3 and poly.area > 180:
        return "Terraced slab"
    if poly.area > 1100 and height < 50 and seed % 3 != 0:
        return "Courtyard block"
    if poly.area > 480 and (cell["after"] > 100 or seed % 3 == 0):
        return "Mixed-use podium"
    return "Stepped midrise" if seed % 4 else "Terraced slab"


class _InfillAccess:
    """Admit new parcels only with a usable route to a motor-connected street.

    Motorway and rail ribbons are barriers, not front-door destinations. Keep
    accepted entrance corridors free when subsequent infill is considered.
    """

    def __init__(self, roads, originals, exclusions):
        from model3d.future_network import graph, ribbons
        from model3d.future_space import Index

        road, xy = ribbons(roads, "road")
        rail, _ = ribbons(roads, "rail")
        _, inv = np.unique(np.round(xy.reshape(-1, 2), 2), axis=0, return_inverse=True)
        edges = inv.reshape(-1, 2)
        labels = graph(edges, int(edges.max()) + 1)[edges[:, 0]]
        length = np.linalg.norm(xy[:, 1] - xy[:, 0], axis=1)
        motor_length = np.bincount(labels, weights=length * (roads["road_group"] < 2))
        eligible = (roads["road_width"] < 12) & (motor_length[labels] >= 250)
        self.streets = Index(road[eligible])
        self.barriers = Index(
            np.r_[originals, rail, road[roads["road_width"] >= 12], np.asarray(exclusions, dtype=object)]
        )
        self.plates, self.corridors = [], []

    def clear(self, poly):
        return (
            self.barriers.clear([poly])[0]
            and not any(poly.distance(p) < 2 for p in self.plates)
            and not any(poly.intersects(p) for p in self.corridors)
        )

    def route(self, poly, *, detour=False):
        targets = self.streets.near(poly, 220)
        if not len(targets):
            return None
        targets = targets[np.argsort(shapely.distance(poly, targets))]
        lines = shapely.shortest_line(poly, targets)
        ok = self.barriers.clear(lines, 1.08)
        if self.plates:
            from model3d.future_space import Index

            ok &= Index(self.plates).clear(lines, 1.08)
        if ok.any():
            return lines[ok][0]
        if detour:
            from model3d.future_space import Index
            from model3d.future_walks import frontage

            local = np.r_[self.barriers.near(poly, 225), self.plates]
            paths = frontage(np.array([poly], dtype=object), self.streets, Index(local), {})
            return paths[0] if paths else None
        return None

    def accept(self, poly, route):
        self.plates.append(poly)
        # A frontage() detour is already a two-metre-wide polygon. A direct
        # line needs that same reserved corridor before the next parcel lands.
        self.corridors.append(route.buffer(1.08) if route.geom_type == "LineString" else route)

    def street_side(self, free, radius):
        """Try every free component from its public-street side, not its centroid."""
        candidates = parts(free)
        candidates.sort(key=lambda p: p.distance(self.streets.shapes[self.streets.tree.nearest(p)]))
        detours = []
        for component in candidates:
            targets = self.streets.near(component, 220)
            targets = targets[np.argsort(shapely.distance(component, targets))[:8]]
            for target in targets:
                for reach in dict.fromkeys((radius, min(radius, 8), min(radius, 5), min(radius, 3), min(radius, 2))):
                    inner = component.buffer(-min(2, reach * 0.6))
                    if inner.is_empty:
                        inner = component
                    anchor = shapely.Point(shapely.shortest_line(inner, target).coords[0])
                    for patch in sorted(
                        parts(component.intersection(anchor.buffer(reach, quad_segs=5))),
                        key=lambda p: p.area,
                        reverse=True,
                    ):
                        if self.clear(patch):
                            route = self.route(patch)
                            if route is not None:
                                yield patch, route
                            elif len(detours) < 12:
                                detours.append(patch)
        # A narrow gap can join otherwise separate pieces of a free parcel.
        # Seed each walk-clear component as well as the nearest street edge,
        # so an inaccessible motorway-side sliver cannot consume every trial.
        nearby = self.barriers.near(free, 1.2)
        walk_clear = free.difference(shapely.union_all(shapely.buffer(nearby, 1.2)))
        interior = []
        for component in sorted(parts(walk_clear), key=lambda p: p.area, reverse=True):
            anchor = component.representative_point()
            for reach in dict.fromkeys((radius, min(radius, 8), min(radius, 5), min(radius, 3), min(radius, 2))):
                for patch in parts(component.intersection(anchor.buffer(reach, quad_segs=5))):
                    if self.clear(patch):
                        interior.append(patch)
        # Only constrained fallback sites pay for a visibility-graph detour.
        # The route still uses the same 2m walk and full transport barriers.
        for patch in [*interior, *detours]:
            route = self.route(patch, detour=True)
            if route is not None:
                yield patch, route


def grassland_cells(cells, transform, project):
    """Project all four corners so a building crossing a cell boundary is covered too."""
    indices = [tuple(map(int, c["id"][1:].split("c"))) for c in cells if c.get("grassland")]
    if not indices:
        return np.empty(0, dtype=object)
    rows, cols = np.asarray(indices).T
    lon, lat = transform @ (cols[:, None] + [0, 1, 1, 0], rows[:, None] + [0, 0, 1, 1])
    return shapely.polygons(project(lon, lat))


def grassland_retention(originals, grassland, keys, cleared):
    """Keep existing parcels touching grassland unless the plan restores their cell."""
    retained = np.zeros(len(originals), bool)
    if len(grassland):
        hits, _ = STRtree(grassland).query(originals, predicate="intersects")
        retained[hits] = True
        retained &= ~np.isin(keys, list(cleared))
    return retained


def prepare(b, cells, transform, project, surface, roads, *, exclusions=()):
    """Choose every replacement once. Return its mask, reusable geometry and audit table."""
    starts, xy = b["start"], b["xy"]
    n = np.diff(starts)
    centres = np.add.reduceat(xy.astype(float), starts[:-1], axis=0) / n[:, None]
    col, row = ~transform @ project.inverse(centres)
    keys = [f"r{int(r)}c{int(c)}" for r, c in zip(row, col)]
    lookup = {c["id"]: c for c in cells}
    originals = shapely.polygons(shapely.linearrings(xy, indices=np.repeat(np.arange(len(n)), n)))
    grassland = grassland_cells(cells, transform, project)
    cleared = {c["id"] for c in cells if c["measure"] and not c["after"] and not c["built"]}
    retained = grassland_retention(originals, grassland, keys, cleared)
    retained_cells = set(np.asarray(keys)[retained])
    removed = np.zeros(len(n), bool)
    buildings, records, infill_footprints = [], [], {}
    by_cell = Counter()
    cell_area, cell_levels = Counter(), Counter()
    old_area, new_area, old_volume, new_volume = 0.0, 0.0, 0.0, 0.0
    old_heights, new_heights = [], []

    def add(poly, cell, source, height, base, seed):
        nonlocal new_area, new_volume
        family = family_for(poly, height, seed, cell)
        tiers = massing(poly, height, family)
        footprint = tiers[0][0].area
        cx, cy = poly.centroid.coords[0]
        levels = max(2, round(height / 3.2))
        records.append(
            [
                source,
                cell["id"],
                family,
                round(height, 3),
                round(footprint, 3),
                round(cx, 3),
                round(cy, 3),
                round(base, 3),
                levels,
            ]
        )
        if source is None:
            infill_footprints[str(len(records) - 1)] = [
                np.round(np.asarray(r.coords), 3).tolist() for r in [tiers[0][0].exterior, *tiers[0][0].interiors]
            ]
        buildings.append((tiers, base, height, family, seed))
        by_cell[cell["id"]] += 1
        cell_area[cell["id"]] += footprint
        cell_levels[cell["id"]] = max(cell_levels[cell["id"]], levels)
        new_area += footprint
        new_volume += sum(p.area * (hi - lo) for p, lo, hi in tiers)
        new_heights.append(height)

    for i, key in enumerate(keys):
        cell = lookup.get(key)
        needle = np.hypot(centres[i, 0] + 560.14, centres[i, 1] - 1432.84) < 3
        if not cell or cell["held"] or needle or retained[i]:
            continue
        removed[i] = True
        if cell["measure"] and cell["after"] <= 0 and cell["built"] <= 0:
            continue
        poly = Polygon(xy[starts[i] : starts[i + 1]])
        if not poly.is_valid:
            poly = shapely.make_valid(poly)
        valid = parts(poly)
        if not valid:
            continue
        poly = max(valid, key=lambda p: p.area).simplify(0.65, preserve_topology=True)
        # Set back from the actual street edge, not a 100 m envelope.
        poly = inset(poly, min(0.8, np.sqrt(poly.area) * 0.035))
        if poly.area < 0.01:
            continue
        # A broad hillside footprint can have a much taller foundation than
        # its nominal surveyed/assumed height. Keep the new roof above the
        # actual old roof too, rather than burying it in the uphill terrain.
        height = max(height_for(cell, b["height"][i]), float(b["top"][i] - b["base"][i]) + 3.2)
        add(poly, cell, i, height, float(b["base"][i]), i)
        old_area += float(b["area"][i])
        old_volume += float(b["area"][i] * b["height"][i])
        old_heights.append(float(b["height"][i]))
    print(f"Architecture: {len(buildings):,} existing parcels redesigned", flush=True)

    # Missing parcels and sparsely built receiving ground get small, independently
    # staggered infill. Roads and existing footprints exclude it. No rows of towers.
    rv, rq = roads["road_verts"], roads["road_quads"]
    street_polys = shapely.polygons(rv[rq, :2])
    rail_polys = shapely.polygons(roads["rail_verts"][roads["rail_quads"], :2])
    obstacles = np.concatenate([street_polys, rail_polys, np.asarray(exclusions, dtype=object), grassland])
    obstacle_tree = STRtree(obstacles)
    original_tree = STRtree(originals)
    access = _InfillAccess(roads, originals, exclusions)
    roads_mid = rv[rq, :2].mean(axis=1)
    from scipy.spatial import cKDTree

    nearest_road = cKDTree(roads_mid)
    infill = 0
    for cell in cells:
        if cell["held"] or cell.get("grassland") or cell["after"] <= 0 or cell["built"] <= 0:
            continue
        count = by_cell[cell["id"]]
        receiving = cell["kind"] == "new homes"
        if count and not receiving:
            continue
        # Retain existing parcel rhythm. Additional volume is mostly vertical.
        wanted = max(1 if count == 0 else 0, min(4, round(cell["built"] / 650) - count))
        if wanted <= 0:
            continue
        r, c = map(int, cell["id"][1:].split("c"))
        rng = np.random.default_rng(r * 1009 + c * 917 + 2080)
        cx, cy = cell["x"], cell["y"]
        _, road = nearest_road.query([cx, cy])
        direction = rv[rq[road, 3], :2] - rv[rq[road, 0], :2]
        direction /= max(np.linalg.norm(direction), 1e-6)
        normal = direction[::-1] * [-1, 1]
        placed = []
        for j in range(160):
            if len(placed) >= wanted:
                break
            # Irregular positions in the cell, with alignment inherited from the road.
            pos = [cx, cy] + rng.uniform(-0.36, 0.36, 2) * [cell["width"], cell["depth"]]
            w, d = (rng.uniform(8, 15), rng.uniform(11, 22)) if j < 80 else (rng.uniform(4, 8), rng.uniform(6, 11))
            corners = pos + np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]]) * [w / 2, d / 2] @ np.stack(
                [direction, normal]
            )
            poly = Polygon(corners)
            if len(obstacle_tree.query(poly.buffer(3), predicate="intersects")):
                continue
            if len(original_tree.query(poly.buffer(2), predicate="intersects")) or any(
                poly.distance(p) < 3 for p in placed
            ):
                continue
            if np.max(surface.restoration(*corners.T)) > 0.35:
                continue
            heights = surface.ground(*corners.T)
            if np.ptp(heights) > 6:
                continue
            if not access.clear(poly):
                continue
            route = access.route(poly)
            if route is None:
                continue
            height = max(9.6, min(80, cell["floors"] * 3.2 + rng.uniform(-2, 4)))
            add(poly, cell, None, height, float(heights.min() - 0.4), r * 109 + c + j)
            access.accept(poly, route)
            placed.append(poly)
            infill += 1
        if count == 0 and not placed:
            # Tight urban cells can be mostly streets or crossed by a building
            # assigned to its neighbour. Carve the genuinely free street-side
            # parcel instead of omitting the cell or drawing over a road.
            ca, sa = np.cos(cell["angle"]), np.sin(cell["angle"])
            corners = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]]) * [
                cell["width"] / 2 - 0.5,
                cell["depth"] / 2 - 0.5,
            ]
            envelope = Polygon(np.array([cx, cy]) + corners @ [[ca, sa], [-sa, ca]])
            blockers = [*obstacles[obstacle_tree.query(envelope)], *originals[original_tree.query(envelope)]]
            occupied = shapely.union_all(shapely.make_valid(blockers)) if blockers else Polygon()
            free = envelope.difference(occupied.buffer(0.35))
            radius = min(13, np.sqrt(max(cell["built"], 20) / np.pi))
            for poly, route in access.street_side(free, radius):
                points = np.asarray(poly.exterior.coords)[:-1]
                if np.ptp(surface.ground(*points.T)) > 6:
                    continue
                point = poly.representative_point()
                height = max(9.6, min(80, cell["floors"] * 3.2))
                add(poly, cell, None, height, float(surface.ground(point.x, point.y) - 0.4), r * 109 + c)
                access.accept(poly, route)
                infill += 1
                break
    missing, hosted = hosted_nearby(cells, retained_cells | {k for k, v in by_cell.items() if v})
    if missing:
        raise ValueError(f"No tested street-facing infill fits occupied cells: {missing}")
    for entry in hosted:
        lookup[entry["cell"]]["architecture"] = f"Residents hosted nearby in {entry['host']} · illustrative"
    for cell in cells:
        if by_cell[cell["id"]]:
            cell["architecture"] = "Rebuilt city · illustrative"
            cell["buildings"] = by_cell[cell["id"]]
            cell["modelFootprint"] = cell_area[cell["id"]]
            cell["modelFloors"] = cell_levels[cell["id"]]
    types = dict(Counter(r[2] for r in records))
    summary = dict(
        types=types,
        replacements=len(records) - infill,
        infill=infill,
        footprintM2=round(new_area, 2),
        previousFootprintM2=round(old_area, 2),
        volumeM3=round(new_volume, 2),
        previousVolumeM3=round(old_volume, 2),
        medianHeightM=round(float(np.median(new_heights)), 2),
        previousMedianHeightM=round(float(np.median(old_heights)), 2),
        removedOriginals=int(removed.sum()),
        outsideGrid=int(sum(k not in lookup for k in keys)),
        hostedNearby=hosted,
    )
    return (
        removed,
        buildings,
        dict(fields=FIELDS, buildings=records, summary=summary, infillFootprints=infill_footprints),
    )


class Meshes:
    """Batch architecture into a handful of tiled layers, not one draw call per house."""

    def __init__(self):
        self.layers = {}

    def mesh(self, name, v, f, color, uv=None):
        v, f = np.asarray(v, dtype="f4"), np.asarray(f, dtype="i4")
        if not len(f):
            return
        color = np.broadcast_to(np.array([(color >> 16) & 255, (color >> 8) & 255, color & 255], dtype="u1"), v.shape)
        self.layers.setdefault(name, []).append((v, f, color, uv))

    def cap(self, name, poly, z, color):
        poly = orient(poly)
        rings = [np.asarray(r.coords)[:-1] for r in [poly.exterior, *poly.interiors]]
        xy = np.concatenate(rings)
        f = mapbox_earcut.triangulate_float64(xy, np.cumsum([len(r) for r in rings], dtype="u4")).reshape(-1, 3)
        v = np.c_[xy, np.full(len(xy), z)]
        self.mesh(name, v, f, color, xy / 8)

    def walls(self, name, poly, lo, hi, color, storey=3.2):
        if hi <= lo:
            return
        rings = [np.asarray(r.coords)[:-1] for r in [orient(poly).exterior, *orient(poly).interiors]]
        xy = np.concatenate(rings)
        nxt = np.concatenate([np.roll(r, -1, axis=0) for r in rings])
        count = len(xy)
        vertices = np.stack(
            [
                np.c_[xy, np.full(count, lo)],
                np.c_[nxt, np.full(count, lo)],
                np.c_[nxt, np.full(count, hi)],
                np.c_[xy, np.full(count, hi)],
            ],
            1,
        ).reshape(-1, 3)
        f = (np.arange(count)[:, None, None] * 4 + np.array([[0, 1, 2], [0, 2, 3]])).reshape(-1, 3)
        width = np.linalg.norm(nxt - xy, axis=1) / 12
        h = (hi - lo) / (4 * storey)
        uv = np.stack(
            [
                np.c_[np.zeros(count), np.full(count, h)],
                np.c_[width, np.full(count, h)],
                np.c_[width, np.zeros(count)],
                np.zeros((count, 2)),
            ],
            1,
        ).reshape(-1, 2)
        self.mesh(name, vertices, f, color, uv)

    def flush(self, emit):
        while self.layers:
            name, batches = self.layers.popitem()
            offsets = np.cumsum([0] + [len(p[0]) for p in batches[:-1]])
            emit(
                name,
                np.concatenate([p[0] for p in batches]),
                np.concatenate([p[1] + i for p, i in zip(batches, offsets)]),
                np.concatenate([p[2] for p in batches]),
                uv=np.concatenate([p[3] for p in batches]),
            )


def render(buildings, ground, emit, detail="browser"):
    """Shared massing at both LODs; film adds floor rims, fins and roof furniture."""
    mesh = Meshes()
    for i, (tiers, base, height, family, seed) in enumerate(buildings):
        if i and i % 20000 == 0:
            mesh.flush(emit)
            print(f"Architecture {detail}: {i:,} buildings", flush=True)
        timber = family == "Timber row"
        glass = family in ("Point tower", "Sky garden")
        finish = future_palette.finish_for(tiers[0][0], family, seed)
        wall, color = finish["name"], finish["color"]
        if height < 5.5 and tiers[0][0].area < 35:
            wall = "Utility walls"
        future_palette.facade(mesh, tiers, base, height, family, seed, finish, detail)
        for level, (poly, lo, hi) in enumerate(tiers):
            mesh.walls(wall, poly, base + lo, base + hi, color)
            # Exposed setbacks are roof gardens, with a warm terrace edge.
            if level < len(tiers) - 1:
                terrace = poly.difference(tiers[level + 1][0])
                for p in parts(terrace):
                    mesh.cap("Rebuilt terraces", p, base + hi + 0.02, finish["garden"])
            else:
                mesh.cap("Rebuilt roofs", poly, base + hi, finish["roof"])
                garden = inset(poly, 1.0)
                if glass and len(tiers) == 1:
                    # Cascade occupies this podium. Keep its audited roof clear of panels.
                    continue
                if poly.area > 90 and seed % 4 != 0:
                    mesh.cap("Rebuilt terraces", garden, base + hi + 0.10, finish["garden"])
                if (detail == "film" or poly.area > 400) and poly.area > 60:
                    rect = np.asarray(poly.minimum_rotated_rectangle.exterior.coords)[:4]
                    centre = np.asarray(poly.representative_point().coords[0])
                    panel = Polygon(centre + (rect - rect.mean(0)) * 0.30).intersection(poly)
                    for p in parts(panel):
                        mesh.cap("Solar", p, base + hi + 0.32, 0x335366)
            # Tower spandrels give a luminous articulated skyline. The full film
            # carries them on every floor; browser shows structural belt levels.
            if glass or detail == "film":
                stride = 3.2 if detail == "film" else 12.8
                for z in np.arange(lo + stride, hi - 0.8, stride):
                    mesh.walls(
                        "Rebuilt frames", poly.buffer(0.035, join_style="mitre"), base + z, base + z + 0.24, 0xE2D8BD
                    )
            if glass:
                # Slender vertical fins articulate the glass towers, with the
                # main ribs reaching the crown instead of leaving dark boxes.
                ring = np.asarray(orient(poly).exterior.coords)[:-1]
                nxt = np.roll(ring, -1, axis=0)
                delta = nxt - ring
                length = np.linalg.norm(delta, axis=1)
                for a, d, span in zip(ring, delta, length):
                    for t in np.arange(0.08, 0.94, max(0.15, 6 / max(span, 1))):
                        p = a + t * d
                        q = p + d / max(span, 1) * 0.32
                        normal = np.array([d[1], -d[0]]) / max(span, 1) * 0.10
                        v = np.array(
                            [
                                [*(p + normal), base + lo],
                                [*(q + normal), base + lo],
                                [*(q + normal), base + hi + 0.8],
                                [*(p + normal), base + hi + 0.8],
                            ]
                        )
                        mesh.mesh("Rebuilt frames", v, [[0, 1, 2], [0, 2, 3]], 0xE1DCCA, v[:, [0, 2]] / 8)
        # Pitched timber roofs break up flat roof repetition in neighbourhoods.
        if timber and 6.4 <= height < 19 and tiers[-1][0].area >= 24:
            poly = tiers[-1][0]
            rect = np.asarray(poly.minimum_rotated_rectangle.exterior.coords)[:4]
            c = rect.mean(0)
            edge = rect[1] - rect[0]
            ridge = c + np.array([-0.28, 0.28])[:, None] * edge
            # Intersecting the gable with the parcel is avoided: only use the
            # inscribed roof when the rectangle stays within the actual parcel.
            rect = c + (rect - c) * 0.88
            if poly.covers(Polygon(rect)):
                z = base + height + 0.14
                v = np.vstack([np.c_[rect, np.full(4, z)], np.c_[ridge, np.full(2, z + 1.8)]])
                f = np.array([[0, 1, 5], [0, 5, 4], [2, 3, 4], [2, 4, 5], [0, 4, 3], [1, 2, 5]])
                mesh.mesh("Rebuilt roofs", v, f, [0x697C7E, 0x9A8D78, 0x787F76][seed % 3], v[:, :2] / 6)
    mesh.flush(emit)
    return future_palette.audit(buildings)
