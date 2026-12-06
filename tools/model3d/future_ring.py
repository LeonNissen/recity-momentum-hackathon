"""Optional Seattle transport and civic architecture fitted to the exported proposal.

The analytical stop and shelter coordinates are search anchors. The rendered
structures can move or shrink to fit. Underground links are diagram-only.
All geometry uses local east, north and elevation in metres.
"""

import json
import sys
from pathlib import Path

import numpy as np
import shapely as g

from model3d import ring_clearance as rc, ring_rail as rail

from model3d.future_glb import rgb

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import citybench  # noqa: E402
import heritage  # noqa: E402
import rehousing  # noqa: E402

ZONES = ("flood_river", "flood_coast", "liquefaction", "landslide", "wildfire")
WET = ("flood_river", "flood_coast", "liquefaction")
TOUCHED = citybench.TOUCHED

# Metro lines as chains of transit-stop ids. The trunk runs north to south on the east side of downtown; the loop
# and the rungs tie the districts together so that no trip has to run through one centre.
LINES = {
    "Trunk": "T24 T14 T20 T21 T19 T15 T09 T06 T11 T03 T01 T13 T04 T10 T17 T07 T05",
    "Downtown loop": "T03 T08 T18 T01",
    "Seattle Center rung": "T08 T12 T02",
    "Lake rung": "T06 T22 T16 T23 T11",
}
# Where each chain stop sat when the lines were drawn. The siting is re-run (the stop ids are renumbered and
# some move), so every chain stop is snapped to the nearest stop of the current plan instead of trusting its id.
ANCHORS = {
    "T01": (-122.32045, 47.60577),
    "T02": (-122.34291, 47.61655),
    "T03": (-122.32135, 47.61835),
    "T04": (-122.30518, 47.57882),
    "T05": (-122.28002, 47.52851),
    "T06": (-122.31416, 47.66146),
    "T07": (-122.28182, 47.5375),
    "T08": (-122.33033, 47.61385),
    "T09": (-122.31506, 47.66865),
    "T10": (-122.2908, 47.55636),
    "T11": (-122.31596, 47.62643),
    "T12": (-122.33392, 47.62104),
    "T13": (-122.30248, 47.5905),
    "T14": (-122.32674, 47.71357),
    "T15": (-122.32045, 47.68213),
    "T16": (-122.30428, 47.64529),
    "T17": (-122.28631, 47.54738),
    "T18": (-122.33392, 47.59948),
    "T19": (-122.32764, 47.68841),
    "T20": (-122.32853, 47.70279),
    "T21": (-122.32853, 47.6956),
    "T22": (-122.30697, 47.65608),
    "T23": (-122.30697, 47.63721),
    "T24": (-122.32404, 47.72075),
}


def _chain(chain, stops):
    """The ids of the current stops nearest to each anchor of a line, without repeats in a row."""
    ids = list(stops)
    xy = np.array([stops[i] for i in ids]) * [np.cos(np.radians(47.6)), 1.0]
    out = []
    for name in chain.split():
        near = ids[int(np.argmin(((xy - np.array(ANCHORS[name]) * [np.cos(np.radians(47.6)), 1.0]) ** 2).sum(1)))]
        if not out or out[-1] != near:
            out.append(near)
    return out


# Where the metro goes up on a viaduct if the ground allows it (open corridors). Everything else, the dense hills and
# downtown, stays bored. A sky stretch is dropped where it would cross a historic district or a landslide cell.
SKY_CHAINS = ["T24 T14 T20 T21 T19 T15 T09 T06", "T13 T04 T10 T17 T07 T05", "T06 T22 T16 T23 T11"]
CABLE = [(-122.35369, 47.63721), (-122.3493, 47.6205), (-122.35458, 47.61745)]  # Flair F16, F06, F17
# The 1962 line (Westlake, Seattle Center) closed into a loop through South Lake Union.
MONORAIL = [
    (-122.3375, 47.6113),
    (-122.3425, 47.6163),
    (-122.3510, 47.6215),
    (-122.3475, 47.6265),
    (-122.3339, 47.6210),
]
VALLEY = (-122.37, 47.5, -122.30, 47.6)  # the bbox of the Flair sites F02 and F12

COLOR = dict(
    rail=0x6CC3FF,
    tunnel=0x9ADCFF,
    deck=0x7B8E97,
    pier=0xB9C2C6,
    glass=0x235368,
    timber=0xD6A66B,
    pv=0x24475E,
    iso=0xFF8041,
    warm=0xFFC478,
    white=0xF2F5F7,
    green=0x7FD6A6,
    marsh=0x52A794,
    freight=0xFF8A5C,
    plinth=0x8A6A4A,
)


