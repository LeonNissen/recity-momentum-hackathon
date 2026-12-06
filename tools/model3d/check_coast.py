"""Check waterfront foundations against the exported terrain, including retained maritime buildings."""

import argparse
import json
from pathlib import Path
import sys

import numpy as np
import shapely as g
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from model3d.check_future import original_cells, triangles, inset, massing, parts, retained_on_grassland  # noqa: E402
from model3d.future_coast import Coast  # noqa: E402
from model3d.future_plan import ROOT, read_plan, require  # noqa: E402
from model3d.future_space import retained_shapes  # noqa: E402
from model3d.prep import Projector  # noqa: E402


def audit(folder, source):
    plan = json.loads((folder / "seattle-plan.json").read_text())
    path = folder / "seattle-2080.glb"
    coast = Coast(dict(np.load(source / "terrain.npz")), plan["originUTM"])
    b = dict(np.load(source / "buildings.npz"))
    a = plan["architecture"]
    project = Projector(32610, *plan["origin"])
    cells, _, _, transform = read_plan(project)
    ids, needle = original_cells(b, transform, project)
    keep = ~np.isin(ids, [c["id"] for c in cells if not c["held"]]) & ~needle
    keep |= retained_on_grassland(cells, b, ids, transform, project) & ~needle
    keep[a["retiredContext"]] = False
    keep[a["portSources"]] = True
    keep[plan["harbour"]["wheelSource"]] = False
    from shapely.geometry import shape

    repairs = a.get("parcels", {})
    b["fitted"] = {int(i): shape(v) for i, v in repairs.get("retained", {}).items()}
    for i, poly in b["fitted"].items():
        keep[i] = not poly.is_empty
    original = retained_shapes(b, ~keep)
    require(not g.intersects(coast.water, original).any(), "Retained building intersects surveyed water")
    near = g.intersects(coast.water.buffer(120), original)
    shapes = list(original[near])
    bases = list(b["base"][keep][near])
    for i, row in enumerate(a["buildings"]):
        source_id, _, family, height, _, x, y, base, _ = row
        if coast.edge.query([x, y], distance_upper_bound=220)[0] > 220:
            continue
        if source_id is None:
            rings = a["infillFootprints"][str(i)]
            p = g.Polygon(rings[0], rings[1:])
        else:
            p = g.Polygon(b["xy"][b["start"][source_id] : b["start"][source_id + 1]])
            p = max(parts(g.make_valid(p)), key=lambda q: q.area).simplify(0.65)
            p = inset(p, min(0.8, np.sqrt(p.area) * 0.035))
            prior = a.get("proportions", {}).get("original", {}).get(str(i), height)
            p = massing(p, prior, family)[0][0]
            if str(source_id) in repairs.get("trimmed", {}):
                p = shape(repairs["trimmed"][str(source_id)])
        shapes.append(p)
        bases.append(base)
    xy, owner = g.get_coordinates(g.segmentize(shapes, 3), return_index=True)
    bases = np.asarray(bases)[owner]
    points = g.points(xy)
    terrain = np.full(len(xy), -np.inf)

    def batches(label, phase):
        for t in triangles(path, plan["planId"], label, phase):
            yield t[:, :, [0, 2, 1]].astype(float) * [1, -1, 1]

    # A centimetre allows for float32 export rounding. Test full projected
    # triangles, including faces that span a channel with three dry corners.
    interior = coast.water.buffer(-0.01)
    g.prepare(interior)
    tested = 0
    samples = g.STRtree(points)
    # Match samples to actual triangles. A millimetre accommodates the JSON
    # rounding of infill vertices at an edge of the float32 GLB.
    for name, phase in [("Ground", "shared"), ("Plan ground", "plan")]:
        for t in batches(name, phase):
            polys = g.polygons(t[:, :, :2])
            require(not g.intersects(interior, polys).any(), "Terrain face intrudes into surveyed water")
            tested += len(polys)
            ij, j = samples.query(polys, predicate="dwithin", distance=0.001)
            if not len(j):
                continue
            edge = t[ij, 1:] - t[ij, :1]
            valid = abs(np.linalg.det(edge[:, :, :2])) > 1e-7
            ij, j, edge = ij[valid], j[valid], edge[valid]
            uv = np.einsum("ij,ijk->ik", xy[j] - t[ij, 0, :2], np.linalg.inv(edge[:, :, :2]))
            z = t[ij, 0, 2] + (uv * edge[:, :, 2]).sum(1)
            np.maximum.at(terrain, j, z)
    print(f"{tested:,} ground triangles clear of basin interiors at 1 cm tolerance")
    require(np.isfinite(terrain).all(), f"{np.isneginf(terrain).sum()} base samples outside terrain")
    walls = np.concatenate(list(batches("Foundation walls", "plan"))).reshape(-1, 3)
    raised = bases - terrain > 0.05
    tree = cKDTree(walls[:, :2])
    hits = tree.query_ball_point(xy[raised], 0.006)
    gaps = sum(
        not len(h) or walls[h, 2].min() > ground + 0.05 or walls[h, 2].max() < base - 0.05
        for h, ground, base in zip(hits, terrain[raised], bases[raised], strict=True)
    )
    print(
        f"{len(shapes):,} waterfront buildings, {len(xy):,} perimeter samples, {raised.sum():,} needing support, {gaps} gaps over 5 cm"
    )
    require(gaps == 0, "Unsupported waterfront wall samples")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=ROOT / "twin/public/data/seattle")
    parser.add_argument("--input", type=Path, default=ROOT / "runs/model3d/seattle-2080/input")
    args = parser.parse_args()
    audit(args.folder, args.input)
