"""Varied new districts on free ground, for the cities of the autocity page (#i122), built by future_any.py.

Seattle has its own spatial plan (future_spatial, future_blocks). Here each receiving cell gets a district type (bars,
courtyard blocks, point towers, towers with bars, or rows of town houses) turned to its streets, on ground that no
road, railway or kept building covers, with a park on its largest open space. Neighbouring cells within the same
300 m square share type and materials, so the districts read as neighbourhoods.

Floor area, not footprint, carries the plan: each cell gets exactly its housed residents times the style's floor
area per person (the floor area tools/designer.py stacks on the style's blocks), and no piece is taller than the
style's height limit. A cell whose free ground cannot hold that at the limit is reported, never silently topped up.
"""

import numpy as np
from matplotlib.path import Path as Polygon
from scipy.ndimage import binary_dilation, distance_transform_edt
from scipy.spatial import cKDTree

from model3d.future_design import _Lots, _quad, _rgb, _trees, _xyz

RES = 2.0  # m, raster of a cell's free ground
STREET_SETBACK = 2.0  # m beyond the sampling slack, so about 2-4 m from a road surface
RAIL_SETBACK = 8.0
BUILDING_GAP = 4.0  # m from a building that stays
EDGE = 3.0  # m from the cell edge, so pieces of neighbouring cells stay 6 m apart
GAP = 6.0  # m between pieces; the infill of a short cell may join them into a street wall
STOREY = 3.0
SAMPLE = 2.2  # m, the farthest a point on a road surface lies from its nearest sample (half a sample diagonal)
KINDS = ("bars", "courtyards", "points", "towers and bars", "rows")
PALETTES = {  # masonry colours per district
    "sandstone": (0xDFC5A4, 0xD8C9AD, 0xB98D71, 0xE8DDC9, 0xC5A388),
    "brick": (0xA4573F, 0xB5654A, 0x94503C, 0xC07A5C, 0x9C5E4A),
    "render": (0xEDEAE2, 0xE2DED3, 0xD9D4C7, 0xF2EFE8, 0xE6E0D0),
    "timber": (0xB58A5E, 0xA57A50, 0xC49A6C, 0x8E6A48, 0xBD9670),
    "concrete": (0xB9BAB6, 0xA8A9A5, 0xC9C7C0, 0x9D9F9C, 0xD1CFC7),
}
GLAZING = (
    (0x194654, 0x295564, 0x316573, 0x497882, 0xC7AB83),
    (0x2B3A44, 0x34474F, 0x3D525B, 0x56707A, 0xA89C86),
    (0x3B5D6B, 0x4A7180, 0x5C8592, 0x7499A3, 0xC9B996),
)


def _surface_points(quads):
    """Points over road or rail quads (n, 4, 2) at most about 3 m apart."""
    if not len(quads):
        return np.zeros((0, 2))
    s, t = np.meshgrid(np.linspace(0, 1, 9), np.linspace(0, 1, 5))
    s, t = s.ravel(), t.ravel()
    weights = np.stack([(1 - s) * (1 - t), s * (1 - t), s * t, (1 - s) * t], axis=1)
    return np.einsum("kj,njd->nkd", weights, quads).reshape(-1, 2)


