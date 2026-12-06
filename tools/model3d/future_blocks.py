"""Fit street-facing housing to free land while conserving assigned gross floor area."""

from functools import lru_cache
import numpy as np
import shapely as g
from shapely import affinity
from model3d.future_design import _quad
from model3d.future_glb import rgb
from model3d.future_space import parcels, parts


def open_land(shape):
    # Remove thin slivers and acute projections unsuitable for habitable rooms.
    return (
        shape.buffer(-4, join_style="mitre", mitre_limit=2)
        .buffer(4, quad_segs=2)
        .intersection(shape)
        .simplify(0.15)
        .intersection(shape)
    )


@lru_cache(maxsize=4096)
def layout(site, angle, target, phase):
    origin = site.centroid
    local = affinity.rotate(site, -angle, origin=origin, use_radians=True)
    x, y, X, Y = local.bounds
    # Through passages split deep sites into daylight bars. A U court opens
    # to the street on wider lots. Try successively less fragmented envelopes.
    mid = (x + X) / 2
    notch = g.box(mid - 10, y - 1, mid + 10, y + 0.68 * (Y - y))
    if phase < 0.5:
        notch = affinity.rotate(notch, 180, origin=((x + X) / 2, (y + Y) / 2))
    cuts = []
    for spacing in (26 + phase * 7, 40 + phase * 6):
        count = max(1, round((Y - y) / spacing))
        cuts.append(g.union_all([g.box(x - 1, t - 3.2, X + 1, t + 3.2) for t in np.linspace(y, Y, count + 1)[1:-1]]))
    cuts.insert(0 if phase < 0.32 else 2, notch)
    cuts.append(g.Polygon())
    for cut in cuts:
        candidate = open_land(local.difference(cut))
        usable = g.union_all(parts(candidate, 90))
        if usable.area >= target:
            break
    if usable.is_empty:
        usable = g.union_all(parts(local, 40))
    return affinity.rotate(usable, angle, origin=origin, use_radians=True).intersection(site)


@lru_cache(maxsize=4096)
def fit(shape, target):
    # Erode uniformly, preserving street alignment and holes. The area
    # function is continuous even when a narrow neck separates two wings.
    lo, hi = 0.0, 100.0
    for _ in range(29):
        mid = (lo + hi) / 2
        p = shape.buffer(-mid, quad_segs=2, join_style="mitre", mitre_limit=2)
        if p.area > target:
            lo = mid
        else:
            hi = mid
    return shape.buffer(-lo, quad_segs=2, join_style="mitre", mitre_limit=2)


