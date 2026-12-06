"""Connected valley beds and dry planting, independent of individual planning parcel seams."""

import numpy as np
import shapely as g
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from model3d.future_space import contours, parts
from model3d.future_design import _Lots, _trees
from model3d.future_glb import rgb
from model3d.future_edges import sample_grid

STEP = 5.0
WET = {"groundwater canals and ponds", "tidal marsh", "salt marsh", "wetland and pond chain", "wetland"}


def drainage(mask, z, noise):
    """Route tributaries to one low outlet per connected pocket. Penalize ridges,
    narrow passages and uphill travel. Broad low pockets become pools."""
    dist = nd.distance_transform_edt(mask)
    r, c = np.nonzero(mask)
    ids = np.full(mask.shape, -1, int)
    ids[r, c] = np.arange(len(r))
    h = z[r, c]
    d = dist[r, c]
    outlet = np.argmin(h - 0.14 * np.minimum(d, 6))
    edges = []
    for a, b in [(0, 1), (1, 0), (1, 1), (1, -1)]:
        j = ids[r + a, c + b]
        i = np.flatnonzero(j >= 0)
        edges.append((i, j[i], np.full(len(i), np.hypot(a, b))))
    i, j, w = map(np.concatenate, zip(*edges))
    i, j, w = np.r_[i, j], np.r_[j, i], np.tile(w, 2)
    friction = 1 + 4 / (1 + d) + 0.56 * noise[r, c] + 0.07 * (h - h.min())
    cost = w * np.maximum(0.3, (friction[i] + friction[j]) / 2) + 5 * np.maximum(0, h[i] - h[j])
    graph = coo_matrix((cost, (i, j)), shape=(len(r), len(r))).tocsr()
    lengths, prev = dijkstra(graph, indices=outlet, return_predecessors=True)
    spine = np.zeros_like(mask)
    spine[r[outlet], c[outlet]] = True
    for k in range(min(40, 1 + len(r) // 860)):
        gap = nd.distance_transform_edt(~spine)[r, c]
        score = gap * np.minimum(1, d / 3) * (1 + 0.24 * noise[r, c])
        if k == 0:
            score *= np.sqrt(lengths + 1)
        start = np.argmax(score)
        if k and gap[start] < 15:
            break
        while start >= 0 and not spine[r[start], c[start]]:
            spine[r[start], c[start]] = True
            start = prev[start]
    centre = nd.gaussian_filter(spine.astype(float), 1.15)
    distance = nd.distance_transform_edt(centre < 0.12)
    # Vary the two banks independently at inlet scale. Keep a narrow
    # continuous low-flow thread even on steep or constrained ground.
    width = 0.72 + 0.13 * np.minimum(dist, 9) + 0.95 * noise
    pool = 2.8 * np.exp(-np.maximum(0, z - h.min()) / 1.8) * np.clip(noise + 0.15, 0, 1)
    # Broad pools belong on the valley floor. On slopes, taper to swales.
    grade = np.hypot(*np.gradient(z, STEP))
    spread = np.clip(1 - grade / 0.065, 0, 1)
    bank = nd.gaussian_filter(noise, 0.6) - nd.gaussian_filter(noise, 3.5)
    setback = 1.05 + np.clip(0.85 - 1.4 * bank, 0, 2) * np.clip((dist.max() - 4) / 6, 0, 1)
    # The eight-direction routing lattice otherwise produces conspicuous
    # parallel diagonals in broad upland basins. Bend the distance field
    # smoothly where there is room, fading to zero at confined outlets.
    y, x = np.indices(mask.shape)
    room = np.clip((dist - 3) / 10, 0, 1) * np.clip((dist.max() - 7) / 6, 0, 1)
    dy = room * (2.25 * np.sin(x / 8.7 + y / 21) + 0.68 * np.sin(x / 3.9))
    dx = room * (2.45 * np.sin(y / 9.4 - x / 25) + 0.74 * np.cos(y / 4.2))
    distance = nd.map_coordinates(distance, [y + dy, x + dx], order=1, mode="nearest")
    thread = 1.02 + np.clip(0.38 * noise, -0.23, 0.68)
    field = np.minimum(dist - setback, np.maximum(thread, thread + spread * (width + pool + bank - thread)) - distance)
    return nd.gaussian_filter(np.where(mask, field, -1.5), 0.85)


def wetlands(cells, surface, barriers, stats):
    lots = _Lots([c for c in cells if c["measure"] in WET])
    # Sample one common world lattice, including across changes in wetland type.
    u, v = np.meshgrid(np.arange(-8, 9), np.arange(-11, 12))
    rc = np.rint(lots.xy[:, None] / STEP).astype(int) + np.c_[u.ravel(), v.ravel()]
    xy = np.unique(rc.reshape(-1, 2), axis=0) * STEP
    nearest = cKDTree(lots.xy).query(xy)[1]
    delta = xy - lots.xy[nearest]
    inside = (abs((delta * lots.e[nearest]).sum(1)) < lots.w[nearest] / 2 + 1) & (
        abs((delta * lots.n[nearest]).sum(1)) < lots.d[nearest] / 2 + 1
    )
    xy = xy[inside & (surface.restoration(*xy.T) > 0.38)]
    xy = xy[barriers.clear(g.points(xy), 4.5)]
    if not len(xy):
        return []
    rc = np.rint(xy[:, ::-1] / STEP).astype(int)
    origin = rc.min(0) - 3
    rc -= origin
    mask = np.zeros(rc.max(0) + 4, bool)
    mask[tuple(rc.T)] = True
    labels, n = nd.label(mask)
    rng = np.random.default_rng(812)
    beds = []
    for k, (a, b) in enumerate(nd.find_objects(labels), 1):
        if (a.stop - a.start) * (b.stop - b.start) < 32:
            continue
        sl = np.s_[a.start - 2 : a.stop + 2, b.start - 2 : b.stop + 2]
        patch = labels[sl] == k
        if patch.sum() < 32:
            continue
        x = (np.arange(patch.shape[1]) + origin[1] + b.start - 2) * STEP
        y = (np.arange(patch.shape[0]) + origin[0] + a.start - 2) * STEP
        z = surface.ground(*np.meshgrid(x, y))
        noise = nd.gaussian_filter(rng.standard_normal(patch.shape), 3) * 10
        noise += nd.gaussian_filter(rng.standard_normal(patch.shape), 1.25) * 1.65
        field = drainage(patch, z, noise)
        for p in contours(x, y, field):
            if p.area < 110:
                continue
            p = p.buffer(3).buffer(-3).simplify(0.75)
            hits = barriers.near(p, 3.2)
            if len(hits):
                p = p.difference(g.union_all(hits).buffer(3.2))
            beds.extend(parts(p, 110))
    stats["drainageCorridors"] = len(beds)
    return beds


def terrain_perimeter(grid):
    return np.concatenate([grid[0, :-1], grid[:-1, -1], grid[-1, :0:-1], grid[:0:-1, 0]])


def terrain_footprint(xy):
    """Follow the projected grid perimeter, including curved and rotated edges."""
    return g.Polygon(terrain_perimeter(xy))


class Drape:
    """Split polygons at the same terrain triangles as the viewer, including steep banks."""

    def __init__(self, t, surface):
        self.xy = t["xy"]
        self.z = t["z"]
        self.surface = surface

    def paving(self, mesh, shapes, name, lift, color):
        self.draw(mesh, shapes, name, lift, color)
        if not len(shapes):
            return 0
        boundary = terrain_footprint(self.xy)
        # Drape clips polygons into DEM triangles. A valid walk may leave that
        # finite raster to meet an existing context street, so emit its remaining
        # pieces too, using the same edge-clamped terrain interpolation.
        g.prepare(boundary)
        outside = np.asarray(shapes, dtype=object)[~g.covers(boundary, shapes)]
        pieces = g.get_parts(g.difference(outside, boundary))
        pieces = pieces[(g.get_type_id(pieces) == 3) & (g.area(pieces) > 0.0001)]
        tris = g.get_parts(g.constrained_delaunay_triangles(pieces))
        if not len(tris):
            return 0
        xy = g.get_coordinates(g.get_exterior_ring(tris)).reshape(-1, 4, 2)[:, :3].reshape(-1, 2)
        xy, inv = np.unique(xy, axis=0, return_inverse=True)
        z = sample_grid(self.z, self.surface.terms(*xy.T) @ self.surface.coeff)
        mesh.add(name, np.c_[xy, z + lift], inv.reshape(-1, 3)[:, ::-1], rgb(color))
        return len(pieces)

    def triangles(self, shapes):
        """Yield terrain-clipped triangles and their source polygon indices."""
        if not len(shapes):
            return
        shapes = np.asarray(shapes)
        for start in range(0, len(shapes), 1000):
            batch = shapes[start : start + 1000]
            x, y, X, Y = g.bounds(batch).T
            # The projected grid is rotated. Its row/column extrema can lie
            # on either diagonal. Missing the other two corners cuts narrow
            # gaps where a long path crosses a paving tile near a DEM seam.
            corners = self.surface.terms(np.r_[x, X, x, X], np.r_[y, y, Y, Y])
            rc = (corners @ self.surface.coeff).reshape(4, -1, 2)
            lower = np.floor(rc.min(0) - 0.001).astype(int).clip(0, np.array(self.z.shape) - 2)
            upper = np.ceil(rc.max(0) + 0.001).astype(int).clip(1, np.array(self.z.shape) - 1)
            ij = [np.mgrid[r:R, c:C].reshape(2, -1).T for (r, c), (R, C) in zip(lower, upper)]
            ids = np.repeat(np.arange(len(batch)), [len(a) for a in ij])
            r, c = np.concatenate(ij).T
            corners = self.xy[r[:, None] + [1, 1, 0, 0], c[:, None] + [0, 1, 1, 0]]
            tiles = g.polygons(corners[:, [0, 1, 2, 0, 2, 3]].reshape(-1, 3, 2))
            pieces, owner = g.get_parts(g.intersection(batch[ids.repeat(2)], tiles), return_index=True)
            keep = (g.get_type_id(pieces) == 3) & (g.area(pieces) > 0.0001)
            tris, parent = g.get_parts(g.constrained_delaunay_triangles(pieces[keep]), return_index=True)
            if not len(tris):
                continue
            xy = g.get_coordinates(g.get_exterior_ring(tris)).reshape(-1, 4, 2)[:, :3].reshape(-1, 2)
            yield xy, start + ids.repeat(2)[owner[keep][parent]]

    def draw(self, mesh, shapes, name, lift, color):
        for xy, _ in self.triangles(shapes):
            xy, inv = np.unique(xy, axis=0, return_inverse=True)
            z = sample_grid(self.z, self.surface.terms(*xy.T) @ self.surface.coeff)
            tint = color(xy) if callable(color) else rgb(color)
            mesh.add(name, np.c_[xy, z + lift], inv.reshape(-1, 3)[:, ::-1], tint)


def planting(cells, surface, barriers, emit, stats, plates, beds, *, exclude=None):
    rng = np.random.default_rng(850)
    lots = _Lots(cells)
    forest = np.array([c["measure"].startswith("root") for c in cells])
    meadow = np.array([c["measure"].startswith("firebreak") for c in cells])
    i = np.repeat(np.arange(len(cells)), np.where(forest, 19, np.where(meadow, 6, 26)))
    xy = lots.at(i, rng.uniform(-0.5, 0.5, len(i)) * lots.w[i], rng.uniform(-0.5, 0.5, len(i)) * lots.d[i])
    # Mixed Douglas-fir silhouettes on higher ground, alder in low pockets.
    elevation = surface.ground(*xy.T)
    evergreen = np.where(forest[i], 0.82, np.clip(0.12 + elevation / 170, 0.12, 0.58))
    broad = rng.random(len(i)) >= evergreen
    h = rng.uniform(6, 14, len(i)) * np.where(forest[i], 1.55, np.where(meadow[i], 0.65, 1))
    # Smaller street trees fit between facades and footways. Vary density in
    # groves and glades without using the parcel boundary as a planting row.
    housing = np.array([c["kind"] == "new homes" for c in cells])[i]
    h[housing] *= 0.62
    groves = np.sin(xy[:, 0] / 43 + np.sin(xy[:, 1] / 62)) + np.cos(xy[:, 1] / 32 + xy[:, 0] / 83)
    h *= np.where(broad, 1, 1.32) * np.clip(1 + 0.16 * groves, 0.7, 1.35)
    radius = h * np.where(broad, 0.46, 0.28) * 1.21
    ok = barriers.clear(g.points(xy), radius + 0.4)
    ok &= housing | (rng.random(len(i)) < np.clip(0.6 + 0.58 * groves, 0.05, 1))
    planted = 0
    for kind in [True, False]:
        keep = ok & (broad == kind)
        planted += _trees(xy[keep], surface.ground, emit, rng, h[keep], kind, exclude=exclude)
    # Sample the actual street-facing block edges, including small trees
    # in narrow verges. The whole crown must clear paving and structures.
    rows = []
    for plate in plates:
        edge = plate.buffer(4.1, quad_segs=2).exterior
        rows.extend(edge.interpolate(d).coords[0] for d in np.arange(rng.uniform(0, 11), edge.length, 12))
    row = np.asarray(rows)
    height = rng.uniform(3.2, 5.9, len(row))
    clear = barriers.clear(g.points(row), height * 0.46 * 1.21 + 0.18)
    stats["vergeTrees"] = _trees(row[clear], surface.ground, emit, rng, height[clear], True, exclude=exclude)
    # Willow and alder groups follow the outer bank. Leave stretches open
    # for meadow and views. Test every crown against wet ground and paving.
    margin = []
    for bed in beds:
        edge = bed.buffer(4.6, quad_segs=2).exterior
        for start in np.cumsum(rng.uniform(18, 66, int(edge.length / 18) + 1)):
            if start >= edge.length:
                break
            if rng.random() < 0.32:
                continue
            margin.extend(
                edge.interpolate((start + d) % edge.length).coords[0]
                for d in np.cumsum(rng.uniform(3, 8, rng.integers(3, 9)))
            )
    count = 0
    if margin:
        shore = np.asarray(margin) + rng.normal(0, 0.7, (len(margin), 2))
        heights = rng.uniform(3.4, 8.2, len(shore))
        # Low, irregular thickets around a subset of the alder groups.
        shrubs = np.repeat(shore[::3], 4, axis=0) + rng.normal(0, 2.3, (4 * len(shore[::3]), 2))
        low = rng.uniform(1.2, 3.5, len(shrubs))
        clear = barriers.clear(g.points(shrubs), low * 0.46 * 1.21 + 0.18)
        stats["bankShrubs"] = _trees(shrubs[clear], surface.ground, emit, rng, low[clear], True, exclude=exclude)
        dry = barriers.clear(g.points(shore), heights * 0.46 * 1.21 + 0.2)
        count = _trees(shore[dry], surface.ground, emit, rng, heights[dry], True, exclude=exclude)
    stats["bankTrees"] = count
    stats["planted"] = planted + stats["vergeTrees"] + count


def crossings(corridors, streets, ground, mesh, stats):
    """Keep channels continuous across local rights of way with short buried
    box drains. Both gravity inlets must sit in open water of the same corridor.
    Dimensions describe a concept only. There is no runoff or sizing model."""
    from model3d.future_design import _quad

    beds = []
    drains = []
    for corridor in corridors:
        nearby = streets.near(corridor, 3.5)
        if not len(nearby):
            beds.append(corridor)
            continue
        road = g.union_all(nearby).buffer(3.3, quad_segs=4)
        # Round the ends against a crossing and remove unplantable points.
        # Intersect again so smoothing cannot reclaim the street setback.
        cut = corridor.difference(road)
        banks = []
        for patch in parts(cut, 95):
            rounded = patch.buffer(-3.1, quad_segs=3).buffer(3.1, quad_segs=3)
            banks.extend(parts(rounded.intersection(patch).simplify(0.35).intersection(patch), 95))
        beds.extend(banks)
        pools = [p.buffer(-2.4, quad_segs=2) for p in banks]
        if len(pools) < 2:
            continue
        tree = g.STRtree(pools)
        cover = corridor.buffer(0.25)
        g.prepare(cover)
        a, b = tree.query(pools, predicate="dwithin", distance=32)
        for i, j in zip(a, b):
            if i >= j:
                continue
            line = g.shortest_line(pools[i], pools[j])
            if line.length < 5 or not road.intersects(line) or not cover.covers(line):
                continue
            ends = np.array(line.coords)
            z = ground(*ends.T)
            if abs(z[0] - z[1]) > line.length * 0.09:
                continue
            axis = (ends[1] - ends[0]) / line.length
            side = axis[::-1] * [0.85, -0.85]
            corners = np.array([ends[0] + side, ends[1] + side, ends[1] - side, ends[0] - side])
            samples = line.segmentize(3)
            invert = float(ground(*g.get_coordinates(samples).T).min()) - 2.5

            def level(height):
                return np.c_[corners, np.full(4, height)]

            low, high = level(invert), level(invert + 1.2)
            faces = [low, high]
            for k in range(4):
                nxt = (k + 1) % 4
                faces.append([low[k], low[nxt], high[nxt], high[k]])
            # Vertical inlet boxes connect the buried barrel to both basins.
            for end, h in zip(ends, z):
                rim = end + np.array([side - axis, side + axis, -side + axis, -side - axis])
                top = np.c_[rim, np.full(4, h + 0.24)]
                base = np.c_[rim, np.full(4, invert)]
                faces.append(top)
                for k in range(4):
                    nxt = (k + 1) % 4
                    faces.append([base[k], base[nxt], top[nxt], top[k]])
            _quad(mesh.add, "Storm drains", faces, rgb(0x657471))
            drains.append(ends.round(2).tolist())
    stats.update(waterBodies=len(beds), waterHa=round(sum(p.area for p in beds) / 1e4, 2), drains=drains)
    return beds