class Mesh:
    """Indexed triangles with one sRGB colour per vertex."""

    def __init__(self):
        self.v, self.f, self.c, self.n = [], [], [], 0

    def add(self, verts, faces, color):
        verts = np.asarray(verts, float).reshape(-1, 3)
        self.v.append(verts)
        self.f.append(np.asarray(faces, int).reshape(-1, 3) + self.n)
        self.c.append(np.broadcast_to(rgb(color), verts.shape))
        self.n += len(verts)

    def box(self, cx, cy, z0, z1, w, d, yaw, color):
        c, s = np.cos(yaw), np.sin(yaw)
        local = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]]) * [w / 2, d / 2]
        xy = np.c_[cx + local[:, 0] * c - local[:, 1] * s, cy + local[:, 0] * s + local[:, 1] * c]
        v = np.vstack([np.c_[xy, np.full(4, z0)], np.c_[xy, np.full(4, z1)]])
        quads = [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7], [4, 5, 6, 7], [3, 2, 1, 0]]
        self.add(v, [t for q in quads for t in ([q[0], q[1], q[2]], [q[0], q[2], q[3]])], color)

    def rod(self, a, b, r0, r1, color, n=6):
        a, b = np.asarray(a, float), np.asarray(b, float)
        axis = b - a
        axis /= np.linalg.norm(axis)
        u = np.cross(axis, [1, 0, 0] if abs(axis[2]) > 0.8 else [0, 0, 1])
        u /= np.linalg.norm(u)
        w = np.cross(axis, u)
        t = np.arange(n)[:, None] * 2 * np.pi / n
        ring = u * np.cos(t) + w * np.sin(t)
        v = np.vstack([a + r0 * ring, b + r1 * ring, a[None], b[None]])
        faces = []
        for i in range(n):
            j = (i + 1) % n
            faces += [[i, j, i + n], [j, j + n, i + n], [2 * n, j, i], [2 * n + 1, i + n, j + n]]
        self.add(v, faces, color)

    def ribbon(self, xy, top, width, thick, color):
        """A rectangular beam along a polyline: top height per point, constant width and thickness."""
        xy, top = np.asarray(xy, float), np.asarray(top, float)
        if len(xy) < 2:
            return
        tangent = np.gradient(xy, axis=0)
        if np.allclose(xy[0], xy[-1], atol=0.001, rtol=0):
            tangent[0] = tangent[-1] = xy[1] - xy[-2]
        tangent /= np.maximum(np.linalg.norm(tangent, axis=1, keepdims=True), 1e-9)
        normal = np.c_[-tangent[:, 1], tangent[:, 0]] * width / 2
        left, right = xy + normal, xy - normal
        v = np.concatenate(
            [np.c_[left, top], np.c_[right, top], np.c_[right, top - thick], np.c_[left, top - thick]], axis=0
        )
        n = len(xy)
        faces = []
        for i in range(n - 1):
            for k in range(4):
                a, b = k * n + i, ((k + 1) % 4) * n + i
                faces += [[a, b, b + 1], [a, b + 1, a + 1]]
        faces += [[0, n, 2 * n], [0, 2 * n, 3 * n], [n - 1, 4 * n - 1, 3 * n - 1], [n - 1, 3 * n - 1, 2 * n - 1]]
        self.add(v, faces, color)

    def emit(self, emit, name):
        if self.n:
            emit(name, np.vstack(self.v), np.vstack(self.f), np.vstack(self.c).astype("u1"))


class Zones:
    """Zone shares and the heritage mask of the 100 m grid at any local point."""

    def __init__(self, inputs, project, root=ROOT):
        self.project = project
        self.inside = inputs["inside"]
        self.transform = inputs["profile"]["transform"]
        self.index = -np.ones(self.inside.shape, int)
        self.index[self.inside] = np.arange(self.inside.sum())
        self.shares = inputs["shares"]
        self.held = heritage.kept_cells(inputs, root)
        if self.held is None:
            raise ValueError("Seattle heritage mask missing")

    def _cells(self, xy):
        lon, lat = self.project.inverse(np.atleast_2d(xy))
        col, row = ~self.transform @ (lon, lat)
        r, c = np.floor(row).astype(int), np.floor(col).astype(int)
        ok = (r >= 0) & (c >= 0) & (r < self.index.shape[0]) & (c < self.index.shape[1])
        return np.where(
            ok, self.index[np.clip(r, 0, self.index.shape[0] - 1), np.clip(c, 0, self.index.shape[1] - 1)], -1
        )

    def at(self, xy):
        i = self._cells(xy)
        out = {}
        for z in ZONES:
            share = np.zeros(len(i))
            share[i >= 0] = self.shares[z][i[i >= 0]]
            out[z] = share
        return out

    def heritage(self, xy):
        """True where a point lies in a cell the solver holds for a historic district."""
        i = self._cells(xy)
        return (i >= 0) & self.held[np.clip(i, 0, len(self.held) - 1)]

    def wet(self, xy):
        s = self.at(xy)
        return np.maximum.reduce([s[z] for z in WET]) > TOUCHED

    def clear(self, xy):
        s = self.at(xy)
        return np.maximum.reduce([s[z] for z in ZONES]) <= TOUCHED

    def cell(self, row, col):
        i = self.index[row, col]
        return {z: float(self.shares[z][i]) if i >= 0 else 0.0 for z in ZONES}