class Site:
    """What a new district may not stand on: roads, railways and the buildings that stay, near the receiving cells."""

    def __init__(self, roads, buildings, removed, homes):
        centres = np.array([(c["x"], c["y"]) for c in homes], float).reshape(-1, 2)
        reach = cKDTree(centres) if len(centres) else None

        def near(xy, r=90.0):
            if reach is None or not len(xy):
                return np.zeros(len(xy), bool)
            return np.isfinite(reach.query(xy, distance_upper_bound=r)[0])

        def quads(verts, faces):
            q = verts[faces][..., :2].astype(float)
            return q[near(q.mean(axis=1))]

        road = quads(roads["road_verts"], roads["road_quads"])
        rail = quads(roads["rail_verts"], roads["rail_quads"]) if "rail_quads" in roads else np.zeros((0, 4, 2))
        self.roads = cKDTree(_surface_points(road)) if len(road) else None
        self.rail = cKDTree(_surface_points(rail)) if len(rail) else None
        # Street direction near each cell: the edge along a road ribbon, weighted by its length.
        self.road_centre = road.mean(axis=1)
        self.road_along = road[:, 1] - road[:, 0]
        self.road_index = cKDTree(self.road_centre) if len(road) else None
        start, xy = buildings["start"], buildings["xy"].astype(float)
        mid = np.add.reduceat(xy, start[:-1], axis=0) / np.diff(start)[:, None]
        keep = np.flatnonzero(~removed & near(mid, 160.0))
        self.rings = [xy[start[k] : start[k + 1]] for k in keep]
        self.ring_index = cKDTree(mid[keep]) if len(keep) else None

    def heading(self, c):
        """The cell's street grid angle (mod 90°), or the cell's own angle without streets."""
        if self.road_index is None:
            return c["angle"]
        k = self.road_index.query_ball_point((c["x"], c["y"]), 0.5 * np.hypot(c["width"], c["depth"]))
        if not k:
            return c["angle"]
        v = self.road_along[k]
        weight = np.linalg.norm(v, axis=1)
        phi = 4 * np.arctan2(v[:, 1], v[:, 0])
        return float(np.arctan2((weight * np.sin(phi)).sum(), (weight * np.cos(phi)).sum()) / 4)

    def free(self, c, theta):
        """Raster of a cell in the frame turned by theta: world points (n, n, 2), the free mask and the axis (n,)."""
        half = 0.5 * np.hypot(c["width"], c["depth"])
        axis = np.arange(-np.ceil(half / RES), np.ceil(half / RES) + 1) * RES
        u, v = np.meshgrid(axis, axis)
        e, n = np.array([np.cos(theta), np.sin(theta)]), np.array([-np.sin(theta), np.cos(theta)])
        centre = np.array([c["x"], c["y"]], float)
        points = centre + u[..., None] * e + v[..., None] * n
        a = c["angle"]
        local = points - centre
        inside = (np.abs(local @ [np.cos(a), np.sin(a)]) <= c["width"] / 2 - EDGE) & (
            np.abs(local @ [-np.sin(a), np.cos(a)]) <= c["depth"] / 2 - EDGE
        )
        free = inside.copy()
        flat = points[inside]
        for tree, setback in ((self.roads, STREET_SETBACK), (self.rail, RAIL_SETBACK)):
            if tree is not None and len(flat):
                hit = np.isfinite(tree.query(flat, distance_upper_bound=SAMPLE + setback)[0])
                free[inside] &= ~hit
        if self.ring_index is not None:
            built = np.zeros(inside.shape, bool)
            for k in self.ring_index.query_ball_point(centre, half + 120.0):
                ring = self.rings[k]
                lo, hi = ring.min(axis=0) - RES, ring.max(axis=0) + RES
                box = np.all((points >= lo) & (points <= hi), axis=-1)
                if box.any():
                    built[box] |= Polygon(ring).contains_points(points[box])
            if built.any():
                free &= ~binary_dilation(built, iterations=max(1, int(round(BUILDING_GAP / RES))))
        return points, free, axis


