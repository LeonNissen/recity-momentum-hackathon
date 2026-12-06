"""Queen Anne park design in Seattle model metres. All grading and water are illustrative."""

from copy import copy

import numpy as np
import shapely as g
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree

from model3d.future_edges import sample_grid
from model3d.future_space import Index, parcels, parts

VIEW = dict(name="Queen Anne", landmark="queen-anne", eye=[-3460, 4620, 1530], target=[-1800, 3160, 100])
EXTENT = g.box(-2590, 1940, -995, 4230)

# A sheltered upper tarn, a long lake below the great lawn and a chain of
# smaller pools down the north ravine. Heights come from the surrounding saddles.
LAKES = [
    (
        105,
        [
            (-1890, 3540),
            (-1840, 3620),
            (-1835, 3715),
            (-1800, 3770),
            (-1760, 3720),
            (-1710, 3700),
            (-1630, 3755),
            (-1590, 3710),
            (-1625, 3630),
            (-1580, 3585),
            (-1505, 3560),
            (-1540, 3520),
            (-1660, 3540),
            (-1730, 3480),
            (-1800, 3505),
        ],
    ),
    (
        130,
        [
            (-1825, 2820),
            (-1790, 2890),
            (-1710, 2880),
            (-1660, 2910),
            (-1620, 2870),
            (-1665, 2795),
            (-1660, 2720),
            (-1735, 2680),
            (-1750, 2735),
            (-1800, 2740),
        ],
    ),
    (79, [(-1510, 3945), (-1460, 4010), (-1400, 4030), (-1380, 3970), (-1420, 3915), (-1485, 3890)]),
    (112, [(-1370, 2630), (-1340, 2715), (-1305, 2700), (-1290, 2620), (-1315, 2560), (-1370, 2570)]),
    (96, [(-2200, 3870), (-2160, 3930), (-2115, 3890), (-2130, 3820), (-2180, 3810)]),
]
ISLANDS = [
    [(-1798, 3582), (-1762, 3627), (-1720, 3630), (-1738, 3592), (-1785, 3565)],
    [(-1650, 3673), (-1634, 3696), (-1623, 3674), (-1639, 3662)],
    [(-1733, 2831), (-1711, 2850), (-1692, 2832), (-1721, 2811)],
]
# Control points carry half-width. Tributaries taper into reed beds.
CREEKS = [
    [
        (-1635, 3690, 23),
        (-1550, 3740, 9),
        (-1540, 3810, 13),
        (-1490, 3840, 6),
        (-1450, 3950, 17),
        (-1415, 4040, 12),
        (-1450, 4110, 6),
        (-1400, 4165, 14),
        (-1385, 4210, 5),
    ],
    [(-1535, 3800, 6), (-1430, 3750, 5), (-1370, 3780, 10), (-1290, 3745, 4), (-1210, 3800, 2)],
    [
        (-1850, 3580, 19),
        (-1920, 3520, 8),
        (-1960, 3530, 5),
        (-2040, 3480, 8),
        (-2120, 3490, 6),
        (-2200, 3420, 11),
        (-2240, 3440, 6),
        (-2320, 3380, 4),
        (-2400, 3500, 8),
        (-2510, 3520, 3),
    ],
    [(-2150, 3860, 18), (-2180, 3760, 6), (-2140, 3690, 9), (-2190, 3590, 5), (-2160, 3460, 7)],
    [
        (-1715, 2695, 13),
        (-1765, 2620, 6),
        (-1850, 2590, 12),
        (-1890, 2510, 6),
        (-2010, 2480, 8),
        (-2100, 2515, 4),
        (-2150, 2420, 2),
    ],
    [
        (-1320, 2960, 3),
        (-1300, 2870, 6),
        (-1340, 2800, 12),
        (-1320, 2640, 14),
        (-1370, 2500, 8),
        (-1320, 2430, 5),
        (-1395, 2370, 13),
        (-1400, 2290, 5),
        (-1490, 2220, 3),
    ],
    [
        (-2020, 3260, 2),
        (-2100, 3200, 7),
        (-2090, 3100, 5),
        (-2190, 3010, 15),
        (-2220, 2930, 6),
        (-2320, 2850, 8),
        (-2310, 2760, 3),
        (-2400, 2720, 2),
    ],
]


def curve(points, closed=False, step=5):
    p = np.asarray(points, float)
    if closed and not np.array_equal(p[0], p[-1]):
        p = np.vstack([p, p[0]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p[:, :2], axis=0), axis=1))]
    return CubicSpline(s, p, bc_type="periodic" if closed else "natural")(np.linspace(0, s[-1], int(s[-1] / step) + 2))


