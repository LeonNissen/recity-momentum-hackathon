"""Resolve intersecting Seattle source parcels before streets, planting and either render pass."""

from collections import Counter, defaultdict

import numpy as np
import shapely as g

from model3d.future_architecture import Meshes, parts
from model3d.future_space import retained_shapes


def conflicts(shapes):
    """Return each pair with intersecting interiors once. Shared boundary lines are legal."""
    i, j = g.STRtree(shapes).query(shapes, predicate="intersects")
    i, j = i[i < j], j[i < j]
    cuts = g.intersection(shapes[i], shapes[j])
    hit = g.area(cuts) > 1e-8
    return i[hit], j[hit], cuts[hit]


def fit(shapes, priority, retained):
    """Give each disputed area to one building. Only cut against earlier surviving walls."""
    i, j, cuts = conflicts(shapes)
    neighbours = defaultdict(list)
    for u, v in zip(i, j):
        if priority[u] > priority[v]:
            u, v = v, u
        neighbours[v].append(u)
    result = shapes.copy()
    for v in sorted(neighbours, key=priority.__getitem__):
        blockers = g.union_all(result[sorted(neighbours[v])])
        if result[v].intersection(blockers).area <= 1e-8:
            continue
        free = result[v].difference(blockers.buffer(0.65, join_style="mitre"))
        # Avoid detached wall slivers, thin spikes and unbuildable remnants.
        free = free.buffer(-0.65, join_style="mitre").buffer(0.65, join_style="mitre").intersection(free)
        minimum = min(9, 0.6 * shapes[v].area)
        radius = min(1.2, 0.2 * np.sqrt(shapes[v].area))
        wings = [p for p in parts(free) if p.area >= minimum and not p.buffer(-radius).is_empty]
        result[v] = g.union_all(wings) if v < retained or not wings else max(wings, key=lambda p: p.area)
    if len(conflicts(result)[0]):
        raise ValueError("Overlapping Seattle parcels after fitting")
    stats = {}
    for name, mask in [
        ("retained", j < retained),
        ("mixed", (i < retained) & (j >= retained)),
        ("rebuilt", i >= retained),
    ]:
        stats[name] = dict(pairs=int(mask.sum()), areaM2=round(g.union_all(cuts[mask]).area, 3))
    return result, stats


def refit_tiers(tiers, plate):
    """Keep the original setbacks inside the new walls, including courtyard holes."""
    result = []
    for original, lo, hi in tiers:
        wings = parts(original.intersection(plate))
        if not wings:
            break
        plate = max(wings, key=lambda p: p.area)
        result.append((plate, lo, hi))
    roof, lo, _ = result[-1]
    result[-1] = roof, lo, tiers[-1][2]
    return result


def volume(tiers):
    return sum(p.area * (hi - lo) for p, lo, hi in tiers)


def fit_city(b, removed, buildings, architecture):
    from model3d.future_cascade import PAIR

    old = retained_shapes(b, removed)
    rows = architecture["buildings"]
    shapes = np.r_[old, [tiers[0][0] for tiers, *_ in buildings]]
    anchors = {s for s, *_ in PAIR}
    ranks = [(0, -p.area, int(i)) for i, p in zip(np.flatnonzero(~removed), old)]
    for i, row in enumerate(rows):
        # Keep the two skybridge podiums, coastal replacement storeys and served infill intact.
        fixed = row[0] is None or row[0] in anchors or str(i) in architecture["addedLevels"]
        ranks.append((1 if fixed else 2, -shapes[len(old) + i].area, i))
    fitted, stats = fit(shapes, ranks, len(old))
    repaired, retained = {}, {}
    sources = np.flatnonzero(~removed)
    for k in np.flatnonzero(~g.equals_exact(shapes, fitted, 0)):
        if k < len(old):
            retained[int(sources[k])] = fitted[k]
        else:
            i = int(k - len(old))
            if ranks[k][0] == 1:
                raise ValueError(f"Review protected parcel {rows[i][0]} before fitting")
            repaired[i] = fitted[k]
    return repaired, retained, stats


def replace_floor_area(loss, cells, rows, buildings, keep, protected, coast):
    """Replace lost occupied volume in storey equivalents. Keep the scored grid fixed."""
    from scipy.spatial import cKDTree
    from model3d.future_cascade import PAIR

    anchors = {s for s, *_ in PAIR}
    hosts = []
    for i in keep:
        source, key, _, _, _, x, y, _, levels = rows[i]
        cell = cells[key]
        if (
            source is None
            or source in anchors
            or i in protected
            or not cell["coastSafe"]
            or not cell["coastResidents"]
            or levels >= 8
            or buildings[i][0][-1][0].area < 60
        ):
            continue
        hosts.append(i)
    if not any(area > 0 and cells[key]["coastResidents"] for key, area in loss.items()):
        return {}, []
    if not hosts:
        raise ValueError("No eligible inland replacement buildings")
    xy = np.asarray([rows[i][5:7] for i in hosts])
    hosts = np.asarray(hosts)[coast.edge.query(xy)[0] >= 350]
    if not len(hosts):
        raise ValueError("No replacement buildings clear of the shoreline")
    tree = cKDTree([rows[i][5:7] for i in hosts])
    spare, extra, transfers = {}, {}, []
    for key, need in sorted(loss.items(), key=lambda pair: -pair[1]):
        if need <= 0 or not cells[key]["coastResidents"]:
            continue
        point = [cells[key]["x"], cells[key]["y"]]
        distances, order = tree.query(point, k=min(256, len(hosts)))
        nearby = [(float(d), int(hosts[j])) for d, j in zip(np.atleast_1d(distances), np.atleast_1d(order))]
        # Share spare space nearby before adding another complete floor. Prefer
        # a roof close to the remaining need over a much larger neighbouring roof.
        while nearby and need > 1e-8:

            def cost(pair):
                distance, i = pair
                if spare.get(i, 0) > 0:
                    return distance - 1200
                area = buildings[i][0][-1][0].area
                return distance + 3 * max(0, area - need) - 0.2 * min(area, need)

            distance, i = min(nearby, key=cost)
            nearby.remove((distance, i))
            if i not in spare:
                tiers, base, height, family, seed = buildings[i]
                roof, lo, hi = tiers[-1]
                tiers[-1] = (roof, lo, hi + 3.2)
                buildings[i] = tiers, base, height + 3.2, family, seed
                rows[i][3] = round(height + 3.2, 3)
                rows[i][8] += 1
                spare[i] = roof.area
                extra[str(rows[i][0])] = roof.area
            take = min(need, spare[i])
            if take > 0:
                transfers.append([key, rows[i][0], take, round(float(distance), 1)])
                spare[i] -= take
                need -= take
        if need > 1e-8:
            raise ValueError(f"Missing replacement floor area near {key}")
    return extra, transfers


