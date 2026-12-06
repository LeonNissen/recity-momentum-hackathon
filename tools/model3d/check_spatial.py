"""Independent plan-view intersection audit of rendered triangles and Today geometry comparison."""

import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path
import numpy as np
import shapely as g

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from model3d.check_future import triangles
from model3d.future_plan import ROOT, require

REBUILT_ROOFS = {"Rebuilt roofs", "Rebuilt terraces"}


def infill_footprints(folder):
    plan = json.loads((folder / "seattle-plan.json").read_text())
    architecture = plan.get("architecture")
    if not architecture:
        return None
    fields = architecture["fields"]
    shapes = []
    for index, row in enumerate(architecture["buildings"]):
        record = dict(zip(fields, row, strict=True))
        if record["source"] is None:
            rings = architecture["infillFootprints"][str(index)]
            # Exported glTF projection is east/south, sidecar is east/north.
            shapes.append(g.Polygon(np.asarray(rings[0]) * [1, -1], [np.asarray(r) * [1, -1] for r in rings[1:]]))
    return np.asarray(shapes, dtype=object)


def classify_inherited(key, cuts, infill):
    """Only inherited parcel/transport alignment can enter the review ledger.

    New infill, new water, planting and walks retain the zero-overlap gate.
    The original spatial plan already logged ambiguous original transport
    crossings rather than claiming they had been surveyed or solved.
    """
    if infill is None or key != "housing/transport":
        return cuts, np.array([], dtype=object)
    strict = np.zeros(len(cuts), bool)
    i, _ = infill.query(cuts, predicate="intersects")
    strict[i] = True
    return cuts[strict], cuts[~strict]


def layers(folder, phase):
    file = folder / ("seattle-today-delta.glb" if phase == "today" else "seattle-2080.glb")
    with file.open("rb") as f:
        size = struct.unpack("<5I", f.read(20))[3]
        doc = json.loads(f.read(size))
    for node in doc["nodes"]:
        if node.get("extras", {}).get("phase") == phase:
            name = node["name"]
            yield name, triangles(file, doc["extras"]["planId"], name, phase)


def analytical(folder):
    plan = json.loads((folder / "seattle-plan.json").read_text())
    fields = ["id", "before", "after", "built", "floors", "kind", "measure", "held", "hazard"]
    indices = [plan["fields"].index(k) for k in fields]
    return sorted(tuple(row[i] for i in indices) for row in plan["cells"])


def today(folder):
    # Partitioning between shared and delta can change. Compare every oriented
    # triangle's exact float32 coordinates, independent of tile and draw order.
    groups = {}
    for phase in ["shared", "today"]:
        for name, batches in layers(folder, phase):
            if name == "Original ground":
                name = "Ground"
            if name == "Local streets in project cells":
                name = "Streets"
            groups.setdefault(name, []).extend(
                np.ascontiguousarray(f).reshape(-1, 9).view("V36").reshape(-1).copy() for f in batches
            )
    return {k: (sum(map(len, v)), hashlib.sha256(np.sort(np.concatenate(v))).hexdigest()) for k, v in groups.items()}


def projected(batches):
    for f in batches:
        xy = f[:, :, [0, 2]].astype(float)
        p = g.polygons(xy)
        yield p[g.area(p) > 0.00001]


def components(polygons):
    from model3d.future_network import graph

    # Allow two millimetres for independent float32 tile rounding.
    edges = g.STRtree(polygons).query(polygons, predicate="dwithin", distance=0.002).T
    return graph(edges, len(polygons))


def fitted_network(folder):
    plan = json.loads((folder / "seattle-plan.json").read_text())
    return "surfaceComponents" in plan.get("summary", {}).get("spatial", {})


def street_access(folder):
    """Check the exported pavement itself, including cuts at tile and terrain seams."""
    names = {"Streets", "Arterials", "Greenways", "Street links"}
    # Dissolve local batches first. This bounds memory on multi-million-face
    # exports. Use the same millimetre precision as the overlap audit and a
    # two-millimetre allowance for independent float32 seams.
    parts = []
    count = 0
    for phase in ("shared", "plan"):
        for name, batches in layers(folder, phase):
            if name not in names:
                continue
            for batch in projected(batches):
                count += len(batch)
                for start in range(0, len(batch), 2000):
                    merged = g.union_all(batch[start:start + 2000], grid_size=0.001)
                    parts.extend(g.get_parts(merged))
    require(len(parts) > 0, "Missing rendered street surfaces")
    pieces = np.asarray(parts, dtype=object)
    labels = components(pieces)
    counts = np.bincount(labels)
    isolated = pieces[labels != counts.argmax()]
    require(len(counts) == 1, f"{len(counts)} rendered street components, isolated bounds {g.bounds(isolated[:5])}")
    print(f"{count} rendered street and greenway triangles form one plan-view component.")