def _resample(xy, step):
    xy = np.asarray(xy, float)
    seg = np.linalg.norm(np.diff(xy, axis=0), axis=1)
    s = np.r_[0, np.cumsum(seg)]
    t = np.linspace(0, s[-1], max(2, int(s[-1] / step) + 1))
    return np.c_[np.interp(t, s, xy[:, 0]), np.interp(t, s, xy[:, 1])], t


def _runs(flag):
    """Index ranges of consecutive True values."""
    edges = np.flatnonzero(np.diff(np.r_[0, flag.astype(int), 0]))
    return list(zip(edges[::2], edges[1::2]))


def frame(yaw):
    return np.array([np.cos(yaw), np.sin(yaw)]), np.array([-np.sin(yaw), np.cos(yaw)])


def pavilion(mesh, glow, p, yaw, low, z, scale, hall=False):
    """Cedar fins, recessed glass, a continuous eave and raised solar banks."""
    a, b = frame(yaw)
    w, d = np.array([29, 19] if hall else [14, 8]) * scale
    h = z + (8 if hall else 4.5)
    mesh.box(*p, low, z + 0.25, w, d, yaw, 0xCAC4B7)
    mesh.box(*p, z + 0.25, h, w * 0.86, d * 0.79, yaw, COLOR["glass"])
    if hall:
        mesh.box(*p, z + 4, z + 4.3, w * 0.92, d * 0.86, yaw, COLOR["timber"])
    for sign in (-1, 1):
        for t in np.linspace(-0.42, 0.42, max(3, int(w / 2.3))):
            mesh.box(*(p + a * t * w + sign * b * d * 0.4), z + 0.25, h, 0.19, 0.27, yaw, COLOR["timber"])
        glow.box(*(p + sign * b * d * 0.44), h - 0.09, h, w * 0.90, 0.08, yaw, COLOR["warm"])
    mesh.box(*p, h, h + 0.43, w, d, yaw, COLOR["timber"])
    for sign in (-1, 1):
        mesh.box(*(p + sign * b * d * 0.24), h + 0.43, h + 0.57, w * 0.92, d * 0.4, yaw, COLOR["pv"])


def commons(mesh, glow, hub, yaw, low, z, scale):
    """A continuous barrel vault with arched glulam ribs and a lantern tower."""
    a, b = frame(yaw)
    p = hub - 16 * scale * b
    tower = hub + 21 * scale * b
    height = 45 + 35 * scale
    # Broad stone steps on the plaza ends and a clear central aisle under
    # the vault. All furniture stays inside the reserved plot.
    for i in range(5):
        mesh.box(*hub, low, z + 0.6 - (4 - i) * 0.16, (99 - i * 1.6) * scale, 75 * scale, yaw, 0xC4B9A3)
    for sign in (-1, 1):
        for u in (23, 37):
            centre = tower + a * sign * u * scale
            mesh.box(*centre, z + 0.6, z + 1.12, 8 * scale, 10 * scale, yaw, COLOR["timber"])
            mesh.box(*centre, z + 1.12, z + 1.45, 7 * scale, 9 * scale, yaw, COLOR["green"])
            for v in (-3, 0, 3):
                plant = centre + b * v * scale
                mesh.rod([*plant, z + 1.4], [*plant, z + 2.1 + 0.14 * v], 2.8 * scale, 1.7 * scale, COLOR["marsh"], 9)
            seat = centre - b * 6 * scale
            mesh.box(*seat, z + 0.6, z + 1.04, 7 * scale, 1.6 * scale, yaw, COLOR["timber"])
        entry = tower + a * sign * 13.1 * scale
        mesh.box(*entry, z + 0.6, z + 3.7, 0.16, 9 * scale, yaw, rail.STEEL)
        mesh.box(*(entry + a * sign * 2 * scale), z + 3.7, z + 4, 5 * scale, 12 * scale, yaw, COLOR["timber"])
        glow.box(*entry, z + 3.52, z + 3.69, 0.20, 8.5 * scale, yaw, COLOR["warm"])
        for u in (-29, -10, 10, 29):
            seat = p + (a * u + b * sign * 11) * scale
            mesh.box(*seat, z + 0.6, z + 1.06, 7 * scale, 1.6 * scale, yaw, COLOR["timber"])
    mesh.box(*tower, z + 0.6, z + height, 26 * scale, 26 * scale, yaw, COLOR["glass"])
    for sign in (-1, 1):
        for t in np.linspace(-13, 13, 7):
            for u, v in [(a, b), (b, a)]:
                xy = tower + scale * (t * u + sign * 13 * v)
                mesh.box(*xy, z + 0.6, z + height, 0.38, 0.38, yaw, COLOR["timber"])
    for h in np.arange(4, height, 4):
        mesh.box(*tower, z + h, z + h + 0.25, 27 * scale, 27 * scale, yaw, COLOR["timber"])
    glow.box(*tower, z + height, z + height + 0.6, 27 * scale, 27 * scale, yaw, COLOR["warm"])
    mesh.box(*tower, z + height + 0.6, z + height + 1, 30 * scale, 30 * scale, yaw, COLOR["pv"])
    angle = np.linspace(0, np.pi, 21)
    arch = np.c_[p + 18 * scale * np.cos(angle)[:, None] * b, z + 0.6 + (8 + 8 * scale) * np.sin(angle)]
    from model3d.future_glb import triangles

    faces = np.arange(len(arch) - 1)[:, None] + [0, 1, len(arch) + 1, len(arch)]
    span = np.r_[45 * scale * a, 0]
    mesh.add(np.vstack([arch - span, arch + span]), triangles(faces), COLOR["glass"])
    for u in np.linspace(-1, 1, 13):
        for left, right in zip(arch, arch[1:]):
            mesh.rod(left + u * span, right + u * span, 0.19, 0.19, COLOR["timber"])
    for pt in arch[4:-4:4]:
        glow.rod(pt - span, pt + span, 0.045, 0.045, COLOR["warm"])


