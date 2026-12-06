"""Continuous guideways, offset foundations and open-sided station platforms."""

import numpy as np
import shapely as g

from model3d.ring_clearance import normals

STONE, EDGE, STEEL = 0xD5CEC0, 0xF0E9DB, 0x50616A
CEDAR, GLASS, PV, LIGHT = 0xD6A66B, 0x235368, 0x24475E, 0xFFC478


def supports(space, ground, mesh, xy, z, width, depth, spacing=55):
    """Slide piers along the span or cantilever from an adjacent free plot."""
    side = normals(xy)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))]
    feet, heights, locations = [], [], []
    for target in np.linspace(4, d[-1] - 4, max(2, int(np.ceil(d[-1] / spacing)) + 1)):
        ids = np.flatnonzero(abs(d - target) < spacing * 0.47)
        offsets = np.arange(-18, 19, 3)
        k = np.repeat(ids, len(offsets))
        offset = np.tile(offsets, len(ids))
        p = xy[k] + side[k] * offset[:, None]
        cost = abs(d[k] - target) + abs(offset) * 1.6
        order = np.argsort(cost)
        found = None
        for chunk in range(0, len(order), 24):
            j = order[chunk : chunk + 24]
            clear = ~np.isfinite(space.tops(g.points(p[j]), 1.85, allow_water=True))
            # Check the full cantilever, which may reach further sideways
            # than the deck and pass over a different roof.
            arms = g.linestrings(np.stack([p[j], xy[k[j]]], axis=1))
            clear &= space.tops(arms, 1.6) < z[k[j]] - depth - 1.6
            if locations:
                clear &= np.linalg.norm(p[j] - locations[-1], axis=1) > 8
            if clear.any():
                found = j[np.argmax(clear)]
                break
        if found is None:
            continue
        i, foot = k[found], p[found]
        locations.append(foot)
        base, cap = float(ground(*foot)), z[i] - depth
        yaw = np.arctan2(*side[i, ::-1])
        mesh.rod([*foot, base - 1.6], [*foot, cap - 1], 1.18, 0.86, STONE, 10)
        mesh.rod([*foot, base - 1.5], [*foot, base + 0.6], 1.55, 1.55, STEEL, 10)
        mesh.rod([*foot, cap - 3.1], [*foot, cap - 0.7], 0.87, 1.55, STONE, 10)
        mesh.box(*xy[i], cap - 1, cap, width, 2.2, yaw, STONE)
        if abs(offset[found]) > 0:
            mesh.box(*((foot + xy[i]) / 2), cap - 1.35, cap - 0.12, abs(offset[found]) + 1.7, 2, yaw, STONE)
        feet.append(g.Point(foot).buffer(1.65))
        heights.append(cap)
    space.reserve(feet, heights)
    return len(feet)


def track(mesh, glow, xy, z, mono):
    side = normals(xy, mono)
    half = 1.45 if mono else 3.65
    mesh.ribbon(xy, z - 0.24, half * 2 - 0.8, 1.56, STONE)
    mesh.ribbon(xy, z, half * 2, 0.38, EDGE)
    mesh.ribbon(xy, z + 0.04, 2.25, 0.05, STEEL)
    if mono:
        mesh.ribbon(xy, z + 0.16, 0.82, 0.13, 0xB0BCC1)
    for sign in (-1, 1):
        if not mono:
            mesh.ribbon(xy + side * sign * 0.73, z + 0.16, 0.13, 0.13, 0xB0BCC1)
        mesh.ribbon(xy + side * sign * (half - 0.09), z + 0.12, 0.18, 0.5, STEEL)
        glow.ribbon(xy + side * sign * half, z - 0.15, 0.05, 0.075, 0xFFE1A5)
    if not mono:
        for i in range(0, len(xy) - 1, 2):
            yaw = np.arctan2(*side[i, ::-1])
            mesh.box(*xy[i], z[i] + 0.045, z[i] + 0.10, 2.1, 0.28, yaw, STONE)
        for i in (0, -1):
            mesh.box(*xy[i], z[i], z[i] + 0.9, 3.1, 0.45, np.arctan2(*side[i, ::-1]), 0xCC6440)


