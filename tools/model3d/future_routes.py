"""Build the visible 2080 network before reserving land for water, entrances and trees.

Distances are metres. Keep surveyed decks separate from ground connections.
All repairs operate on pavement widths, including the outside of a bend.
"""

import numpy as np
import shapely as g

from model3d.future_edges import sample_grid
from model3d.future_network import graph, ribbons
from model3d.future_space import Index, parts


def terrain_height(surface, xy):
    return sample_grid(surface.z, surface.terms(*xy.T) @ surface.coeff)


def gentle_link(xy, radius, obstacles, ground):
    """Ease a winding walk only when a shorter alignment fits at a comparable grade."""
    line = g.LineString(xy)
    chord = xy[-1] - xy[0]
    span = np.linalg.norm(chord)
    if span < 9 or line.length < span * 1.09:
        return None
    t = np.linspace(0, 1, max(9, int(span / 2)))[:, None]
    direct = xy[0] + t * chord
    normal = chord[::-1] * [-1, 1] / span
    offset = np.median((xy - xy[0]) @ normal)

    # Retain one broad bend on the occupied side of the chord. Never flatten
    # a switchback when it is needed to keep the climb manageable.
    def grade(points):
        run = np.linalg.norm(np.diff(points, axis=0), axis=1)
        return np.max(abs(np.diff(ground(*points.T))) / np.maximum(run, 0.01))

    limit = min(0.16, max(0.06, grade(xy) + 0.01))
    for bend in [np.clip(offset, -span * 0.09, span * 0.09), 0]:
        trial = direct + 4 * t * (1 - t) * bend * normal
        curve = g.LineString(trial)
        if curve.length > line.length * 0.96 or grade(trial) > limit:
            continue
        paving = curve.buffer(radius, quad_segs=4)
        if obstacles.clear([paving], 0.2)[0]:
            return paving
    return None


def ease_walks(xy, walk, widths, shapes, fixed, ground):
    """Pin every junction and every contact with a different route."""
    _, inv, counts = np.unique(xy.reshape(-1, 2).round(2), axis=0, return_inverse=True, return_counts=True)
    a, b = inv.reshape(-1, 2).T
    join = walk[:-1] & walk[1:] & (b[:-1] == a[1:]) & (counts[b[:-1]] == 2) & (widths[:-1] == widths[1:])
    starts = np.flatnonzero(np.r_[True, ~join])
    ends = np.r_[starts[1:], len(xy)]
    traffic = g.STRtree(shapes)
    changed = []
    for i, j in zip(starts, ends):
        if not walk[i] or j - i < 3:
            continue
        points = np.vstack([xy[i:j, 0], xy[j - 1, 1]])
        if np.linalg.norm(np.diff(points, axis=0), axis=1).sum() < 1.09 * np.linalg.norm(points[-1] - points[0]):
            continue
        radius = min(1.5, widths[i] / 2)
        paving = gentle_link(points, radius, fixed, ground)
        if paving is None:
            continue
        old = g.union_all(shapes[i:j])
        near = traffic.query(old.union(paving), predicate="intersects")
        others = shapes[near[(near < i) | (near >= j)]]
        # A mid-block path can meet the side of a strip without a source node.
        # Preserve those contacts and never introduce a new crossing.
        if np.any(g.intersects(others, old) != g.intersects(others, paving)):
            continue
        shapes[i] = paving
        shapes[i + 1 : j] = g.Polygon()
        changed.extend(range(i, j))
    return changed


def clear_buildings(shapes, buildings):
    """Trim inherited drive ends flush to walls. Return affected strip indices."""
    i, j = buildings.tree.query(shapes, predicate="dwithin", distance=0.06)
    order = np.argsort(i)
    ids, starts = np.unique(i[order], return_index=True)
    for k, near in zip(ids, np.split(j[order], starts[1:])):
        walls = g.union_all(buildings.shapes[near]).buffer(0.08, quad_segs=2)
        shapes[k] = shapes[k].difference(walls)
    return ids