def blocks(homes, obstacles, street_lines, stats):
    rng = np.random.default_rng(714)
    envelopes = []
    centres = np.array([[c["x"], c["y"]] for c in homes])
    cells = parcels(homes)
    for i, (c, cell) in enumerate(zip(homes, cells)):
        phase = rng.random()
        near = obstacles.near(cell, 4)
        site = cell.buffer(-2.4).difference(g.union_all(near).buffer(2.25, quad_segs=4))
        if site.is_empty:
            envelopes.append(g.Polygon())
            continue
        line = street_lines.geometries[street_lines.nearest(cell.centroid)]
        dx, dy = np.diff(line.coords, axis=0)[0]
        envelope = layout(site, np.arctan2(dy, dx), c["built"], phase)
        envelopes.append(g.union_all([p for p in parts(envelope, 85) if not p.buffer(-3).is_empty]))
    # The solver can put a full plate on a railway junction. Keep its ledger
    # immutable. Account explicitly for any model floor space hosted nearby.
    gross = np.array([c["built"] * c["floors"] for c in homes])
    capacity = g.area(envelopes) * 12
    assigned = np.minimum(gross, capacity)
    transfers = []
    for i in np.flatnonzero(gross > capacity):
        left = gross[i] - assigned[i]
        distance = np.linalg.norm(centres - centres[i], axis=1)
        for j in np.argsort(distance):
            amount = min(left, capacity[j] - assigned[j])
            if amount <= 1e-6:
                continue
            assigned[j] += amount
            left -= amount
            transfers.append(
                dict(
                    source=homes[i]["id"],
                    host=homes[j]["id"],
                    floorM2=float(amount),
                    metres=round(float(distance[j]), 1),
                )
            )
            if left < 1e-6:
                break
        if left > 1e-6:
            raise ValueError("Insufficient receiving land")
    plates = []
    owners = []
    for i, (c, envelope, area) in enumerate(zip(homes, envelopes, assigned)):
        if area < 1e-6:
            c.update(modelFloors=0, modelFootprint=0.0, buildings=0, architecture="Capacity hosted nearby")
            continue
        levels = max(c["floors"], min(12, int(np.ceil(area / envelope.area - 1e-9))))
        target = area / levels
        good = parts(fit(envelope, target), 0.001)
        # Reallocate very small detached pieces to the main wings. Grow only
        # inside the original buildable envelope, never into a setback.
        main = g.union_all([p for p in good if p.area >= 65 and not p.buffer(-2.3).is_empty])
        if not main.is_empty and main.area < target - 0.01:
            lo, hi = 0.0, 120.0
            for _ in range(29):
                mid = (lo + hi) / 2
                grown = main.buffer(mid, quad_segs=2).intersection(envelope)
                if grown.area < target:
                    lo = mid
                else:
                    hi = mid
            good = parts(main.buffer(hi, quad_segs=2).intersection(envelope), 0.001)
        actual = sum(p.area for p in good)
        if abs(actual - target) > 0.02:
            # Very acute mitres can collapse discontinuously in GEOS. A
            # straight end cut has monotone area even on disconnected sites.
            x, y, X, Y = envelope.bounds
            lo, hi = x, X
            for _ in range(32):
                mid = (lo + hi) / 2
                if envelope.intersection(g.box(x - 1, y - 1, mid, Y + 1)).area < target:
                    lo = mid
                else:
                    hi = mid
            good = parts(envelope.intersection(g.box(x - 1, y - 1, hi, Y + 1)), 0.001)
            actual = sum(p.area for p in good)
            if abs(actual - target) > 0.02:
                raise ValueError("Cannot fit " + c["id"])
        c.update(
            modelFloors=levels,
            modelFootprint=actual,
            buildings=len(good),
            architecture="Courtyard block"
            if any(p.interiors for p in good)
            else "Street apartments"
            if len(good) > 1
            else "Terrace block",
        )
        plates.extend(good)
        owners.extend([i] * len(good))
    stats.update(
        adjustedCells=sum(c["modelFloors"] != c["floors"] for c in homes),
        maxStoreys=max(c["modelFloors"] for c in homes),
        transfers=transfers,
        grossFloorM2=round(sum(gross)),
        modelFloorM2=round(sum(c["modelFootprint"] * c["modelFloors"] for c in homes)),
        maxFloorErrorM2=round(max(abs(a - c["modelFootprint"] * c["modelFloors"]) for a, c in zip(assigned, homes)), 4),
    )
    return np.array(plates), np.array(owners)