def shore(points, amplitude=1):
    xy = curve(points, True, 3)
    x, y = xy.T
    jitter = np.c_[np.sin(y / 9 + x / 15) + 0.4 * np.cos(x / 3), np.cos(x / 12 - y / 8) + 0.3 * np.sin(y / 4)]
    return g.Polygon(xy + amplitude * jitter).buffer(0).simplify(0.55)


def footprint(cells):
    selected = [
        c for c in cells if c["measure"] == "groundwater canals and ponds" and EXTENT.contains(g.Point(c["x"], c["y"]))
    ]
    if not selected:
        return g.Polygon()
    return g.union_all(parcels(selected)).intersection(EXTENT).buffer(0.05).buffer(-0.05)


def waterways(site, corridors, obstacles):
    # Keep the existing reservations during street and housing fitting. Replace
    # only the channels inside this park once all those footprints are fixed.
    outside = []
    for p in corridors:
        outside.extend(parts(p.difference(site), 110) if site.intersects(p) else [p])
    pools = [shore(points, 1.8) for _, points in LAKES]
    streams = []
    for points in CREEKS:
        xyz = curve(points, step=2)
        x, y, w = xyz.T
        radii = np.maximum(2.4, w * (1 + 0.11 * np.sin(x / 14 + y / 8) + 0.06 * np.cos(y / 4)))
        streams.append(g.union_all(g.buffer(g.points(x, y), radii, quad_segs=5)).simplify(0.45))
    free = site.buffer(-4).difference(g.union_all(obstacles.near(site, 8)).buffer(4))
    wet = g.union_all(pools + streams).buffer(8).buffer(-8).intersection(free)
    islands = g.union_all([shore(p) for p in ISLANDS])
    return outside + parts(wet.difference(islands).simplify(0.6), 110)


def habitat(xy):
    """Overlapping forest stands leave a continuous sunny central lawn and smaller glades."""
    x, y = xy.T
    u = x + 38 * np.sin(y / 86 + x / 141) + 12 * np.sin(x / 21 - y / 30)
    v = y + 31 * np.cos(x / 71 - y / 139) + 9 * np.cos(y / 15 + x / 26)
    stands = [
        (-2320, 3860, 220, 440),
        (-2140, 3590, 140, 160),
        (-2450, 3050, 210, 395),
        (-2180, 2740, 195, 290),
        (-2010, 2380, 260, 170),
        (-1740, 2310, 215, 190),
        (-1150, 2530, 150, 440),
        (-1450, 2850, 100, 210),
        (-1880, 2790, 95, 185),
        (-1240, 3550, 180, 280),
        (-1530, 3800, 170, 145),
        (-1780, 4010, 260, 170),
        (-1960, 3400, 95, 140),
        (-1480, 3300, 75, 80),
        (-2120, 3070, 56, 90),
    ]
    score = np.maximum.reduce([1 - ((u - a) / w) ** 2 - ((v - b) / h) ** 2 for a, b, w, h in stands])
    edge = 0.26 * np.sin(x / 31 + y / 23) + 0.17 * np.cos(y / 12 - x / 16) + 0.12 * np.cos(x / 7 + y / 9)
    return np.clip(0.48 + 0.62 * score + edge, 0, 1)


def grade(t, surface, site, protected):
    """A separate proposal surface keeps the survey, exposure grid and Today untouched."""
    xy = t["xy"]
    inside = g.contains_xy(site.buffer(-35), *np.moveaxis(xy, 2, 0))
    q = xy[inside]
    pt = g.points(q)
    nearby = protected.near(site, 100)
    tree = g.STRtree(nearby)
    gap = g.distance(pt, nearby[tree.nearest(pt)])
    fade = np.clip((gap - 34) / 45, 0, 1)
    base = t["z"][inside]
    x, y = q.T
    z = base + 1.7 * np.sin(x / 69 + y / 110) * np.cos(y / 51 - x / 125) + 0.8 * np.sin(y / 38 + x / 39)
    for level, points in LAKES:
        d = g.distance(pt, shore(points, 1.8))
        f = np.clip((d - 26) / 82, 0, 1)
        f = f * f * (3 - 2 * f)
        z = f * z + (1 - f) * (level + np.maximum(0, d - 21) * 0.045)
    for points in ISLANDS:
        island = shore(points)
        d = g.distance(pt, island.centroid)
        z += 2.1 * np.exp(-((d / 15) ** 2)) * g.contains_xy(island, x, y)
    delta = np.zeros_like(t["z"])
    delta[inside] = fade * (z - base)
    model = copy(surface)
    model.z = surface.z + delta
    original = surface.ground

    def ground(x, y):
        x, y = np.broadcast_arrays(x, y)
        use = (x > -2630) & (x < -950) & (y > 1900) & (y < 4270)
        h = np.array(original(x, y))
        if use.any():
            h[use] = sample_grid(model.z, model.terms(x[use], y[use]) @ model.coeff)
        return h

    model.ground = ground
    return model, delta