def bypasses(shapes, motor, buildings, fixed, ground):
    """Reconnect opposite approaches cut by a footprint, using the shorter
    clear arc around its setback. A single driveway stops at the wall."""
    from shapely.ops import substring

    pieces = g.get_parts(shapes)
    tree = g.STRtree(pieces)
    walls = buildings.tree.query(pieces, predicate="dwithin", distance=0.1)[1]
    links = []
    for wall in buildings.shapes[np.unique(walls)]:
        ids = tree.query(wall, predicate="dwithin", distance=0.1)
        if len(ids) < 2:
            continue
        nearby = g.union_all(pieces[tree.query(wall, predicate="dwithin", distance=5)])
        arms = [p for p in parts(nearby, 4) if p.distance(wall) < 0.1]
        if len(arms) != 2:
            continue
        for outline in parts(wall.buffer(2.35, quad_segs=4)):
            ring = g.LineString(outline.exterior)
            hits = [ring.intersection(p) for p in arms]
            if any(h.is_empty for h in hits):
                continue
            a, b = sorted(ring.project(h.interpolate(0.5, normalized=True)) for h in hits)
            if b - a <= ring.length / 2:
                line = substring(ring, a, b)
            else:
                line = g.LineString([*substring(ring, b, ring.length).coords, *substring(ring, 0, a).coords])
            if line.length > min(70, 2 * arms[0].distance(arms[1]) + 18) or line.length < 1:
                continue
            xy = np.asarray(line.segmentize(2).coords)
            if np.any(abs(np.diff(ground(*xy.T))) > 0.13 * np.linalg.norm(np.diff(xy, axis=0), axis=1)):
                continue
            drive = all(not motor.clear([h])[0] for h in hits)
            strip = line.buffer(1.75 if drive else 1, quad_segs=4)
            if fixed.clear([strip], 0.12)[0] and not any(strip.intersects(p) for p, _ in links):
                links.append((strip, drive))
    return links


def components(shapes, *, deck=None, nodes=None):
    edges = g.STRtree(shapes).query(shapes, predicate="dwithin", distance=0.001).T
    if deck is not None:
        # A street under a bridge is not an entrance. Only join a deck at
        # a mapped shared node, even if the projected ribbons overlap.
        separate = deck[edges].any(axis=1)
        a, b = edges[separate].T
        shared = (nodes[a, :, None] == nodes[b, None, :]).any(axis=(1, 2))
        separate[separate] = ~shared
        edges = edges[~separate]
    return graph(edges, len(shapes))


def reconnect(shapes, motor, fixed, ground, stats, *, excluded=None, deck=None, nodes=None):
    """Reconnect small islands to the street fabric by the shortest clear approach.

    Start with the largest motor network. Each accepted component becomes
    a possible destination on the next pass. Never land on a deck or freeway.
    """
    labels = components(shapes, deck=deck, nodes=nodes)
    area = np.bincount(labels, weights=g.area(shapes) * motor)
    live = labels == area.argmax()
    eligible = np.ones(len(shapes), bool) if excluded is None else ~excluded
    links, driving = [], []
    pending = set(labels[~live])
    stats["surfaceComponentsBefore"] = len(np.unique(labels))
    while pending:
        target = np.flatnonzero(live & eligible)
        tree = g.STRtree(shapes[target])
        found = []
        for label in sorted(pending):
            ids = np.flatnonzero((labels == label) & eligible)
            i, j = tree.query(shapes[ids], predicate="dwithin", distance=40 if area[label] > 2000 else 18)
            if not len(i):
                continue
            a, b = ids[i], target[j]
            dist = g.distance(shapes[a], shapes[b])
            for k in np.argsort(dist, kind="stable"):
                drive = bool(motor[a[k]] and motor[b[k]] and dist[k] <= 10)
                line = g.shortest_line(shapes[a[k]], shapes[b[k]])
                if line.length < 0.001:
                    continue
                points = np.asarray(line.segmentize(2).coords)
                if np.any(
                    abs(np.diff(ground(*points.T)))
                    > (0.10 if drive else 0.14) * np.linalg.norm(np.diff(points, axis=0), axis=1)
                ):
                    continue
                strip = line.buffer(1.75 if drive else 1.05, quad_segs=3)
                if not fixed.clear([strip], 0.2)[0] or any(strip.intersects(p) for p in links):
                    continue
                links.append(strip)
                driving.append(drive)
                found.append(label)
                break
        if not found:
            break
        live |= np.isin(labels, found)
        pending.difference_update(found)
    stats.update(surfaceLinks=len(links), retiredIslands=len(pending))
    return live, links, driving


