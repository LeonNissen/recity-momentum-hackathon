"""Fit illustrative assemblies to the actual top roof, preserving holes and setbacks."""

import json
import sys
from pathlib import Path

import numpy as np
import shapely as sh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components


def fit(rows, t):
    """Return plan index, xyz, width, depth, height, angle, levels and timber flag.

    Rows follow future_architecture.FIELDS. Group horizontal triangles by shared
    3D corners before matching roof elevation and plan centroid. The footprint
    of the entire assembly, including the slab, must clear the roof boundary.
    """
    if not len(rows) or not len(t):
        return np.empty((0, 10))
    xy = np.array([r[5:7] for r in rows])
    h = np.array([r[3] for r in rows])
    z = np.array([r[7] for r in rows]) + h

    _, ids = np.unique(t.reshape(-1, 3), axis=0, return_inverse=True)
    ids = ids.reshape(-1, 3)
    a, b, c = ids.T
    _, cc = connected_components(
        coo_matrix((np.ones(2 * len(a)), (np.r_[a, b], np.r_[b, c])), shape=(ids.max() + 1,) * 2), directed=False
    )
    groups = cc[a]
    ix = np.argsort(groups)
    cuts = np.r_[0, np.where(np.diff(groups[ix]))[0] + 1, len(ix)]
    tri = sh.polygons(t[ix, :, :2].astype(float))
    roof = np.array([sh.union_all(tri[i:j]) for i, j in zip(cuts, cuts[1:])])
    rz = t[ix[cuts[:-1]], 0, 2]
    ok = sh.is_valid(roof) & (sh.get_type_id(roof) == 3) & (sh.area(roof) > 3)
    roof, rz = roof[ok], rz[ok]
    print("roof polygons", len(roof))
    i, j = sh.STRtree(roof).query(sh.points(xy), predicate="dwithin", distance=60)
    dist = np.linalg.norm(xy[i] - sh.get_coordinates(sh.centroid(roof[j])), axis=1)
    valid = (abs(z[i] - rz[j]) < 0.0012) & (dist < np.maximum(2, np.sqrt(np.array([r[4] for r in rows])[i]) * 0.65))
    i, j = i[valid], j[valid]
    # Reject uncertain matches where multiple buildings could own the same roof.
    one = (np.bincount(i)[i] == 1) & (np.bincount(j)[j] == 1)
    i, j = i[one], j[one]
    roof = roof[j]
    print("matched", len(i))
    if not len(i):
        return np.empty((0, 10))
    circle = sh.maximum_inscribed_circle(roof, tolerance=0.04)
    center = sh.get_coordinates(sh.get_point(circle, 0))
    r = sh.length(circle)
    with np.errstate(divide="ignore", invalid="ignore"):
        rect = sh.get_coordinates(sh.oriented_envelope(roof)).reshape(-1, 5, 2)
    edges = np.diff(rect, axis=1)
    u = edges[np.arange(len(i)), np.linalg.norm(edges, axis=2).argmax(axis=1)]
    u /= np.linalg.norm(u, axis=1)[:, None]
    v = np.column_stack((-u[:, 1], u[:, 0]))
    timber = np.array([rows[k][2] == "Timber row" and h[k] < 20 for k in i])
    w = np.minimum(np.maximum(0, r - 0.28) * 1.33, np.where(timber, 4.6, np.clip(h[i] * 0.16, 4.4, 14)))
    depth = w * 0.84
    corners = (
        center[:, None, :]
        + (w[:, None] * u)[:, None, :] * np.array([-0.5, 0.5, 0.5, -0.5])[None, :, None]
        + (depth[:, None] * v)[:, None, :] * np.array([-0.5, -0.5, 0.5, 0.5])[None, :, None]
    )
    clear = sh.contains(roof, sh.polygons(corners)) & (sh.distance(sh.boundary(roof), sh.polygons(corners)) > 0.20)
    keep = clear & (w >= np.where(timber, 1.55, 2.05))
    levels = np.array([rows[k][8] for k in i])
    data = np.column_stack(
        [i, center, z[i] - h[i] + 0.04, w, depth, h[i] - 0.10, np.arctan2(u[:, 1], u[:, 0]), levels, timber]
    )[keep]
    return data


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    rows = json.loads((folder / "rows.json").read_text())
    np.save(folder / "fit.npy", fit(rows, np.load(folder / "roofs.npy")))