def access(folder):
    groups = [*layers(folder, "shared"), *layers(folder, "plan")]

    def collect(names):
        parts = [p for n, b in groups if n in names for p in projected(b)]
        return np.concatenate(parts) if parts else np.array([], dtype=object)

    infill = infill_footprints(folder)
    if infill is None:
        roofs = collect({"Homes"})
    else:
        # Existing-source parcels keep protected existing street links. Only
        # newly positioned infill promises a modelled front door. Extract its
        # actual rendered roof triangles before testing path connectivity.
        index = g.STRtree(infill)
        pieces = []
        seen = set()
        for name, batches in groups:
            if name not in REBUILT_ROOFS:
                continue
            for batch in projected(batches):
                i, j = index.query(batch, predicate="intersects")
                seen.update(j)
                pieces.append(batch[np.unique(i)])
        require(len(seen) == len(infill), "New infill footprint without rendered roof")
        roofs = np.concatenate(pieces) if pieces else np.array([], dtype=object)
    paths = collect({"Paths"})
    require(len(roofs) > 0 and len(paths) > 0, "Missing rendered housing or paths")
    blocks = components(roofs)
    walks = components(paths)
    index = g.STRtree(paths)
    i, _ = index.query(roofs, predicate="dwithin", distance=0.002)
    missing = set(blocks) - set(blocks[i])
    require(not missing, f"{len(missing)} rendered buildings lack a walk")
    connected = set()
    for name, batches in groups:
        if name in {"Streets", "Greenways", "Arterials", "Street links"}:
            for batch in projected(batches):
                _, j = index.query(batch, predicate="dwithin", distance=0.002)
                connected.update(walks[j])
    missing = set(walks) - connected
    require(not missing, f"{len(missing)} rendered walk components lack a street")
    print(
        f"{len(set(blocks))} rendered {'new-infill' if infill is not None else 'housing'} footprints meet walks. All {len(connected)} walk components meet streets."
    )


def park_access(folder):
    """Trace the actual gravel and timber triangles to city streets in plan view."""
    from model3d.queen_anne import footprint

    plan = json.loads((folder / "seattle-plan.json").read_text())
    if "queenAnne" not in plan["summary"]["spatial"]:
        return
    cells = [dict(zip(plan["fields"], row, strict=True)) for row in plan["cells"]]
    # Allow centimetre-scale rounding when projecting the GLB back to metres.
    site = footprint(cells).buffer(0.01)
    g.prepare(site)
    for name, batches in layers(folder, "plan"):
        if name in {"Park trails", "Queen Anne timber", "Park habitat", "Sedges", "Meadow flowers"}:
            for batch in batches:
                xyz = batch.reshape(-1, 3)
                require(g.contains_xy(site, xyz[:, 0], -xyz[:, 2]).all(), f"{name} outside Queen Anne park")
    groups = [*layers(folder, "shared"), *layers(folder, "plan")]

    def collect(name):
        return np.concatenate([p for n, b in groups if n == name for p in projected(b)])

    gravel = collect("Park trails")
    timber = collect("Queen Anne timber")
    pieces = np.r_[gravel, timber]
    labels = components(pieces)
    index = g.STRtree(pieces)
    connected = set()
    for name, batches in groups:
        if name in {"Streets", "Greenways", "Arterials", "Street links"}:
            for batch in projected(batches):
                _, j = index.query(batch, predicate="dwithin", distance=0.003)
                connected.update(labels[j])
    missing = set(labels[: len(gravel)]) - connected
    require(not missing, f"{len(missing)} disconnected Queen Anne trail components")
    print(f"Queen Anne: {len(gravel)} gravel and {len(timber)} timber triangles checked. All gravel reaches streets.")


def landings(folder):
    """Check both ends against rendered deck and street triangles in 3D.

    Coordinates in the site register are rounded to millimetres. Allow 3 mm
    horizontally for this and GLB float32 rounding, then compare heights.
    """
    plan = json.loads((folder / "seattle-plan.json").read_text())
    spans = plan["summary"]["spatial"].get("boardwalks", [])
    if not spans:
        return
    xy = np.asarray([s["ends"] for s in spans]).reshape(-1, 2) * [1, -1]
    points = g.STRtree(g.points(xy))
    decks, streets = ([[] for _ in xy] for _ in range(2))
    for phase in ("shared", "plan"):
        for name, batches in layers(folder, phase):
            if name not in {"Park timber", "Streets", "Greenways", "Arterials", "Street links"}:
                continue
            heights = decks if name == "Park timber" else streets
            for tris in batches:
                flat = tris[:, :, [0, 2]].astype(float)
                i, j = points.query(g.polygons(flat), predicate="dwithin", distance=0.003)
                for a, b in zip(i, j):
                    uv = (flat[a, 1:] - flat[a, 0]).T
                    if abs(np.linalg.det(uv)) < 1e-6:
                        continue
                    weights = np.linalg.solve(uv, xy[b] - flat[a, 0])
                    heights[b].append(tris[a, 0, 1] + weights @ (tris[a, 1:, 1] - tris[a, 0, 1]))
    gaps = [min((abs(a - b) for a in deck for b in road), default=np.inf) for deck, road in zip(decks, streets)]
    require(max(gaps) < 0.04, f"Boardwalk landing height mismatch {max(gaps)}")
    print(f"{len(gaps)} boardwalk ends meet rendered streets, largest height difference {max(gaps):.3f} m")


