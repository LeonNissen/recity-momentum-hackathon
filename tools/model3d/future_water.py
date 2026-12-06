"""Illustrative connected wetland beds. No flow, depth or protection is inferred here."""

import numpy as np

from model3d.future_glb import rgb


def clip_positive(points, values, triangles):
    """Clip a linear scalar field at zero. Adjacent triangles share the same crossing vertex."""
    inside = values[triangles] > 0
    count = inside.sum(axis=1)
    faces = [triangles[count == 3]]
    crossings = []
    for n in (1, 2):
        mask = count == n
        # Rotate to put the odd vertex first, preserving winding.
        first = np.argmax(inside[mask] == (n == 1), axis=1)
        a, b, c = np.take_along_axis(triangles[mask], (first[:, None] + np.arange(3)) % 3, axis=1).T
        start = len(points) + sum(len(e) for e in crossings)
        ab = start + np.arange(len(a))
        ac = ab + len(a)
        crossings.extend([np.c_[a, b], np.c_[a, c]])
        if n == 1:
            faces.append(np.c_[a, ab, ac])
        else:
            faces.extend([np.c_[ab, b, c], np.c_[ab, c, ac]])
    edges, inverse = np.unique(np.sort(np.concatenate(crossings), axis=1), axis=0, return_inverse=True)
    a, b = edges.T
    t = values[a] / (values[a] - values[b])
    cut = points[a] + t[:, None] * (points[b] - points[a])
    f = np.concatenate(faces)
    new = f >= len(points)
    f[new] = len(points) + inverse.ravel()[f[new] - len(points)]
    used, remap = np.unique(f.ravel(), return_inverse=True)
    return np.vstack([points, cut])[used], remap.reshape(-1, 3)


def beds(lots, name, ground, restoration, emit, rng):
    # Evaluate a common field in projected metres. Cell boundaries only limit
    # the treatment where the adjacent cell has a different use.
    xy = lots.xy
    offsets = np.array([[-1, 0], [1, 0], [0, -1], [0, 1]])
    # Find adjacent cells from their projected centres, including rotated grids.
    from scipy.spatial import cKDTree

    neighbours = lots.at(np.arange(len(xy))[:, None], offsets[:, 0] * lots.w[:, None], offsets[:, 1] * lots.d[:, None])
    adjacent = cKDTree(xy).query(neighbours)[0] < 2
    u, v = np.meshgrid(np.linspace(-0.5, 0.5, 9), np.linspace(-0.5, 0.5, 13))
    u, v = u.ravel(), v.ravel()
    p = lots.at(np.arange(len(xy))[:, None], u * lots.w[:, None], v * lots.d[:, None])
    x, y = p.transpose(2, 0, 1)
    # Broad meanders with narrower tributaries and intermittent wider pools.
    along = y - 0.37 * x
    across = x + 0.37 * y + 23 * np.sin(along / 67) + 9 * np.sin(y / 26)
    main = np.abs(np.sin(across * np.pi / 168)) * 53
    side = np.abs(np.sin((y - 0.65 * x + 21 * np.sin(x / 44)) * np.pi / 228)) * 72
    pools = (0.5 + 0.5 * np.cos(x / 47 + y / 53)) ** 4
    width = {"Canals": 9, "Marsh": 15, "Ponds": 13}[name]
    field = np.maximum(width + 19 * pools - main, 5 + 8 * pools - side)
    # An isolated wet parcel still gets a local basin.
    basin = 17 - np.hypot((u * lots.w[:, None]) * 0.9, v * lots.d[:, None] * 0.68)
    field = np.where(adjacent.any(1)[:, None], field, basin)
    distance = np.stack(
        [
            (u + 0.5) * lots.w[:, None],
            (0.5 - u) * lots.w[:, None],
            (v + 0.5) * lots.d[:, None],
            (0.5 - v) * lots.d[:, None],
        ],
        axis=2,
    )
    margin = np.min(np.where(adjacent[:, None, :], np.inf, distance), axis=2)
    field = np.minimum(field, margin - 3)
    if restoration is not None:
        field = np.minimum(field, (restoration(x, y) - 0.5) * 38)
    i = np.arange(len(u)).reshape(13, 9)[:-1, :-1].ravel()
    q = np.stack([i, i + 1, i + 10, i + 9], axis=1)
    faces = (q[None, :, :] + len(u) * np.arange(len(xy))[:, None, None])[:, :, [0, 1, 2, 0, 2, 3]].reshape(-1, 3)
    # Carry distance to the bank through clipping for a reed and shallows gradient.
    # Nudge exact zeros outside to avoid duplicated vertices on a triangle corner.
    field = np.where(np.abs(field) < 1e-5, -1e-4, field)
    points, faces = clip_positive(np.c_[x.ravel(), y.ravel(), field.ravel()], field.ravel(), faces)
    if len(faces):
        xw, yw, d = points.T
        bank = rgb(0xA8BE61 if name == "Marsh" else 0x83AB77)
        deep = rgb(0x20887F if name == "Marsh" else 0x206789)
        blend = np.clip(d / 5, 0, 1)[:, None]
        colors = bank * (1 - blend) + deep * blend
        emit(name, np.c_[xw, yw, ground(xw, yw) + 0.49], faces, colors.astype("u1"))
    # Return dry planting positions from the same field so trees avoid channels.
    dry = (field < -3) & (margin > 3)
    if restoration is not None:
        dry &= restoration(x, y) >= 0.5
    choices = np.flatnonzero(dry & (rng.random(dry.shape) < 0.085))
    return p.reshape(-1, 2)[choices]