def junctions(shapes, xy, motor, fixed):
    """Open the kerbs across actual junctions and fill the small wedge between turning arms."""
    ids = np.flatnonzero(motor)
    tree = g.STRtree(shapes[ids])
    pts, inv, counts = np.unique(xy[ids].reshape(-1, 2).round(2), axis=0, return_inverse=True, return_counts=True)
    # Two independently capped streets meeting at a sharp elbow need an
    # outside corner too. Straight degree-two samples need no junction.
    delta = xy[ids, 1] - xy[ids, 0]
    unit = delta / np.maximum(1e-6, np.linalg.norm(delta, axis=1, keepdims=True))
    turns = np.zeros_like(pts)
    np.add.at(turns, inv.ravel(), np.stack([unit, -unit], axis=1).reshape(-1, 2))
    elbows = (counts == 2) & (np.linalg.norm(turns, axis=1) > 0.75)
    patches = []
    for point in g.points(pts[(counts >= 3) | elbows]):
        near = tree.query(point, predicate="dwithin", distance=7)
        arms = g.union_all(shapes[ids[near]]).intersection(point.buffer(6, quad_segs=3))
        if arms.is_empty:
            continue
        connected = [p for p in parts(arms) if p.distance(point) < 0.01]
        if not connected:
            continue
        arms = g.union_all(connected)
        radius = min(3.2, max(1.5, np.sqrt(arms.area) / 3))
        patch = (
            arms.union(point.buffer(radius, quad_segs=4))
            .buffer(1.6, quad_segs=3)
            .buffer(-1.6, quad_segs=3)
            .simplify(0.065)
        )
        if not fixed.clear([patch], 0.05)[0]:
            patch = arms
        patches.extend(parts(patch, 1))
    return patches


def approaches(xy, shapes, motor, deck, fixed, ground):
    """Extend a free tip to a facing strip or T junction, never sideways along a parallel street."""
    points = xy.reshape(-1, 2)
    _, inv, counts = np.unique(points.round(2), axis=0, return_inverse=True, return_counts=True)
    tree = g.STRtree(shapes)
    added, driving = [], []
    for end in np.flatnonzero(counts[inv.ravel()] == 1):
        i = end // 2
        tip = g.Point(points[end])
        if deck[i] or shapes[i].distance(tip) > 0.1:
            continue
        direction = points[end] - points[end ^ 1]
        direction /= max(0.001, np.linalg.norm(direction))
        near = tree.query(tip, predicate="dwithin", distance=12)
        near = near[(near != i) & ~deck[near]]
        if not len(near):
            continue
        lines = g.shortest_line(tip, shapes[near])
        for k in np.argsort(g.length(lines)):
            j, line = near[k], lines[k]
            if line.length < 0.1:
                break
            drive = bool(motor[i] and motor[j])
            if motor[i] and not drive:
                continue
            delta = np.asarray(line.coords[-1]) - points[end]
            if direction @ delta < 0.72 * line.length:
                continue
            if shapes[i].distance(shapes[j]) < 0.1:
                break
            z = ground(*np.asarray(line.coords).T)
            if abs(z[1] - z[0]) > line.length * (0.1 if drive else 0.15):
                continue
            strip = line.buffer(1.8 if drive else 1, quad_segs=4)
            if fixed.clear([strip], 0.15)[0]:
                added.append(strip)
                driving.append(drive)
                break
    return added, driving


def service_walks(nodes, service, vacant, length):
    """Follow a vacant lane across reversed source lines. Stop at frontage,
    a motor junction or a branch, never at an arbitrary digitising seam."""
    ids = np.flatnonzero(service & vacant)
    convert = np.zeros(len(service), bool)
    if not len(ids):
        return convert
    degree = np.bincount(nodes.ravel())
    ends = nodes[ids].ravel()
    order = np.argsort(ends)
    same = (ends[order[1:]] == ends[order[:-1]]) & (degree[ends[order[1:]]] == 2)
    edges = np.column_stack([order[:-1][same], order[1:][same]]) // 2
    labels = graph(edges, len(ids))
    span = np.bincount(labels, weights=length[ids])
    # Never put a walking-only gap between two occupied driveway sections.
    contact = np.isin(nodes[ids], nodes[service & ~vacant]) & (degree[nodes[ids]] == 2)
    occupied_ends = np.bincount(labels, weights=contact.sum(1))
    convert[ids] = (occupied_ends[labels] == 0) | ((occupied_ends[labels] == 1) & (span[labels] >= 35))
    return convert