def resolve(b, removed, buildings, architecture, cells, project, transform, coast):
    """One physical layout for the viewer, film, transport, planting and foundations."""
    repaired, retained, stats = fit_city(b, removed, buildings, architecture)
    lookup = {c["id"]: c for c in cells}
    rows = architecture["buildings"]
    loss = Counter()
    ids = np.array(sorted(retained), dtype=int)
    old = retained_shapes(b, ~np.isin(np.arange(len(removed)), ids))
    centres = np.add.reduceat(b["xy"].astype(float), b["start"][:-1], axis=0) / np.diff(b["start"])[:, None]
    col, row = ~transform @ project.inverse(centres[ids])
    for i, original, x, y in zip(ids, old, col, row):
        key = f"r{int(y)}c{int(x)}"
        if key in lookup:
            loss[key] += (original.area - retained[i].area) * float(b["height"][i]) / 3.2
        removed[i] = retained[i].is_empty
    # Original rings still feed Today. The proposed spatial pass reads the fitted outlines.
    b["fitted"] = retained
    dropped, plates = [], {}
    for i, plate in repaired.items():
        record = rows[i]
        tiers, base, height, family, seed = buildings[i]
        loss[record[1]] += volume(tiers) / 3.2
        if plate.is_empty:
            dropped.append(record[0])
            continue
        tiers = refit_tiers(tiers, plate)
        plate = tiers[0][0]
        loss[record[1]] -= volume(tiers) / 3.2
        buildings[i] = tiers, base, height, family, seed
        record[4:7] = [round(v, 3) for v in (plate.area, plate.centroid.x, plate.centroid.y)]
        plates[str(record[0])] = plate.__geo_interface__
    keep = [i for i in range(len(rows)) if i not in repaired or not repaired[i].is_empty]
    extra, transfers = replace_floor_area(
        loss, lookup, rows, buildings, keep, set(map(int, architecture["addedLevels"])) | set(repaired), coast
    )
    for name in ("addedLevels", "infillFootprints"):
        previous = architecture[name]
        architecture[name] = {str(j): previous[str(i)] for j, i in enumerate(keep) if str(i) in previous}
    rows[:] = [rows[i] for i in keep]
    buildings[:] = [buildings[i] for i in keep]
    stats.update(
        trimmed=len(plates),
        absorbed=len(dropped),
        retainedTrimmed=sum(not p.is_empty for p in retained.values()),
        retainedAbsorbed=sum(p.is_empty for p in retained.values()),
        extraStoreys=len(extra),
        lostFloorM2=round(sum(v for k, v in loss.items() if lookup[k]["coastResidents"]), 2),
        addedFloorM2=round(sum(extra.values()), 2),
    )
    architecture["parcels"] = dict(
        lostByCell={k: v for k, v in loss.items() if lookup[k]["coastResidents"] and v > 0},
        trimmed=plates,
        absorbed=dropped,
        retained={str(i): p.__geo_interface__ for i, p in retained.items()},
        extraStoreys=extra,
        transfers=transfers,
    )
    summary = architecture["summary"]
    summary.update(
        parcels=stats,
        replacements=len(rows) - summary["infill"],
        types=dict(Counter(r[2] for r in rows)),
        footprintM2=round(sum(t[0][0].area for t, *_ in buildings), 2),
        volumeM3=round(sum(volume(t) for t, *_ in buildings), 2),
        medianHeightM=round(float(np.median([h for _, _, h, *_ in buildings])), 2),
        removedOriginals=int(removed.sum()),
    )
    touched = set(loss) | {r[1] for r in rows if str(r[0]) in extra}
    for k in touched:
        lookup[k].update(buildings=0, modelFootprint=0.0, modelFloors=0)
    for record in rows:
        if record[1] in touched:
            cell = lookup[record[1]]
            cell["buildings"] += 1
            cell["modelFootprint"] += record[4]
            cell["modelFloors"] = max(cell["modelFloors"], record[8])
    print("Parcel repairs", stats, flush=True)


def render_retained(b, emit, roof_heights=None):
    """Render refitted outlines and lowered roofs. Their originals stay in Today."""
    mesh = Meshes()
    for i, shape in b["fitted"].items():
        for p in parts(shape):
            wall = "Residential siding" if b["height"][i] < 9.5 else "Low-rise facades"
            top = (roof_heights or {}).get(str(i), b["top"][i])
            mesh.walls(wall, p, b["base"][i], top, 0xC6BCA9)
            mesh.cap("Fitted roofs", p, top, 0x958E81)
    mesh.flush(emit)