def platform(mesh, glow, xy, z, side, sign, lift):
    """Follow the actual grade and curvature. The central train envelope stays open."""

    def strip(offset, width, high, thickness, color, target=mesh):
        target.ribbon(xy + side * (sign * offset), z + high, width, thickness, color)

    strip(4.7, 5.4, 0.94, 1.38, STONE)
    strip(4.7, 5.4, 1.02, 0.09, CEDAR)
    strip(2.28, 0.17, 1.04, 0.022, 0xF3BE57)
    strip(7.31, 0.12, 2.18, 1.18, GLASS)
    strip(7.31, 0.17, 2.24, 0.06, EDGE)
    strip(4.55, 6.55, 6.08, 0.38, CEDAR)
    strip(4.55, 6.65, 6.17, 0.10, EDGE)
    for offset in (2.6, 4.55, 6.5):
        strip(offset, 1.74, 6.27, 0.10, PV)
    strip(1.55, 0.10, 5.69, 0.08, LIGHT, glow)
    for i in range(len(xy)):
        yaw = np.arctan2(-side[i, 0], side[i, 1])

        def at(q):
            return xy[i] + side[i] * (sign * q)

        mesh.box(*at(6.45), z[i] + 1, z[i] + 5.7, 0.28, 0.32, yaw, CEDAR)
        mesh.box(*at(4.55), z[i] + 5.48, z[i] + 5.71, 0.22, 6.42, yaw, CEDAR)
        # Glass wind screens alternate with open bays. A continuous handrail
        # and short end returns leave the boarding edge unobstructed.
        if i in (0, len(xy) - 1):
            mesh.box(*at(4.7), z[i] + 1, z[i] + 2.15, 0.10, 5.35, yaw, GLASS)
            mesh.box(*at(4.7), z[i] + 2.15, z[i] + 2.22, 0.13, 5.36, yaw, EDGE)
        if i % 3 == 0:
            mesh.box(*at(7.23), z[i] + 1, z[i] + 3.3, 2.9, 0.10, yaw, GLASS)
        if i == lift:
            continue
        if i % 3 == 1:
            mesh.box(*at(5.4), z[i] + 1, z[i] + 1.42, 2.4, 0.56, yaw, CEDAR)
            mesh.box(*at(5.65), z[i] + 1.42, z[i] + 1.85, 2.4, 0.09, yaw, CEDAR)
        if i % 4 == 2:
            mesh.box(*at(3.3), z[i] + 4.5, z[i] + 5.51, 0.17, 1.9, yaw, STEEL)
            glow.box(*at(3.3), z[i] + 5.25, z[i] + 5.36, 0.18, 1.8, yaw, LIGHT)


def distances(points):
    return np.r_[0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]


def fit_terminals(space, zones, xy, sites, ground):
    """Look between coarse samples when a named stop consumes a long terminal approach."""
    stops = fit_stops(space, zones, xy, sites, ground)
    if not stops:
        return xy, stops
    d = distances(xy)
    first, last = stops[0], stops[-1]
    # Allow the same 110 m platform spacing and 45 m end buffer as fit_stops.
    refine = np.zeros(len(d) - 1, dtype=bool)
    if first[3] and d[first[0]] > 155:
        refine[: first[0]] = True
    if last[3] and d[-1] - d[last[0]] > 155:
        refine[last[0] :] = True
    if not refine.any():
        return xy, stops
    i = np.flatnonzero(refine)
    finer = np.insert(xy, i + 1, (xy[i] + xy[i + 1]) / 2, axis=0)
    candidate = fit_stops(space, zones, finer, sites, ground)
    named = {s[3] for s in stops if s[3]}
    if len(candidate) > len(stops) and named.issubset(s[3] for s in candidate):
        return finer, candidate
    return xy, stops


def fit_stops(space, zones, xy, sites, ground):
    """Choose the outermost usable lifts first, then fit intermediate stops."""
    d = distances(xy)
    indices = np.flatnonzero((d > 45) & (d < d[-1] - 45))
    if not len(indices):
        return []
    k = np.repeat(indices, 2)
    signs = np.tile([-1, 1], len(indices))
    feet = xy[k] + normals(xy)[k] * (signs * 5.4)[:, None]
    clear = zones.clear(feet) & ~zones.heritage(feet)
    clear &= ~np.isfinite(space.tops(g.points(feet), 2.8))
    choices = np.flatnonzero(clear)
    if not len(choices) or d[k[choices[-1]]] - d[k[choices[0]]] < 110:
        return []
    remaining = dict(sites)
    selected = []

    def accessible(order):
        for j in order:
            if not clear[j]:
                continue
            walk = space.street_walk(feet[j], radius=160)
            if walk is not None:
                path = g.get_coordinates(walk.segmentize(1.5))
                levels = ground(*path.T) + 0.17
                join = space.pavement_height(path[-1], levels[-1]) + 0.025
                remaining = distances(path[::-1])[::-1]
                levels += (join - levels[-1]) * np.maximum(0, 1 - remaining / min(8, remaining[0]))
                # Move the lift if the street edge would require a steep ramp.
                if np.all(abs(np.diff(levels)) <= 0.08 * -np.diff(remaining)):
                    return j, np.c_[path, levels]
            clear[j] = False
        return None

    def add(j, walk, sid):
        selected.append((k[j], int(signs[j]), feet[j], sid, walk))
        if sid is not None:
            del remaining[sid]
        clear[abs(d[k] - d[k[j]]) < 110] = False

    for order in (choices, choices[::-1]):
        found = accessible(order)
        if found is None:
            return []
        j, walk = found
        near = [s for s, p in remaining.items() if np.linalg.norm(p - feet[j]) <= 170]
        add(j, walk, min(near, key=lambda s: np.linalg.norm(remaining[s] - feet[j]), default=None))
    for sid, p in list(remaining.items()):
        dist = np.linalg.norm(feet - p, axis=1)
        candidates = np.flatnonzero(clear & (dist <= 300))
        found = accessible(candidates[np.argsort(dist[candidates])])
        if found is not None:
            add(*found, sid)
    return sorted(selected, key=lambda stop: stop[0])