def trim_spurs(shapes, xy, nodes, candidate, destinations):
    """Peel abandoned tips on restored land. Keep side contacts, entrances,
    water access and through routes even when their source nodes differ."""
    tree = g.STRtree(shapes)
    degree = np.bincount(nodes.ravel())
    incident = {}
    for i in np.flatnonzero(candidate):
        for node in nodes[i]:
            incident.setdefault(node, []).append(i)
    queue = [node for node in incident if degree[node] == 1]
    removed = set()
    while queue:
        node = queue.pop()
        if degree[node] != 1:
            continue
        for i in incident.get(node, ()):
            if i in removed:
                continue
            end = int(nodes[i, 1] == node)
            tip, base = xy[i, end], xy[i, 1 - end]
            if not destinations.clear([g.Point(tip)], 14)[0]:
                break
            # Only the join at the base may be shared with another strip.
            exposed = shapes[i].difference(g.Point(base).buffer(2.2))
            near = tree.query(exposed, predicate="dwithin", distance=0.1)
            if any(j != i and j not in removed for j in near):
                break
            removed.add(i)
            degree[nodes[i]] -= 1
            queue.append(nodes[i, 1 - end])
            break
    shapes[list(removed)] = g.Polygon()
    return len(removed)


def plan(roads, retired, occupied, sea, reserve, surface, stats):
    buildings = Index(occupied)
    rail, _ = ribbons(roads, "rail")
    tunnel = roads["rail_tunnel"]
    rail[tunnel] = g.Polygon()
    clear_buildings(rail, buildings)
    fixed = Index(np.r_[occupied, rail, sea, reserve])
    shapes, xy = ribbons(roads, "road")
    ids = np.flatnonzero(~retired)
    shapes, xy = shapes[ids], xy[ids]
    widths = roads["road_width"][ids]
    motor = (roads["road_group"][ids] < 2) & ~roads["green"][ids]
    deck = ~Index(sea).clear(shapes, 3)
    # Preserve approach ramps until the source strip meets dry ground.
    heights = roads["road_verts"][roads["road_quads"][ids], 2][:, :2]
    deck |= np.any(heights - terrain_height(surface, xy.reshape(-1, 2)).reshape(-1, 2) > 0.48, axis=1)
    # A service lane crossing restored open land without any frontage is
    # useful as a walk. Treat the whole junction-to-junction run consistently.
    _, inv = np.unique(xy.reshape(-1, 2).round(2), axis=0, return_inverse=True)
    service = motor & (widths <= 4) & ~deck
    restored = surface.changed(xy.mean(1))
    vacant = restored & buildings.clear(shapes, 18)
    convert = service_walks(inv.reshape(-1, 2), service, vacant, np.linalg.norm(xy[:, 1] - xy[:, 0], axis=1))
    motor[convert] = False
    stats["vacantServiceStrips"] = int(convert.sum())
    # Try forward connections before retiring any vacant dead ends.
    changed = ease_walks(xy, ~motor & ~deck, widths, shapes, fixed, surface.ground)
    stats["easedWalkStrips"] = len(changed)
    clear_buildings(shapes, buildings)
    forbidden = Index(np.r_[fixed.shapes, shapes[(widths >= 12) | deck]])
    extra, drive = approaches(xy, shapes, motor, deck, forbidden, surface.ground)
    stats["approachLinks"] = len(extra)
    destinations = Index(np.r_[fixed.shapes, extra])
    # Protect a shortened curve as one unit. Its source samples no longer
    # describe independent strips that could be peeled from either end.
    candidate = ~motor & restored & ~deck
    candidate[changed] = False
    stats["trimmedSpurs"] = trim_spurs(shapes, xy, inv.reshape(-1, 2), candidate, destinations)
    bypass = bypasses(shapes, Index(shapes[motor]), buildings, forbidden, surface.ground)
    stats["buildingBypasses"] = len(bypass)
    for strip, driving in bypass:
        extra.append(strip)
        drive.append(driving)
    patches = junctions(shapes, xy, motor & ~deck, fixed)
    stats["junctions"] = len(patches)
    # Split cut strips before testing reachability. Two sides of a building
    # must not inherit a connection merely because they share a source ID.
    pieces, parent = g.get_parts(np.r_[shapes, extra, patches], return_index=True)
    ok = g.area(pieces) > 0.001
    pieces, parent = pieces[ok], parent[ok]
    source = np.r_[ids, np.full(len(extra) + len(patches), -1, int)][parent]
    drive = np.r_[motor, np.asarray(drive, bool), np.ones(len(patches), bool)][parent]
    width = np.r_[widths, np.full(len(extra) + len(patches), 4.0)][parent]
    patch = parent >= len(ids) + len(extra)
    elevated = np.r_[deck, np.zeros(len(extra) + len(patches), bool)][parent]
    nodes = np.vstack([inv.reshape(-1, 2), np.full((len(extra) + len(patches), 2), -1)])[parent]
    live, links, driving = reconnect(
        pieces,
        drive,
        forbidden,
        surface.ground,
        stats,
        excluded=elevated | (width >= 12),
        deck=elevated,
        nodes=nodes,
    )
    road = np.r_[pieces[live], links]
    source = np.r_[source[live], np.full(len(links), -1, int)]
    drive = np.r_[drive[live], np.asarray(driving, bool)]
    width = np.r_[width[live], np.full(len(links), 4.0)]
    patch = np.r_[patch[live], np.zeros(len(links), bool)]
    elevated = np.r_[elevated[live], np.zeros(len(links), bool)]
    if not buildings.clear(road).all() or not buildings.clear(rail).all():
        raise ValueError("Surface route enters an occupied footprint")
    stats.update(tunnelQuads=int(tunnel.sum()), surfaceComponents=len(np.unique(components(road))))
    if stats["surfaceComponents"] != 1:
        raise ValueError("Disconnected proposal pavement")
    print("Surface network", stats, flush=True)
    return dict(road=road, rail=rail, source=source, motor=drive, width=width, patch=patch, deck=elevated)


