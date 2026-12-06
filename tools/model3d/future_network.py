"""Retire complete links, preserving motor access separately from pedestrian connectivity."""

from collections import deque

import numpy as np
import shapely as g
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components


def graph(edges, n):
    return connected_components(coo_matrix((np.ones(len(edges)), edges.T), shape=(n, n)), directed=False)[1]


def connected_subset(edges, mandatory, cost):
    """Contract mandatory links, connect terminals cheaply, then peel unused branches."""
    n = int(edges.max()) + 1
    parent = graph(edges[mandatory], n)
    # Component numbers are not node indices. Give each a separate union-find root.
    endpoints = parent[edges]
    roots = np.arange(parent.max() + 1)

    def find(i):
        while roots[i] != i:
            roots[i] = roots[roots[i]]
            i = roots[i]
        return i

    keep = mandatory.copy()
    incident = {}
    for k in np.argsort(cost, kind="stable"):
        if mandatory[k]:
            continue
        a, b = endpoints[k]
        i, j = find(a), find(b)
        if i != j:
            roots[i] = j
            keep[k] = True
            for u in (a, b):
                incident.setdefault(u, set()).add(k)
    terminal = set(endpoints[mandatory].ravel())
    queue = deque(i for i, e in incident.items() if len(e) == 1 and i not in terminal)
    while queue:
        i = queue.popleft()
        if not incident[i]:
            continue
        k = incident[i].pop()
        keep[k] = False
        j = endpoints[k].sum() - i
        incident[j].remove(k)
        if j not in terminal and len(incident[j]) == 1:
            queue.append(j)
    before, after = graph(edges, n), graph(edges[keep], n)
    nodes = np.unique(edges[keep])
    if len(np.unique(before[nodes])) != len(np.unique(after[nodes])):
        raise ValueError("Retirement disconnected surviving streets")
    return keep


def ribbons(roads, kind):
    q = roads[kind + "_verts"][roads[kind + "_quads"], :2].astype(float)
    # Include the full swept width, even at sharp bends with inverted quads.
    return g.convex_hull(g.polygons(q)), (q[:, :2] + q[:, 3:1:-1]) / 2