def render_blocks(mesh, plates, owners, homes, ground, walks):
    rng = np.random.default_rng(1905)
    for p, i, walk in zip(plates, owners, walks, strict=True):
        floors = homes[i]["modelFloors"]
        z = ground(*g.get_coordinates(p.segmentize(6)).T)
        entry = z.max() - 0.28
        top = entry + 3 * floors
        glass = rgb(int(rng.choice([0xBBC6BD, 0xCAD5CA, 0x9CB1BA, 0xDFBD96, 0xD9CDBA])))
        trim = rgb(int(rng.choice([0xF4DBB1, 0xE8DBC0, 0xD9975C, 0xF5E9CC])))
        # Neighbouring blocks share a material family, with exceptions at
        # individual sites. Taller buildings favour lighter glazed fronts.
        x, y = p.centroid.coords[0]
        coastal = x > 2600 or y > 6500
        masonry = abs(x) < 1800 and -3200 < y < 1600
        roll = rng.random()
        facade = "Apartment fronts"
        if roll < (0.62 if masonry else 0.18) and floors <= 10:
            facade = "Brick apartments"
            glass = rgb(int(rng.choice([0xEEB190, 0xD28C72, 0xF5D4AD])))
        elif roll > (0.38 if coastal else 0.77):
            facade = "Timber apartments"
            glass = rgb(int(rng.choice([0xEEC591, 0xAEC7C1, 0xF1E7CD])))
        mesh.flat("Homes", p, top, rgb(0xF1E2C4))
        for ring in [p.exterior, *p.interiors]:
            xy = np.asarray(ring.coords)
            a, b = xy[:-1], xy[1:]

            def walls(a, b, low, high, name, color):
                corners = np.stack([a, b, b, a], axis=1)
                h = np.broadcast_to(np.stack(np.broadcast_arrays(low, low, high, high), axis=-1), corners.shape[:2])
                _quad(mesh.add, name, np.dstack([corners, h]), color)

            walls(a, b, z.min() - 1, top, facade, glass)
            # Recessed glazing reads between warm slab edges and vertical fins.
            delta = b - a
            span = np.maximum(np.linalg.norm(delta, axis=1), 0.001)
            sign = 1 if ring.is_ccw == (ring == p.exterior) else -1
            normal = sign * delta[:, ::-1] * [1, -1] / span[:, None]
            a, b = a + 0.055 * normal, b + 0.055 * normal
            glazed = facade == "Apartment fronts"
            levels = np.unique(np.r_[1, np.arange(3, floors, 3) if glazed else [], floors])
            h = np.repeat(entry + 3 * levels, len(a))
            walls(np.tile(a, (len(levels), 1)), np.tile(b, (len(levels), 1)), h - 0.42, h, "Facades", trim)
            n = np.maximum(1, np.floor(span / 4.6).astype(int))
            n[span < 3] = 0
            if not glazed:
                continue
            j = np.repeat(np.arange(len(a)), n)
            t = (np.arange(len(j)) - np.repeat(np.cumsum(n) - n, n) + 0.5) / n[j]
            start = a[j] + delta[j] * t[:, None] - 0.025 * normal[j]
            walls(start, start + delta[j] * np.minimum(0.24 / span[j], 0.3)[:, None], entry, top, "Facades", trim)
        # Face the entrance toward the actual landing. Use the longest
        # shared wall segment so an opening never wraps a corner.
        edges = np.asarray(p.exterior.coords)
        candidates = g.get_parts(g.intersection(g.linestrings(np.stack([edges[:-1], edges[1:]], 1)), walk.buffer(0.02)))
        if len(candidates):
            door = candidates[np.argmax(g.length(candidates))]
            if door.length > 1:
                a, b = np.asarray(door.coords)[[0, -1]]
                axis = (b - a) / door.length
                normal = axis[::-1] * [1, -1] * (1 if p.exterior.is_ccw else -1)
                centre = (a + b) / 2 + 0.09 * normal
                half = axis * min(1.45, 0.48 * door.length)
                threshold = float(ground(*centre))
                walls(
                    (centre - half)[None], (centre + half)[None], threshold, threshold + 2.65, "Facades", rgb(0x173946)
                )
                walls(
                    (centre - half)[None],
                    (centre + half)[None],
                    threshold + 2.65,
                    threshold + 3.05,
                    "Facades",
                    rgb(0xF3B364),
                )
        garden = p.buffer(-0.75, quad_segs=2)
        if garden.is_empty:
            continue
        mesh.flat(
            "Roof gardens", garden, top + 0.12, rgb(int(rng.choice([0x729365, 0x90A664, 0x70894E, 0xB6B28B, 0x809580])))
        )
        # Reserve a shared timber terrace and a stair enclosure. Fit compact
        # PV arrays on the remaining roof, with access aisles between banks.
        usable = garden.buffer(-1.25, quad_segs=1)
        if usable.is_empty:
            continue
        # Align the roof programme with the longest frontage. A roof can
        # favour a common garden, a long sun deck or a larger solar array.
        delta = np.diff(p.exterior.coords, axis=0)
        dx, dy = delta[np.argmax(np.linalg.norm(delta, axis=1))]
        bearing = np.degrees(np.arctan2(dy, dx)) % 180
        origin = p.centroid
        usable = affinity.rotate(usable, -bearing, origin=origin)

        def world(shape):
            return affinity.rotate(shape, bearing, origin=origin)

        use = rng.choice(["allotment", "deck", "solar"], p=[0.36, 0.32, 0.32])
        centre = g.maximum_inscribed_circle(usable, tolerance=0.25)
        (x, y), _ = centre.coords
        radius = min(11.0 if use != "solar" else 4.8, centre.length * 0.82)
        if radius > 2.3:
            terrace = g.box(x - radius, y - radius * 0.64, x + radius, y + radius * 0.64).intersection(usable)
            if use == "deck":
                terrace = g.box(x - 2 * radius, y - 0.64 * radius, x + 2 * radius, y + 0.64 * radius).intersection(
                    usable
                )
                terrace = next(q for q in parts(terrace) if q.covers(g.Point(x, y)))
            mesh.flat("Roof terraces", world(terrace), top + 0.17, rgb(0xCA9968))
            core = g.box(x - radius * 0.68, y - radius * 0.38, x, y + radius * 0.38)
            core = world(core)
            mesh.flat("Roof terraces", core, top + 2.65, rgb(0xE6D8BB))
            ring = np.asarray(core.exterior.coords)
            walls(ring[:-1], ring[1:], top + 0.17, top + 2.65, "Facades", trim)
            for sign in [-1, 0, 1] if use == "allotment" else [-1, 1] if use == "deck" else []:
                planter = g.box(
                    x + 0.22 * radius,
                    y + sign * 0.38 * radius - 0.48,
                    x + 0.86 * radius,
                    y + sign * 0.38 * radius + 0.48,
                )
                planter = world(planter)
                mesh.flat("Roof gardens", planter, top + 0.55, rgb(0x4A803F))
                ring = np.asarray(planter.exterior.coords)
                walls(ring[:-1], ring[1:], top + 0.17, top + 0.55, "Facades", trim)
            usable = usable.difference(terrace.buffer(0.9))
        if usable.is_empty:
            continue
        x, y, X, Y = usable.bounds
        offset = rng.uniform(0, 3)
        if use == "allotment":
            # Break beds at working aisles. Leave part of the roof in
            # meadow, with a distinct mix of crops on each occupied patch.
            for u in np.arange(x + offset, X - 3, 11):
                for v in np.arange(y + 1, Y - 2, 5):
                    if rng.random() < 0.43:
                        continue
                    bed = g.box(u, v, u + rng.uniform(5, 9), v + rng.uniform(1.6, 3.1))
                    if usable.covers(bed):
                        mesh.flat(
                            "Roof gardens",
                            world(bed),
                            top + 0.16,
                            rgb(int(rng.choice([0x507451, 0xA9B665, 0x768C42, 0xAF8953]))),
                        )
            continue
        for u in np.arange(x + offset, X - 2, 10 if use == "solar" else 15):
            for v in np.arange(y + 1, Y - 2, 9):
                if rng.random() < (0.08 if use == "solar" else 0.38):
                    continue
                for dy in [0, 2.35]:
                    for panel in parts(usable.intersection(g.box(u, v + dy, u + 8, v + dy + 1.85)), 5):
                        mesh.flat("Solar", world(panel), top + 0.36, rgb(0x31536C))
