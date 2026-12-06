"""Front doors and park walks terminate on real street or path edges."""

import numpy as np
import shapely as g
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from model3d.future_space import Index, parts


def detour(start, targets, obstacles):
    """Local visibility graph around buffered corners, including other housing wings."""
    # Targets can be up to 220 m away. A fixed 110 m clipping disk can erase
    # the very corners needed to get around a motorway or another long wall.
    ends = g.get_coordinates(g.shortest_line(start, targets)).reshape(-1, 2, 2)
    radius = max(110, float(np.linalg.norm(ends[:, 1] - ends[:, 0], axis=1).max()) + 20)
    area = start.buffer(radius)
    walls = g.union_all(obstacles.near(start, radius + 5)).intersection(area).buffer(1.16, quad_segs=2)
    # Only the free component touching a facade can provide a walk. Clipping
    # targets to that component also avoids choosing a blocked end of a street
    # quad whose other end is reachable. Retain all of its corners.
    for component in parts(area.difference(walls).buffer(-0.22, quad_segs=1)):
        facade = start.intersection(component)
        if facade.is_empty:
            continue
        reachable = g.intersection(targets, component)
        reachable = reachable[~g.is_empty(reachable)]
        if not len(reachable):
            continue
        corners = g.get_coordinates(component.simplify(0.12))
        ends = g.get_coordinates(g.shortest_line(facade, reachable)).reshape(-1, 2, 2)
        line = visibility_route(ends, corners, walls)
        if line is not None and obstacles.clear([line], 1.01)[0]:
            return line
    return None


def visibility_route(ends, corners, walls):
    """Return the shortest visible endpoint pair without discarding far corners."""
    points = np.vstack([ends[:, 0], ends[:, 1], corners])
    n = len(ends)
    i, j = np.triu_indices(len(points), 1)
    lines = g.linestrings(np.stack([points[i], points[j]], 1))
    g.prepare(walls)
    ok = ~g.intersects(walls, lines)
    graph = coo_matrix((g.length(lines[ok]), (i[ok], j[ok])), shape=(len(points),) * 2).tocsr()
    dist, prev = dijkstra(graph, directed=False, indices=np.arange(n), return_predecessors=True)
    a, b = np.unravel_index(np.argmin(dist[:, n : 2 * n]), (n, n))
    b += n
    if not np.isfinite(dist[a, b]):
        return None
    route = [b]
    while route[-1] != a:
        route.append(prev[a, route[-1]])
    return g.LineString(points[route[::-1]])


def frontage(plates, streets, solid, stats):
    buildings = Index(plates)
    walks = []
    missing = []
    for i, p in enumerate(plates):
        targets = streets.near(p, 220)
        targets = targets[np.argsort(g.distance(targets, p))]
        if not len(targets):
            missing.append(i)
            continue
        direct = g.shortest_line(p, targets[0])
        if solid.clear([direct], 1.5)[0] and len(buildings.near(direct, 1.5)) == 1:
            walk = direct.buffer(1, quad_segs=3)
            # Widen the entrance into a shared paved landing where space permits.
            door = g.Point(direct.coords[0])
            if solid.clear([door], 3.7)[0] and len(buildings.near(door, 3.7)) == 1:
                walk = walk.union(door.buffer(3.5, quad_segs=3))
            paths = parts(walk.difference(p))
            connected = [q for q in paths if q.distance(p) < 0.001 and q.distance(targets[0]) < 0.001]
            if connected:
                walks.append(max(connected, key=lambda q: q.area))
                continue
        near = buildings.tree.query(p, predicate="dwithin", distance=225)
        barriers = Index(np.r_[solid.near(p, 225), plates[near[near != i]]])
        lines = g.shortest_line(p, targets)
        ok = barriers.clear(lines, 1.08)
        line = lines[ok][0] if ok.any() else None
        if line is None:
            # Bound endpoint pairs per graph, while still trying farther streets
            # if nearby ones lie across an impassable motorway.
            for first in range(0, len(targets), 36):
                line = detour(p, targets[first:first + 36], barriers)
                if line is not None:
                    break
        if line is None or not barriers.clear([line], 1.01)[0]:
            missing.append(i)
            continue
        # Trim the entrance flush to its own wall, including reentrant wings.
        paths = parts(line.buffer(1, quad_segs=3).difference(p))
        connected = [
            q
            for q in paths
            if q.distance(p) < 0.001
            and len(streets.near(q, 0.001))
            and solid.clear([q], 0.02)[0]
            and len(buildings.near(q, 0.01)) == 1
        ]
        if connected:
            walks.append(max(connected, key=lambda q: q.area))
        else:
            missing.append(i)
    stats.update(frontWalks=len(walks), unlinkedPlates=missing)
    return walks