def tint(xy, colors, site):
    keep = g.contains_xy(site, *xy.T)
    q = xy[keep]
    x, y = q.T
    f = habitat(q)[:, None]
    straw = (0.5 + 0.28 * np.sin(x / 55 + y / 61) + 0.22 * np.cos(y / 28 - x / 42))[:, None]
    grass = [126, 159, 94] + straw * [54, 22, 21]
    # Meadow colour follows loose drifts, with small changes at the grass edge.
    drift = np.clip(
        0.45 * np.sin(x / 23 + y / 37) + 0.37 * np.cos(x / 58 - y / 31) + 0.23 * np.sin(x / 11 - y / 15), 0, 1
    )[:, None]
    grass += drift * [20, 6, 19]
    colors[keep] = grass * (1 - f) + f * [73, 106, 78]


# Shared nodes join the lake circuit, hilltop circuit and neighbourhood gates.
N = (-1800, 3820)
E = (-1435, 3510)
S = (-1770, 3425)
W = (-1930, 3590)
T = (-1870, 2860)
U = (-1580, 2860)
V = (-1720, 2600)
ROUTES = [
    (
        4.8,
        [
            N,
            (-1660, 3815),
            (-1560, 3735),
            (-1540, 3630),
            E,
            (-1540, 3450),
            (-1650, 3465),
            S,
            (-1890, 3470),
            W,
            (-1880, 3710),
            N,
        ],
    ),
    (
        4.8,
        [
            S,
            (-1850, 3320),
            (-1830, 3180),
            (-1825, 3030),
            T,
            (-1865, 2720),
            V,
            (-1590, 2680),
            (-1550, 2775),
            U,
            (-1595, 2990),
            (-1680, 3120),
            (-1650, 3280),
            S,
        ],
    ),
    (2.5, [(-2015, 3180), (-1890, 3220), (-1830, 3180)]),
    (4.5, [E, (-1310, 3470), (-1210, 3540), (-1030, 3490), (-975, 3500)]),
    (4.5, [U, (-1540, 2920), (-1480, 2970), (-1450, 3040)]),
    (3.4, [N, (-1740, 3920), (-1830, 4040), (-1950, 4070), (-2130, 4000), (-2270, 4040)]),
    (2.3, [(-1740, 3920), (-1600, 3980), (-1510, 4050), (-1420, 4080), (-1320, 4140), (-1130, 4170)]),
    (
        2.2,
        [
            W,
            (-2020, 3600),
            (-2080, 3720),
            (-2220, 3810),
            (-2280, 3670),
            (-2180, 3550),
            (-2120, 3370),
            (-2200, 3270),
            (-2370, 3210),
        ],
    ),
    (2.3, [(-2120, 3370), (-2170, 3190), (-2140, 3090), (-2240, 2930), (-2130, 2800), (-1990, 2810)]),
    (2.5, [V, (-1650, 2510), (-1500, 2480), (-1390, 2530), (-1240, 2600), (-1210, 2770), (-960, 2810)]),
    (2.2, [(-1390, 2530), (-1430, 2670), (-1390, 2800), (-1480, 2970)]),
    (2.2, [(-1650, 2510), (-1800, 2490), (-1910, 2530), (-1990, 2420)]),
    (2.4, [E, (-1400, 3380), (-1510, 3250), (-1480, 3110)]),
    (2.8, [(-1540, 3630), (-1590, 3600), (-1640, 3610)]),
]


def network(site, streets, blocked):
    roads = g.union_all(streets.near(site, 5))
    limit = site.difference(g.union_all(blocked.near(site, 5)).buffer(4))
    routes = []
    for width, points in ROUTES:
        line = g.LineString(curve(points, points[0] == points[-1], 3))
        for part in g.get_parts(line.intersection(limit)):
            if part.length > 6:
                routes.append((part, width))
    gate_limit = limit.buffer(0.05)
    # Close short gaps at neighbourhood gates. Keep junctions, closed circuits
    # and the lake overlook fixed. Never extend through a retained parcel.
    for i, (line, width) in enumerate(routes):
        if line.is_ring:
            continue
        coords = list(line.coords)
        for end in (0, -1):
            tip = g.Point(coords[end])
            if tip.distance(roads) <= width / 2 or any(
                tip.distance(other) < w / 2 for j, (other, w) in enumerate(routes) if j != i
            ):
                continue
            candidates = g.shortest_line(tip, streets.near(tip, 45))
            for j in np.argsort(g.length(candidates)):
                link = candidates[j]
                if not gate_limit.covers(link):
                    continue
                coords.insert(0 if end == 0 else len(coords), link.coords[-1])
                break
        routes[i] = (g.LineString(coords), width)
    # A route can reach a street via another trail. Discard disconnected pieces.
    reached = roads
    pending = routes
    connected = []
    while pending:
        found = [(p, w) for p, w in pending if p.distance(reached) < w / 2]
        if not found:
            break
        connected.extend(found)
        pending = [r for r in pending if r not in found]
        reached = g.union_all([reached] + [p.buffer(w / 2) for p, w in found])
    return connected