def network(roads, surface, retained, homes, sites, stats):
    road, xy = ribbons(roads, "road")
    rail, _ = ribbons(roads, "rail")
    group = roads["road_group"]
    # Weld only coincident surveyed vertices. Crossing a viaduct in plan is not a junction.
    points, inv = np.unique(np.round(xy.reshape(-1, 2), 2), axis=0, return_inverse=True)
    edges = inv.reshape(-1, 2)
    centre = xy.mean(1)
    length = np.linalg.norm(xy[:, 1] - xy[:, 0], axis=1)
    restore = surface.restoration(*centre.T)
    coast = getattr(surface, "coast", None)
    if coast:
        restore = np.maximum(restore, g.contains_xy(coast.belt, *centre.T).astype(float))
    candidate = ((group != 0) & ((restore > 0.36) | surface.changed(centre))) | (
        (roads["road_width"] == 10) & (restore > 0.65)
    )
    if coast:
        candidate |= (group != 0) & g.contains_xy(coast.water, *centre.T)
        candidate[g.contains_xy(coast.port, *centre.T)] = False
    drive = np.flatnonzero(group < 2)
    access = np.vstack([retained, [[c["x"], c["y"]] for c in homes + sites if "x" in c]])
    nearest = drive[g.STRtree(road[drive]).nearest(g.points(access))]
    candidate[nearest] = False
    # Keep or retire a whole junction-to-junction run. A project boundary or
    # a protected driveway must never cut a street in the middle of a block.
    deg = np.bincount(edges.ravel(), minlength=len(points))
    join = (deg[edges[:-1, 1]] == 2) & (edges[:-1, 1] == edges[1:, 0]) & (group[:-1] == group[1:])
    runs = np.cumsum(np.r_[True, ~join]) - 1
    starts = np.flatnonzero(np.r_[True, ~join])
    ends = np.r_[starts[1:] - 1, len(edges) - 1]
    links = np.c_[edges[starts, 0], edges[ends, 1]]
    optional = np.logical_and.reduceat(candidate, starts)
    # A few metres outside a project used to preserve a whole abandoned
    # service drive. Allow retirement across that seam only without frontage.
    protected = np.zeros(len(group), bool)
    protected[nearest] = True
    service = (group == 1) & (roads["road_width"] <= 4) & ~protected
    fringe = np.add.reduceat(length * ~candidate, starts)
    optional |= (
        np.logical_and.reduceat(service, starts) & (fringe < 12) & (fringe < 0.2 * np.add.reduceat(length, starts))
    )
    cost = np.add.reduceat(length * (1 + 3 * restore), starts)
    motor = group[starts] < 2
    mandatory = ~optional
    mandatory[motor] = connected_subset(links[motor], mandatory[motor], cost[motor])
    chosen = connected_subset(links, mandatory, cost)
    # Reopening a link for walkers may also expose a motor stub. Close
    # both graphs under reconnection and continuation until neither changes.
    while True:
        count = chosen.sum()
        chosen[motor] = finish_links(links[motor], chosen[motor], cost[motor], len(points))
        chosen = finish_links(links, chosen, cost, len(points))
        if chosen.sum() == count:
            break
    # Some local links survive solely to join walking routes. Test a second
    # motor backbone on the surviving graph. Preserve frontage, major routes,
    # component connectivity and continuations at every remaining junction.
    eligible = optional & np.logical_and.reduceat((group == 1) & (roads["road_width"] <= 7) & (restore > 0.42), starts)
    driving = chosen & motor
    keep_motor = finish_links(links[driving], ~eligible[driving], cost[driving], len(points))
    convert = np.zeros_like(chosen)
    convert[driving] = ~keep_motor
    converted = convert[runs]
    if converted[nearest].any():
        raise ValueError("Converted protected motor frontage")
    stats["convertedLinks"] = int(convert.sum())
    stats["convertedKm"] = round(float(length[converted].sum() / 1000), 2)
    keep = chosen[runs]
    if not keep[nearest].all():
        raise ValueError("Lost frontage or introduced a dead end")
    stats.update(
        retiredLinks=int((~chosen).sum()),
        retiredKm=round(length[~keep].sum() / 1000, 2),
        protectedAccessPoints=len(nearest),
        newDeadEnds=0,
        railQuads=len(rail),
    )
    components = graph(edges[keep], len(points))
    label = components[edges[:, 0]]
    motor_length = np.bincount(label, weights=length * keep * (group < 2) * ~converted)
    # Do not route a front door to an isolated mapped footpath or parking spur.
    reachable = motor_length[label[keep]] >= 250
    stats["streetComponents"] = int(len(np.unique(label[keep])))
    stats["retiredPathKm"] = round(float(length[~keep & (group == 2)].sum() / 1000), 2)
    return ~keep, road[keep], rail, xy[keep], group[keep], roads["road_width"][keep], reachable, converted


def finish_links(links, chosen, cost, n):
    chosen = connected_subset(links, chosen, cost)
    # Restore the cheapest continuation at a newly exposed stub, all the
    # way to another live node or an original terminus.
    degree = np.bincount(links.ravel(), minlength=n)
    live = np.bincount(links[chosen].ravel(), minlength=n)
    unused = {}
    for k in np.flatnonzero(~chosen):
        for i in links[k]:
            unused.setdefault(i, []).append(k)
    queue = deque(np.flatnonzero((live == 1) & (degree > 1)))
    while queue:
        i = queue.popleft()
        if live[i] != 1 or degree[i] <= 1:
            continue
        k = min((k for k in unused[i] if not chosen[k]), key=lambda k: cost[k])
        chosen[k] = True
        j = links[k].sum() - i
        live[i] += 1
        live[j] += 1
        queue.append(j)
    if np.any((live == 1) & (degree > 1)):
        raise ValueError("Introduced a street stub")
    return chosen


