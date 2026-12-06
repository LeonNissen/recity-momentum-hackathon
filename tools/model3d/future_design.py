"""Illustrative architecture and landscape for the solver's changed Seattle cells.

All coordinates are metres in the main model's east, north, up frame. The plan
sets a *total* footprint (including retained floor plates) and a storey count.
The massing below represents that total once. Parcel layouts, facade materials,
plant positions, water features and rooftop equipment are design choices.
"""

import numpy as np

from model3d.future_trees import crowns


def _rgb(*hexes):
    return np.array([[(c >> 16) & 255, (c >> 8) & 255, c & 255] for c in hexes], np.uint8)


def _xyz(xy, z):
    return np.concatenate((xy, np.broadcast_to(z, xy.shape[:-1])[..., None]), axis=-1)


def _quad(emit, name, points, colors):
    """Independent quads with one colour per face."""
    vertices = np.asarray(points).reshape(-1, 4, 3)
    if not len(vertices):
        return
    faces = np.array([[0, 1, 2], [0, 2, 3]]) + 4 * np.arange(len(vertices))[:, None, None]
    rgb = np.broadcast_to(colors, (len(vertices), 3))
    emit(name, vertices.reshape(-1, 3), faces.reshape(-1, 3), np.repeat(rgb, 4, axis=0))


class _Lots:
    """Parcel-local axes. A quarter turn also exchanges the usable dimensions."""

    def __init__(self, rows, turns=0):
        self.xy = np.array([(c["x"], c["y"]) for c in rows])
        a = np.array([c["angle"] for c in rows]) + turns * np.pi / 2
        self.e = np.stack([np.cos(a), np.sin(a)], axis=1)
        self.n = np.stack([-np.sin(a), np.cos(a)], axis=1)
        w, d = np.array([(c["width"], c["depth"]) for c in rows]).T
        self.w, self.d = np.where(turns % 2, d, w), np.where(turns % 2, w, d)

    def at(self, i, x, y):
        return self.xy[i] + self.e[i] * np.asarray(x)[..., None] + self.n[i] * np.asarray(y)[..., None]