def district(row, col, small):
    """Type and materials shared by every cell of one 300 m square."""
    rng = np.random.default_rng([2080, row // 3, col // 3])
    kind = rng.choice(["rows", "bars", "courtyards"], p=[0.6, 0.25, 0.15]) if small else rng.choice(KINDS[:4], p=[0.3, 0.25, 0.2, 0.25])
    palette = list(PALETTES)[rng.integers(len(PALETTES))]
    return str(kind), palette, int(rng.integers(len(GLAZING)))


def shapes(kind, floors, top, rng):
    """The pieces a district type tries, in order of preference: (along u, along v, storeys, courtyard).

    A courtyard piece is a square block of four wings around a yard; the rest are single boxes."""
    def storeys(delta):
        return int(np.clip(floors + delta, 2, top))

    depth = rng.uniform(10, 12) if kind == "rows" else rng.uniform(11, 14)
    length = rng.uniform(22, 38) if kind == "rows" else rng.uniform(30, 56)
    side = rng.uniform(16, 22)
    bar = [(length, depth, storeys(0 if kind == "rows" else rng.choice([-2, -1, 0]))), (depth, length, storeys(0 if kind == "rows" else -1))]
    short = [(length * 0.6, depth, storeys(-1)), (depth, length * 0.6, storeys(-1))]
    tower = [(side * rng.uniform(0.9, 1.15), side, int(top))]
    if kind == "courtyards":
        size = rng.uniform(38, 54)
        return [(size, size, storeys(0), True), (size * 0.8, size * 0.8, storeys(-1), True)] + [(*p, False) for p in bar + short]
    if kind == "points":
        return [(*p, False) for p in tower + [(side * 0.8, side * 0.8, int(top) - 1)] + short]
    if kind == "towers and bars":
        return [(*p, False) for p in tower + bar + tower + short]
    return [(*p, False) for p in bar + short]


def _fits(blocked, ka, kb):
    """Top-left raster indices (row, col) where a kb x ka window holds no blocked point."""
    if ka > blocked.shape[1] or kb > blocked.shape[0]:
        return np.zeros((0, 0), bool)
    ii = np.pad(blocked.astype(np.int32).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    return (ii[kb:, ka:] - ii[:-kb, ka:] - ii[kb:, :-ka] + ii[:-kb, :-ka]) == 0


def _wings(u, v, size, wing, high):
    """Four wings of a courtyard block; the south wing two storeys lower, for sun in the yard."""
    offset = (size - wing) / 2
    return [
        [u, v + offset, size, wing, high],
        [u, v - offset, size, wing, max(2, high - 2)],
        [u + offset, v, wing, size - 2 * wing, max(2, high - 1)],
        [u - offset, v, wing, size - 2 * wing, max(2, high - 1)],
    ]


def layout(free, axis, kind, floors, top, target, rng):
    """Pack a district type onto a free raster; return pieces (u, v, along u, along v, storeys) with floor area
    `target`, the park centre (u, v) and the shortfall in m² (0 when the cell holds its residents).

    Pieces go where they fit nearest a street, so they line the blocks and leave the inner ground open; a park
    is kept on the largest open space when the cell has ground to spare."""
    pad = int(np.ceil(GAP / RES))
    edge = distance_transform_edt(free)
    blocked = ~free
    r, c = np.unravel_index(np.argmax(edge), edge.shape)
    park = np.array([axis[c], axis[r]])
    spare = free.sum() * RES * RES - 2.2 * target / max(floors, 1)
    park_mask = np.zeros(free.shape, bool)
    if spare > 0:
        radius = min(22.0, np.sqrt(spare / np.pi) * 0.6, edge[r, c] * RES)
        uu, vv = np.meshgrid(axis, axis)
        park_mask = np.hypot(uu - park[0], vv - park[1]) < radius
        blocked = blocked | park_mask
    options = shapes(kind, floors, top, rng)
    pieces, area, tried = [], 0.0, 0
    while area < target and tried < len(options):
        a, b, f, court = options[tried % len(options)]
        ka, kb = int(np.ceil(a / RES)) + 1, int(np.ceil(b / RES)) + 1
        ok = _fits(blocked, ka, kb)
        if not ok.any():
            tried += 1  # this shape fits nowhere any more; try the next
            continue
        rows, cols = np.nonzero(ok)
        centre_r, centre_c = rows + (kb - 1) // 2, cols + (ka - 1) // 2
        score = edge[centre_r, centre_c] + rng.uniform(0, 2.5, len(rows))
        k = int(np.argmin(score))
        u = axis[cols[k]] + (ka - 1) * RES / 2
        v = axis[rows[k]] + (kb - 1) * RES / 2
        new = _wings(u, v, a, rng.uniform(11, 14), f) if court else [[u, v, a, b, f]]
        pieces += new
        area += sum(p[2] * p[3] * p[4] for p in new)
        blocked = blocked.copy()
        blocked[max(rows[k] - pad, 0) : rows[k] + kb + pad, max(cols[k] - pad, 0) : cols[k] + ka + pad] = True
        options = options[tried:] + options[:tried]  # keep the district's rhythm: start again from the preferred shape
        tried = 0 if not court else tried
    pieces = np.array(pieces, float).reshape(-1, 5)
    if (pieces[:, 2] * pieces[:, 3] * pieces[:, 4]).sum() < target:
        pieces[:, 4] = top  # every piece at the height limit before a cell is called short
        # Then infill at the limit, joined to its neighbours into street walls, on all free ground but the park.
        taken = np.zeros(free.shape, bool)
        for u, v, a, b, _ in pieces:
            cu = slice(*np.clip(np.round((np.array([u - a / 2, u + a / 2]) - axis[0]) / RES).astype(int) + [0, 1], 0, len(axis)))
            cv = slice(*np.clip(np.round((np.array([v - b / 2, v + b / 2]) - axis[0]) / RES).astype(int) + [0, 1], 0, len(axis)))
            taken[cv, cu] = True
        room = ~free | taken | park_mask
        for a, b in ((28, 14), (14, 28), (18, 12), (12, 18), (12, 10), (10, 12), (8, 8)):
            ka, kb = int(a / RES), int(b / RES)
            while (pieces[:, 2] * pieces[:, 3] * pieces[:, 4]).sum() < target:
                ok = _fits(room, ka + 1, kb + 1)
                if not ok.any():
                    break
                rows, cols = np.nonzero(ok)
                k = int(np.argmin(edge[rows + kb // 2, cols + ka // 2] + rng.uniform(0, 1, len(rows))))
                room[rows[k] : rows[k] + kb + 1, cols[k] : cols[k] + ka + 1] = True
                u, v = axis[cols[k]] + ka * RES / 2, axis[rows[k]] + kb * RES / 2
                pieces = np.vstack([pieces, [u, v, ka * RES, kb * RES, top]])
    # Drop the pieces nearest the park until the floor area just suffices, then shrink the rest to the exact figure.
    order = np.argsort(-np.hypot(pieces[:, 0] - park[0], pieces[:, 1] - park[1]))
    total = np.cumsum(pieces[order, 2] * pieces[order, 3] * pieces[order, 4])
    pieces = pieces[order[: int(np.searchsorted(total, target - 1e-6)) + 1]]
    held = (pieces[:, 2] * pieces[:, 3] * pieces[:, 4]).sum()
    if held > target:
        pieces[:, 2:4] *= np.sqrt(target / held)
    return pieces, park, max(0.0, target - held)


SPILL_M = 300.0  # a short cell's surplus may go to new-homes cells this close


def plan(rows, site, floor_m2, top):
    """Pieces of every receiving cell: (x, y, angle, width, depth, storeys, cell index, type, palette, glazing);
    tree points; the floor area per cell id; and a report: floor area that a short cell handed to a neighbour
    within SPILL_M (in residents, with the farthest hand-over), and what no cell could hold."""
    frames = []
    for c in rows:
        row, col = map(int, c["id"][1:].split("c"))
        floors = int(c["floors"] or top)
        kind, palette, glazing = district(row, col, floors <= 4)
        theta = site.heading(c)
        points, free, axis = site.free(c, theta)
        frames.append((row, col, min(floors, top), kind, palette, glazing, theta, points, free, axis))

    def run(k, target):
        row, col, floors, kind, _, _, _, _, free, axis = frames[k]
        return layout(free, axis, kind, floors, top, target, np.random.default_rng([2080, row, col]))

    # Pass 1: what each cell holds at most. Pass 2: hand each cell's surplus to the nearest cells with room.
    need = np.array([c["after"] * floor_m2 for c in rows])
    room = np.array([float((p[:, 2] * p[:, 3] * p[:, 4]).sum()) for p, _, _ in (run(k, np.inf) for k in range(len(rows)))])
    target = np.minimum(need, room)
    xy = np.array([(c["x"], c["y"]) for c in rows], float).reshape(-1, 2)
    moved, farthest = 0.0, 0.0
    for k in np.flatnonzero(need > room + 1):
        surplus = need[k] - room[k]
        distance = np.hypot(*(xy - xy[k]).T)
        for j in np.argsort(distance):
            if distance[j] > SPILL_M or surplus <= 1:
                break
            give = min(surplus, room[j] - target[j])
            if give > 1:
                target[j] += give
                surplus -= give
                moved += give
                farthest = max(farthest, float(distance[j]))
    out, trees, areas = [], [], {}
    for index, c in enumerate(rows):
        _, _, _, kind, palette, glazing, theta, points, free, axis = frames[index]
        pieces, park, _ = run(index, target[index])
        rng = np.random.default_rng([2081, index])
        e, n = np.array([np.cos(theta), np.sin(theta)]), np.array([-np.sin(theta), np.cos(theta)])
        centre = np.array([c["x"], c["y"]], float)
        for u, v, a, b, f in pieces:
            p = centre + u * e + v * n
            out.append((p[0], p[1], theta, a, b, int(f), index, kind, palette, glazing))
        areas[c["id"]] = float((pieces[:, 2] * pieces[:, 3] * pieces[:, 4]).sum())
        # Trees on open ground: a grove in the park, a scatter elsewhere.
        uu, vv = np.meshgrid(axis, axis)
        open_ground = free.copy()
        for u, v, a, b, _ in pieces:
            open_ground &= ~((np.abs(uu - u) < a / 2 + 2) & (np.abs(vv - v) < b / 2 + 2))
        near_park = np.hypot(uu - park[0], vv - park[1]) < 22
        pick = rng.random(open_ground.shape) < np.where(near_park, 0.16, 0.025) * open_ground
        trees.append(points[pick] + rng.uniform(-RES / 2, RES / 2, (int(pick.sum()), 2)))
    held = sum(areas.values())
    report = dict(
        floorAreaNeeded=round(float(need.sum())),
        floorAreaModelled=round(held),
        handedOverResidents=round(moved / floor_m2),
        handedOverMaxM=round(farthest),
        unhousedResidents=round(max(0.0, need.sum() - held) / floor_m2),
    )
    trees = np.concatenate(trees) if trees else np.zeros((0, 2))
    return out, trees, areas, report


def _draw(lots, i, x, y, w, d, floors, height, ground, emit, rng, palette, glass=GLAZING[0], solar=None):
    """Walls, glazing bands, fins, a planted roof and solar banks of rectangular pieces.

    Piece k stands on lot i[k] at local centre (x, y), w by d metres, with floors[k] storeys over height[k] metres.
    `palette` holds the masonry colours, `glass` five glazing colours; `solar` (bool per piece, default all) the roofs with panels.
    """
    corners = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]])

    def rectangle(cx, cy, width, depth):
        u = cx[:, None] + width[:, None] * corners[:, 0] / 2
        v = cy[:, None] + depth[:, None] * corners[:, 1] / 2
        return lots.at(i[:, None], u, v)

    outline = rectangle(x, y, w, d)
    z = ground(*outline.reshape(-1, 2).T).reshape(-1, 4)
    # A foundation follows the hillside. Keep the specified storeys above a
    # horizontal entry level near the high side so no sloping lot loses its roof.
    entry = np.maximum(ground(*lots.at(i, x, y).T), z.max(axis=1) - 1.0)
    roof = entry + height
    top = _xyz(outline, roof[:, None])
    base = _xyz(outline, z.min(axis=1)[:, None] - 1.5)
    wall = np.stack([base, np.roll(base, -1, axis=1), np.roll(top, -1, axis=1), top], axis=2)
    masonry = palette[rng.integers(len(palette), size=len(i))]
    _quad(emit, "Homes", wall, np.repeat(masonry, 4, axis=0))
    _quad(emit, "Homes", top, _rgb(0xEBD6AA))
    _quad(emit, "Homes", base[:, ::-1], _rgb(0x897568))

    # Recessed-looking glazing bands and narrow vertical timber fins. Insets
    # leave the masonry visible as piers and continuous spandrels between floors.
    p = outline.reshape(-1, 2)
    edge = np.roll(outline, -1, axis=1).reshape(-1, 2) - p
    normals = np.stack([edge[:, 1], -edge[:, 0]], axis=1) / np.linalg.norm(edge, axis=1)[:, None]
    side = np.repeat(np.arange(len(p)), np.repeat(floors, 4))
    block = side // 4
    level = np.arange(len(side)) - np.repeat(
        np.cumsum(np.repeat(floors, 4)) - np.repeat(floors, 4), np.repeat(floors, 4)
    )
    storey = height[block] / floors[block]
    lo = entry[block] + (level + 0.20) * storey
    hi = lo + 0.65 * storey
    a = p[side] + normals[side] * 0.045 + edge[side] * 0.055
    b = a + edge[side] * 0.89
    glass = _rgb(*glass)
    _quad(
        emit,
        "Facades",
        np.stack([_xyz(a, lo), _xyz(b, lo), _xyz(b, hi), _xyz(a, hi)], axis=1),
        glass[rng.choice(5, size=len(side), p=[0.28, 0.28, 0.23, 0.15, 0.06])],
    )
    panels = np.maximum(1, np.ceil(np.linalg.norm(edge, axis=1) / 8).astype(int))
    counts = panels - 1
    side = np.repeat(np.arange(len(p)), counts)
    block = side // 4
    pos = (np.arange(len(side)) - np.repeat(np.cumsum(counts) - counts, counts) + 1) / panels[side]
    a = p[side] + normals[side] * 0.09 + edge[side] * pos[:, None]
    b = a + edge[side] * (0.06 / panels[side])[:, None]
    lo, hi = entry[block], roof[block]
    _quad(emit, "Facades", np.stack([_xyz(a, lo), _xyz(b, lo), _xyz(b, hi), _xyz(a, hi)], axis=1), masonry[block])

    # A light parapet surrounds a planted roof. Two narrow tilted blue panel
    # banks leave a strip of planting visible on both sides.
    _quad(
        emit,
        "Roof gardens",
        _xyz(rectangle(x, y, w * 0.91, d * 0.94), roof[:, None] + 0.12),
        _rgb(0x849969, 0x9CA477, 0x738B69)[rng.integers(3, size=len(i))],
    )
    if solar is not None:
        i, x, y, w, d, roof = (a[solar] for a in (i, x, y, w, d, roof))
    for shift in (-0.17, 0.17):
        pv = rectangle(x + shift * w, y, w * 0.29, d * 0.57)
        _quad(emit, "Solar", _xyz(pv, roof[:, None] + [0.31, 0.31, 0.66, 0.66]), _rgb(0x466577))
        for seam in (-0.095, 0.095):
            stripe = rectangle(x + shift * w, y + d * seam, w * 0.29, d * 0.009)
            _quad(emit, "Solar", _xyz(stripe, roof[:, None] + 0.52 + seam * 0.62), _rgb(0x8BAEB7))



def draw(rows, site, floor_m2, top, ground, emit, rng):
    """Draw the districts of plan(); return the floor area per receiving cell in m² and plan()'s report."""
    pieces, trees, areas, report = plan(rows, site, floor_m2, top)
    groups = {}
    for p in pieces:
        groups.setdefault((p[8], p[9]), []).append(p)
    for (palette, glazing), group in sorted(groups.items()):
        x, y, theta, w, d, f = (np.array([p[k] for p in group], float) for k in range(6))
        lots = _Lots([dict(x=a, y=b, angle=t, width=ww, depth=dd) for a, b, t, ww, dd in zip(x, y, theta, w, d)])
        floors = f.astype(int)
        zero = np.zeros(len(group))
        _draw(lots, np.arange(len(group)), zero, zero, w, d, floors, floors * STOREY, ground, emit, rng,
              _rgb(*PALETTES[palette]), GLAZING[glazing], solar=rng.random(len(group)) < 0.6)
    evergreen = rng.random(len(trees)) < 0.3
    _trees(trees[~evergreen], ground, emit, rng, rng.uniform(7, 14, int((~evergreen).sum())), broad=True)
    _trees(trees[evergreen], ground, emit, rng, rng.uniform(9, 18, int(evergreen.sum())))
    return areas, report