def textured(drape, emit, name, shapes, quads, uv, deck, lift, tint):
    """Keep the road texture continuous across terrain cuts. Preserve whole
    quads on planar ground so the viewer can still place lamps and traffic."""
    from model3d.future_glb import triangles
    from model3d.future_landscape import terrain_footprint

    boundary = terrain_footprint(drape.xy)
    g.prepare(boundary)
    # Context streets extend beyond the DEM. Keep their original edge heights.
    deck = deck | ~g.covers(boundary, shapes)
    v = quads.astype(float).copy()
    xy = v[~deck, :, :2].reshape(-1, 2)
    v[~deck, :, 2] = (terrain_height(drape.surface, xy) + lift).reshape(-1, 4)
    whole = g.equals(shapes, g.polygons(quads[:, :, :2]))
    # Test the long edges, short edges and triangle diagonal against the
    # actual terrain. Subdivide non-planar or building-trimmed sections.
    mid = (v + np.roll(v, 1, axis=1)) / 2
    samples = np.concatenate([mid, (v[:, :1] + v[:, 2:3]) / 2], axis=1)
    z = terrain_height(drape.surface, samples[:, :, :2].reshape(-1, 2)).reshape(-1, 5)
    whole &= deck | (np.max(abs(z + lift - samples[:, :, 2]), axis=1) < 0.025)
    q = np.arange(4 * whole.sum()).reshape(-1, 4)
    emit(name, v[whole].reshape(-1, 3), triangles(q), tint, uv=uv[whole].reshape(-1, 2))

    def fragments():
        ids = np.flatnonzero(~whole & ~deck)
        for points, parent in drape.triangles(shapes[ids]):
            yield points, ids[parent], terrain_height(drape.surface, points) + lift
        ids = np.flatnonzero(~whole & deck)
        tris, parent = g.get_parts(g.constrained_delaunay_triangles(shapes[ids]), return_index=True)
        if len(tris):
            points = g.get_coordinates(g.get_exterior_ring(tris)).reshape(-1, 4, 2)[:, :3].reshape(-1, 2)
            yield points, ids[parent], None

    vertices, coords = [], []
    for points, parent, z in fragments():
        # Interpolate between the two cross-sections, including tapered widths.
        strip = v[parent.repeat(3)]
        a, b = (strip[:, 0] + strip[:, 3]) / 2, (strip[:, 1] + strip[:, 2]) / 2
        axis = b[:, :2] - a[:, :2]
        t = ((points - a[:, :2]) * axis).sum(1) / np.maximum(1e-8, (axis * axis).sum(1))
        half = strip[:, 0, :2] - a[:, :2]
        half += t[:, None] * (strip[:, 1, :2] - b[:, :2] - half)
        side = ((points - a[:, :2]) * half).sum(1) - t * (axis * half).sum(1)
        u = 0.5 + 0.5 * side / np.maximum(1e-8, (half * half).sum(1))
        along = uv[parent.repeat(3), :2, 1]
        coords.append(np.c_[u, along[:, 0] + t * (along[:, 1] - along[:, 0])])
        if z is None:
            z = a[:, 2] + t * (b[:, 2] - a[:, 2])
        vertices.append(np.c_[points, z])
    if vertices:
        v = np.concatenate(vertices)
        emit(name, v, np.arange(len(v)).reshape(-1, 3)[:, ::-1], tint, uv=np.concatenate(coords))


