"""Seattle Proposed height limits and replacement floor area on wider inland plates."""

from collections import Counter

import numpy as np
import shapely as g
from scipy.spatial import cKDTree

from model3d.future_cascade import PAIR
from model3d.future_parcels import volume
from model3d.future_space import retained_shapes

STOREY = 3.2
# Illustrative envelope in metres. Narrow accessory plots stay low. Broad downtown
# sites can carry towers. Interpolation avoids abrupt changes at class boundaries.
WIDTH = [0, 1.8, 2.5, 3.5, 5, 7, 10, 14, 20, 30, 40, 55, 90]
RISE = [2.7, 3.0, 4.0, 6.6, 10.5, 15.8, 25, 42, 84, 178, 285, 390, 440]


def width(plates):
    """A circle must fit inside the usable plate, excluding courtyard holes."""
    return 2 * g.length(g.maximum_inscribed_circle(plates, tolerance=0.08))


def limit(w):
    return np.interp(w, WIDTH, RISE)


def high_ground(plates, surface):
    # Sample edges as well as vertices on long hillside parcels.
    result = np.full(len(plates), -np.inf)
    for start in range(0, len(plates), 5000):
        xy, ids = g.get_coordinates(g.segmentize(plates[start : start + 5000], 6), return_index=True)
        np.maximum.at(result, start + ids, surface.ground(*xy.T))
    return result


def envelope(tiers, widths, plinth, tower=False):
    """Bound the whole building and each exposed shaft above its own setback."""
    cap = plinth + limit(widths[0])
    for (_, lo, _), w in zip(tiers[1:], widths[1:]):
        # A tall shaft can be slimmer above a broad podium, but a narrow attic
        # cannot inherit a full tower height from the parcel beneath it.
        rise = max(limit(w), 6 * w) if tower and w >= 12 else limit(w)
        cap = min(cap, max(lo, plinth) + rise)
    if tower and tiers[0][2] < tiers[-1][2]:
        # The compact Cascade glass shaft uses 76% of the radius and an
        # elliptical short axis of 88%. Bound its rise above the podium too.
        cap = min(cap, tiers[0][2] + 9 * min(widths[0], 74) * 0.76 * 0.88)
    return max(plinth + 2.7, cap)


def shorten(tiers, cap, plinth):
    if tiers[-1][2] <= cap + 1e-6:
        return tiers
    # Cut at full storeys above the uphill grade. Do not leave a thin final
    # band floating above a setback or stretch a lower tier beyond its old roof.
    height = plinth + max(2.7, np.floor((cap - plinth) / STOREY) * STOREY)
    result = []
    for poly, lo, hi in tiers:
        if lo >= height or (result and height - lo < 2.6 and lo >= plinth + 2.7):
            break
        result.append((poly, lo, min(hi, height)))
    return result


def floor_area(tiers):
    """Whole-storey proxy sampled at storey centres, in addition to the volume check."""
    return sum(p.area * (int(hi / STOREY + 0.5) - int(lo / STOREY + 0.5)) for p, lo, hi in tiers)


def capacity_loss(before, after, w):
    # Very narrow accessory structures receive no residential credit.
    if w < 3:
        after = []
    return max(0.0, (volume(before) - volume(after)) / STOREY, floor_area(before) - floor_area(after))


def retained_heights(b, removed, cells, project, transform, surface, architecture, loss):
    from model3d.future_harbour import wheel_source

    ids = np.flatnonzero(~removed)
    shapes = retained_shapes(b, removed)
    widths = width(shapes)
    ground = high_ground(shapes, surface)
    starts = b["start"]
    centres = np.add.reduceat(b["xy"].astype(float), starts[:-1], axis=0) / np.diff(starts)[:, None]
    col, row = ~transform @ project.inverse(centres[ids])
    protected = set(architecture["portSources"]) | {wheel_source(b)}
    revised = {}
    for j, i in enumerate(ids):
        key = f"r{int(row[j])}c{int(col[j])}"
        if i in protected or cells.get(key, {}).get("held") or np.linalg.norm(centres[i] - [-560.14, 1432.84]) < 3:
            continue
        grade = max(float(b["base"][i]), ground[j])
        top = float(b["top"][i])
        # Leave ordinary single-storey retained sheds alone.
        if top - grade <= max(5.0, limit(widths[j])):
            continue
        height = max(2.7, np.floor(limit(widths[j]) / STOREY) * STOREY)
        revised[str(i)] = float(grade + height)
        b["fitted"][int(i)] = shapes[j]
        if cells.get(key, {}).get("coastResidents"):
            loss[key] += shapes[j].area * np.ceil((top - revised[str(i)]) / STOREY)
    return revised