def park_walks(cells, streets, solid, surface, stats):
    rng = np.random.default_rng(913)
    paths = []
    for c in cells:
        if not c["measure"] or rng.random() > 0.38:
            continue
        origin = g.Point(c["x"] + rng.uniform(-18, 18), c["y"] + rng.uniform(-28, 28))
        if not solid.clear([origin], 3)[0]:
            continue
        nearby = streets.near(origin, 105)
        if len(nearby) < 2:
            continue
        lines = g.shortest_line(origin, nearby)
        lines = lines[g.length(lines) > 13]
        if not len(lines):
            continue
        lines = lines[np.argsort(g.length(lines))[:90]]
        lines = lines[solid.clear(lines, 2.2)]
        if len(lines) < 2:
            continue
        ends = g.get_coordinates(lines).reshape(-1, 2, 2)[:, 1]
        delta = ends - np.array(origin.coords)
        unit = delta / np.linalg.norm(delta, axis=1)[:, None]
        a, b = np.nonzero(unit @ unit.T < -0.45)
        if not len(a):
            continue
        j = np.argmin(g.length(lines)[a] + g.length(lines)[b])
        start, end = ends[a[j]], ends[b[j]]
        t = np.linspace(0, 1, 16)[:, None]
        xy = (1 - t) ** 2 * start + 2 * t * (1 - t) * np.array(origin.coords) + t * t * end
        # Prefer a direct, gentle connection. Keep the bowed route where it
        # avoids an obstacle or materially reduces climbing. Never add waves
        # purely for variety or duplicate a nearby path through the same gap.
        direct = start + t * (end - start)
        candidates = []
        for route in (direct, xy):
            line = g.LineString(route)
            if len(streets.near(g.LineString(route[2:-2]), 1.6)):
                continue
            rise = abs(np.diff(surface.ground(*route.T)))
            grade = rise / np.maximum(0.01, np.linalg.norm(np.diff(route, axis=0), axis=1))
            if grade.max() > 0.16:
                continue
            path = line.buffer(1.55, quad_segs=4)
            if not solid.clear([path], 0.3)[0] or len(streets.near(path, 0.001)) < 2:
                continue
            if any(path.intersects(other) and path.intersection(other).area > 0.25 * path.area for other in paths):
                continue
            candidates.append((line.length + 2 * rise.sum() + 30 * grade.max(), path))
        if candidates:
            paths.append(min(candidates, key=lambda pair: pair[0])[1])
    stats["parkWalks"] = len(paths)
    return paths


def sidewalks(plates, walks):
    """Wrap each frontage in a continuous accessible-width apron. Every
    building already has a tested entrance walk to the street network."""
    buildings = Index(plates)
    result = []
    for plate, walk in zip(plates, walks, strict=True):
        # The plate setback exceeds this width on all sides. Keep only the
        # outside circuit and leave enclosed light wells unpaved.
        outline = g.Polygon(plate.exterior)
        apron = outline.buffer(1.55, quad_segs=2).difference(outline)
        if apron.distance(walk) < 0.001 and len(buildings.near(apron, 0.02)) == 1:
            result.append(apron.union(walk))
        else:
            result.append(walk)
    return result