def access_node(lines, p, lifts):
    """Return a real network vertex, inserting one on a tunnel segment if needed."""
    target = min(lifts, key=lambda q: np.linalg.norm(q[:2] - p))
    best = np.linalg.norm(target[:2] - p)
    split = None
    for line in lines:
        if line["kind"] != "tunnel":
            continue
        xyz = np.asarray(line["pts"])
        v = np.diff(xyz, axis=0)
        delta = p - xyz[:-1, :2]
        length2 = (v[:, :2] ** 2).sum(1)
        t = np.clip((delta * v[:, :2]).sum(1) / np.maximum(length2, 1e-12), 0, 1)
        q = xyz[:-1] + t[:, None] * v
        dist = np.linalg.norm(q[:, :2] - p, axis=1)
        i = np.argmin(dist)
        if dist[i] < best:
            best, target = dist[i], q[i].round(4)
            split = (line["pts"], i)
    if split:
        pts, i = split
        if target.tolist() not in pts[i : i + 2]:
            pts.insert(i + 1, target.tolist())
    return target


def lift(mesh, glow, foot, low, z, yaw, across, approach):
    mesh.box(*foot, low - 1.6, z + 5.4, 3.4, 3.2, yaw, GLASS)
    along = np.array([np.cos(yaw), np.sin(yaw)])
    for sign in (-1, 1):
        for end in (-1, 1):
            post = foot + sign * across * 1.61 + end * along * 1.64
            mesh.box(*post, low - 1.6, z + 5.4, 0.18, 0.18, yaw, CEDAR)
    outward = max((along, -along, across, -across), key=lambda v: v @ approach)
    for level, face in ((low + 0.17, outward), (z + 1.02, -across)):
        door = foot + face * (1.7 if abs(face @ along) > 0.5 else 1.6)
        angle = np.arctan2(face[1], face[0]) + np.pi / 2
        mesh.box(*door, level, level + 2.5, 1.7, 0.10, angle, STEEL)
        glow.box(*door, level + 2.5, level + 2.61, 1.75, 0.12, angle, LIGHT)
    for level in np.arange(low + 3, z, 4):
        mesh.box(*foot, level, level + 0.13, 3.52, 3.45, yaw, STEEL)
    mesh.box(*foot, low - 0.9, low + 0.08, 3.9, 3.9, yaw, STONE)


def headhouse(mesh, glow, p, z, side, sign, end):
    """Close the buffer end with a glazed wall and wrap the roof over the cab."""
    along = np.array([side[1], -side[0]]) * (1 if end == 0 else -1)
    yaw = np.arctan2(*along[::-1])
    across = side * sign
    centre = p + across * 1.9
    mesh.box(*centre, z - 0.38, z + 0.1, 0.55, 11.3, yaw, STONE)
    mesh.box(*centre, z + 0.1, z + 5.72, 0.20, 11.3, yaw, GLASS)
    for offset in (-3.55, -1.8, 0, 1.8, 3.65, 5.5, 7.3):
        mesh.box(*(p + across * offset), z, z + 5.78, 0.35, 0.19, yaw, CEDAR)
    roof = p - across * 1.27 + along * 4
    mesh.box(*roof, z + 5.7, z + 6.08, 9, 5.35, yaw, CEDAR)
    mesh.box(*roof, z + 6.08, z + 6.17, 9, 5.35, yaw, EDGE)
    mesh.box(*roof, z + 6.17, z + 6.27, 8.6, 4.95, yaw, PV)
    glow.box(*centre, z + 5.41, z + 5.57, 0.39, 11.3, yaw, LIGHT)


def trim_bores(lines):
    """Remove unused tails between a relocated entrance and its old planning anchor."""
    from collections import Counter

    degree = Counter()
    for line in lines:
        if line["kind"] in {"tunnel", "transfer"}:
            for a, b in zip(line["pts"], line["pts"][1:]):
                degree[tuple(a)] += 1
                degree[tuple(b)] += 1
    changed = True
    while changed:
        changed = False
        for line in lines:
            if line["kind"] != "tunnel":
                continue
            pts = line["pts"]
            for end in (0, -1):
                while len(pts) > 1 and degree[tuple(pts[end])] == 1:
                    pts.pop(end)
                    degree[tuple(pts[end])] -= 1
                    changed = True
    lines[:] = [line for line in lines if len(line["pts"]) > 1]
