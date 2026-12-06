"""Translate the main model's projected arrays into shared, today-only and proposal-only city meshes."""

import mapbox_earcut
import numpy as np
from scipy.ndimage import map_coordinates

from model3d.future_edges import plan_paint, sample_grid
from model3d.future_glb import rgb, triangles
from model3d.future_trees import crowns

LAND = {
    "new homes": 0x93AB78,
    "park": 0x83AC65,
    "tidal marsh": 0x849466,
    "salt marsh": 0xA19E74,
    "wetland and pond chain": 0x859668,
    "groundwater canals and ponds": 0x91A078,
    "root forest with terraces": 0x667D5C,
    "firebreak orchard and meadow": 0xA5A875,
}


class Surface:
    """Fast local inverse of the projected terrain grid, checked against the sampled grid points."""

    def __init__(self, t, cells, up, *, edges=None):
        xy = t["xy"]
        self.z = np.maximum(t["z"], t["water_level"])
        self.up = up
        rows, cols = np.indices(self.z.shape)
        step = min(32, max(1, min(self.z.shape) // 4))
        sample = np.s_[::step, ::step]
        x, y = xy[sample].reshape(-1, 2).T
        target = np.column_stack([rows[sample].ravel(), cols[sample].ravel()])
        self.coeff = np.linalg.lstsq(self.terms(x, y), target, rcond=None)[0]
        if np.max(np.abs(self.terms(x, y) @ self.coeff - target)) > 0.001:
            raise ValueError("Projection does not fit the Seattle terrain grid")
        self.paint = np.zeros((*np.array(self.z.shape) // up, 3), dtype="u1")
        codes = np.zeros(self.paint.shape[:2], dtype="u1")
        hazards = np.full(codes.shape, "", dtype=object)
        palette = np.array([rgb(0)] + [rgb(value) for value in LAND.values()])
        for c in cells:
            row, col = map(int, c["id"][1:].split("c"))
            kind = c["measure"] or c["kind"]
            codes[row, col] = list(LAND).index(kind) + 1
            self.paint[row, col] = palette[codes[row, col]]
            if kind == "new homes":
                hazards[row, col] = "homes"
            elif edges is not None:
                hazards[row, col] = c.get("hazard", "")
        self.tint, self.alpha, self._restoration, self._lines = plan_paint(
            codes, hazards, palette, edges, xy, self.z, up
        )

    def boundaries(self):
        """Flat XYZ segment endpoints per hazard in local east/north/up metres."""
        return self._lines

    def restoration(self, x, y):
        """Continuous restoration opacity at projected points, excluding housing."""
        x, y = np.broadcast_arrays(x, y)
        rc = (self.terms(x, y) @ self.coeff) * 2
        inside = np.all((rc >= 0) & (rc <= np.array(self._restoration.shape) - 1), axis=1)
        return np.where(inside, sample_grid(self._restoration, rc), 0).reshape(x.shape)

    @staticmethod
    def terms(x, y):
        a, b = np.asarray(x, float).ravel() / 10000, np.asarray(y, float).ravel() / 10000
        return np.column_stack([np.ones_like(a), a, b, a * b, a * a, b * b, a**3, a * a * b, a * b * b, b**3])

    def ground(self, x, y):
        x, y = np.broadcast_arrays(x, y)
        rc = self.terms(x, y) @ self.coeff
        return map_coordinates(self.z, rc.T, order=1, mode="nearest").reshape(x.shape)

    def changed(self, xy):
        r, c = np.floor((self.terms(*xy.T) @ self.coeff + 0.5) / self.up).astype(int).T
        inside = (r >= 0) & (c >= 0) & (r < len(self.paint)) & (c < self.paint.shape[1])
        hit = np.zeros(len(r), bool)
        hit[inside] = self.paint[r[inside], c[inside], 0] > 0
        return hit


def grid(xy, z):
    h, w = z.shape
    i = np.arange(h * w).reshape(h, w)[:-1, :-1].ravel()
    return np.column_stack([xy.reshape(-1, 2), z.ravel()]), np.column_stack([i + w, i + w + 1, i + 1, i])


def regional_edge(t, far, faces, color, shared, today, proposal):
    """Join regional relief to the exact city perimeter without burying edge streets."""
    import shapely as g
    from scipy.spatial import cKDTree
    from model3d.future_landscape import terrain_footprint, terrain_perimeter

    city = terrain_footprint(t["xy"])
    g.prepare(city)
    # Only inspect regional triangles whose bounds reach the detailed grid.
    xmin, ymin, xmax, ymax = city.bounds
    xy = far[faces, :2]
    candidate = ((xy.max(1) >= [xmin, ymin]) & (xy.min(1) <= [xmax, ymax])).all(1)
    cut = candidate.copy()
    cut[candidate] = g.intersects(city, g.polygons(xy[candidate]))
    shared("Cascades", far, faces[~cut], color, tile=40000)
    today("Cascades", far, faces[cut], color, tile=40000)
    crossing = g.polygons(xy[cut])
    crossing = crossing[~g.covers(city, crossing)]
    if not len(crossing):
        return
    pieces = g.difference(crossing, city)
    tris = g.get_parts(g.constrained_delaunay_triangles(pieces))
    rings = g.get_exterior_ring(tris)
    coords = g.get_coordinates(rings).reshape(-1, 4, 2)[:, :3]
    vertices, inverse = np.unique(coords.reshape(-1, 2), axis=0, return_inverse=True)
    indices = inverse.reshape(-1, 3)
    reverse = ~g.is_ccw(rings)
    indices[reverse] = indices[reverse, ::-1]

    # Clipping introduces only city boundary points. Interpolate on the exact
    # source edge so both meshes meet even on steep or rotated grid sections.
    nearest = cKDTree(far[:, :2]).query(vertices)[1]
    z = far[nearest, 2].copy()
    rim = np.asarray(city.exterior.coords)
    heights = terrain_perimeter(t["z"])
    heights = np.r_[heights, heights[0]]
    edges = g.linestrings(np.stack([rim[:-1], rim[1:]], axis=1))
    points = g.points(vertices)
    which = g.STRtree(edges).nearest(points)
    seam = g.distance(points, edges[which]) < 0.0001
    i = which[seam]
    f = g.line_locate_point(edges[i], points[seam], normalized=True)
    z[seam] = heights[i] * (1 - f) + heights[i + 1] * f
    proposal("Cascades edge", np.c_[vertices, z], indices, color[nearest], tile=40000)


def terrain(t, surface, shared, today, proposal, *, erased=None, beds=None, park=None):
    v, q = grid(t["xy"], t["z"])
    coast = getattr(surface, "coast", None)
    original_grid = coast.original if coast else t
    original_v = grid(t["xy"], original_grid["z"])[0] if coast else v
    tree = t["lc_tree"].reshape(-1, 1)
    built = t["lc_built"].reshape(-1, 1)
    color = np.clip(rgb(0x95A17B) * (1 - tree - built) + tree * rgb(0x376957) + built * rgb(0x99928A), 0, 255)
    # A plan quad is split at its edge midpoints and centre, retaining the
    # original diagonal, elevations and interpolated ground on the inactive side.
    # Today still uses the original two triangles, even along a reconstructed cut.
    h, w = surface.alpha.shape
    active = surface.alpha > 0
    changed = np.logical_or.reduce([active[i : h - 2 + i : 2, j : w - 2 + j : 2] for i in range(3) for j in range(3)])
    cleanup = np.zeros_like(changed)
    if erased is not None:
        import shapely as g

        # Half the terrain diagonal plus a margin covers roofs and retired
        # paving between samples. Only switch extra tiles at the photo edge.
        mid = (v[q[:, 0], :2] + v[q[:, 2], :2]) / 2
        hits, _ = g.STRtree(erased).query(g.points(mid), predicate="dwithin", distance=20)
        cleanup.ravel()[hits] = True
        changed |= cleanup
    if coast:
        changed |= coast.changed.ravel()[q].any(1).reshape(changed.shape)
    shared("Ground", v, triangles(q[~changed.ravel()]), color)
    today("Original ground", original_v, triangles(q[changed.ravel()]), color)
    if coast:
        from scipy.ndimage import binary_erosion

        changed &= ~binary_erosion(t["wet"], iterations=3)[:-1, :-1]
    if changed.any():
        r, c = np.nonzero(changed)
        starts = (r * w + c) * 2
        starts = (starts[:, None] + [0, 1, w, w + 1]).ravel()
        ids, faces = np.unique((starts[:, None] + [w, w + 1, 1, 0]).ravel(), return_inverse=True)
        rc = np.column_stack(np.divmod(ids, w)) / 2
        edited = sample_grid(v.reshape(*t["z"].shape, 3), rc)
        original = sample_grid(color.reshape(*t["z"].shape, 3), rc)
        alpha = surface.alpha.ravel()[ids, None]
        blended = original * (1 - alpha) + surface.tint.reshape(-1, 3)[ids]
        # Continuous meadow and woodland variation at landscape scale.
        # Weights fade to zero at the untouched edge, preserving shared seams.
        from scipy.ndimage import gaussian_filter

        noise = np.random.default_rng(712).standard_normal(surface.alpha.shape).astype("f4")
        field = gaussian_filter(noise, 4) * 12 + gaussian_filter(noise, 12) * 24
        variation = np.clip(field.ravel()[ids, None], -2, 2)
        if erased is not None:
            from scipy.ndimage import map_coordinates

            mask = gaussian_filter(cleanup.astype("f4"), 0.85)
            cover = np.clip(map_coordinates(mask, (rc - 0.5).T, order=1)[:, None] * 1.5, 0, 1) * (1 - alpha)
            blended += cover * (rgb(0x879669) - original)
            alpha = alpha + cover
        blended += alpha * variation * [9, 7, 3]
        if park is not None:
            from model3d.queen_anne import tint

            site, delta = park
            edited[:, 2] += sample_grid(delta, rc)
            tint(edited[:, :2], blended, site)
        if beds:
            # Broad, uneven belts of moist planting link otherwise isolated
            # pools. Colour follows distance to the bank across parcel seams.
            import shapely as g
            from scipy.spatial import cKDTree

            bank = cKDTree(g.get_coordinates(g.segmentize(g.boundary(beds), 5)))
            distance = bank.query(edited[:, :2], distance_upper_bound=60)[0][:, None]
            margin = np.clip(1 - distance / (32 + 9 * variation), 0, 1) * alpha
            blended = blended * (1 - margin) + (rgb(0x527953) + variation * [15, 12, 4]) * margin
        if coast:
            coast.ground(edited, triangles(faces.reshape(-1, 4)), np.clip(blended, 0, 255), proposal)
            coast.lakes(proposal)
        else:
            proposal("Plan ground", edited, triangles(faces.reshape(-1, 4)), np.clip(blended, 0, 255))
    wet = original_grid["wet"].ravel()[q].any(1)
    water = original_v.copy()
    water[:, 2] = original_grid["water_level"].ravel()
    depth = np.clip((water[:, 2] - original_v[:, 2]) / 18, 0, 1)[:, None]
    (today if coast else shared)(
        "Lakes and Sound", water, triangles(q[wet]), rgb(0x65968E) * (1 - depth) + rgb(0x396777) * depth
    )
    if "sur_xy" in t:  # a website city may come without its surroundings (future_any.py)
        # Preserve the full mountain grid including Rainier. Keep the regional mesh in broad tiles.
        far, q = grid(t["sur_xy"], t["sur_z"])
        snow = np.maximum(t["sur_snow"].ravel(), np.clip((far[:, 2] - 2000) / 1200, 0, 1))[:, None]
        trees = t["sur_tree"].reshape(-1, 1)
        color = ((1 - trees) * rgb(0x869684) + trees * rgb(0x416559)) * (1 - snow) + snow * rgb(0xFFF4E9)
        if erased is None:
            shared("Cascades", far, triangles(q), color, tile=40000)
        else:
            regional_edge(t, far, triangles(q), color, shared, today, proposal)
    (today if coast else shared)(
        "Sound beyond city",
        [[-150000, -150000, -0.1], [150000, -150000, -0.1], [150000, 150000, -0.1], [-150000, 150000, -0.1]],
        [[0, 1, 2], [0, 2, 3]],
        0x396777,
    )


def streets(original, roads, retired, shared, today, proposal):
    for kind in ("road", "rail"):
        v = roads[kind + "_verts"]
        old = original[kind + "_verts"]
        q = roads[kind + "_quads"]
        changed = np.any((v != old).any(axis=1)[q], axis=1)
        active = ~retired if kind == "road" else np.ones(len(q), bool)
        uv = np.empty((len(v), 2), dtype="f4")
        uv[q] = roads[kind + "_uv"]
        uv[:, 1] /= 5 if kind == "rail" else 12
        if kind == "road":
            major = roads["road_group"] == 0
            groups = [("Arterials", major), ("Streets", ~major)]
        else:
            groups = [("Rail", active)]
        green = roads["green"] if kind == "road" else np.zeros(len(q), bool)
        changed |= green
        if green.any():
            proposal("Greenways", v, triangles(q[green]), 0xD3BD91)
        for name, mask in groups:
            tint = 0xEBE8DD if kind == "rail" else 0xCBCAC5
            shared(name, old, triangles(q[mask & active & ~changed]), tint, uv=uv)
            today(name, old, triangles(q[mask & (~active | changed)]), tint, uv=uv)
            proposal(name, v, triangles(q[mask & active & changed & ~green]), tint, uv=uv)


def canopy(t, replaced, shared, today):
    xyz, h, kind = t["xyz"][::6], t["height"][::6], t["kind"][::6]
    palette = np.array([rgb(c) for c in [0x4A6D49, 0x667E4C, 0x82915C, 0x375E51]])
    angle = np.random.default_rng(1907).uniform(0, 2 * np.pi, len(h))
    for keep, emit in [(~replaced, shared), (replaced, today)]:
        broad = kind[keep] != 3
        crowns(
            xyz[keep, :2],
            xyz[keep, 2],
            h[keep],
            h[keep] * np.where(broad, 0.36, 0.25),
            angle[keep],
            broad,
            palette[kind[keep]],
            emit,
            "Existing canopy",
        )


def roof_equipment(points, caps, top, emit):
    # The incircle of a roof triangle lies inside even a concave footprint.
    # Pick its broadest triangle; fit one illustrative mechanical enclosure there.
    tri = points[caps]
    lengths = np.linalg.norm(tri - np.roll(tri, -1, axis=1), axis=2)
    weights = lengths[:, [1, 2, 0]]
    perimeter = np.maximum(weights.sum(1), 1e-6)
    ab, ac = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    radius = np.abs(ab[:, 0] * ac[:, 1] - ab[:, 1] * ac[:, 0]) / perimeter
    valid = radius > 3.5
    tri, weights = tri[valid], weights[valid]
    centre = (tri * weights[:, :, None]).sum(1) / perimeter[valid, None]
    r = np.minimum(radius[valid] * 0.75, 6)
    edge = tri[:, 1] - tri[:, 0]
    e = edge / np.linalg.norm(edge, axis=1)[:, None]
    n = e[:, ::-1] * [-1, 1]
    corners = centre[:, None] + r[:, None, None] * (
        e[:, None] * np.array([-0.82, 0.82, 0.82, -0.82])[None, :, None]
        + n[:, None] * np.array([-0.48, -0.48, 0.48, 0.48])[None, :, None]
    )
    z = top[caps[valid, 0]]
    levels = np.concatenate([np.zeros(4), np.ones(4)])
    v = np.dstack([np.tile(corners, (1, 2, 1)), z[:, None] + levels * np.minimum(2.6, r * 0.5)[:, None]])
    quads = np.array([[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7], [4, 5, 6, 7]])
    f = triangles(quads) + np.arange(len(v))[:, None, None] * 8
    tint = np.broadcast_to(np.array([[114, 119, 114]] * 4 + [[186, 192, 184]] * 4), v.shape)
    emit("Mechanical penthouses", v.reshape(-1, 3), f.reshape(-1, 3), tint.reshape(-1, 3))


def hip_roofs(points, n, start, roof_z, height, area, tint, emit):
    """Fit a hipped roof inside small, convex quadrilateral footprints."""
    candidates = np.flatnonzero((n == 4) & (height < 11.5) & (area > 26) & (area < 420))
    q = points[start[candidates, None] + np.arange(4)]
    edge = np.roll(q, -1, axis=1) - q
    next_edge = np.roll(edge, -1, axis=1)
    cross = edge[:, :, 0] * next_edge[:, :, 1] - edge[:, :, 1] * next_edge[:, :, 0]
    convex = (cross > 0).all(1) | (cross < 0).all(1)
    idx, q = candidates[convex], q[convex]
    long = np.linalg.norm(edge[convex], axis=2).argmax(1)
    q = np.take_along_axis(q, ((long[:, None] + np.arange(4)) % 4)[:, :, None], axis=1)
    left, right = (q[:, 0] + q[:, 3]) / 2, (q[:, 1] + q[:, 2]) / 2
    ridge = right - left
    length = np.linalg.norm(ridge, axis=1)
    width = (np.linalg.norm(q[:, 3] - q[:, 0], axis=1) + np.linalg.norm(q[:, 2] - q[:, 1], axis=1)) / 2
    hip = np.minimum(0.34, 0.35 * width / np.maximum(length, 0.1))[:, None]
    profile = np.concatenate([q, (left + hip * ridge)[:, None], (right - hip * ridge)[:, None]], axis=1)
    drop = np.minimum(0.32 * height[idx], 0.26 * width)
    z = roof_z[idx, None] - drop[:, None] * [1, 1, 1, 1, 0, 0]
    v = np.dstack([profile, z])
    face = np.array([[0, 1, 5], [0, 5, 4], [1, 2, 5], [2, 3, 4], [2, 4, 5], [3, 0, 4]])
    f = face[None] + 6 * np.arange(len(v))[:, None, None]
    colors = np.clip(tint[idx] * [0.64, 0.68, 0.70], 0, 255).astype("u1").repeat(6, 0)
    emit("Shingle roofs", v.reshape(-1, 3), f.reshape(-1, 3), colors)
    eaves = np.zeros(len(n), dtype=float)
    eaves[idx] = drop
    return eaves


def buildings(b, removed, shared, today, needle=True, wheel=None):
    """needle=False for a city without the Space Needle (future_any.py); the return value is then 0."""
    starts, xy = b["start"], b["xy"]
    counts = np.diff(starts)
    centres = np.add.reduceat(xy.astype(float), starts[:-1], axis=0) / counts[:, None]
    if not needle:
        needle = np.zeros(len(counts), bool)
    else:
        # Replace only the Space Needle's solid footprint with its recognisable tripod and saucer.
        needle = np.hypot(centres[:, 0] + 560.14, centres[:, 1] - 1432.84) < 3
        if needle.sum() != 1 or removed[needle].any():
            raise ValueError("Space Needle footprint or plan changed")
    rng = np.random.default_rng(2080)
    palette = np.array([rgb(c) for c in [0xD3C8B6, 0xB7B8B2, 0x96A8AC, 0xB09781, 0xB4A99A]])
    roofs = palette[rng.integers(len(palette), size=len(counts))]
    roofs[b["height"] > 45] = rgb(0x7493A3)
    display = ~needle
    if wheel is not None:
        display[wheel] = False
    for keep, emit in [(~removed & display, shared), (removed & display, today)]:
        n = counts[keep]
        points = xy[np.repeat(keep, counts)]
        top, base = np.repeat(b["top"][keep], n), np.repeat(b["base"][keep], n)
        v = np.vstack([np.c_[points, base], np.c_[points, top]])
        end = np.cumsum(n)
        start = end - n
        i = np.arange(len(points))
        nxt = i + 1
        nxt[end - 1] = start
        walls = triangles(np.c_[i, nxt, nxt + len(i), i + len(i)])
        caps = np.concatenate(
            [
                mapbox_earcut.triangulate_float32(points[a:z], np.array([z - a], dtype="u4")).astype(np.int32)
                + a
                + len(i)
                for a, z in zip(start, end)
            ]
        ).reshape(-1, 3)
        roof = np.repeat(roofs[keep], n, axis=0)
        eaves = hip_roofs(points, n, start, b["top"][keep], b["height"][keep], b["area"][keep], roofs[keep], emit)
        flat = np.repeat(eaves == 0, n)
        emit("Seattle roofs", v[len(i) :], caps[flat[caps[:, 0] - len(i)]] - len(i), roof)
        v[len(i) :, 2] -= np.repeat(eaves, n)
        # Independent wall corners let every real street frontage carry upright,
        # metre-scaled windows even around reentrant footprint corners.
        height = np.repeat(b["height"][keep], n)
        width = np.linalg.norm(points[nxt] - points, axis=1)
        wall_corners = walls.reshape(-1, 6)[:, [0, 1, 2, 5]]
        for name, eligible, span, storey in [
            ("Utility walls", height < 4.8, 8, 3),
            ("Residential siding", (height >= 4.8) & (height < 9.5), 16, 3.05),
            ("Low-rise facades", (height >= 9.5) & (height < 36), 17, 3.4),
            ("Office facades", height >= 36, 15, 3.85),
        ]:
            keep_edge = eligible & (width > 0.01)
            corners = v[wall_corners[keep_edge]]
            w = width[keep_edge] / span
            floors = np.maximum(1, np.rint(height[keep_edge] / storey))
            dz = (top[keep_edge] - base[keep_edge]) / np.maximum(height[keep_edge], 0.1)
            first = np.zeros_like(w)
            u = np.stack([first, w, w, first], axis=1)
            vv = np.stack([dz * floors / 4, dz * floors / 4, first, first], axis=1)
            colors = roof[keep_edge, None, :] * np.array([0.8, 0.8, 1.0, 1.0])[None, :, None]
            colors = 100 + colors * 0.62
            emit(
                name,
                corners.reshape(-1, 3),
                triangles(np.arange(4 * len(w)).reshape(-1, 4)),
                colors.reshape(-1, 3),
                uv=np.stack([u, vv], -1).reshape(-1, 2),
            )
        caps -= len(i)
        # Choose at most one candidate per mid-rise or tower.
        roof_ids = np.searchsorted(end, caps[:, 0], side="right")
        large = b["height"][keep][roof_ids] > 13
        ca, ids = caps[large], roof_ids[large]
        pts = points[ca]
        ab, ac = pts[:, 1] - pts[:, 0], pts[:, 2] - pts[:, 0]
        area = np.abs(ab[:, 0] * ac[:, 1] - ab[:, 1] * ac[:, 0])
        order = np.lexsort((-area, ids))
        first = np.unique(ids[order], return_index=True)[1]
        roof_equipment(points, ca[order[first]], top, emit)
    return float(b["top"][needle][0] - b["height"][needle][0]) if needle.any() else 0.0


def landmarks(base, shared):
    """Hand-built landmark silhouettes, in the main model's local metre frame."""
    verts, faces, colors = [], [], []
    cream, glass, orange = 0xFFEDD8, 0x235368, 0xC97949

    def rod(a, b, r, s, color, n=8):
        a, b = np.asarray(a), np.asarray(b)
        axis = b - a
        axis = axis / np.linalg.norm(axis)
        u = np.cross(axis, [1, 0, 0] if abs(axis[2]) > 0.8 else [0, 0, 1])
        u /= np.linalg.norm(u)
        v = np.cross(axis, u)
        t = np.arange(n)[:, None] * 2 * np.pi / n
        ring = u * np.cos(t) + v * np.sin(t)
        k = len(verts)
        verts.extend(a + r * ring)
        verts.extend(b + s * ring)
        colors.extend([rgb(color)] * (2 * n))
        for i in range(n):
            left, j = k + i, k + (i + 1) % n
            faces.extend([[left, j, left + n], [j, j + n, left + n]])
        for i in range(1, n - 1):
            faces.extend([[k, k + i + 1, k + i], [k + n, k + n + i, k + n + i + 1]])

    def at(z, r=0, a=0):
        return [-560.14 + r * np.cos(a), 1432.84 + r * np.sin(a), base + z]

    rod(at(0), at(150), 4, 4, glass)
    for a in np.arange(3) * 2 * np.pi / 3:
        for sign in [-1, 1]:
            path = [at(0, 24, a + sign * 0.21), at(64, 8, a + sign * 0.13), at(95, 10, a), at(144, 24, a + sign * 0.24)]
            for p, q in zip(path, path[1:]):
                rod(p, q, 1.65, 1.65, cream)
        rod(at(7, 4, a), at(140, 4, a), 0.7, 0.7, orange)
    for z, h, r, s, color in [
        (139, 7, 10, 27, cream),
        (146, 2, 27, 20, cream),
        (148, 6, 20, 22, glass),
        (154, 5, 29, 11, orange),
        (159, 5, 11, 3, cream),
        (164, 20, 2, 0.4, cream),
    ]:
        rod(at(z), at(z + h), r, s, color, 48)

    shared("Seattle landmarks", verts, faces, colors)