def deck(line, width, ground, timber, lookout):
    """Taper the timber approaches down to the gravel. Widen the blind end into a lake overlook."""
    s = np.linspace(0, line.length, max(4, int(line.length / 1.5) + 1))
    xy = g.get_coordinates(g.line_interpolate_point(line, s))
    tangent = np.gradient(xy, axis=0)
    side = tangent[:, ::-1] * [-1, 1] / np.linalg.norm(tangent, axis=1)[:, None]
    end = line.length - s
    half = np.full_like(s, width / 2) + (np.clip((11 - end) / 5, 0, 1) * 2.7 if lookout else 0)
    left, right = xy + side * half[:, None], xy - side * half[:, None]
    lift = 0.17 + 0.79 * np.clip((s if lookout else np.minimum(s, end)) / 13, 0, 1)
    z = np.maximum.reduce([ground(*p.T) for p in [xy, left, right]]) + lift
    for j in range(len(s) - 1):
        for k in range(5):
            quad = [
                [*(left[i] * (1 - f) + right[i] * f), z[i]]
                for i, f in [(j, k / 5), (j, (k + 1) / 5), (j + 1, (k + 1) / 5), (j + 1, k / 5)]
            ]
            timber.add(quad, [[0, 1, 2], [0, 2, 3]], [0xB88A5F, 0xC19771, 0xB48B68, 0xC89E76][(j + 3 * k) % 4])
    edges = [(left, z), (right, z)]
    if lookout:
        edges.append((np.array([left[-1], right[-1]]), z[[-1, -1]]))
        yaw = np.arctan2(*side[-1, ::-1])
        for sign in [-1, 1]:
            p = xy[-3] + sign * side[-3] * 2.8
            timber.box(*p, z[-3], z[-3] + 0.45, 0.46, 2.4, yaw, 0x584737)
            timber.box(*p, z[-3] + 0.45, z[-3] + 0.52, 0.62, 2.5, yaw, 0xD3A675)
    for edge, h in edges:
        for dz, w in [(0, 0.23), (0.56, 0.045), (1.12, 0.11)]:
            timber.ribbon(edge, h + dz, w, w, 0x674D38)
        for p, top in zip(edge[::2], h[::2]):
            timber.box(*p, float(ground(*p)) - 0.25, top + 1.12, 0.15, 0.15, 0, 0x795A40)
    return g.Polygon(np.vstack([left, right[::-1]])).buffer(0)


def trails(site, streets, blocked, road, beds, ground, drape, mesh, timber, stats):
    routes = network(site, streets, blocked)
    water = g.union_all(Index(beds).near(site, 10))
    roads = g.union_all(Index(road).near(site, 5))
    banks = water.buffer(18).difference(roads.buffer(2))
    paths, bridges = [], []
    for line, w in routes:
        paths.append(line.buffer(w / 2))
        for part in g.get_parts(line.intersection(banks)):
            if part.length < 5 or part.distance(water) > w / 2:
                continue
            lookout = g.Point(part.coords[-1]).distance(g.Point(-1640, 3610)) < 1
            bridges.append(deck(part, w, ground, timber, lookout))
    gravel = g.union_all(paths).intersection(site).difference(roads).difference(water)
    drape.draw(mesh, parts(gravel), "Park trails", 0.15, 0xDCC397)
    stats["queenAnne"] = dict(
        trailKm=round(g.union_all([p for p, _ in routes]).length / 1000, 2), bridges=len(bridges), islands=len(ISLANDS)
    )
    return paths + bridges, routes