def paving_union(walks, streets):
    """Tile the union to keep citywide boolean operations local."""
    paving, traffic = g.STRtree(walks), g.STRtree(streets)
    if not len(walks):
        return []
    x, y, X, Y = g.total_bounds(walks)
    result = []
    for a in np.arange(x, X, 180):
        for b in np.arange(y, Y, 180):
            tile = g.box(a, b, a + 180, b + 180)
            ids = paving.query(tile)
            if not len(ids):
                continue
            path = g.union_all(walks[ids]).intersection(tile)
            kerb = g.union_all(streets[traffic.query(path)])
            result.extend(parts(path.difference(kerb), 0.0001))
    return result


def render(original, roads, routes, drape, mesh, today, proposal, sea):
    from model3d.future_glb import triangles

    # Keep the surveyed comparison exactly reproducible, including its original
    # tunnel depiction. The proposal has its own terrain-following surfaces.
    road, source = routes["road"], routes["source"]
    motor, deck = routes["motor"], routes["deck"]
    major = roads["road_group"] == 0
    for name, mask in [("Streets", ~major), ("Arterials", major), ("Rail", None)]:
        rail = mask is None
        kind = "rail" if rail else "road"
        q = roads[kind + "_quads"]
        uv = roads[kind + "_uv"].copy()
        uv[:, :, 1] /= 5 if rail else 12
        tint = 0xEBE8DD if rail else 0xCBCAC5
        keep = np.ones(len(q), bool) if rail else mask
        today(
            name,
            original[kind + "_verts"][q[keep]].reshape(-1, 3),
            triangles(np.arange(4 * keep.sum()).reshape(-1, 4)),
            tint,
            uv=uv[keep].reshape(-1, 2),
        )
        if rail:
            ids = np.flatnonzero(g.area(routes["rail"]) > 0.001)
            shapes = routes["rail"][ids]
            elevated = ~sea.clear(shapes, 3)
        else:
            select = motor & (source >= 0) & mask[source]
            ids, shapes, elevated = source[select], road[select], deck[select]
        textured(
            drape,
            proposal,
            name,
            shapes,
            roads[kind + "_verts"][q[ids]],
            uv[ids],
            elevated,
            0.22 if rail else 0.16,
            tint,
        )
    # Unite adjoining footways and trim them at the kerb. The roadway owns
    # the crossing surface, with paint added only where both sides have paths.
    walks = paving_union(road[~motor & ~deck], road[motor & ~deck])
    drape.paving(mesh, walks, "Greenways", 0.13, 0xD3BD91)
    # Keep elevated pedestrian bridges on their decks.
    for shape, i in zip(road[~motor & deck], source[~motor & deck], strict=True):
        q = roads["road_verts"][roads["road_quads"][i]]
        a, b = (q[0] + q[3]) / 2, (q[1] + q[2]) / 2
        tris = g.get_parts(g.constrained_delaunay_triangles(shape))
        xy = g.get_coordinates(g.get_exterior_ring(tris)).reshape(-1, 4, 2)[:, :3].reshape(-1, 2)
        axis = b[:2] - a[:2]
        z = a[2] + (xy - a[:2]) @ axis * (b[2] - a[2]) / max(axis @ axis, 1e-8)
        mesh.add("Greenways", np.c_[xy, z], np.arange(len(xy)).reshape(-1, 3)[:, ::-1], np.array([211, 189, 145]))
    drape.paving(mesh, road[motor & (source < 0)], "Street links", 0.195, 0xCBCAC5)
