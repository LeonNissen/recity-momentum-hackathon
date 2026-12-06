"""Small public spaces chosen by frontage, terrain and destinations. Concept dimensions in metres."""

import numpy as np
import shapely as g

from model3d.future_space import Index, parts
from model3d.future_glb import rgb

WOOD = 0xC28C5D
POST = 0x554A3E


def spans(point, streets):
    """Prefer short crossings with approaches on opposite shores."""
    nearby = streets.near(point, 105)
    if len(nearby) < 2:
        return
    rays = g.shortest_line(point, nearby)
    ends = g.get_coordinates(rays).reshape(-1, 2, 2)[:, 1]
    delta = ends - np.array(point.coords)
    dist = np.linalg.norm(delta, axis=1)
    ids = np.argsort(dist)[:80]
    unit = delta[ids] / np.maximum(0.1, dist[ids, None])
    a, b = np.nonzero(np.triu(unit @ unit.T < -0.68))
    for j in np.argsort(dist[ids[a]] + dist[ids[b]])[:60]:
        yield ends[ids[[a[j], b[j]]]]


def landing_heights(roads, retired, reachable):
    """Interpolate the actual road edge elevation, including bridge approaches."""
    from model3d.future_network import ribbons

    active = np.flatnonzero(~retired)[reachable]
    tree = g.STRtree(ribbons(roads, "road")[0][active])

    def heights(ends):
        ids = active[tree.nearest(g.points(ends))]
        q = roads["road_verts"][roads["road_quads"][ids]].astype(float)
        result = []
        for point, quad in zip(ends, q):
            delta = np.roll(quad, -1, axis=0) - quad
            t = np.clip(
                ((point - quad[:, :2]) * delta[:, :2]).sum(1) / np.maximum(1e-9, (delta[:, :2] ** 2).sum(1)), 0, 1
            )
            nearest = quad + t[:, None] * delta
            j = np.argmin(np.linalg.norm(nearest[:, :2] - point, axis=1))
            result.append(nearest[j, 2] + 0.015)
        return result

    return heights


def boardwalks(beds, streets, blocked, all_roads, ground, timber, stats, landings=None, *, replace=None):
    """A pile walk must meet two streets, span water and have room for both ramps."""
    output = timber
    reserved, sites = [], []
    water = Index(beds)
    for bed in sorted(beds, key=lambda p: -p.area):
        if bed.area < 850:
            break
        point = bed.representative_point()
        if any(point.distance(p) < 250 for p in reserved):
            continue
        for ends in spans(point, streets):
            line = g.LineString(ends)
            if not 24 < line.length < 135:
                continue
            footprint = line.buffer(1.8, cap_style="flat")
            if not blocked.clear([footprint], 0.5)[0] or any(footprint.intersects(p) for p in reserved):
                continue
            # No hidden road crossing in the middle or approach to a third street.
            if len(all_roads.near(line.difference(g.MultiPoint(ends).buffer(3)), 1.8)):
                continue
            wet = line.intersection(bed)
            if wet.length < 6 or len(water.near(footprint)) != 1:
                continue
            a, b = np.sort(g.line_locate_point(line, g.points(g.get_coordinates(wet))))[[0, -1]]
            length = line.length
            if min(a, length - b) < 9 or b - a > 58:
                continue
            axis = (ends[1] - ends[0]) / length
            side = axis[::-1] * [-1, 1]
            s = np.linspace(0, length, int(np.ceil(length / 3)) + 1)
            xy = ends[0] + s[:, None] * axis
            z = ground(*xy.T)
            bank = (s >= a - 2) & (s <= b + 2)
            deck = z[bank].max() + 0.82
            start, end = landings(ends) if landings else z[[0, -1]] + 0.19
            top = np.interp(s, [0, a, b, length], [start, deck, deck, end])
            if np.max(abs(np.diff(top) / np.diff(s))) > 0.082 or np.max(top - z) > 3:
                continue
            edges = [xy + side * sign * 1.46 for sign in (-1, 1)]
            if any(np.min(top - ground(*edge.T)) < 0.04 for edge in edges):
                continue
            # Where the crossing is long enough, widen one side over the
            # water for a seat. Keep the through route clear of the rail.
            middle = (a + b) / 2
            lookout = b - a >= 23
            if lookout:
                bay = ends[0] + middle * axis
                area = g.Point(bay).buffer(8)
                lookout = blocked.clear([area])[0] and all_roads.clear([area])[0] and bed.covers(g.Point(bay))
            # Preserve the original spacing reservations for neighbouring sites.
            # A custom park supplies its own structures inside the replacement.
            if lookout:
                footprint = footprint.union(area)
            timber = type(output)() if replace is not None and replace.intersects(footprint) else output
            if lookout:
                edges[1] += np.clip((8 - abs(s - middle)) / 4, 0, 1)[:, None] * side * 2.4
                yaw = np.arctan2(axis[1], axis[0])
                bx, by = bay + 3.15 * side
                timber.box(bx, by, deck, deck + 0.42, 3.4, 0.48, yaw, POST)
                timber.box(bx, by, deck + 0.42, deck + 0.51, 3.6, 0.63, yaw, WOOD)
            # Plank bands follow the ramps and widen with the viewing bay.
            for j in range(len(s) - 1):
                for k in range(5):
                    corners = []
                    for edge, t in [
                        (edges[0], k / 5),
                        (edges[0], (k + 1) / 5),
                        (edges[1], (k + 1) / 5),
                        (edges[1], k / 5),
                    ]:
                        corners.append([*((1 - t) * edge[j] + t * edge[j + 1]), (1 - t) * top[j] + t * top[j + 1]])
                    timber.add(corners, [[0, 1, 2], [0, 2, 3]], [WOOD, 0xB37B50, 0xC99161, 0xBB855A][(5 * j + k) % 4])
            for edge in edges:
                timber.ribbon(edge, top - 0.02, 0.16, 0.26, WOOD)
                timber.ribbon(edge, top + 1.12, 0.12, 0.12, POST)
                timber.ribbon(edge, top + 0.56, 0.065, 0.065, POST)
                for (x, y), h, base in zip(edge, top, ground(*edge.T)):
                    timber.box(x, y, base - 0.6, h + 1.1, 0.16, 0.16, 0, POST)
            reserved.append(footprint)
            sites.append(
                dict(
                    ends=ends.round(3).tolist(),
                    lookout=bool(lookout),
                    length=round(length, 1),
                    water=round(wet.length, 1),
                )
            )
            break
    stats["boardwalks"] = sites
    return reserved


