"""Visual reconstruction of fractional hazard coverage, never an input to the solver.

Shares constrain area but do not identify a unique boundary. For a partial cell,
estimate the inward normal from its neighbours. Invert the area of a half-plane
inside a unit square to place the cut. A narrow ridge between two lower neighbours
gets a centred strip when the neighbour contrasts identify a cross-section.
Shared edge samples average both predictions so neighbouring triangles agree.
This last blend and finite sampling make the final areas approximate. Directionless
fractions retain a uniform tint without a claimed contour. Missing data stay masked.
"""

import numpy as np
from scipy.ndimage import map_coordinates, maximum_filter

from model3d.future_plan import ROOT, rehousing

BANDS = rehousing.citybench.ZONE_BANDS
SUB = 8  # intervals per solver cell, including a centre sample for narrow strips


def read_edges(root=ROOT, *, sources=None):
    inputs = rehousing.city_inputs("seattle", root)
    # The solver replaces absent hazard values with zero. Recover validity from
    # the same source bands so unknown regions never become apparent safe edges.
    bench = rehousing.citybench
    bands, _, _, files, _ = bench.load_city(inputs["city"], root, bench.files_by_call_id(root))
    if sources is not None:
        sources.update(files)
    inside = inputs["inside"]
    shares = {}
    for name, band in BANDS.items():
        field = np.full(inside.shape, np.nan)
        field[inside] = inputs["shares"][name]
        field[~np.isfinite(bands[band])] = np.nan
        shares[name] = field
    return Edges(shares)


def _offset(f, nx, ny):
    """Signed plane offset for fraction f. The projected square has trapezoidal density."""
    a, b = np.maximum(abs(nx), abs(ny)), np.minimum(abs(nx), abs(ny))
    q = np.minimum(f, 1 - f)
    # Corner triangle of area q until it reaches the shorter side, then a trapezoid.
    inset = np.where(2 * q * a < b, np.sqrt(2 * q * a * b), q * a + b / 2)
    return np.sign(f - 0.5) * ((a + b) / 2 - inset)


def _cuts(share):
    """Return linear or strip parameters at fractional cells, in row/column units."""
    r, c = np.nonzero((share > 0) & (share < 1))
    f = share[r, c]
    padded = np.pad(share, 1, mode="edge")

    def neighbour(dr, dc):
        a = padded[r + 1 + dr, c + 1 + dc]
        return np.where(np.isfinite(a), a, f)

    n, s, w, e = (neighbour(*d) for d in [(-1, 0), (1, 0), (0, -1), (0, 1)])
    nw, ne, sw, se = (neighbour(*d) for d in [(-1, -1), (-1, 1), (1, -1), (1, 1)])
    # Sobel gradients. The curvature eigenvector distinguishes an elongated
    # ridge or gap from an isolated, directionless fractional observation.
    dr = (2 * (s - n) + se + sw - ne - nw) / 8
    dc = (2 * (e - w) + se + ne - sw - nw) / 8
    slope = np.hypot(dr, dc)
    rr, cc, rc = n + s - 2 * f, e + w - 2 * f, (se + nw - ne - sw) / 4
    anisotropy = np.hypot(rr - cc, 2 * rc)
    bend = rr + cc
    strip = (anisotropy > 1e-6) & (abs(bend) > 4 * slope + 1e-6)
    angle = 0.5 * np.arctan2(2 * rc, rr - cc) + np.where(bend < 0, np.pi / 2, 0)
    scale = np.where(slope > 0, slope, 1)
    nr = np.where(strip, np.cos(angle), dr / scale)
    nc = np.where(strip, np.sin(angle), dc / scale)
    # A gap is the complement of a strip. The strip's two tails share the omitted area.
    sign = np.where(bend < 0, 1, -1)
    width = _offset(np.where(bend < 0, (1 + f) / 2, 1 - f / 2), nr, nc)
    return r, c, nr, nc, _offset(f, nr, nc), strip, width, sign, strip | (slope > 1e-6)