def build(project, surface, cells, emit, space, root=ROOT):
    """Emit the layer through `emit(name, vertices, faces, colors)`. Return the info block for the viewer."""
    inputs = rehousing.city_inputs("seattle", root)
    zones = Zones(inputs, project, root)
    rng = np.random.default_rng(2080)
    ground = surface.ground
    stops = {
        f["id"]: np.array(f["geometry"]["coordinates"])
        for f in json.loads((root / "data/siting/seattle-stops.geojson").read_text())["features"]
    }
    shelters = json.loads((root / "data/siting/seattle-shelters.geojson").read_text())["features"]

    def local(lonlat):
        return project(*np.asarray(lonlat, float).reshape(-1, 2).T)

    layers = {
        name: Mesh()
        for name in [
            "Ring lights",
            "Ring metro viaduct",
            "Ring stations",
            "Ring station walks",
            "Ring monorail",
            "Ring cable car",
            "Ring resilience halls",
            "Ring Powerhouse and Commons",
            "Ring Pump Grove",
            "Ring Heron Line",
            "Ring Freight Gate",
        ]
    }
    stats = {}
    lines = []  # polylines for the viewer's screen-width overlay, which stays visible from the whole-city view

    def trace(kind, xy, z, **extra):
        lines.append(dict(kind=kind, pts=np.c_[xy, z].round(4).tolist(), **extra))

    glow = layers["Ring lights"]
    sk = layers["Ring stations"]
    station_xy = local([stops[k] for k in sorted(stops)])
    sites = dict(zip(sorted(stops), station_xy))
    deck_at = {}
    entrances = {}
    walks = {}
    sky_m = wet_m = 0.0
    sky_edges = {
        frozenset(pair) for chain in SKY_CHAINS for ids in [_chain(chain, stops)] for pair in zip(ids, ids[1:])
    }
    angles = np.deg2rad([0, 90, 32, -58, -20, 70])
    # Reserve space for the Commons before routing. Scale the pavilion and
    # tower together where a full-size lot is unavailable.
    anchor = local(next(f["geometry"]["coordinates"] for f in shelters if f["properties"]["id"] == "S01"))[0]
    for scale in (1, 0.75, 0.55, 0.4, 0.3, 0.22):
        lot = rc.fit(space, anchor, 100 * scale, 76 * scale, 295, ground, zones=zones, angles=angles)
        if lot:
            break
    if not lot:
        raise ValueError("No clear Commons site")
    hub, hub_yaw, base, z0, footprint = lot
    space.reserve([footprint], z0 + 90)
    commons(layers["Ring Powerhouse and Commons"], glow, hub, hub_yaw, base, z0, scale)
    stats.update(commonsScale=scale, commonsOffsetM=round(float(np.linalg.norm(hub - anchor))), skyBridges=0)

    # A transfer is a passenger connection. Its vertical leg follows the
    # actual lift. Only the underground portion is schematic.
    def below(p):
        return np.r_[p, float(ground(*p)) - 18]

    def link(kind, points):
        path = np.asarray(points)
        path = path[np.r_[True, np.linalg.norm(np.diff(path, axis=0), axis=1) > 0.001]]
        if len(path) > 1:
            trace(kind, path[:, :2], path[:, 2])

    def tunnel(path):
        path = np.asarray(path)
        link("tunnel", np.c_[path, ground(*path.T) - 18])

    def guideway(xy, mono):
        nonlocal sky_m, wet_m
        mesh = layers["Ring monorail" if mono else "Ring metro viaduct"]
        width = 3 if mono else 9
        platforms = []
        if not mono:
            xy, platforms = rail.fit_terminals(
                space, zones, xy, [(sid, p) for sid, p in sites.items() if sid not in deck_at], ground
            )
            if not platforms:
                return None
            # End the track inside each terminal, with room for all four
            # cars and a buffer beyond the cab. Continue underground from the lift.
            first, last = platforms[0][0], platforms[-1][0]
            d = rail.distances(xy)
            lo = np.searchsorted(d, d[first] - 43) - 1
            hi = np.searchsorted(d, d[last] + 43)
            xy = xy[lo : hi + 1]
        side = rc.normals(xy, mono)
        z = rc.profile(space, ground, xy, width, 16, loop=mono)
        rail.track(mesh, glow, xy, z, mono)
        travel = rail.distances(np.c_[xy, z])
        stops_m, names = [], []
        if not mono:
            d = rail.distances(xy)
            sky_m += d[-1]
            wet_m += np.diff(d)[zones.wet(xy[:-1])].sum()
            for index, sign, foot, sid, walk in platforms:
                i = index - lo
                if sid is None:
                    sid = f"X{len(deck_at) + 1:02d}"
                terminal = 0 if index == first else -1 if index == last else None
                left = 0 if terminal == 0 else np.searchsorted(d, d[i] - 39) - 1
                right = len(d) if terminal == -1 else np.searchsorted(d, d[i] + 39) + 1
                section = slice(left, right)
                rail.platform(sk, glow, xy[section], z[section], side[section], sign, i - left)
                if terminal is not None:
                    rail.headhouse(sk, glow, xy[terminal], z[terminal], side[terminal], sign, terminal)
                yaw = np.arctan2(-side[i, 0], side[i, 1])
                low = float(ground(*foot))
                path, levels = walk[:, :2], walk[:, 2]
                walks[sid] = walk.round(4).tolist()
                layers["Ring station walks"].ribbon(path, levels, 1.8, 0.28, rail.STONE)
                space.reserve([g.LineString(path).buffer(1)], float(max(levels)))
                rail.lift(sk, glow, foot, low, z[i], yaw, side[i] * sign, path[1] - foot)
                space.reserve([g.Point(foot).buffer(2.8)], z[i] + 6)
                entrances[sid] = foot
                deck_at[sid] = (xy[i], float(z[i]), float(yaw), int(sign))
                link("transfer", [np.r_[xy[i], z[i]], np.r_[foot, z[i] + 1.02], np.r_[foot, low], below(foot)])
                stops_m.append(float(travel[i]))
                names.append(sid)
        rail.supports(space, ground, mesh, xy, z, 2.7 if mono else 6.6, 1.8)
        trace("monorail" if mono else "sky", xy, z, stops=stops_m, stationIds=names)
        space.reserve(g.buffer(rc.segments(xy), width), np.maximum(z[:-1], z[1:]) + 7)
        if mono:
            return rail.distances(xy)[-1]
        return first, last, entrances[names[0]], entrances[names[-1]]

    # Route the north trunk and Lake rung together. Their shared stop used
    # to have two independently fitted buffers at different elevations.
    north, south, lake = [_chain(chain, stops) for chain in SKY_CHAINS]
    if north[-1] != lake[0]:
        raise ValueError("North and Lake routes must share a junction")
    for ids in (north + lake[1:], south):
        pts = np.array([sites[i] for i in ids])
        xy = rc.detour(space, ground, rc.steer(space, ground, rc.rounded(pts)), 9)
        clear = ~zones.heritage(xy) & (zones.at(xy)["landslide"] <= TOUCHED)
        cursor, origin = 0, pts[0]
        for a, b in _runs(clear):
            if b - a < 42:
                continue
            served = guideway(xy[a:b], False)
            if served is None:
                continue
            first, last, entry, exit_point = served
            tunnel([origin, *xy[cursor : a + first], entry])
            cursor, origin = a + last + 1, exit_point
        tunnel([origin, *xy[cursor:], pts[-1]])

    for chain in LINES.values():
        ids = _chain(chain, stops)
        bored = np.array([frozenset(pair) not in sky_edges for pair in zip(ids, ids[1:])])
        for start, end in _runs(bored):
            path = [sites[sid] for sid in ids[start : end + 1]]
            tunnel(path)
            # At an intermediate junction the tunnel meets the nearest
            # actual boarding point, even when the fitted route moved.
            for sid in (ids[start], ids[end]):
                if sid == north[-1]:
                    foot = min(entrances.values(), key=lambda p: np.linalg.norm(p - sites[sid]))
                    tunnel([sites[sid], foot])

    stats.update(skyKm=round(sky_m / 1000, 1), viaductKm=round(wet_m / 1000, 1), skyStations=len(deck_at))
    loop = rc.street_loop(space, ground, local(MONORAIL))
    for _ in range(5):
        loop = rc.rounded(loop, step=4, radius=32, loop=True)
    loop = rc.detour(space, ground, loop, 3, loop=True)
    stats["monorailKm"] = round(guideway(loop, True) / 1000, 1)

    stations = []
    for sid, p in {**sites, **entrances}.items():
        if sid not in deck_at:
            lot = rc.fit(space, p, 14, 8, 135, ground, zones=zones, angles=angles)
            if lot is None:
                lot = rc.fit(space, p, 7, 4, 175, ground, zones=zones, angles=angles)
            if lot is None:
                raise ValueError(f"No clear entrance for {sid}")
            p, yaw, low, high, shape = lot
            pavilion(sk, glow, p, yaw, low, high, min(1, np.sqrt(shape.area / 112)))
            space.reserve([shape], high + 8)
            # Split the nearest bore at the exact interpolated elevation,
            # or connect to an existing lift. Never board a passing viaduct.
            target = rail.access_node(lines, p, [below(q) for q in entrances.values()])
            # Long gaps need a local underground service, not a kilometre-long station passage.
            if np.linalg.norm(target[:2] - p) > 250:
                link("tunnel", [below(p), target])
                target = below(p)
            link("transfer", [np.r_[p, float(ground(*p))], below(p), target])
        stations.append(dict(id=sid, x=float(p[0]), y=float(p[1]), z=float(ground(*p)), sky=sid in deck_at))
        if sid in walks:
            stations[-1]["walk"] = walks[sid]
    rail.trim_bores(lines)
    tunnel_m = sum(rail.distances(np.asarray(line["pts"])[:, :2])[-1] for line in lines if line["kind"] == "tunnel")
    stats["tunnelKm"] = round(tunnel_m / 1000, 1)
    stats["stations"] = len(stations)
    station_xy = np.array([[s["x"], s["y"]] for s in stations])
    cx, cy = (np.array([c[key] for c in cells]) for key in ("x", "y"))
    reach = np.hypot(cx[:, None] - station_xy[:, 0], cy[:, None] - station_xy[:, 1]).min(1)
    for key in ("before", "after"):
        population = [c.get("coastResidents", c[key]) if key == "after" else c[key] for c in cells]
        total = sum(population)
        for metres in (500, 1000):
            share = sum(n for n, d in zip(population, reach) if d <= metres) / total
            stats[f"near{metres}_{key}"] = round(share, 3)

    cable = layers["Ring cable car"]
    towers = []
    cc = local(CABLE)
    for p in [*(_resample(cc[:2], 350)[0][:-1]), *_resample(cc[1:], 350)[0]]:
        lot = rc.fit(space, p, 4, 4, 90, ground)
        if lot:
            towers.append(lot[0])

    towers = np.asarray(towers)
    top = ground(*towers.T) + 38
    # Include sag and the suspended cabins in the clearance envelope.
    high = space.tops(rc.segments(towers), 3) + 17
    top = np.maximum(top, np.maximum(np.r_[high, -np.inf], np.r_[-np.inf, high]))
    space.reserve(g.buffer(g.points(towers), 1.2), top)
    for p, h in zip(towers, top):
        cable.rod([*p, ground(*p) - 1], [*p, h], 1.1, 0.6, COLOR["white"])
    for (p, h), (q, end_z) in zip(zip(towers, top), zip(towers[1:], top[1:])):
        t = np.linspace(0, 1, 17)
        line = np.c_[p + (q - p) * t[:, None], h + (end_z - h) * t - 36 * t * (1 - t)]
        for u, v in zip(line, line[1:]):
            cable.rod(u, v, 0.18, 0.18, COLOR["white"], n=4)
        for k in (5, 11):
            c = line[k]
            yaw = np.arctan2(*(q - p)[::-1])
            cable.rod(c, c - [0, 0, 1.6], 0.09, 0.09, rail.STEEL)
            cable.box(*c[:2], c[2] - 4.4, c[2] - 1.5, 3.6, 3.6, yaw, COLOR["green"])
            cable.box(*c[:2], c[2] - 3.5, c[2] - 1.7, 3.63, 3.63, yaw, COLOR["glass"])
        trace("cable", line[:, :2], line[:, 2])
        space.reserve([g.LineString(line[:, :2]).buffer(3)], max(h, end_z))
    stats["cableKm"] = round(float(np.linalg.norm(np.diff(towers, axis=0), axis=1).sum()) / 1000, 1)

    halls = layers["Ring resilience halls"]
    count = 1
    for f in shelters:
        if f["properties"]["id"] == "S01":
            continue
        anchor = local(f["geometry"]["coordinates"])[0]
        for scale in (1, 0.73, 0.48):
            lot = rc.fit(space, anchor, 29 * scale, 19 * scale, 125, ground, zones=zones, angles=angles)
            if lot:
                break
        if not lot:
            continue
        p, yaw, low, high, shape = lot
        pavilion(halls, glow, p, yaw, low, high, scale, hall=True)
        space.reserve([shape], high + 12)
        count += 1
    stats.update(halls=count, hallsSkipped=len(shelters) - count)

    # --- Duwamish valley: Pump Grove, Heron Line and the Freight Gate -----------------------------------------------
    rows = np.array([int(c["id"][1:].split("c")[0]) for c in cells])
    cols = np.array([int(c["id"][1:].split("c")[1]) for c in cells])
    cell_zone = [zones.cell(r, c) for r, c in zip(rows, cols)]
    lonlat = np.array(project.inverse(np.c_[cx, cy])).T
    in_valley = (
        (lonlat[:, 0] >= VALLEY[0])
        & (lonlat[:, 0] <= VALLEY[2])
        & (lonlat[:, 1] >= VALLEY[1])
        & (lonlat[:, 1] <= VALLEY[3])
    )
    freed = [
        i
        for i, c in enumerate(cells)
        if in_valley[i]
        and c["measure"]
        and c["kind"] != "new homes"
        and max(cell_zone[i][z] for z in ("landslide", "wildfire")) <= TOUCHED
        and max(cell_zone[i][z] for z in WET) > TOUCHED
    ]
    freed.sort(key=lambda i: -cy[i])
    chosen = []
    for i in freed:
        if all(np.hypot(cx[i] - cx[j], cy[i] - cy[j]) >= 650 for j in chosen):
            chosen.append(i)
    grove = layers["Ring Pump Grove"]
    heron = layers["Ring Heron Line"]
    path = []
    for i in chosen:
        lot = rc.fit(space, np.array([cx[i], cy[i]]), 5, 5, 55, ground)
        if not lot:
            continue
        x, y = lot[0]
        z = float(ground(x, y))
        h = max(float(rng.uniform(34, 48)), (space.tops([g.Point(x, y)], 18)[0] + 3 - z) / 0.78)
        space.reserve([g.Point(x, y).buffer(17)], z + h + 5)
        grove.rod([x, y, z - 1], [x, y, z + h], 2.6, 1.0, COLOR["timber"], n=7)
        for k, (r, frac) in enumerate([(17, 0.78), (12, 0.88), (7, 0.97)]):
            grove.rod(
                [x, y, z + h * frac],
                [x, y, z + h * frac + 1.3],
                r,
                r * 0.9,
                COLOR["green"] if k % 2 == 0 else COLOR["marsh"],
                n=10,
            )
        grove.rod([x, y, z + h + 1.3], [x, y, z + h + 5], 1.8, 0.1, COLOR["warm"], n=5)
        path.append((x, y, z + h * 0.78 + 1.3))
    stats["pumpTowers"] = len(path)
    # The Heron Line links neighbouring towers into walkways, never jumping more than 1.3 km across the valley.
    heron_m = 0.0
    left = list(range(len(path)))
    while left:
        here = left.pop(0)
        walk = [here]
        while left:
            gap = [np.hypot(path[here][0] - path[j][0], path[here][1] - path[j][1]) for j in left]
            k = int(np.argmin(gap))
            if gap[k] > 1300:
                break
            here = left.pop(k)
            walk.append(here)
        if len(walk) < 2:
            continue
        for i, j in zip(walk, walk[1:]):
            line_xy, d = _resample([path[i][:2], path[j][:2]], 9)
            # Connect to the lower observation decks, above intervening roofs.
            floors = np.linspace(path[i][2], path[j][2], len(d))
            high = space.tops(rc.segments(line_xy), 3)
            # Only the end towers are intentional contacts.
            near_end = (d[:-1] < 21) | (d[-1] - d[1:] < 21)
            high[near_end] = -np.inf
            floor = np.maximum(floors, np.maximum(np.r_[high, -np.inf], np.r_[-np.inf, high]) + 5)
            deck = np.maximum.accumulate(floor + d * 0.08) - d * 0.08
            deck = np.maximum.accumulate((deck - d * 0.08)[::-1])[::-1] + d * 0.08
            if deck[0] > floors[0] + 1 or deck[-1] > floors[-1] + 1:
                continue
            deck[[0, -1]] = floors[[0, -1]]
            heron.ribbon(line_xy, deck, 4.2, 0.9, COLOR["timber"])
            for sign in (-1, 1):
                heron.ribbon(line_xy + sign * 2 * rc.normals(line_xy), deck + 1.15, 0.12, 1.15, COLOR["glass"])
            rail.supports(space, ground, heron, line_xy, deck, 4, 0.9, 72)
            space.reserve(g.buffer(rc.segments(line_xy), 2.2), np.maximum(deck[:-1], deck[1:]) + 1.2)
            trace("heron", line_xy, deck + 2)
            heron_m += d[-1]
    stats["heronKm"] = round(heron_m / 1000, 1)

    # Freight Gate: a raised truck and pod deck over the densest group of kept, resident-free buildings in a flood zone.
    built = np.array([inputs["built"][zones.index[r, c]] if zones.index[r, c] >= 0 else 0 for r, c in zip(rows, cols)])
    kept = np.array(
        [
            in_valley[i]
            and built[i] > 0
            and c["kind"] == "buildings only"
            and c["after"] < 0.5
            and max(cell_zone[i][z] for z in ("flood_river", "flood_coast")) > TOUCHED
            and cell_zone[i]["landslide"] <= TOUCHED
            for i, c in enumerate(cells)
        ]
    )
    pos = np.c_[cx, cy]
    score = np.array([(kept & (np.hypot(*(pos - pos[i]).T) < 350)).sum() if kept[i] else -1 for i in range(len(cells))])
    gate = pos[int(np.argmax(score))]
    stats["freightGateCells"] = int(score.max())
    base = float(ground(*gate))
    along = np.c_[np.full(81, gate[0]), np.linspace(gate[1] - 360, gate[1] + 360, 81)]
    deck_z = rc.profile(space, ground, along, 14, 18)
    gate_mesh = layers["Ring Freight Gate"]
    gate_mesh.ribbon(along, deck_z, 24, 2.4, COLOR["plinth"])
    rail.supports(space, ground, gate_mesh, along, deck_z, 21, 2.4)
    for k in range(10, 72, 6):
        y, level = along[k, 1], deck_z[k] + 0.23
        x = gate[0] - 6 + 12 * ((k // 6) % 2)
        gate_mesh.box(x, y, level, level + 3.4, 7, 14, 0, COLOR["freight"])
        for s in (-1, 1):
            gate_mesh.box(x + s * 2.5, y, level - 0.52, level, 1, 12, 0, rail.STEEL)
    for i in (29, 51):
        y, level = along[i, 1], deck_z[i]
        for sign in (-1, 1):
            gate_mesh.box(gate[0] + sign * 11.2, y, level - 0.15, level + 17, 1.4, 2.4, 0, COLOR["white"])
        gate_mesh.box(gate[0], y, level + 15, level + 17, 26, 2.4, 0, COLOR["white"])
    gate_xy = gate

    stats["note"] = (
        "Illustrative geometry fitted to the exported city. Reach uses displayed entrances and straight-line distance."
    )
    for name, mesh in layers.items():
        mesh.emit(emit, name)

    # A raised station that stands on the viaduct, for the close camera view.
    wanted = [i for name in ("T09", "T20", "T15", "T10") for i in _chain(name, stops)]
    if not deck_at:
        raise ValueError("No clear raised station for the Sky rail view")
    pick = next((k for k in wanted if k in deck_at), next(iter(deck_at)))
    sp, height, yaw, sign = deck_at[pick]
    direction, side = frame(yaw)
    eye = sp - direction * 69 - sign * side * 49
    ring_view = np.mean(station_xy, axis=0)
    a, b = frame(hub_yaw)
    commons_eye = hub + 92 * a - 70 * b
    info = dict(
        stats=stats,
        lines=lines,
        stations=stations,
        views=dict(
            overview=dict(
                eye=[float(ring_view[0] - 5500), float(ring_view[1] - 9500), 25500],
                target=[float(ring_view[0] - 3800), float(ring_view[1]), 0],
            ),
            commons=dict(eye=[*commons_eye.tolist(), float(z0 + 70)], target=[*hub.tolist(), float(z0 + 29)]),
            sky=dict(eye=[*eye.tolist(), height + 32], target=[*sp.tolist(), height + 2]),
            valley=dict(
                eye=[float(gate_xy[0] - 900), float(gate_xy[1] - 1500), float(base + 520)],
                target=[float(gate_xy[0]), float(gate_xy[1]), float(base)],
            ),
        ),
    )
    from model3d.check_ring import passenger_network

    passenger_network(lines, stations)
    return info