def bridges(roads, retired, sea, mesh, stats):
    """Give existing over-water ribbons a structural depth and spaced supports.
    Keep surveyed alignments and the source model's assumed crossing elevation."""
    from model3d.future_design import _quad
    from model3d.future_glb import rgb

    spans = 0
    for kind in ("road", "rail"):
        q = roads[kind + "_verts"][roads[kind + "_quads"]]
        active = np.ones(len(q), bool) if kind == "rail" else ~retired
        if kind == "rail" and "rail_tunnel" in roads:
            active &= ~roads["rail_tunnel"]
        mid = q.mean(1)
        wet = active & ~sea.clear(g.points(mid[:, :2]))
        deck = q[wet].astype(float)
        spans += len(deck)
        if not len(deck):
            continue
        drop = np.array([0, 0, 0.85])
        for a, b in [(0, 1), (2, 3)]:
            _quad(
                mesh.add,
                "Bridge girders",
                np.stack([deck[:, a], deck[:, b], deck[:, b] - drop, deck[:, a] - drop], 1),
                rgb(0x877969),
            )
        _quad(mesh.add, "Bridge girders", deck - drop, rgb(0x776E65))
        uv = roads[kind + "_uv"][wet, :, 1]
        piers = mid[wet][np.floor(uv[:, 0] / 32) != np.floor(uv[:, 1] / 32)]
        if len(piers):
            cap = piers[:, None] + np.array(
                [[-0.65, -0.65, -0.8], [0.65, -0.65, -0.8], [0.65, 0.65, -0.8], [-0.65, 0.65, -0.8]]
            )
            for i in range(4):
                a, b = cap[:, i], cap[:, (i + 1) % 4]
                _quad(mesh.add, "Bridge piers", np.stack([a, b, b - [0, 0, 12], a - [0, 0, 12]], 1), rgb(0xA99E8D))
    stats["supportedDeckQuads"] = spans