def reconstruct(share):
    """A continuous signed field on shared vertices and a mask of cells that support lines."""
    if np.any((share < 0) | (share > 1)):
        raise ValueError("Hazard shares must be fractions")
    known = np.isfinite(share)
    r, c, nr, nc, offset, strip, width, sign, directed = _cuts(share)
    valid = known.copy()
    valid[r, c] = directed
    h, w = share.shape
    field = np.zeros((h * SUB + 1, w * SUB + 1), dtype="f4")
    count = np.zeros(field.shape, dtype="u1")
    # Uniform cells contribute a saturated value. Keep the signed distance
    # small enough that a neighbouring thin partial cut can reach the seam.
    base = np.where(known, (share - 0.5) * (2 / SUB), 0).astype("f4")
    for i in range(SUB + 1):
        for j in range(SUB + 1):
            sl = np.s_[i : i + h * SUB : SUB, j : j + w * SUB : SUB]
            d = nr * (i / SUB - 0.5) + nc * (j / SUB - 0.5)
            cut = np.where(strip, sign * (width - abs(d)), d + offset)
            sample = base.copy()
            sample[r[directed], c[directed]] = cut[directed]
            field[sl] += sample
            count[sl] += known
    field /= np.maximum(count, 1)
    field[count == 0] = -1
    return field, valid