def amenities(routes, site, blocked, ground, timber, stats):
    """Small clearings attached to dry paths. Timber floors step above sloping ground."""
    sites = [
        ("pavilion", (-1840, 3400)),
        ("play", (-1540, 2960)),
        ("picnic", (-1610, 3280)),
        ("picnic", (-1810, 3030)),
        ("pavilion", (-1588, 2670)),
        ("play", (-1260, 3480)),
        ("bench", (-1780, 3820)),
        ("bench", (-1870, 2830)),
        ("bench", (-1530, 3620)),
        ("bench", (-1650, 3470)),
        ("bench", (-2190, 3760)),
        ("bench", (-1400, 2540)),
    ]
    pads, placed = [], []
    paths = g.union_all([p.buffer(w / 2) for p, w in routes])
    for kind, anchor in sites:
        line, w = min(routes, key=lambda r: r[0].distance(g.Point(anchor)))
        radius = {"play": 8, "pavilion": 6, "picnic": 5, "bench": 2.2}[kind]
        for offset in [0, 9, -9, 18, -18, 32, -32]:
            s = np.clip(line.project(g.Point(anchor)) + offset, 1, line.length - 1)
            p, q = [np.array(line.interpolate(s + i).coords[0]) for i in (0, 1)]
            a = (q - p) / np.linalg.norm(q - p)
            b = a[::-1] * [-1, 1]
            for sign in (1, -1):
                mid = p + sign * b * (radius + w / 2 - 0.6)
                pad = g.Point(mid).buffer(radius, quad_segs=8)
                if (
                    not site.covers(pad)
                    or any(pad.distance(other) < 4 for other in pads)
                    or not blocked.clear([pad], 0.5)[0]
                    or paths.distance(g.Point(mid)) < radius - 1
                ):
                    continue
                heights = ground(*g.get_coordinates(pad).T)
                if np.ptp(heights) > 0.85:
                    continue
                z = max(float(ground(*mid)), float(heights.max())) + 0.12
                yaw = np.arctan2(a[1], a[0])

                def box(x, y, h, dx, dy, dz, color):
                    timber.box(*(mid + x * a + y * b), z + h, z + h + dz, dx, dy, yaw, color)

                def rod(start, end, r, color):
                    def pt(x, y, h):
                        return [*(mid + x * a + y * b), z + h]

                    timber.rod(pt(*start), pt(*end), r, r, color, 9)

                # Level the deck above the high edge. A short flared approach
                # meets the draped walk even when the bank falls away.
                timber.rod([*mid, z - 1.1], [*mid, z], radius, radius, 0xCCA778 if kind == "play" else 0xB68B61, 32)
                entry = mid - sign * b * (radius - 0.4)
                start = p - sign * b * 0.25
                timber.ribbon(
                    np.array([start, entry]), np.array([float(ground(*start)) + 0.16, z + 0.015]), 2.1, 0.12, 0xC09669
                )
                if kind != "play":
                    for v in np.arange(-radius + 0.15, radius, 0.24):
                        length = 2 * np.sqrt(max(0, (radius - 0.1) ** 2 - v * v))
                        if length > 0.1:
                            box(0, v, 0.002, length, 0.216, 0.014, 0xC59B72 if int(v * 10) % 3 else 0xB78960)
                if kind in ("picnic", "pavilion"):
                    for x in [-1.85, 1.85]:
                        for y in [-0.85, 0, 0.85]:
                            for dx in [-0.83, 0.83]:
                                box(x + dx, y, 0, 0.12, 0.18, 0.40 if y else 0.71, 0x534637)
                            box(x, y, 0.40 if y else 0.71, 2.4, 0.4 if y else 0.84, 0.09, 0xD8AE78)
                    if kind == "pavilion":
                        for x in [-3, 3]:
                            for y in [-2.5, 2.5]:
                                box(x, y, 0, 0.22, 0.22, 3.3, 0x795238)
                        for y in [-3.5, 3.5]:
                            roof = [
                                [*(mid + x * a + v * b), z + h]
                                for x, v, h in [(-4, y, 3.1), (4, y, 3.1), (4, 0, 4.55), (-4, 0, 4.55)]
                            ]
                            timber.add(roof, [[0, 1, 2], [0, 2, 3]], 0x486860)
                        for x in np.linspace(-4, 4, 9):
                            for y in [-3.5, 3.5]:
                                rod((x, y, 3.1), (x, 0, 4.55), 0.085, 0x674935)
                elif kind == "play":
                    # A low wood curb leaves the trail entrance open. Two
                    # caregiver benches face the swings across the play surface.
                    angle = np.linspace(0.21, 2 * np.pi - 0.21, 36)
                    edge = mid + 7.85 * (np.sin(angle)[:, None] * a - sign * np.cos(angle)[:, None] * b)
                    timber.ribbon(edge, np.full(len(edge), z + 0.14), 0.16, 0.14, 0x875F43)
                    for x in [-2.8, 2.8]:
                        for foot in [-0.85, 0.85]:
                            box(x + foot, -5.3, 0, 0.15, 0.5, 0.43, 0x514B40)
                        box(x, -5.3, 0.43, 2.35, 0.57, 0.08, 0xB47D51)
                        box(x, -5.56, 0.53, 2.35, 0.09, 0.4, 0x95653E)
                    for x in [-4, 0]:
                        for y in [-1.5, 1.5]:
                            rod((x, y, 0), (x, 0, 3.2), 0.13, 0x895637)
                    rod((-4, 0, 3.2), (0, 0, 3.2), 0.14, 0xB07642)
                    for x in [-3, -1]:
                        for dx in [-0.28, 0.28]:
                            rod((x + dx, 0, 0.55), (x + dx, 0, 3.15), 0.024, 0x49483C)
                        box(x, 0, 0.5, 0.66, 0.32, 0.08, 0x385657)
                    for i in range(9):
                        x, y = 2.7 + 1.1 * np.sin(i * 0.76), i - 4
                        rod((x, y, 0), (x, y, 0.32 + 0.15 * np.cos(i)), 0.34, 0xA96B3E)
                    # Cedar climbing platform with steps and a low slide.
                    for x in [-1.7, -0.3]:
                        for y in [3.2, 4.6]:
                            box(x, y, 0, 0.15, 0.15, 2.35, 0x855A39)
                    box(-1, 3.9, 1.1, 1.75, 1.7, 0.18, 0xA96B3E)
                    for x in [-1.7, -0.3]:
                        for y in [3.2, 4.6]:
                            box(x, y, 2.35, 0.14, 0.14, 0.91, 0x805334)
                    roof = [[*(mid + x * a + y * b), z + 3.24] for x, y in [(-2, 2.9), (0, 2.9), (0, 4.9), (-2, 4.9)]]
                    timber.add(
                        roof + [[*(mid - a + 3.9 * b), z + 4.03]], [[i, (i + 1) % 4, 4] for i in range(4)], 0x58786D
                    )
                    for h in [0.3, 0.58, 0.86]:
                        box(-1, 4.7, h, 1.3, 0.16, 0.09, 0xBB8551)
                    for y in [3.2, 4.6]:
                        box(-1, y, 2.17, 1.5, 0.12, 0.12, 0x6C4B35)
                    slide = np.array([mid - 0.15 * a + 3.9 * b, mid + 2.5 * a + 3.9 * b])
                    timber.ribbon(slide, np.array([z + 1.28, z + 0.22]), 0.95, 0.09, 0x819B99)
                    for side in [-0.47, 0.47]:
                        timber.ribbon(slide + side * b, np.array([z + 1.43, z + 0.37]), 0.08, 0.21, 0xC18647)
                else:
                    for x in [-0.85, 0.85]:
                        box(x, 0, 0, 0.12, 0.48, 0.44, 0x4E453C)
                    for y in [-0.21, 0, 0.21]:
                        box(0, y, 0.44, 2.3, 0.19, 0.075, 0xE0AE76)
                    box(0, sign * 0.29, 0.53, 2.3, 0.09, 0.39, 0xA47850)
                pads.append(pad)
                placed.append(dict(kind=kind, xy=mid.round(2).tolist(), z=round(z, 2)))
                break
            else:
                continue
            break
    stats["queenAnne"]["amenities"] = placed
    return pads