def _massing(area, width, depth, rng):
    """Distribute smaller buildings over the whole parcel without changing its occupied area.

    Each pavilion has a private rectangular envelope. At high coverage we first
    reduce the number of cuts, then narrow the lanes. At full coverage even a
    single rounded corner would lose floor area, so use a rectangular plate.
    """
    if np.any(~np.isfinite(area) | (area <= 0) | (area > width * depth)):
        raise ValueError("Residential footprint must fit the projected lot")
    fill = area / (width * depth)
    # At typical Seattle densities leave a crossing every 25–35 m. Very small
    # allocations need fewer divisions to retain inhabitable room dimensions.
    short = np.where((area >= 780) & (fill < 0.72), 2, 1)
    long = np.select(
        [(area < 270) | (fill > 0.84), (area < 1200) | (fill > 0.61), (fill < 0.43) & (area > 1900)],
        [1, 2, 4],
        default=3,
    )
    nx, ny = np.where(width < depth, short, long), np.where(width < depth, long, short)
    counts = nx * ny
    i = np.repeat(np.arange(len(area)), counts)
    slot = np.arange(len(i)) - np.repeat(np.cumsum(counts) - counts, counts)
    sw, sd = width[i] / nx[i], depth[i] / ny[i]
    centre = np.stack([(slot % nx[i] + 0.5) * sw - width[i] / 2, (slot // nx[i] + 0.5) * sd - depth[i] / 2], axis=1)

    # One broad bevel and a narrower opposite corner turn the sun deck around
    # two faces. Each diagonal subtracts exactly half its bounding rectangle.
    cuts = rng.uniform(0.09, 0.26, (len(i), 4))
    cuts[np.arange(len(i)), rng.integers(4, size=len(i))] = rng.uniform(0.32, 0.43, len(i))
    share = fill[i]
    lost = (cuts**2).sum(axis=1) / 2
    cuts *= np.minimum(1, np.sqrt(0.55 * (1 - share) / lost))[:, None]
    factor = 1 - (cuts**2).sum(axis=1) / 2
    # Solve in real metres. Modest variations in aspect and position use only
    # the spare space in each slot, so no neighbouring plates can intersect.
    scale = np.sqrt(share / factor)
    stretch = np.exp(rng.uniform(-0.26, 0.26, len(i)) * (1 - scale))
    size = np.stack([sw * scale * stretch, sd * scale / stretch], axis=1)
    spare = np.maximum(0, np.stack([sw, sd], axis=1) - size)
    centre += rng.uniform(-0.11, 0.11, centre.shape) * spare
    a, b, c, d = cuts.T
    half = np.full(len(i), 0.5)
    shape = np.stack(
        [
            np.stack([a - half, -half], 1),
            np.stack([half - b, -half], 1),
            np.stack([half, b - half], 1),
            np.stack([half, half - c], 1),
            np.stack([half - c, half], 1),
            np.stack([d - half, half], 1),
            np.stack([-half, half - d], 1),
            np.stack([-half, a - half], 1),
        ],
        axis=1,
    )
    # Fully occupied lots still use eight distinct vertices for the shared mesh
    # topology. Put the extra points partway along each straight wall.
    shape[share == 1] = [[0, -0.5], [0.5, -0.5], [0.5, 0], [0.5, 0.5], [0, 0.5], [-0.5, 0.5], [-0.5, 0], [-0.5, -0.5]]
    return i, centre, size, shape, np.min(spare, axis=1) * 0.37, nx, ny


def _trees(xy, ground, emit, rng, height, broad=False, *, exclude=None):
    """Textured deciduous or evergreen crowns."""
    if not len(xy):
        return 0
    z = ground(xy[:, 0], xy[:, 1])
    angle = rng.uniform(0, np.pi / 2, len(xy))
    palette = _rgb(0x779354, 0x92A163, 0x617E53, 0xA69857) if broad else _rgb(0x345F4F, 0x477657, 0x385E50, 0x5A754B)
    colors = palette[rng.integers(len(palette), size=len(xy))]
    radius = height * (0.46 if broad else 0.28)
    if exclude is not None:
        # Draw random attributes before filtering so a local landmark never
        # reshuffles planting elsewhere in the city.
        import shapely as g

        keep = exclude.clear(g.points(xy), radius * 1.21 + 0.4)
        xy, z, height, radius, angle, colors = (a[keep] for a in (xy, z, height, radius, angle, colors))
    if len(xy):
        crowns(xy, z, height, radius, angle, broad, colors, emit, "Planting")
    return len(xy)


def _slope(lots, ground):
    """Rise across the east and north extents, from the city's terrain."""
    i = np.arange(len(lots.w))[:, None]
    samples = lots.at(i, lots.w[:, None] * [-0.4, 0.4, 0, 0], lots.d[:, None] * [0, 0, -0.4, 0.4])
    z = ground(*samples.reshape(-1, 2).T).reshape(-1, 4)
    return z[:, 1] - z[:, 0], z[:, 3] - z[:, 2]


def _station_court(row, ground, emit, rng):
    """An open crescent around a south-facing public forecourt on suitable station sites.

    Each level has exactly the same occupied area. The projecting open decks
    change depth independently. Solve the inner radius from the actual polygon
    area so coarse tessellation cannot change the residential footprint.
    """
    w, d, area = row["width"], row["depth"], row["built"]
    floors, height = row["floors"], row["height"]
    if not (0.15 < area / (w * d) < 0.53 and floors >= 4):
        return None
    centre = np.array([row["x"], row["y"]])
    ca, sa = np.cos(row["angle"]), np.sin(row["angle"])
    axes = np.array([[ca, sa], [-sa, ca]])
    opening = rng.uniform(-0.38, 0.38) - np.pi / 2
    gap = rng.uniform(0.28, 0.52)
    theta = np.linspace(opening + gap, opening + 2 * np.pi - gap, 23)
    unit = np.stack([np.cos(theta), np.sin(theta)], axis=1)
    power = rng.uniform(2.0, 4.0)
    unit /= (np.abs(unit) ** power).sum(axis=1, keepdims=True) ** (1 / power)
    shell = (unit * [0.438 * w, 0.438 * d]) @ axes
    sectors = (shell[:-1, 0] * shell[1:, 1] - shell[1:, 0] * shell[:-1, 1]) / 2
    outer_area = sectors.sum()
    if area > 0.84 * outer_area:
        return None
    scale = np.clip(np.sqrt(area / (0.65 * outer_area)), 0.76, 1.0)
    shell *= scale
    outer_area *= scale**2
    inner = np.sqrt(1 - area / outer_area)
    radius = np.linalg.norm(shell, axis=1, keepdims=True)
    out = centre + shell
    inside = centre + inner * shell
    heights = ground(*np.vstack([out, inside]).T)
    if np.ptp(heights) > 9:
        return None
    entry = max(heights.mean(), heights.max() - 0.65)
    roof = entry + height
    base = heights.min() - 1.5
    cream, cedar, glass = 0xFFF1CE, 0xCB7940, 0x145468

    def strip(name, a, b, color):
        # Along a counterclockwise arc, outer before inner gives upward faces.
        q = np.stack([a[:-1], a[1:], b[1:], b[:-1]], axis=1)
        _quad(emit, name, q, _rgb(color))

    strip("Homes", _xyz(out, roof), _xyz(inside, roof), cream)
    strip("Homes", _xyz(inside, base), _xyz(out, base), cedar)
    strip("Homes", _xyz(out, base), _xyz(out, roof), glass)
    strip("Homes", _xyz(inside, roof), _xyz(inside, base), glass)
    for j, a, b in [(0, inside, out), (-1, out, inside)]:
        edge = np.array([a[j], b[j]])
        strip("Homes", _xyz(edge, base), _xyz(edge, roof), cedar)

    # Pale ribbons taper along each storey. Wider planted terraces migrate
    # around the outside while the shaded inner gallery faces the courtyard.
    for level in range(1, floors + 1):
        z = entry + height * level / floors
        wave = 0.5 + 0.5 * np.cos(2 * theta - level * 0.72)
        terrace = out + shell / radius * (0.60 + 2.35 * wave[:, None])
        gallery = inside - shell / radius * 1.1
        strip("Facades", _xyz(terrace, z), _xyz(out, z), cream)
        strip("Facades", _xyz(inside, z), _xyz(gallery, z), cream)
        strip("Facades", _xyz(terrace, z - 0.39), _xyz(terrace, z + 0.10), cream)
        strip("Facades", _xyz(gallery, z + 0.10), _xyz(gallery, z - 0.39), cream)
        # Occasional lit bays break the glass ribbon into inhabited rooms.
        lit = np.flatnonzero(rng.random(len(out) - 1) < 0.16)
        glazing = out + 0.045 * shell / radius
        edge = np.diff(glazing, axis=0)[lit]
        a = glazing[lit] + 0.15 * edge
        b = a + 0.55 * edge
        _quad(
            emit,
            "Facades",
            np.stack([_xyz(a, z - 2.25), _xyz(b, z - 2.25), _xyz(b, z - 0.83), _xyz(a, z - 0.83)], axis=1),
            _rgb(0xFFB766),
        )
        if level % 2 == 0:
            planter = terrace - 0.19 * shell / radius
            strip("Roof gardens", _xyz(planter, z + 0.15), _xyz(planter, z + 0.51), 0x6DA84D)
            strip("Roof gardens", _xyz(planter, z + 0.51), _xyz(0.72 * planter + 0.28 * out, z + 0.51), 0xA0CB62)
    # Timber mullions terminate at the roof parapet.
    for arc, sign in [(out, 1), (inside, -1)]:
        xy = arc + sign * 0.10 * shell / radius
        nxt = xy[:-1] + 0.095 * np.diff(xy, axis=0)
        a, b = (xy[:-1], nxt) if sign == 1 else (nxt, xy[:-1])
        _quad(
            emit,
            "Facades",
            np.stack([_xyz(a, entry), _xyz(b, entry), _xyz(b, roof), _xyz(a, roof)], axis=1),
            _rgb(cedar),
        )
    strip("Roof gardens", _xyz(out, roof + 0.12), _xyz(inside, roof + 0.12), 0x8EC44D)
    # Broken PV arc leaves paths through the planted roof.
    for j in range(1, len(out) - 2, 4):
        sl = slice(j, j + 3)
        strip(
            "Solar",
            _xyz(0.76 * out[sl] + 0.24 * inside[sl], roof + 0.42),
            _xyz(0.28 * out[sl] + 0.72 * inside[sl], roof + 1.12),
            0x21465F,
        )
    # A pedestrian loop follows the courtyard side, with small trees inside.
    walk = centre + 0.66 * (inside - centre)
    edge = centre + 0.53 * (inside - centre)
    strip("Paths", _xyz(walk, ground(*walk.T) + 0.32), _xyz(edge, ground(*edge.T) + 0.32), 0xE6C796)
    trees = centre + 0.31 * (inside[::5] - centre)
    _trees(trees, ground, emit, rng, rng.uniform(5, 8, len(trees)), broad=True)
    return outer_area * (1 - inner**2)


def _homes(rows, ground, emit, rng):
    areas = {}
    # A few recognizable station courts anchor otherwise varied timber blocks.
    # The nearest suitable site gets priority. These distances are composition
    # choices and never change the solver's assigned residents or floor area.
    centres = []
    for row in sorted(rows, key=lambda r: r.get("rail_distance", np.inf)):
        if row["floors"] < 1 or row["height"] <= 0:
            raise ValueError("Each receiving cell needs floors and height")
        if row.get("rail_distance", np.inf) > 300:
            continue
        x, y = row["x"], row["y"]
        if any((x - a) ** 2 + (y - b) ** 2 < 145**2 for a, b in centres):
            continue
        area = _station_court(row, ground, emit, rng)
        if area is not None:
            row["architecture"] = "Station courtyard"
            row["buildings"] = 1
            centres.append((x, y))
            areas[row["id"]] = area
    blocks = [r for r in rows if r["id"] not in areas]
    if blocks:
        areas.update(_garden_blocks(blocks, ground, emit, rng))
    return areas


def _cap(emit, name, ring, color, down=False):
    """Indexed fan for convex roof and foundation plates."""
    n, k = ring.shape[:2]
    vertices = np.concatenate([ring, ring.mean(axis=1, keepdims=True)], axis=1)
    j = np.arange(k)
    faces = np.stack([j, (j + 1) % k, np.full(k, k)], axis=1)
    if down:
        faces = faces[:, ::-1]
    faces = faces[None] + np.arange(n)[:, None, None] * (k + 1)
    emit(name, vertices.reshape(-1, 3), faces.reshape(-1, 3), np.repeat(np.broadcast_to(color, (n, 3)), k + 1, axis=0))


def _band(emit, name, a, b, color, closed=False):
    """Join matching arcs with shared vertices, including the seam on closed walls."""
    n, k = a.shape[:2]
    if not n:
        return
    j = np.arange(k if closed else k - 1)
    nxt = (j + 1) % k
    faces = np.stack([j, nxt, nxt + k, j, nxt + k, j + k], axis=1)
    faces = faces[None] + np.arange(n)[:, None, None] * (2 * k)
    v = np.concatenate([a, b], axis=1)
    emit(name, v.reshape(-1, 3), faces.reshape(-1, 3), np.repeat(np.broadcast_to(color, (n, 3)), 2 * k, axis=0))


def _garden_decks(outline, centre, clearance, entry, height, floors, emit, rng):
    """A planted ribbon wraps a different corner every two storeys.

    Its pale edge sweeps out around the bend and pulls back at the ends. The
    cantilever is bounded by the pavilion's own envelope, even on dense lots.
    """
    delta = outline - centre[:, None]
    unit = delta / np.linalg.norm(delta, axis=2)[:, :, None]
    # Start on the south face. Mirror the winding between neighbouring buildings.
    start = np.argmin(outline[:, ::2, 1], axis=1) * 2
    direction = rng.choice([-1, 1], size=len(outline))
    for level in range(2, int(floors.max()) + 1, 2):
        i = np.flatnonzero((floors >= level) & (clearance > 0.65))
        if not len(i):
            continue
        first = start[i] + direction[i] * (level - 2)
        arc = (first[:, None] + np.arange(4)) % 8
        inner = outline[i[:, None], arc]
        radial = unit[i[:, None], arc]
        reach = np.minimum(clearance[i], 3.4)[:, None] * [0.16, 1.0, 0.86, 0.14]
        outer = inner + radial * reach[:, :, None]
        z = (entry[i] + height[i] * level / floors[i])[:, None]
        _band(emit, "Facades", _xyz(outer, z - 0.42), _xyz(outer, z + 0.10), _rgb(0xFFF3DB))
        _band(emit, "Roof gardens", _xyz(outer, z + 0.10), _xyz(inner, z + 0.10), _rgb(0x91C852))
        # A planted upstand thickens the projecting corner without enclosing
        # floor area or changing the number of inhabited levels.
        rim = outer[:, 1:3] - 0.08 * radial[:, 1:3]
        _band(emit, "Roof gardens", _xyz(rim, z + 0.10), _xyz(rim, z + 0.59), _rgb(0x4B9550))


def _garden_blocks(rows, ground, emit, rng):
    # Orient the passages along the terrain gradient where it is pronounced.
    sites = _Lots(rows)
    dx, dy = _slope(sites, ground)
    uphill = np.where(np.abs(dx) > np.abs(dy), np.where(dx > 0, 3, 1), np.where(dy >= 0, 0, 2))
    turns = np.where(np.maximum(abs(dx), abs(dy)) > 3, uphill, rng.integers(4, size=len(rows)))
    lots = _Lots(rows, turns)
    area = np.array([r["built"] for r in rows])
    i, local, size, shape, clearance, nx, ny = _massing(area, lots.w, lots.d, rng)
    floors = np.array([r["floors"] for r in rows], int)[i]
    height = np.array([r["height"] for r in rows])[i]
    centre = lots.at(i, *local.T)
    offset = shape * size[:, None, :]
    outline = centre[:, None] + lots.e[i, None] * offset[:, :, 0, None] + lots.n[i, None] * offset[:, :, 1, None]
    z = ground(*outline.reshape(-1, 2).T).reshape(len(i), 8)
    # Each small pavilion meets the hill independently. Only the foundation
    # extends downhill below the horizontal entry datum.
    entry = np.maximum(ground(*centre.T), z.max(axis=1) - 1.0)
    roof = entry + height
    top = _xyz(outline, roof[:, None])
    base = _xyz(outline, z.min(axis=1)[:, None] - 1.5)
    glass = _rgb(0x14596B, 0x123B54, 0x296478, 0x205257)[rng.integers(4, size=len(i))]
    _band(emit, "Homes", base, top, glass, closed=True)
    _cap(emit, "Homes", top, _rgb(0xFFF0CF))
    _cap(emit, "Homes", base, _rgb(0x736157), down=True)

    # Ceramic floor lines on the four main faces, interspersed with copper
    # sunshades and warm windows. Chamfers remain transparent-looking glass.
    inset = outline - centre[:, None]
    skin = outline + inset * np.minimum(0.007, clearance[:, None, None] / (size.max(axis=1)[:, None, None] + 1))
    a, b = skin[:, ::2], skin[:, 1::2]
    block = np.repeat(np.arange(len(i)), floors)
    level = np.arange(len(block)) - np.repeat(np.cumsum(floors) - floors, floors) + 1
    h = (entry[block] + height[block] * level / floors[block])[:, None]
    lit = rng.random((len(block), 4)) < 0.075
    lo = h - np.where(lit, 1.28, 0.44)
    hi = h - np.where(lit, 0.65, 0.04)
    colors = np.where(lit[:, :, None], _rgb(0xFFC56A), _rgb(0xFDE5BC))
    _quad(
        emit,
        "Facades",
        np.stack([_xyz(a[block], lo), _xyz(b[block], lo), _xyz(b[block], hi), _xyz(a[block], hi)], axis=2),
        colors.reshape(-1, 3),
    )
    # Recess the timber uprights behind the ceramic lines to avoid coplanar faces.
    mullions = outline + 0.45 * (skin - outline)
    a, b = mullions[:, ::2], mullions[:, 1::2]
    post = a + 0.16 * (b - a)
    end = a + 0.25 * (b - a)
    _quad(
        emit,
        "Facades",
        np.stack(
            [
                _xyz(post, entry[:, None]),
                _xyz(end, entry[:, None]),
                _xyz(end, roof[:, None]),
                _xyz(post, roof[:, None]),
            ],
            axis=2,
        ),
        _rgb(0xD88247),
    )
    _garden_decks(outline, centre, clearance, entry, height, floors, emit, rng)

    # Planted roof with a light parapet and paired photovoltaic blades. The
    # northern edge is higher independently of how the parcel was rotated.
    terrace = centre[:, None] + 0.89 * inset
    _cap(
        emit,
        "Roof gardens",
        _xyz(terrace, roof[:, None] + 0.12),
        _rgb(0x73966A, 0x97A665, 0x528276)[rng.integers(3, size=len(i))],
    )
    # Mix rooftop gardens with timber terraces. Keep all furniture and panels
    # inside the chamfered plate and outside the occupied floor count.
    roof_rng = np.random.default_rng(34)
    deck = roof_rng.random(len(i)) < 0.48

    def patch(ids, u, v, w, d):
        east = (u + w * np.array([-0.5, 0.5, 0.5, -0.5])) * size[ids, 0, None]
        north = (v + d * np.array([-0.5, -0.5, 0.5, 0.5])) * size[ids, 1, None]
        return centre[ids, None] + east[:, :, None] * lots.e[i[ids], None] + north[:, :, None] * lots.n[i[ids], None]

    patio = np.flatnonzero(deck)
    if len(patio):
        floor = patch(patio, 0.12, 0, 0.27, 0.44)
        _quad(emit, "Roof gardens", _xyz(floor, roof[patio, None] + 0.17), _rgb(0xCE9861))
        planted = patio[size[patio].min(1) > 12]
        if len(planted):
            trees = patch(planted, 0.18, 0, 0, 0.28)[:, [0, 2]].reshape(-1, 2)
            elevations = np.repeat(roof[planted] + 0.24, 2)
            _trees(trees, lambda x, y: elevations, emit, roof_rng, roof_rng.uniform(1.9, 3.3, len(trees)), True)
    for shift, ids in [(-0.145, np.arange(len(i))), (0.145, np.flatnonzero(~deck))]:
        if not len(ids):
            continue
        for v in (-0.12, 0.12):
            pv = patch(ids, shift, v, 0.23, 0.205)
            north = pv[:, :, 1]
            lift = 0.48 + 0.38 * (north - north.mean(axis=1)[:, None]) / np.ptp(north, axis=1)[:, None]
            _quad(emit, "Solar", _xyz(pv, roof[ids, None] + lift), _rgb(0x244561))

    # Place the shared walk in a continuous centre gap, with trees at the
    # intersections. Dense sites without enough space keep their full plate.
    free = np.minimum.reduceat(clearance, np.r_[0, np.flatnonzero(np.diff(i)) + 1])
    j = np.flatnonzero(((nx % 2 == 0) | (ny % 2 == 0)) & (free > 1.6))
    if len(j):
        across = nx[j] % 2 != 0
        along = np.where(across, lots.w[j], lots.d[j])[:, None] * [-0.47, -0.47, 0.47, 0.47]
        cross = np.full_like(along, [-1.0, 1.0, 1.0, -1.0])
        path = lots.at(j[:, None], np.where(across[:, None], along, cross), np.where(across[:, None], -cross, along))
        path_z = ground(*path.reshape(-1, 2).T).reshape(-1, 4) + 0.35
        _quad(emit, "Paths", _xyz(path, path_z), _rgb(0xE6CC9D))
        j = j[free[j] > 3]
        if len(j):
            across = nx[j] % 2 != 0
            for t in (-0.32, 0, 0.32):
                pts = lots.at(j, np.where(across, lots.w[j] * t, 2.0), np.where(across, 2.0, lots.d[j] * t))
                _trees(pts, ground, emit, rng, rng.uniform(6, 9, len(pts)), broad=True)

    for row, count in zip(rows, nx * ny, strict=True):
        row["buildings"] = int(count)
        row["architecture"] = "Garden pavilions" if count > 1 else "Garden pavilion"
    # Integrate the actual octagonal plates, independently of the sizing rule.
    nxt = np.roll(offset, -1, axis=1)
    plate = (offset[:, :, 0] * nxt[:, :, 1] - offset[:, :, 1] * nxt[:, :, 0]).sum(axis=1) / 2
    measured = np.bincount(i, weights=plate, minlength=len(rows))
    return {r["id"]: float(a) for r, a in zip(rows, measured, strict=True)}


def _land(rows, measure, ground, emit, rng, restoration):
    lots = _Lots(rows)
    n = len(rows)
    index = np.arange(n)

    def plant(pts, low, high, broad=False):
        if restoration is not None:
            pts = pts[restoration(*pts.T) >= 0.5]
        if len(pts):
            _trees(pts, ground, emit, rng, rng.uniform(low, high, len(pts)), broad)

    water = {
        "groundwater canals and ponds": "Canals",
        "tidal marsh": "Marsh",
        "salt marsh": "Marsh",
        "wetland and pond chain": "Ponds",
        "wetland": "Ponds",
    }
    if measure in water:
        from model3d.future_water import beds

        pts = beds(lots, water[measure], ground, restoration, emit, rng)
        if water[measure] != "Marsh":
            plant(pts, 5, 13, True)
        return

    def surface(name, u, v, offset, color):
        xy = lots.at(index[:, None, None], u * lots.w[:, None, None], v * lots.d[:, None, None]).reshape(-1, 4, 2)
        if restoration is not None:
            xy = xy[(restoration(xy[:, :, 0], xy[:, :, 1]) >= 0.5).all(1)]
        if len(xy):
            z = ground(*xy.reshape(-1, 2).T).reshape(xy.shape[:-1])
            _quad(emit, name, _xyz(xy, z + offset), _rgb(color))

    def ribbon(name, centre, half_width, offset, color):
        t = np.linspace(-0.5, 0.5, centre.shape[1])
        left, right = centre - half_width, centre + half_width
        u = np.stack([left[:, :-1], right[:, :-1], right[:, 1:], left[:, 1:]], axis=2)
        v = t[np.arange(len(t) - 1)[:, None] + [0, 0, 1, 1]]
        surface(name, u, v, offset, color)

    phase = rng.uniform(0, 2 * np.pi, (n, 1))
    t = np.linspace(-0.5, 0.5, 17)
    envelope = np.cos(np.pi * t) ** 2
    wave = envelope * (np.sin(phase + 3 * t) + 0.19 * np.cos(phase * 2 + 7 * t))
    broad = False
    if measure == "root forest with terraces":
        # Find the local contour direction, then draw two terraced walks.
        samples = lots.at(index[:, None], lots.w[:, None] * [-0.3, 0.3, 0, 0], lots.d[:, None] * [0, 0, -0.3, 0.3])
        z = ground(*samples.reshape(-1, 2).T).reshape(-1, 4)
        dx, dy = (z[:, 1] - z[:, 0]) / lots.w, (z[:, 3] - z[:, 2]) / lots.d
        angle = np.arctan2(dx / lots.d, -dy / lots.w)
        for h in (-0.19, 0.19):
            along = np.array([-0.37, -0.12, 0.12, 0.37])
            a = along[np.arange(3)[:, None] + [0, 1, 1, 0]]
            b = h + np.array([-0.02, -0.02, 0.02, 0.02])
            c, s = np.cos(angle)[:, None, None], np.sin(angle)[:, None, None]
            surface("Paths", a * c - b * s, a * s + b * c, 0.65, 0xC1AA73)
        trees, low, high = 13, 11, 24
    elif measure == "firebreak orchard and meadow":
        u, v = np.meshgrid([-0.30, 0, 0.30], [-0.33, -0.11, 0.11, 0.33])
        xy = lots.at(index[:, None], lots.w[:, None] * u.ravel(), lots.d[:, None] * v.ravel())
        plant(xy.reshape(-1, 2), 6, 9, True)
        return
    elif measure in ("park", "forest"):
        ribbon("Paths", 0.23 * wave, 0.026, 0.45, 0xE6CC9D)
        trees, low, high, broad = 9, 8, 16, measure == "park"
    else:
        raise ValueError(f"Unknown landscape measure {measure!r}")

    i = np.repeat(index, trees)
    u = rng.uniform(-0.45, 0.45, len(i))
    pts = lots.at(i, u * lots.w[i], rng.uniform(-0.45, 0.45, len(i)) * lots.d[i])
    _trees(pts, ground, emit, rng, rng.uniform(low, high, len(i)), broad)


def design(cells, ground, emit, restoration=None):
    """Emit indexed, outward-facing triangles and sRGB vertex colours by layer.

    Return the modelled horizontal building area per receiving cell in m².
    Annotate each receiving row with its illustrative architecture for the viewer.
    """
    rng = np.random.default_rng(2080)
    rows = sorted(cells, key=lambda c: c["id"])
    homes = [c for c in rows if c["kind"] == "new homes"]
    # Group repeated pieces before the exporter subdivides them into spatial tiles.
    batches = {}

    def collect(name, vertices, faces, colors):
        batches.setdefault(name, []).append((vertices, faces, colors))

    area = _homes(homes, ground, collect, rng) if homes else {}
    groups = {}
    for c in rows:
        if c["kind"] in ("park", "wetland"):
            groups.setdefault(c.get("measure") or c["kind"], []).append(c)
    for measure, group in sorted(groups.items()):
        _land(group, measure, ground, collect, rng, restoration)
    while batches:
        name, parts = batches.popitem()
        vertices, faces, colors = zip(*parts)
        offsets = np.cumsum([0] + [len(v) for v in vertices[:-1]])
        indices = np.concatenate([f + offset for f, offset in zip(faces, offsets, strict=True)])
        emit(name, np.concatenate(vertices), indices, np.concatenate(colors))
    return area