def audit(folder, *, retained=True):
    groups = [*layers(folder, "shared"), *layers(folder, "plan")]

    def polygons(names):
        parts = [p for n, b in groups if n in names for p in projected(b)]
        return np.concatenate(parts) if parts else np.array([], dtype=object)

    infill = infill_footprints(folder)
    infill_index = None if infill is None else g.STRtree(infill)
    roofs = polygons({"Homes"} if infill is None else REBUILT_ROOFS)
    water = polygons({"Canals", "Ponds", "Marsh"})
    crowns = polygons({"Planting", "Existing canopy"})
    trees = {"housing": g.STRtree(roofs), "water": g.STRtree(water), "canopy": g.STRtree(crowns)}
    overlaps = {
        key: []
        for key in [
            "housing/transport",
            "water/transport",
            "housing/water",
            "walk/water",
            "walk/housing",
            "canopy/transport",
            "walk/canopy",
            "canopy/water",
        ]
    }
    fitted = fitted_network(folder)
    inherited = {"housing/transport": []}

    def compare(key, shapes, index):
        i, j = index.query(shapes, predicate="intersects")
        if not len(i):
            return
        cuts = g.intersection(shapes[i], index.geometries[j])
        # A walk terminates flush at the wall. Independent float32 rounding
        # can shift the cut by a millimetre at Seattle's outer coordinates.
        if key == "walk/housing":
            cuts = g.buffer(cuts, -0.002)
        cuts = cuts[g.area(cuts) > 0.00001]
        strict, review = classify_inherited(key, cuts, None if fitted else infill_index)
        overlaps[key].extend(strict)
        if len(review):
            inherited[key].extend(review)

    compare("housing/water", water, trees["housing"])
    compare("canopy/water", water, trees["canopy"])
    if retained:
        # Earlier proposals deliberately included rooftop trees. Only the
        # new ground planting scheme promises clearance from all roofs.
        overlaps["canopy/housing"] = []
        compare("canopy/housing", roofs, trees["canopy"])
        for label in trees:
            overlaps[label + "/retained"] = []
        heritage = polygons({"Seattle roofs", "Shingle roofs", "Fitted roofs"})
        for label, index in trees.items():
            compare(label + "/retained", heritage, index)
        if fitted:
            trees["heritage"] = g.STRtree(heritage)
            overlaps.update({"heritage/transport": [], "walk/heritage": []})
    for name, batches in groups:
        if name in {
            "Streets",
            "Greenways",
            "Arterials",
            "Rail",
            "Street links",
            "Rail repairs",
            "Local crossings",
            "Paths",
            "Park trails",
        }:
            for shapes in projected(batches):
                for label, index in trees.items():
                    compare(
                        "walk/" + label if name in {"Paths", "Park trails"} else label + "/transport", shapes, index
                    )
    if infill is not None and not fitted:
        print(
            "Inherited source-parcel alignment review overlap m² (not certified clear)",
            {key: round(g.union_all(value, grid_size=0.001).area, 3) for key, value in inherited.items()},
            flush=True,
        )
    return {key: round(g.union_all(value, grid_size=0.001).area, 3) for key, value in overlaps.items()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--folder", type=Path, default=ROOT / "twin/public/data/seattle")
    args = parser.parse_args()
    if args.baseline:
        print("Baseline overlap m²", audit(args.baseline, retained=False), flush=True)
        cells = analytical(args.baseline)
        require(cells == analytical(args.folder), "Analytical grid changed")
        print("Identical analytical cell records", len(cells), flush=True)
        original = today(args.baseline)
        current = today(args.folder)
        require(original == current, "Today changed " + str([k for k in original if original[k] != current.get(k)]))
        print("Identical Today triangles", sum(n for n, _ in original.values()), flush=True)
    if fitted_network(args.folder):
        street_access(args.folder)
    access(args.folder)
    park_access(args.folder)
    landings(args.folder)
    result = audit(args.folder)
    print("Proposal overlap m²", result)
    require(max(result.values()) < 0.1, "Rendered overlap exceeds float tolerance")