def inside_crowns(site, xy, radius):
    """Keep the full overhead tree card within the restoration footprint."""
    return g.contains_xy(site, *xy.T) & (g.distance(g.points(xy), site.boundary) > 1.22 * radius)


def plant(site, beds, blocked, ground, emit, timber, mesh, stats, drape):
    """Mixed-age Douglas fir, western redcedar, bigleaf maple and red alder stands."""
    from model3d.future_trees import crowns
    from model3d.future_glb import rgb

    rng = np.random.default_rng(1903)
    wet = Index(beds).near(site, 5)
    shoreline = g.union_all(wet).boundary
    bank = cKDTree(g.get_coordinates(shoreline.segmentize(2)))
    xy = rng.uniform(site.bounds[:2], site.bounds[2:], (69000, 2))
    xy = xy[g.contains_xy(site, *xy.T)]
    dist = bank.query(xy)[0]
    f = habitat(xy)
    # A few spreading specimen maples punctuate the clearings. Concentrate
    # shorter alders near water, with gaps for views from paths.
    riparian = np.clip(1 - dist / 33, 0, 1) * (0.5 + 0.5 * np.cos(xy[:, 1] / 28 + xy[:, 0] / 35))
    # Secondary groves break up large lawns while preserving long views.
    satellite = np.clip(np.sin(xy[:, 0] / 47 + xy[:, 1] / 77) + np.cos(xy[:, 1] / 42 - xy[:, 0] / 35) - 1.52, 0, 1)
    density = np.maximum(0.012 + 0.67 * f**1.6 + 0.68 * satellite, 0.65 * riparian)
    keep = rng.random(len(xy)) < density
    xy, dist, f = xy[keep], dist[keep], f[keep]
    evergreen = rng.random(len(xy)) < (0.12 + 0.51 * f) * np.clip(dist / 34, 0, 1)
    species = np.where(evergreen, rng.integers(0, 2, len(xy)), np.where(dist < 32, 3, 2))
    heights = np.array([36, 27, 20, 15])[species] * rng.uniform(0.45, 1.15, len(xy))
    radius = heights * np.array([0.235, 0.285, 0.52, 0.39])[species] * rng.uniform(0.87, 1.1, len(xy))
    colors = np.array([rgb(c) for c in [0x66856B, 0x527165, 0x9DAC62, 0x83A46C]])[species].astype(float)
    colors = np.clip(colors + rng.normal(0, 14, (len(xy), 1)), 0, 148)
    ok = blocked.clear(g.points(xy), 1.22 * radius + 0.4)
    ok &= g.contains_xy(site.buffer(-6), *xy.T) & inside_crowns(site, xy, radius)
    # Avoid coincident trunks while allowing the canopy to close.
    pairs = cKDTree(xy).query_pairs(4, output_type="ndarray")
    ok[pairs[ok[pairs].all(1), 1]] = False
    xy = xy[ok]
    crowns(
        xy,
        ground(*xy.T),
        heights[ok],
        radius[ok],
        rng.uniform(0, np.pi, len(xy)),
        ~evergreen[ok],
        colors[ok],
        emit,
        "Planting",
    )
    stats["queenAnne"]["trees"] = dict(
        zip(
            ["Douglas fir", "western redcedar", "bigleaf maple", "red alder"],
            np.bincount(species[ok], minlength=4).tolist(),
        )
    )
    stats["planted"] += len(xy)

    # Alder and willow thickets on the islands and sheltered banks. Their
    # small crowns fit close to the water where a mature tree would overhang.
    shore = g.get_coordinates(shoreline.segmentize(2))
    shore = shore[g.contains_xy(site, *shore.T)]
    island = g.union_all([g.Polygon(curve(p, True)) for p in ISLANDS])
    thicket = np.repeat(shore, 4, axis=0) + rng.normal(0, 8, (len(shore) * 4, 2))
    x, y = thicket.T
    on_island = g.contains_xy(island, x, y)
    keep = g.contains_xy(site, x, y) & (on_island | (np.sin(x / 27 + y / 48) + np.cos(y / 17 - x / 31) > 0.35))
    h = rng.uniform(1.5, 6.8, len(x)) * np.where(on_island, 1.55, 1)
    r = h * rng.uniform(0.42, 0.64, len(x))
    keep &= blocked.clear(g.points(thicket), 1.23 * r + 0.2) & inside_crowns(site, thicket, r)
    q = thicket[keep]
    colors = rng.uniform([84, 110, 48], [146, 148, 109], (len(q), 3))
    crowns(
        q,
        ground(*q.T),
        h[keep],
        r[keep],
        rng.uniform(0, np.pi, len(q)),
        np.ones(len(q), bool),
        colors,
        emit,
        "Planting",
    )
    stats["queenAnne"]["bankThickets"] = len(q)
    stats["bankShrubs"] += len(q)

    # Low evergreen planting wraps part of each clearing. Leave the approach
    # and the long view across the meadow open.
    garden_rng = np.random.default_rng(2080)
    shrubs = []
    for place in stats["queenAnne"]["amenities"]:
        if place["kind"] == "bench":
            continue
        radius = {"pavilion": 6, "picnic": 5, "play": 8}[place["kind"]]
        a = garden_rng.normal(garden_rng.uniform(0, 2 * np.pi), 0.84, 95)
        d = radius + garden_rng.uniform(1.6, 5, len(a))
        shrubs.extend(place["xy"] + np.c_[np.cos(a) * d, np.sin(a) * d])
    if shrubs:
        q = np.array(shrubs)
        h = garden_rng.uniform(0.65, 2.45, len(q))
        r = h * 0.56
        keep = blocked.clear(g.points(q), 1.23 * r + 0.16) & inside_crowns(site, q, r)
        q, h, r = q[keep], h[keep], r[keep]
        colors = garden_rng.uniform([78, 103, 58], [141, 147, 108], (len(q), 3))
        crowns(
            q, ground(*q.T), h, r, garden_rng.uniform(0, np.pi, len(q)), np.ones(len(q), bool), colors, emit, "Planting"
        )
        stats["queenAnne"]["gardenShrubs"] = len(q)

    # Lobed patches of emergent plants extend into the shallows. Vary the
    # fringe width along each bank and leave long stretches of open water.
    x, y = shore.T
    width = 1 + 5 * np.sin(x / 19 + y / 47) + 4 * np.cos(y / 29 - x / 37) + 2 * np.sin(x / 6 + y / 8)
    patches = g.union_all(g.buffer(g.points(shore[width > 1]), width[width > 1], quad_segs=3))
    fringe = patches.intersection(g.union_all(wet)).simplify(0.45).intersection(site)

    def marsh(q):
        x, y = q.T
        f = (0.5 + 0.3 * np.sin(x / 11 + y / 7) + 0.2 * np.cos(y / 5 - x / 8))[:, None]
        return [87, 119, 73] + f * [68, 42, 12]

    drape.draw(mesh, parts(fringe, 3), "Reed banks", 0.19, marsh)

    # Sparse groups of glacial stones and fallen trunks along woodland edges.
    samples = xy[::45]
    for j, p in enumerate(samples):
        if not blocked.clear([g.Point(p)], 5)[0]:
            continue
        z = float(ground(*p))
        if j % 4 == 0:
            a = rng.uniform(0, 2 * np.pi)
            q = p + 4 * np.array([np.cos(a), np.sin(a)])
            timber.rod([*p, z + 0.24], [*q, float(ground(*q)) + 0.18], 0.32, 0.18, 0x66513B, 8)
        else:
            for _ in range(3):
                q = p + rng.normal(0, 0.8, 2)
                h = float(ground(*q))
                r = rng.uniform(0.36, 1.55)
                timber.rod(
                    [*q, h - 0.36],
                    [*(q + [0.16, 0.12]), h + 0.49 * r],
                    r,
                    0.52 * r,
                    int(rng.choice([0x878981, 0x777D74, 0x999787])),
                    7,
                )

    # Batch sedge tussocks and drifts of camas, yarrow and woolly sunflower.
    # Tiny flower heads are grouped into clumps at fly-through scale.
    edge = shore
    edge = edge[np.sin(edge[:, 0] / 18) + np.cos(edge[:, 1] / 23) > 0.05]
    reeds = np.repeat(edge, 5, axis=0) + rng.normal(0, 2.1, (len(edge) * 5, 2))
    reeds = reeds[g.contains_xy(fringe, *reeds.T) | ~g.contains_xy(g.union_all(wet).buffer(-1), *reeds.T)]
    # Scatter can move the base past the parcel, and blades lean up to 0.57 m.
    reeds = reeds[g.contains_xy(site.buffer(-0.8), *reeds.T)]
    centers = rng.uniform(site.bounds[:2], site.bounds[2:], (650, 2))
    centers = centers[g.contains_xy(site.buffer(-30), *centers.T) & (habitat(centers) < 0.24)]
    flowers = np.repeat(centers, 75, axis=0) + rng.normal(0, [7, 3], (len(centers) * 75, 2))
    flowers = flowers[g.contains_xy(site.buffer(-0.5), *flowers.T) & blocked.clear(g.points(flowers), 0.35)]
    for points, flower in [(reeds, False), (flowers, True)]:
        z = ground(*points.T)
        h = rng.uniform(0.42, 0.85, len(z)) if flower else rng.uniform(0.66, 1.65, len(z))
        palette = [0xB5A4DC, 0xE4DDB3, 0xF1C553] if flower else [0xA4A453, 0x839153, 0xB7AC68]
        color = np.array([rgb(c) for c in palette])[np.floor(points[:, 0] / 17 + points[:, 1] / 23).astype(int) % 3]
        for k in range(3):
            a = rng.uniform(0, 2 * np.pi, len(z))
            u = np.c_[np.cos(a), np.sin(a)]
            v = u[:, ::-1] * [-1, 1]
            base = np.c_[points, z + (0.0 if flower else 0.02)]
            top = np.c_[points + u * h[:, None] * 0.34, z + h * (0.8 + k * 0.1)]
            side = np.c_[v * (0.13 if flower else 0.19), np.zeros(len(z))]
            if flower:
                # Narrow stems with small clusters of petals at the tips.
                top[:, 2] -= 0.13
                verts = np.stack([base, top - side * 0.25, top + side * 0.25], axis=1)
                heads = np.stack([top - side * 0.65, top + side * 0.65, top + [0, 0, 0.16]], axis=1)
                mesh.add(
                    "Meadow flowers",
                    heads.reshape(-1, 3),
                    np.arange(3 * len(z)).reshape(-1, 3),
                    np.repeat(color, 3, axis=0),
                )
            else:
                verts = np.stack([base - side, base + side, top], axis=1)
            colors = np.stack([np.tile(rgb(0x687C43), (len(z), 1)), color, color], axis=1)
            if flower:
                colors[:] = rgb(0x729048)
            mesh.add(
                "Meadow flowers" if flower else "Sedges",
                verts.reshape(-1, 3),
                np.arange(3 * len(z)).reshape(-1, 3),
                colors.reshape(-1, 3),
            )
    stats["queenAnne"].update(flowerClumps=len(flowers), sedges=len(reeds))