def commons(walks, homes, water, blocked, ground, timber, stats, *, replace=None):
    """Widen a path into a sitting terrace or growing space on nearly level land."""
    output = timber
    reserved, sites = [], []
    walks_index = Index(walks)
    nearby = {}
    for walk in walks:
        if walk.area < 65:
            continue
        near_homes = len(homes.near(walk, 125))
        near_water = len(water.near(walk, 65))
        if not (near_homes >= 3 or near_water):
            continue
        key = tuple(np.floor(np.array(walk.centroid.coords[0]) / 300).astype(int))
        if any(walk.distance(p) < 195 for p in nearby.get(key, [])):
            continue
        garden = near_homes >= 5 and not near_water
        edge = walk.exterior
        for d in np.linspace(0, edge.length, 12, endpoint=False):
            p = np.array(edge.interpolate(d).coords[0])
            along = np.array(edge.interpolate((d + 1) % edge.length).coords[0]) - p
            if np.linalg.norm(along) < 0.8:
                continue
            along /= np.linalg.norm(along)
            normal = along[::-1] * ([1, -1] if edge.is_ccw else [-1, 1])
            mid = p + normal * (5 if garden else 3.2)
            radius = 5.6 if garden else 3.9
            pad = g.Point(mid).buffer(radius, quad_segs=5)
            if not blocked.clear([pad], 0.35)[0] or not pad.intersects(walk):
                continue
            # Keep furniture off all walking lines, even a neighbouring apron.
            if len(walks_index.near(g.Point(mid), radius - 1.1)):
                continue
            samples = np.vstack([mid, g.get_coordinates(pad)])
            z = ground(*samples.T)
            if np.ptp(z) > 0.27:
                continue
            yaw = np.arctan2(along[1], along[0])
            timber = type(output)() if replace is not None and replace.intersects(pad) else output
            if garden:
                for a in (-2.6, 0, 2.6):
                    for b in (-1.6, 1.6):
                        x, y = mid + a * along + b * normal
                        h = float(ground(x, y))
                        timber.box(x, y, h - 0.15, h + 0.64, 1.36, 2.4, yaw, WOOD)
                        timber.box(x, y, h + 0.64, h + 0.76, 1.18, 2.2, yaw, 0x73934C if a else 0xA7B457)
            else:
                for sign in (-1, 1):
                    x, y = mid + sign * 2.05 * along
                    h = float(ground(x, y))
                    timber.box(x, y, h - 0.12, h + 0.52, 0.58, 2.5, yaw, POST)
                    timber.box(x, y, h + 0.52, h + 0.60, 0.68, 2.6, yaw, WOOD)
            reserved.append(pad)
            for i in (-1, 0, 1):
                for j in (-1, 0, 1):
                    nearby.setdefault((key[0] + i, key[1] + j), []).append(pad)
            sites.append(dict(kind="garden" if garden else "seating", xy=mid.round(2).tolist()))
            break
    stats["commons"] = sites
    return reserved