def segments(field, valid):
    """March the two triangles of each fine square. Return pairs of row/column coordinates."""
    side = field >= 0
    crossing = (side[:-1, :-1] != side[1:, 1:]) | (side[:-1, 1:] != side[1:, :-1]) | (side[:-1, :-1] != side[:-1, 1:])
    r, c = np.nonzero(crossing)
    keep = valid[r // SUB, c // SUB]
    origin = np.column_stack([r[keep], c[keep]])
    corners = origin[:, None, :] + [[0, 0], [0, 1], [1, 0], [1, 1]]
    tri = corners[:, [0, 1, 2, 2, 1, 3]].reshape(-1, 3, 2)
    values = field[tri[:, :, 0], tri[:, :, 1]]
    i, a = np.nonzero((values >= 0) != (np.roll(values, -1, axis=1) >= 0))
    b = (a + 1) % 3
    t = values[i, a] / (values[i, a] - values[i, b])
    points = tri[i, a] + (tri[i, b] - tri[i, a]) * t[:, None]
    lines = points.reshape(-1, 2, 2)
    return lines[np.linalg.norm(lines[:, 1] - lines[:, 0], axis=1) > 1e-6]


def sample_grid(values, rc):
    """Interpolate on the terrain's SW–NE triangle diagonal, including edge midpoints."""
    rc = np.clip(rc, 0, np.array(values.shape[:2]) - 1)
    ij = np.minimum(rc.astype(int), np.array(values.shape[:2]) - 2)
    r, c = ij.T
    a, b = (rc - ij).T
    k = np.maximum(0, a + b - 1)
    weights = np.column_stack([1 - a - b + k, b - k, a - k, k])
    if values.ndim == 3:
        weights = weights[..., None]
    return (values[r[:, None] + [0, 0, 1, 1], c[:, None] + [0, 1, 0, 1]] * weights).sum(1)


def compact_segments(xyz):
    """Remove tiny and nearly collinear pieces while keeping junctions and endpoints.

    Collapse independent degree-two vertices only when the replacement chord
    misses them by at most 15 cm in 3D. Four passes bound cumulative deviation
    to 60 cm, plus rounding, including where a line rises over a ridge.
    """
    points, inv = np.unique(np.round(xyz, 1), axis=0, return_inverse=True)
    links = np.unique(np.sort(inv.reshape(-1, 2), axis=1), axis=0)
    links = links[links[:, 0] != links[:, 1]]
    for _ in range(4):
        ends = links.ravel()
        degree = np.bincount(ends, minlength=len(points))
        joint = np.flatnonzero(degree == 2)
        start = np.cumsum(degree)[joint] - 2
        order = np.argsort(ends)
        a, b = order[start], order[start + 1]
        # Each pair of consecutive slots in ends is one segment. Flipping
        # the low bit gives its opposite endpoint.
        left, right = ends[a ^ 1], ends[b ^ 1]
        u = points[right] - points[left]
        v = points[joint] - points[left]
        t = (v * u).sum(1) / np.maximum((u * u).sum(1), 1e-9)
        good = (t > 0) & (t < 1) & (np.linalg.norm(v - t[:, None] * u, axis=1) <= 0.15)
        # A deterministic ranking avoids favouring any map direction.
        rank = np.full(len(points), len(points) * 4 + 1, dtype=np.int64)
        rank[joint[good]] = (joint[good] * 2654435761) % (len(points) * 4 + 1)
        take = good & (rank[joint] < rank[left]) & (rank[joint] < rank[right])
        if not take.any():
            break
        ends[a[take]] = right[take]
        links = np.delete(links, b[take] // 2, axis=0)
    return points[links].ravel().tolist()


class Edges:
    """Reconstruct one hazard at a time. Cache only the display contour and the needed opacity values."""

    def __init__(self, shares):
        self.shares = shares
        self.labels = {h: BANDS[h] for h in shares}

    def fields(self, shape, xy, z, up):
        for hazard, share in self.shares.items():
            if share.shape != shape:
                raise ValueError(f"{hazard} does not match the plan grid")
            field, valid = reconstruct(share)
            rc = segments(field, valid).reshape(-1, 2) * (up / SUB) - 0.5
            xyz = np.column_stack([sample_grid(xy, rc), sample_grid(z, rc)])
            # Interpolate opacity across a narrow band on the active side. At a
            # directionless partial cell use the fraction rather than invent a side.
            opacity = np.clip(0.5 + field * SUB, 0, 1)
            for r, c in zip(*np.nonzero(np.isfinite(share) & ~valid)):
                opacity[r * SUB + 1 : (r + 1) * SUB, c * SUB + 1 : (c + 1) * SUB] = share[r, c]
            yield hazard, opacity, compact_segments(xyz)


def smooth(value):
    t = np.clip(value, 0, 1)
    return t * t * (3 - 2 * t)


def plan_paint(codes, hazards, palette, edges, xy, z, up):
    """Mix colours on a half-terrain-step lattice, with zero weight returning the original ground.

    Interpolate the support of each existing action, including its hazard-free
    fallback. A colour fades away at the inferred boundary and at the outside
    of the solver's intervention. No threshold or subcell estimate writes back
    to the plan or changes the footprint mask.
    """
    shape = codes.shape
    fine = tuple(2 * np.array(z.shape) - 1)
    tint = np.zeros((*fine, 3), dtype="f4")
    alpha = np.zeros(fine, dtype="f4")
    restoration = np.zeros(fine, dtype="f4")
    lines = {}
    # The half-step lattice begins at the first terrain sample (the centre of
    # that terrain pixel). Limit interpolation to the neighbourhood of changes.
    r, c = np.nonzero(maximum_filter(codes, size=3))
    i, j = np.indices((2 * up, 2 * up)).reshape(2, -1)
    r, c = (a[:, None] * (2 * up) + b for a, b in ((r, i), (c, j)))
    keep = (r < fine[0]) & (c < fine[1])
    r, c = r[keep], c[keep]
    rc = (np.stack([r, c]) + 1) / (2 * up)
    coarse = rc - 0.5

    def add(name, opacity):
        mask = (hazards == name) & (codes != 0)
        if not mask.any():
            return
        area = map_coordinates(mask.astype("f4"), coarse, order=1, mode="nearest")
        weight = area.copy()
        if opacity is not None:
            weight *= map_coordinates(opacity, rc * SUB, order=1, mode="nearest")
        factor = np.divide(weight, area, out=np.zeros_like(area), where=area > 0)
        for channel in range(3):
            source = np.where(mask, palette[codes, channel], 0).astype("f4")
            shade = map_coordinates(source, coarse, order=1, mode="nearest")
            tint[r, c, channel] += shade * factor
        alpha[r, c] += weight
        if name != "homes":
            restoration[r, c] += weight

    add("homes", None)
    add("", None)
    if edges is not None:
        for name, opacity, boundary in edges.fields(shape, xy, z, up):
            lines[name] = boundary
            add(name, opacity)
    unknown = set(hazards[codes != 0]) - {"", "homes"} - lines.keys()
    if unknown:
        raise ValueError(f"Missing hazard shares for {sorted(unknown)}")
    # Fade the outer edge of the intervention. The shared half-step samples
    # remove the old axis-aligned colour jumps between adjacent land uses.
    coverage = map_coordinates((codes != 0).astype("f4"), coarse, order=1, mode="nearest")
    support = smooth((coverage - 0.5) / 0.3) / np.maximum(coverage, 1e-6)
    tint[r, c] *= support[:, None]
    alpha[r, c] *= support
    restoration[r, c] *= support
    return tint, alpha, restoration, lines