def fit_corridors(roads, retired, old, t, surface, stats, review, converted, fixed):
    """Taper assumed widths where frontage is tight. Preserve centre lines,
    minimum usable widths and ambiguous mapped crossings for explicit review."""
    from scipy.ndimage import distance_transform_edt
    from model3d.future_edges import sample_grid

    result = dict(roads)
    buildings = g.STRtree(old)
    # Transition off decks over a 65 m approach, retaining clearance at shore.
    dry = distance_transform_edt(~t["wet"], sampling=(25, 17))
    for kind in ("road", "rail"):
        original = roads[kind + "_verts"]
        q = roads[kind + "_quads"]
        active = ~retired if kind == "road" else np.ones(len(q), bool)
        v = original.copy()
        result[kind + "_verts"] = v
        n = len(v) // 2
        centre = (v[:n, :2].astype(float) + v[n:, :2]) / 2
        rc = surface.terms(*centre.T) @ surface.coeff
        base = sample_grid(t["z"], rc)
        water = sample_grid(t["water_level"], rc)
        distance = sample_grid(dry, rc)
        lift = original[:n, 2] - np.maximum(surface.ground(*centre.T), water + 4)
        deck = np.maximum(base, water + 4 - distance * 4 / 65) + np.clip(lift, 0.12, 0.32)
        lower = (distance > 0) & (v[:n, 2] > deck + 0.06) & (base < water + 4)
        v[:n, 2][lower] = deck[lower]
        v[n:, 2][lower] = deck[lower]
        coast = getattr(surface, "coast", None)
        if coast:
            near = coast.edge.query(centre, distance_upper_bound=90)[0] < 90
            v[:n, 2][near] = deck[near]
            v[n:, 2][near] = deck[near]
        strips, xy = ribbons(roads, kind)
        ids = np.flatnonzero(active)
        i, j = buildings.query(strips[ids], predicate="intersects")
        affected = ids[i]
        stats[kind + "SourcePairs"] = len(i)
        if kind == "road":
            clearance = g.distance(g.linestrings(xy[affected]), old[j]) - 0.25
            width = roads["road_width"][affected]
            minimum = np.minimum(width, np.choose(roads["road_group"][affected], [8.0, 3.4, 1.6]))
            ratio = np.clip(np.maximum(minimum, 2 * clearance) / width, 0.0, 1.0)
            # Keep through paths in restored landscapes as permeable walks.
            # Reclaim excess paving on wide pedestrian ribbons. Retain cycle width.
            restored = surface.restoration(*xy.mean(1).T)
            if coast:
                restored = np.maximum(restored, g.contains_xy(coast.belt, *xy.mean(1).T))
            green = converted | (
                active & (roads["road_group"] == 2) & ((restored > 0.42) | surface.changed(xy.mean(1)))
            )
            # Keep two-way local access through parks, with unmarked pavement.
            calm = active & ~green & (roads["road_group"] == 1) & (roads["road_width"] == 7) & (restored > 0.42)
            stats["calmedKm"] = round(float(np.linalg.norm(xy[calm, 1] - xy[calm, 0], axis=1).sum() / 1000), 2)
            result["green"] = green
            stats["greenPathKm"] = round(float(np.linalg.norm(xy[green, 1] - xy[green, 0], axis=1).sum() / 1000), 2)
            scale = np.ones(n)
            np.minimum.at(scale, q[calm, 2:], 6.2 / 7)
            np.minimum.at(scale, q[green, 2:], np.minimum(1, 3.0 / roads["road_width"][green, None]))
            np.minimum.at(scale, q[affected, 2:], ratio[:, None])
            for side in (v[:n], v[n:]):
                narrow = scale < 1
                side[narrow, :2] = centre[narrow] + (side[narrow, :2] - centre[narrow]) * scale[narrow, None]
            stats["taperedSections"] = int(narrow.sum())
            result["eased"] = ease_edges(result, active, buildings, fixed, surface.ground)
            stats["easedQuads"] = len(result["eased"])
        updated, _ = ribbons(result, kind)
        i, j = buildings.query(updated[ids], predicate="intersects")
        stats[kind + "RemainingPairs"] = len(i)
        # Preserve ambiguous inherited structures and give reviewers locations.
        # One occupied ring may intersect several successive ribbon segments.
        cuts = g.intersection(updated[ids[i]], old[j])
        area = g.area(cuts)
        take = area > 0.1
        for index, point, size in zip(ids[i[take]], g.get_coordinates(g.point_on_surface(cuts[take])), area[take]):
            review.append((point, dict(layer=kind, sourceQuad=int(index), overlapM2=round(float(size), 2))))
        stats[kind + "ReviewPairs"] = int(take.sum())
        stats[kind + "LoweredSections"] = int(lower.sum())
    return result