def banks(drape, mesh, beds):
    """Sedge margins, shallow shelves and darker pools. Shelves vary with basin width."""

    def mix(a, b, weight):
        f = np.clip(weight, 0, 1)[:, None]
        return (1 - f) * rgb(a) + f * rgb(b)

    def sedge(xy):
        x, y = xy.T
        return mix(0x517757, 0xB6AD58, 0.48 + 0.38 * np.sin(x / 13 + y / 21) + 0.23 * np.cos(y / 6 - x / 9))

    drape.draw(mesh, beds, "Reed banks", 0.12, sedge)
    shallows = []
    for bed in beds:
        x, y = bed.centroid.coords[0]
        margin = 1.45 + 0.48 * np.sin(x / 87 + y / 97)
        shallows.extend(parts(bed.buffer(-margin, quad_segs=2), 1))
    # Interpolate colour across a single water surface. Stacked opaque
    # surfaces produced a second hard outline and flickered at city scale.
    edges = g.STRtree(g.boundary(shallows))

    def water(xy):
        x, y = xy.T
        points = g.points(xy)
        depth = g.distance(points, edges.geometries[edges.nearest(points)])
        shade = 0.22 + 0.16 * depth + 0.21 * np.sin(x / 23 + y / 11) + 0.12 * np.cos(y / 9 - x / 8)
        return mix(0x5A9983, 0x245F72, shade)

    drape.draw(mesh, shallows, "Ponds", 0.16, water)


def crosswalks(roads, retired, walks, barriers, mesh, *, routes=None, surface=None):
    """Paint short local crossings only where both kerbs already meet walks.

    Interpolate each band on the actual strip, away from junctions, rail,
    buildings and other crossings. These markings are a design suggestion.
    """
    from model3d.future_design import _quad
    from model3d.future_network import ribbons

    strips, _ = ribbons(roads, "road")
    motor = ~retired & (roads["road_group"] < 2) & ~roads["green"]
    local = motor & (roads["road_group"] == 1) & (roads["road_width"] >= 6)
    walkers = Index(np.r_[walks, strips[roads["green"]]])
    traffic = Index(strips[motor])
    if routes is not None:
        road, drive = routes["road"], routes["motor"]
        walkers = Index(np.r_[walks, road[~drive & ~routes["deck"]]])
        traffic = Index(road[drive & ~routes["patch"]])
        junctions = Index(road[routes["patch"]])
        eligible = routes["source"][drive & ~routes["deck"]]
        local &= np.isin(np.arange(len(local)), eligible)
    ids = np.flatnonzero(local & ~walkers.clear(strips, 0.05))
    painted = []
    occupied = set()
    for quad in roads["road_verts"][roads["road_quads"][ids]].astype(float):
        a, b, c, d = quad
        length = min(np.linalg.norm((a - b)[:2]), np.linalg.norm((c - d)[:2]))
        if length < (7 if routes is None else 0.5) or abs(a[2] - b[2]) > 0.07 * length:
            continue
        margin = 2 / length if routes is None else min(0.5, 0.3 / length)
        for t in np.linspace(margin, 1 - margin, int(length / 1.4) + 1):
            left, right = a + t * (b - a), d + t * (c - d)
            if walkers.clear(g.points([left[:2], right[:2]]), 0.05).any():
                continue
            mid = (left + right) / 2
            key = tuple(np.floor(mid[:2] / 24).astype(int))
            if key in occupied:
                continue
            zone = g.LineString([left[:2], right[:2]]).buffer(1.65)
            if not barriers.clear([zone])[0]:
                continue
            if routes is None and len(traffic.near(zone)) != 1:
                continue
            if routes is not None and not junctions.clear([zone])[0]:
                continue
            width = np.linalg.norm((left - right)[:2])
            if not 5 <= width <= 9.5:
                continue
            offsets = np.arange(0.55, width - 0.45, 0.84)
            corners = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]])
            if surface is None:
                bands = []
                for u in offsets:
                    band = []
                    for v, w in corners:
                        f = (u + w * 0.22) / width
                        k = t + v * 1.4 / length
                        band.append((1 - f) * (a + k * (b - a)) + f * (d + k * (c - d)) + [0, 0, 0.045])
                    bands.append(band)
                bands = np.asarray(bands)
            else:
                from model3d.future_routes import terrain_height

                # Adjacent strips of one street can share a crossing. Reject
                # skewed approaches and marks that would spill beyond a kerb.
                along = (b + c - a - d)[:2]
                if abs(along @ (right - left)[:2]) > 0.26 * np.linalg.norm(along) * width:
                    continue
                paving = g.union_all(traffic.near(zone))
                # Extrapolating a tapered short strip beyond its ends can
                # invert a stripe. Lay out rigid parallel rectangles instead.
                across = (right - left)[:2] / width
                tangent = across[::-1] * [1, -1]
                centres = left[:2] + offsets[:, None] * across
                bands = np.empty((len(offsets), 4, 3))
                bands[:, :, :2] = centres[:, None, :] + corners @ np.array([1.4 * tangent, 0.22 * across])
                if not g.covers(paving, g.polygons(bands[:, :, :2])).all():
                    continue
                bands[:, :, 2] = terrain_height(surface, bands[:, :, :2].reshape(-1, 2)).reshape(-1, 4) + 0.24
            _quad(mesh.add, "Local crossings", bands, rgb(0xF4E9CA))
            painted.append(mid[:2].round(2).tolist())
            occupied.update((key[0] + i, key[1] + j) for i in (-1, 0, 1) for j in (-1, 0, 1))
            break
    return painted