def allocate(need, hosts, cells):
    """Assign whole extra storeys, sharing any spare space across nearby cells.

    Each host is (building index, cell, x, y, roof area, available storeys).
    Expand the search if the nearest roofs are already full.
    """
    if not need:
        return {}, []
    if not hosts:
        raise ValueError("No wide inland roofs for replacement housing")
    xy = np.asarray([h[2:4] for h in hosts])
    tree = cKDTree(xy)
    levels, spare, transfers = Counter(), Counter(), []
    for key, missing in sorted(need.items(), key=lambda item: (-item[1], item[0])):
        centre = [cells[key]["x"], cells[key]["y"]]
        n = min(64, len(hosts))
        while missing > 1e-7:
            distances, indices = tree.query(centre, k=n)
            choices = []
            for d, j in zip(np.atleast_1d(distances), np.atleast_1d(indices)):
                i, k, _, _, area, maximum = hosts[j]
                if spare[i] <= 1e-7 and levels[i] >= maximum:
                    continue
                score = d - 100 * (key == k) - 35 * cells[k]["nearRail"] - 300 * (spare[i] > 1e-7) + 100 * levels[i]
                choices.append((score, i, float(d), area))
            for _, i, d, area in sorted(choices):
                if spare[i] <= 1e-7:
                    levels[i] += 1
                    spare[i] = area
                take = min(missing, spare[i])
                transfers.append([key, i, take, round(d, 1)])
                spare[i] -= take
                missing -= take
                if missing <= 1e-7:
                    break
            if not choices and n == len(hosts):
                raise ValueError(f"Insufficient proportionate replacement capacity near {key}")
            if not choices:
                n = min(len(hosts), n * 2)
    return {str(i): n for i, n in levels.items()}, transfers


def apply(b, removed, buildings, architecture, cells, project, transform, coast):
    rows = architecture["buildings"]
    # The earlier parcel and shoreline ledgers describe the input to this pass.
    # Keep their allocations intact and book all subsequent losses here.
    lookup = {c["id"]: c for c in cells}
    loss = Counter()
    retained = retained_heights(b, removed, lookup, project, transform, coast.surface, architecture, loss)
    ground = high_ground([t[0][0] for t, *_ in buildings], coast.surface)
    widths = width([p for tiers, *_ in buildings for p, _, _ in tiers])
    offsets = np.cumsum([0] + [len(t) for t, *_ in buildings])
    anchors = {s for s, *_ in PAIR}
    distances = coast.edge.query(np.array([r[5:7] for r in rows]))[0]
    hosts, original = [], {}
    for i, (tiers, base, h, family, seed) in enumerate(buildings):
        row = rows[i]
        cell = lookup[row[1]]
        if row[0] in anchors:
            continue
        w = widths[offsets[i] : offsets[i + 1]]
        plinth = max(0.0, ground[i] - base)
        tower = family in ("Point tower", "Sky garden") and h >= 75
        cap = envelope(tiers, w, plinth, tower)
        fitted = shorten(tiers, cap, plinth)
        if cell["coastResidents"] and (fitted is not tiers or w[0] < 3):
            loss[row[1]] += capacity_loss(tiers, fitted, w[0])
        if fitted is not tiers:
            original[str(i)] = float(row[3])
            h = fitted[-1][2]
            buildings[i] = fitted, base, h, family, seed
            row[3] = round(float(h), 3)
            row[8] = max(1, round((h - plinth) / STOREY))
            continue
        if (
            not cell["coastSafe"]
            or not cell["coastResidents"]
            or distances[i] < 350
            or row[8] >= 8
            or w[0] < 9
            or w[-1] < 8
            or tiers[-1][0].area < 85
        ):
            continue
        n = min(2, 8 - row[8], int((cap - h) / STOREY))
        if n > 0:
            hosts.append((i, row[1], row[5], row[6], tiers[-1][0].area, n))
    loss = {k: float(v) for k, v in loss.items() if v > 1e-7}
    added, transfers = allocate(loss, hosts, lookup)
    supplied = 0.0
    for key, n in added.items():
        i = int(key)
        tiers, base, h, family, seed = buildings[i]
        original[key] = float(rows[i][3])
        p, lo, hi = tiers[-1]
        tiers[-1] = p, lo, hi + n * STOREY
        supplied += p.area * n
        buildings[i] = tiers, base, h + n * STOREY, family, seed
        rows[i][3] = round(float(h + n * STOREY), 3)
        rows[i][8] += n
    levels = Counter()
    for row in rows:
        levels[row[1]] = max(levels[row[1]], row[8])
    for k, n in levels.items():
        lookup[k]["modelFloors"] = n
    stats = dict(
        lowered=len(original) - len(added),
        retainedLowered=len(retained),
        extended=len(added),
        extraStoreys=sum(added.values()),
        lostFloorM2=round(sum(loss.values()), 2),
        addedFloorM2=round(supplied, 2),
        maxDistanceM=max((t[3] for t in transfers), default=0),
    )
    architecture["proportions"] = dict(
        original=original, retained=retained, added=added, lostByCell=loss, transfers=transfers
    )
    architecture["summary"].update(
        proportions=stats,
        volumeM3=round(float(sum(volume(t) for t, *_ in buildings)), 2),
        medianHeightM=round(float(np.median([r[3] for r in rows])), 2),
    )
    print("Proportions", stats, flush=True)