def close_gaps(roads, retired, barriers, mesh, stats):
    """Join only short, facing, same-class ends. Never infer a junction at
    a crossing or extend a siding or street through a building or water."""
    from scipy.spatial import cKDTree
    from model3d.future_design import _quad
    from model3d.future_glb import rgb

    added = []
    for kind in ("road", "rail"):
        q = roads[kind + "_verts"][roads[kind + "_quads"]].astype(float)
        if kind == "road":
            q = q[~retired]
            classes = roads["road_group"][~retired]
            widths = roads["road_width"][~retired]
        strips = g.STRtree(g.convex_hull(g.polygons(q[:, :, :2])))
        sections = q[:, [0, 3, 2, 1]].reshape(-1, 2, 3)
        centre = sections.mean(1)
        _, inv, counts = np.unique(centre[:, :2].round(2), axis=0, return_inverse=True, return_counts=True)
        ends = np.flatnonzero(counts[inv.ravel()] == 1)
        a, b = cKDTree(centre[ends, :2]).query_pairs(12, output_type="ndarray").T
        pairs = np.c_[ends[a], ends[b]]
        used = set()
        before = len(added)
        for i, j in pairs:
            if i in used or j in used or i // 2 == j // 2:
                continue
            if kind == "road":
                if classes[i // 2] != classes[j // 2] or classes[i // 2] == 0 or widths[i // 2] != widths[j // 2]:
                    continue
            delta = centre[j] - centre[i]
            distance = np.linalg.norm(delta[:2])
            if distance < 0.15 or abs(delta[2]) > 0.08 * distance + 0.1:
                continue
            tangents = centre[[i, j], :2] - centre[[i ^ 1, j ^ 1], :2]
            cosine = (tangents @ delta[:2]) / np.maximum(0.001, np.linalg.norm(tangents, axis=1) * distance)
            if cosine[0] < 0.94 or cosine[1] > -0.94:
                continue
            strip = np.vstack([sections[i], sections[j]])
            shape = g.Polygon(strip[:, :2])
            if (
                not shape.is_valid
                or not barriers[kind].clear([shape], 0.4)[0]
                or any(shape.intersects(p) for p in added)
            ):
                continue
            if set(strips.query(shape, predicate="intersects")) - {i // 2, j // 2}:
                continue
            _quad(mesh.add, "Rail repairs" if kind == "rail" else "Street links", strip[None], rgb(0xCBCAC5))
            added.append(shape)
            used.update([i, j])
        stats[kind + "GapsJoined"] = len(added) - before
    return added


def ease_edges(roads, active, buildings, fixed, ground):
    """Shift a local strip around a projecting corner without moving any junction.

    Keep the surveyed centre inside the pavement, keep both adjacent sections
    clear, and never move a deck, rail line, major road or shared endpoint.
    """
    strips, xy = ribbons(roads, "road")
    q, v = roads["road_quads"], roads["road_verts"]
    hits = np.zeros(len(q), bool)
    hits[buildings.query(strips, predicate="intersects")[0]] = True
    # Only internal sections of a continuous source polyline can move.
    _, inv, counts = np.unique(xy.reshape(-1, 2).round(2), axis=0, return_inverse=True, return_counts=True)
    degree = counts[inv.reshape(-1, 2)[:, 1]]
    minor = active & (roads["road_group"] != 0)
    candidates = np.flatnonzero(
        minor[:-1] & minor[1:] & (hits[:-1] | hits[1:]) & (degree[:-1] == 2) & (q[:-1, 2] == q[1:, 3])
    )
    traffic = g.STRtree(strips)
    shifted = []
    for i in candidates:
        pair = q[i : i + 2]
        ids = q[i, 1:3]
        centre = xy[i, 1]
        half = v[ids[1], :2].astype(float) - centre
        radius = np.linalg.norm(half)
        reach = min(np.linalg.norm(xy[i, 0] - centre), np.linalg.norm(xy[i + 1, 1] - centre))
        limit = min(radius - 0.18, 0.18 * reach, 2.4)
        if limit < 0.25 or abs(v[ids[0], 2] - ground(*centre)) > 0.5:
            continue
        original = v[pair, :2].astype(float)
        if not len(buildings.query(g.polygons(original), predicate="intersects")[0]):
            continue
        for offset in (np.linspace(limit / 4, limit, 4)[:, None] * [1, -1]).ravel():
            move = half * (offset / radius)
            trial = original.copy()
            trial[0, 1:3] += move
            trial[1, [0, 3]] += move
            shapes = g.polygons(trial)
            if not g.is_valid(shapes).all() or len(buildings.query(shapes, predicate="dwithin", distance=0.12)[0]):
                continue
            if len(fixed.query(shapes, predicate="intersects")[0]):
                continue
            # Leave other corridors a full adjustment radius. Adjacent strips
            # still meet on their unchanged outer sections.
            nearby = traffic.query(g.Point(centre + move), predicate="dwithin", distance=radius + 2.5)
            if any(active[j] and j not in (i, i + 1) for j in nearby):
                continue
            v[ids, :2] += move
            v[ids, 2] += float(ground(*(centre + move)) - ground(*centre))
            shifted.extend([i, i + 1])
            break
    return np.unique(shifted).astype(int)
