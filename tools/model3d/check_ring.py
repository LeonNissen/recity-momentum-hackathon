"""Audit the saved Ring City triangles and moving train corridors against the displayed city."""

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import shapely as g

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from model3d.future_plan import ROOT, require
from model3d.ring_clearance import Space, batches, segments


def vehicle_clearance(lines, meshes):
    """Check the train body against platforms, piers and crossing infrastructure.

    Project each nearby triangle onto the local grade plane. Allow rail contact
    below the chassis and the end stops beyond the shuttle's travel limits.
    """
    tracks = []
    for line in lines:
        if line["kind"] in {"sky", "monorail"}:
            xyz = np.array(line["pts"], dtype=float)
            if line["kind"] == "sky":
                for i, j in [(0, 1), (-1, -2)]:
                    delta = xyz[j] - xyz[i]
                    xyz[i] += delta * min(0.9, 2.6 / np.linalg.norm(delta))
            tracks.append(np.stack([xyz[:-1], xyz[1:]], 1))
    spans = np.concatenate(tracks)
    tree = g.STRtree(g.linestrings(spans[:, :, :2]))
    conflicts = Counter()
    for name, t in meshes:
        shapes = g.convex_hull(g.polygons(t[:, :, :2]))
        i, j = tree.query(shapes, predicate="dwithin", distance=1.88)
        start = spans[j, 0]
        delta = spans[j, 1] - start
        local = t[i] - start[:, None]
        along = np.einsum("ijk,ik->ij", local[:, :, :2], delta[:, :2]) / (delta[:, :2] ** 2).sum(1)[:, None]
        height = local[:, :, 2] - along * delta[:, 2, None]
        hit = (height.max(1) > 0.32) & (height.min(1) < 3.85)
        if hit.any():
            if not conflicts[name]:
                print(name, "train envelope", t[i[hit][0]].round(2))
            conflicts[name] += int(hit.sum())
    print("Train envelope conflicts", dict(conflicts))
    require(not conflicts, "Obstruction in train envelope")


def passenger_network(lines, stations):
    """Only coincident XYZ vertices count as connections. A crossing is not a transfer."""
    graph = defaultdict(set)
    entrances = {s["id"]: tuple(round(s[k], 4) for k in "xyz") for s in stations}
    require(len(entrances) == len(stations), "Duplicate station ID")
    lifts = {tuple(line["pts"][0]): line["pts"] for line in lines if line["kind"] == "transfer"}
    served = set()
    terminals = 0
    for line in lines:
        if line["kind"] not in {"sky", "tunnel", "transfer"}:
            continue
        pts = list(map(tuple, line["pts"]))
        for a, b in zip(pts, pts[1:]):
            graph[a].add(b)
            graph[b].add(a)
        if line["kind"] != "sky":
            continue
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
        stops = line.get("stops", [])
        ids = line.get("stationIds", [])
        require(len(ids) == len(stops) >= 2 and np.all(np.diff(stops) > 0), "Missing or unordered platforms")
        require(39 <= stops[0] <= 55 and 39 <= d[-1] - stops[-1] <= 55, "Train reverses away from terminal")
        terminals += 2
        for sid, stop in zip(ids, stops):
            i = np.argmin(abs(d - stop))
            require(abs(d[i] - stop) < 0.02, "Stop is off the guideway")
            access = lifts.get(pts[i], [])
            require(sid in entrances and entrances[sid] in map(tuple, access), f"Missing platform lift at {sid}")
            require(sid not in served, f"Duplicate platform {sid}")
            served.add(sid)
    require(served and served == {s["id"] for s in stations if s["sky"]}, "Unserved elevated station")
    seen, todo = set(), [next(iter(graph))]
    while todo:
        node = todo.pop()
        if node not in seen:
            seen.add(node)
            todo.extend(graph[node] - seen)
    require(len(seen) == len(graph) and set(entrances.values()) <= seen, "Disconnected passenger network")
    print(len(entrances), "connected stations,", len(served), "platforms,", terminals, "terminal stops")


def audit(folder, space=None):
    plan = json.loads((folder / "seattle-plan.json").read_text())
    ring = json.loads((folder / "seattle-ring-city.json").read_text())
    require(ring.get("modelId") == plan["modelId"], "Stale Ring City")
    if space is None:
        space = Space(batches(folder / "seattle-2080.glb", {"shared", "plan"}))
    passenger_network(ring["lines"], ring["stations"])
    for station in ring["stations"]:
        if not station["sky"]:
            continue
        path = np.asarray(station["walk"])
        require(np.linalg.norm(path[0, :2] - [station["x"], station["y"]]) < 0.01, "Walk misses lift")
        delta = np.diff(path, axis=0)
        require(np.all(abs(delta[:, 2]) <= 0.08 * np.linalg.norm(delta[:, :2], axis=1) + 0.001), "Steep lift approach")
        x, y, z = path[-1]
        require(abs(space.pavement_height(np.array([x, y]), z) - z) < 0.05, "Walk misses street level")
    conflicts = Counter()
    count = spans = 0
    for name, t in batches(folder / "seattle-ring-city.glb", {"ring"}):
        count += len(t)
        shapes = g.convex_hull(g.polygons(t[:, :, :2]))
        # Conservative even for sloped triangles. Foundations may enter water.
        walk = name == "Ring station walks"
        hit = space.tops(shapes, 0.02, allow_water=not walk, allow_paving=walk) >= t[:, :, 2].min(1) - 0.02
        if hit.any():
            if not conflicts[name]:
                print(name, "first suspect triangle", t[hit][0].round(2), flush=True)
            conflicts[name] += int(hit.sum())
    for line in ring["lines"]:
        if line["kind"] not in {"sky", "monorail"}:
            continue
        xyz = np.array(line["pts"], dtype=float)
        xy, z = xyz[:, :2], xyz[:, 2]
        lengths = np.linalg.norm(np.diff(xy, axis=0), axis=1)
        require(np.all(lengths > 0), "Duplicate guideway point")
        require(g.LineString(xy).is_simple, "Self-crossing guideway")
        require(np.max(abs(np.diff(z)) / lengths) < 0.0552, "Grade above 5.5%")
        if line["kind"] == "monorail":
            require(np.array_equal(xyz[0], xyz[-1]), "Open monorail seam")
        top = space.tops(segments(xy), 3)
        require(np.all(np.minimum(z[1:], z[:-1]) - top > 5), "Train corridor blocked")
        spans += len(lengths)
    print(count, "Ring triangles,", spans, "guideway segments. Potential conflicts", dict(conflicts))
    vehicle_clearance(ring["lines"], batches(folder / "seattle-ring-city.glb", {"ring"}))
    require(count and spans and not conflicts, "Review flagged geometry")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=ROOT / "twin/public/data/seattle")
    audit(parser.parse_args().folder)
