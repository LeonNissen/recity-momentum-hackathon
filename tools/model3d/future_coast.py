"""Proposal-only waterfront, in the same local UTM metres as the terrain and harbour."""

from collections import Counter
import hashlib
import json

import numpy as np
import shapely as g
from scipy.ndimage import binary_dilation, distance_transform_edt
from scipy.spatial import cKDTree
from shapely.geometry import shape

from model3d.future_edges import sample_grid
from model3d.future_glb import rgb, triangles
from model3d.future_landscape import terrain_footprint
from model3d.future_plan import ROOT
from model3d.future_space import Index, Mesh, parts
from model3d.future_trees import crowns

SOURCE = "data/model3d/seattle-coast.json"


def tiles(poly, size=350):
    """Local pieces for the existing street, wetland and vegetation spatial indexes."""
    result = []
    pending = parts(poly)
    while pending:
        p = pending.pop()
        x, y, X, Y = p.bounds
        if max(X - x, Y - y) <= size:
            result.append(p)
            continue
        # Split before intersecting. A fine rectangular mesh over a long
        # winding shoreline would otherwise test thousands of empty boxes.
        if X - x > Y - y:
            m = (x + X) / 2
            halves = (g.box(x, y, m, Y), g.box(m, y, X, Y))
        else:
            m = (y + Y) / 2
            halves = (g.box(x, y, X, m), g.box(x, m, X, Y))
        for half in halves:
            pending.extend(parts(p.intersection(half)))
    return np.asarray(result, dtype=object)


def working_port():
    # Design envelopes around Container Terminals 5/18/30/46, Smith Cove,
    # Colman Dock, Fishermen's Terminal, the shipyards and Fauntleroy ferry.
    # Never use these as permission to generate waterfront apartments.
    return g.union_all(
        [
            g.Polygon(
                [
                    (-2800, -1700),
                    (-1900, -1340),
                    (-1150, -2140),
                    (-100, -1800),
                    (145, -1410),
                    (525, -1410),
                    (470, -4100),
                    (-1260, -4200),
                    (-2370, -3270),
                ]
            ),
            g.box(-3300, 1860, -2550, 2910),
            g.box(95, -700, 330, -455),
            g.box(-2940, 5310, -2110, 5920),
            g.box(-3560, 6130, -2280, 6500),
            g.box(-690, -5850, 510, -4250),
            g.box(-5650, -9820, -5140, -9450),
        ]
    )


class Coast:
    def __init__(self, t, origin):
        data = json.loads((ROOT / SOURCE).read_text())
        if not np.allclose(origin, data["originUTM"], rtol=0, atol=0.01):
            raise ValueError("Shore survey and model origins differ")
        self.origin = np.asarray(origin)
        self.extent = terrain_footprint(t["xy"])
        self.port = working_port()
        # Keep engineered edges crisp, including downtown piers and the canal.
        hard = g.union_all([self.port, g.box(-950, -1500, 500, 800), g.box(-4350, 4150, 1300, 6700)])
        self.basins = []
        for f in data["features"]:
            p = shape(f["geometry"])
            soft = p.buffer(6, quad_segs=4).buffer(-12, quad_segs=4).buffer(6, quad_segs=4)
            p = g.union_all([p.intersection(hard), soft.difference(hard)]).simplify(0.55)
            self.basins.append((p, f["properties"]["level"]))
        self.water = g.union_all([p for p, _ in self.basins])
        self.bank = self.water.boundary.intersection(self.extent)
        self.sea = tiles(self.water.intersection(self.extent.buffer(150)))
        self.edge = cKDTree(g.get_coordinates(self.bank.segmentize(2)))
        # Compact central quays, wider residential shores, broad estuary and habitat margins.
        urban = g.box(-1200, -1700, 600, 1200).union(g.box(-900, 1900, 1250, 4500))
        habitat = g.union_all(
            [
                g.box(-1800, -14500, 7200, -4200),
                g.box(-7300, 4100, -4750, 14500),
                g.box(2850, 3500, 7600, 6400),
                g.box(-600, 6900, 1150, 8800),
            ]
        )
        self.reserve = g.union_all(
            [
                self.water.buffer(35),
                self.water.buffer(55).difference(urban),
                self.water.buffer(80).intersection(habitat),
            ]
        )
        self.belt = self.reserve.difference(self.water).difference(self.port).intersection(self.extent)
        self.belt_tiles = tiles(self.belt)
        for p in (self.port, self.water, self.reserve, self.belt):
            g.prepare(p)
        self.stats = dict(
            surveySHA256=hashlib.sha256((ROOT / SOURCE).read_bytes()).hexdigest(),
            setbacksM=[35, 55, 80],
            shoreKm=round(self.bank.length / 1000, 2),
            publicCorridorGrossHa=round(self.belt.area / 10000, 2),
        )

    def grade(self, t, surface):
        xy = t["xy"]
        x, y = np.moveaxis(xy, 2, 0)
        wet = g.contains_xy(self.water, x, y)
        d, nearest = distance_transform_edt(~wet, sampling=(25, 17), return_indices=True)
        level = np.zeros_like(t["z"])
        for p, z in self.basins:
            if z:
                level[g.contains_xy(p, x, y)] = z
        level = level[tuple(nearest)]
        old = t["z"]
        port = g.contains_xy(self.port, x, y)
        # Do not resurrect the old underwater bed where the survey recovers land.
        # Extend the nearest dry grade gently, then form a low planted shelf.
        source = distance_transform_edt(t["wet"], return_distances=False, return_indices=True)
        dry = np.where(t["wet"], np.minimum(old[tuple(source)], level + 1 + d * 0.09), old)
        # Away from Seattle the input city mask treats neighbouring mainland
        # as sea. Recover its regional relief instead of extending a flat shelf.
        context = t["wet"] & ~wet & (d > 85)
        if "sur_xy" in t and context.any():
            regional = cKDTree(t["sur_xy"].reshape(-1, 2))
            gap, idx = regional.query(xy[context], k=4)
            weights = 1 / np.maximum(1, gap) ** 2
            relief = (weights * t["sur_z"].ravel()[idx]).sum(1) / weights.sum(1)
            fade = np.clip((d[context] - 85) / 240, 0, 1) * np.clip((relief - level[context]) / 6, 0, 1)
            dry[context] += fade * (relief - dry[context])
        self.context = np.where(t["wet"] & ~wet, np.clip((d - 65) / 140, 0, 1), 0)
        blend = np.clip((d - 13) / 50, 0, 1)
        shelf = np.where(port, 2.6, 0.32 + np.maximum(0, d - 18) * 0.033)
        # A perched lake controls its own bank only. Return to the surveyed
        # dry grade inland, even where that grade is below the nearest lake.
        z = (level + shelf) * (1 - blend) + np.maximum(dry, 0.45) * blend
        # Water nodes support interpolation right up to the vector cut. The
        # submerged part of every crossing face is removed from the export.
        # Shallow seasonal hollows on low, wide banks. Leave high slopes and
        # quays alone. No storage volume or hydraulic protection is credited.
        low = (d >= 35) & (d <= 70) & (dry >= level) & (dry - level < 4) & g.contains_xy(self.belt, x, y)
        hollow = np.clip((np.sin(x / 56 + y / 93) + np.cos(y / 39 - x / 122) - 0.6) / 1.4, 0, 1)
        self.swale = np.where(low, hollow, 0)
        z -= self.swale * np.minimum(0.65, np.maximum(z - level - 0.2, 0))
        self.stats["swaleHa"] = round(
            float(
                (self.swale > 0.25).sum()
                * np.linalg.norm(xy[1, 0] - xy[0, 0])
                * np.linalg.norm(xy[0, 1] - xy[0, 0])
                / 10000
            ),
            2,
        )
        z = np.where(wet, level + np.where(port, 2.6, 0.16), z).astype("f4")
        # Bring the central quay up to the 3 m public pier decks. Ease back
        # to the street grade inland and to the low banks north of the aquarium.
        waterfront = (x > -320) & (x < 360) & (y > -510) & (y < 155)
        apron = (
            waterfront * np.clip((50 - d) / 30, 0, 1) * np.clip((155 - y) / 45, 0, 1) * np.clip((y + 510) / 65, 0, 1)
        )
        z = (z * (1 - apron) + 2.95 * apron).astype("f4")
        self.surface = surface
        self.changed = (z != old) | wet | (d < 115)
        self.original = t
        surface.z = z
        surface.coast = self
        # Match prep.terrain_heights so bridge clearance cannot lift inland roads.
        bank = binary_dilation(wet, structure=np.ones((3, 3), bool))
        local_level = np.where(bank, level, np.minimum(level, z - 5)).astype("f4")
        return dict(t, z=z, wet=wet, water_level=local_level)

    def ground(self, v, faces, colors, emit):
        """Cut the actual terrain triangles. Interpolate heights on each source plane."""
        xy = v[:, :2]
        centre = xy[faces].mean(1)
        near = self.edge.query(centre, distance_upper_bound=22)[0] < 22
        dry = ~g.contains_xy(self.water, *centre.T)
        distance = self.edge.query(xy, distance_upper_bound=112)[0]
        strip = (distance < 105) & ~g.contains_xy(self.port, *xy.T)
        x, y = xy[strip].T
        d = distance[strip, None]
        noise = np.sin(x / 35 + y / 61) + np.cos(y / 19 - x / 71)
        marsh = np.clip(1 - d / 22, 0, 1)
        meadow = (1 - marsh) * rgb(0x94AF68) + marsh * rgb(0x628E70) + noise[:, None] * [8, 7, 3]
        swale = sample_grid(self.swale, self.surface.terms(x, y) @ self.surface.coeff)[:, None]
        meadow = meadow * (1 - swale) + rgb(0x497E68) * swale
        w = np.clip((100 - d) / 29, 0, 1)
        colors = colors.astype(float)
        # Blend neighbouring mainland into the regional satellite backdrop.
        # The coarse city mask had classified that entire area as open water.
        context = sample_grid(self.context, self.surface.terms(*xy.T) @ self.surface.coeff)
        outside = context > 0
        if outside.any():
            from PIL import Image

            region = ROOT / "data/model3d/seattle-region"
            bounds = json.loads(region.with_suffix(".json").read_text())["bounds"]
            with Image.open(region.with_suffix(".jpg")) as photo:
                pixels = np.asarray(photo.convert("RGB"))
            east, north = (xy[outside] + self.origin).T
            rc = np.c_[
                (bounds[3] - north) / (bounds[3] - bounds[1]) * len(pixels),
                (east - bounds[0]) / (bounds[2] - bounds[0]) * pixels.shape[1],
            ]
            weight = context[outside, None]
            colors[outside] = colors[outside] * (1 - weight) + sample_grid(pixels, rc) * weight
        colors[strip] = colors[strip] * (1 - w) + meadow * w
        if not np.isfinite(colors).all() or colors.min() < 0 or colors.max() > 255:
            raise ValueError("Out-of-range waterfront terrain colour")
        emit("Plan ground", v, faces[dry & ~near], colors)
        cut = faces[near]
        # Use a local water union per kilometre to avoid clipping each triangle
        # against the entire city. Intersections preserve shared cut vertices.
        sea = Index(self.sea)
        groups = np.floor(centre[near] / 1000).astype(int)
        mesh = Mesh()
        for a, b in np.unique(groups, axis=0):
            ids = cut[(groups == [a, b]).all(1)]
            local = g.union_all(sea.near(g.box(a * 1000, b * 1000, a * 1000 + 1000, b * 1000 + 1000), 30))
            source = xy[ids].astype(float)
            pieces = g.difference(g.polygons(source), local)
            tris, owner = g.get_parts(g.constrained_delaunay_triangles(pieces), return_index=True)
            if not len(tris):
                continue
            points = g.get_coordinates(g.get_exterior_ring(tris)).reshape(-1, 4, 2)[:, :3]
            reverse = ~g.is_ccw(g.get_exterior_ring(tris))
            points[reverse] = points[reverse, ::-1]
            p = source[owner]
            uv = (points - p[:, :1]) @ np.linalg.inv(p[:, 1:] - p[:, :1])
            weights = np.concatenate([1 - uv.sum(2, keepdims=True), uv], axis=2)
            verts = weights @ v[ids[owner]]
            tint = weights @ colors[ids[owner]]
            # A narrow gravel margin on exposed natural shores, fading into
            # sedges. Keep working quay faces and the downtown apron distinct.
            q = points.reshape(-1, 2)
            d = self.edge.query(q, distance_upper_bound=8)[0]
            natural = ~g.contains_xy(self.port, *q.T) & ~((q[:, 0] > -900) & (q[:, 0] < 450) & (abs(q[:, 1]) < 1500))
            beach = (
                np.clip(1 - d / 6, 0, 1) * natural * np.clip(0.5 + 0.45 * np.sin(q[:, 0] / 95 + q[:, 1] / 121), 0, 1)
            )
            f = beach.reshape(-1, 3, 1)
            tint = tint * (1 - f) + rgb(0xB7AB7D) * f
            mesh.add("Plan ground", verts.reshape(-1, 3), np.arange(len(verts) * 3).reshape(-1, 3), tint.reshape(-1, 3))
            # Use the exact cut edges for the bank face, including at high quays.
            ends = np.roll(points, -1, axis=1)
            mid = (points + ends).reshape(-1, 2) / 2
            bank = g.intersects_xy(local.boundary.buffer(0.0001), *mid.T)
            if bank.any():
                u = verts.reshape(-1, 3)[bank]
                w = np.roll(verts, -1, axis=1).reshape(-1, 3)[bank]
                bottom = np.stack([w, u], axis=1).copy()
                bottom[:, :, 2] = -1
                wall = np.concatenate([u[:, None], w[:, None], bottom], axis=1).reshape(-1, 3)
                mesh.add("Shore banks", wall, triangles(np.arange(len(wall)).reshape(-1, 4)), rgb(0x917E61))
        mesh.flush(emit)

    def lakes(self, emit):
        # One open Sound plane reaches the horizon. A second
        # almost coplanar saltwater sheet caused the moiré in the original view.
        mesh = Mesh()
        mesh.add(
            "Proposed water",
            np.array(
                [[-150000, -150000, -0.1], [150000, -150000, -0.1], [150000, 150000, -0.1], [-150000, 150000, -0.1]]
            ),
            np.array([[0, 1, 2], [0, 2, 3]]),
            rgb(0x396777),
        )
        for p, z in self.basins:
            if z:
                mesh.flat("Proposed lakes", p.intersection(self.extent), z, rgb(0x457780))
        mesh.flush(emit)

    def connect_paths(self, path, streets, obstacles):
        """Join isolated waterfront sections to fitted pavement with short, dry spurs."""
        street = g.STRtree(streets)
        paths = []
        added = []
        for part in g.get_parts(path):
            if len(street.query(part, predicate="intersects")):
                paths.append(part)
                continue
            ids = street.query(part, predicate="dwithin", distance=100)
            if not len(ids):
                continue
            lines = g.shortest_line(part, street.geometries[ids])
            for line in lines[np.argsort(g.length(lines))[:64]]:
                spur = line.buffer(2.1)
                if not self.extent.covers(spur) or self.water.intersects(spur) or self.port.intersects(spur):
                    continue
                if len(obstacles.query(spur, predicate="dwithin", distance=0.7)):
                    continue
                paths.extend([part, spur])
                added.append(line)
                break
        self.stats["pathConnections"] = len(added)
        self.stats["connectionKm"] = round(sum(line.length for line in added) / 1000, 3)
        return g.union_all(paths)

    def landscape(self, drape, blocked, obstructions, streets, emit):
        """A shared walking/cycling route turns inland around the working yards."""
        domain = self.water.union(self.port)
        # Bend around obstacles touching the corridor. The resulting boundary
        # follows the inland side of a reed bed instead of ending at its edge.
        setback = domain.buffer(23)
        tree = g.STRtree(obstructions)
        near = tree.query(tiles(setback.difference(domain)), predicate="intersects")[1]
        obstacles = tree.geometries[np.unique(near)]
        small = obstacles[g.area(obstacles) < 18000]
        setback = g.union_all([setback, *g.buffer(small, 4)])
        route = setback.buffer(9).buffer(-9).boundary.intersection(self.extent.buffer(-4))
        route = route.difference(domain.buffer(5))
        route = g.union_all([line for line in g.get_parts(route) if line.length > 45])
        # Road intersections are at grade. Clear occupied sites, rail and wet beds.
        path = route.buffer(2.8, quad_segs=3)
        hits = tree.query(tiles(path), predicate="intersects")[1]
        obstacles = tree.geometries[np.unique(hits)]
        if len(obstacles):
            path = path.difference(g.union_all(g.buffer(obstacles, 0.7)))
        path = g.union_all(parts(path, 65))
        path = self.connect_paths(path, streets, tree)
        mesh = Mesh()
        strips = tiles(path, 65)
        drape.draw(mesh, strips, "Greenways", 0.19, 0xE1C694)
        mesh.flush(emit)
        rng = np.random.default_rng(731)
        patches = tiles(self.belt, 100)
        x, y, X, Y = g.bounds(patches).T
        n = np.ceil((X - x) * (Y - y) / 145).astype(int)
        xy = rng.uniform(np.c_[x, y].repeat(n, 0), np.c_[X, Y].repeat(n, 0))
        xy = xy[g.contains_xy(self.belt, *xy.T)]
        d = self.edge.query(xy)[0]
        wave = np.sin(xy[:, 0] / 41) + np.cos(xy[:, 1] / 29)
        xy = xy[(d > 9) & (rng.random(len(xy)) < 0.48 + 0.2 * wave)]
        xy = xy[blocked.clear(g.points(xy), 5) & Index(strips).clear(g.points(xy), 5)]
        # Thin close pairs before fitting the crowns.
        pairs = cKDTree(xy).query_pairs(8, output_type="ndarray")
        xy = np.delete(xy, np.unique(pairs[:, 1]), axis=0)
        z = sample_grid(drape.z, drape.surface.terms(*xy.T) @ drape.surface.coeff)
        h = rng.uniform(5, 13, len(xy))
        palette = np.array([rgb(c) for c in [0x457653, 0x6B914C, 0x93AC57, 0x386853]])
        crowns(
            xy,
            z - 0.12,
            h,
            # The square overhead crown reaches 0.85 * sqrt(2) times its radius.
            # Keep its corners within the five-metre planting clearance.
            np.minimum(h * 0.34, 4.1),
            rng.random(len(xy)) * 6.28,
            h < 11,
            palette[rng.integers(4, size=len(xy))],
            emit,
            "Planting",
        )
        self.stats.update(pathKm=round(route.intersection(path).length / 1000 + self.stats["connectionKm"], 2), trees=len(xy))
        return strips

    def foundations(self, b, removed, buildings, drape, emit):
        """Seal downhill gaps to the actual triangular grade, preserving every roof elevation."""
        from model3d.future_space import retained_shapes

        shapes = np.r_[retained_shapes(b, removed), [t[0][0] for t, *_ in buildings]]
        bases = np.r_[b["base"][~removed], [base for _, base, *_ in buildings]]
        supported = 0
        mesh = Mesh()
        for start in range(0, len(shapes), 5000):
            polygons, parents = g.get_parts(shapes[start : start + 5000], return_index=True)
            rings, owner = g.get_rings(polygons, return_index=True)
            parent = parents[owner]
            xy, i = g.get_coordinates(g.segmentize(rings, 3), return_index=True)
            z = sample_grid(drape.z, drape.surface.terms(*xy.T) @ drape.surface.coeff)
            base = bases[start + parent[i]]
            edge = (i[:-1] == i[1:]) & ((z[:-1] < base[:-1] + 0.15) | (z[1:] < base[1:] + 0.15))
            a = np.flatnonzero(edge)
            if not len(a):
                continue
            supported += len(np.unique(parent[i[a]]))
            u = np.c_[xy, base]
            v = np.c_[xy, np.minimum(base - 0.05, z - 0.6)]
            walls = np.stack([u[a], u[a + 1], v[a + 1], v[a]], axis=1).reshape(-1, 3)
            mesh.add("Foundation walls", walls, triangles(np.arange(len(walls)).reshape(-1, 4)), rgb(0x817D70))
        mesh.flush(emit)
        self.stats["groundedBases"] = supported

    def housing(self, b, cells, removed, buildings, architecture, project, transform):
        """Apply one final full-plate gate to every generator, including fallback infill.

        Distribute the cell's planned residents by gross model volume. Transfer
        their share in thousandths, adding real storeys on screened inland sites.
        """
        rows = architecture["buildings"]
        lookup = {c["id"]: c for c in cells}
        plates = np.array([t[0][0] for t, *_ in buildings])
        reject = g.intersects(self.reserve, plates)
        original = g.polygons(g.linearrings(b["xy"], indices=np.repeat(np.arange(len(removed)), np.diff(b["start"]))))
        touches = g.intersects(self.reserve, original)
        # Low, broad sheds on dry working quays are a proxy where use is unknown.
        maritime = (
            touches
            & g.covers(self.port, original)
            & ~g.intersects(self.water, original)
            & (b["area"] >= 180)
            & (b["height"] <= 23)
        )
        was_shared = ~removed.copy()
        # Retain dry heritage. Remove over-water proxies even outside planning
        # cells. Purpose-built pile-supported piers are a separate harbour layer.
        # Match the source-cell assignment in future_architecture.prepare.
        centres = np.add.reduceat(b["xy"].astype(float), b["start"][:-1], axis=0) / np.diff(b["start"])[:, None]
        context = np.flatnonzero(was_shared & touches)
        col, row = ~transform @ project.inverse(centres[context])
        heritage = np.array([lookup.get(f"r{int(r)}c{int(c)}", {}).get("held", False) for r, c in zip(row, col)], bool)
        removed[context[~heritage]] = True
        removed[g.intersects(self.water, original)] = True
        removed[maritime] = False
        for i, row in enumerate(rows):
            if row[0] is not None and touches[row[0]]:
                reject[i] = True
        volume = np.array([sum(p.area * (hi - lo) for p, lo, hi in tiers) for tiers, *_ in buildings])
        total, lost = Counter(), Counter()
        for i, row in enumerate(rows):
            total[row[1]] += volume[i]
            if reject[i]:
                lost[row[1]] += volume[i]
        # Grassland and historic parcels can remain in the source design.
        # Account for these homes too when a wet or exposed parcel is retired.
        shared = np.flatnonzero(was_shared)
        if len(shared):
            col, row = ~transform @ project.inverse(centres[shared])
            for i, x, y in zip(shared, col, row):
                key = f"r{int(y)}c{int(x)}"
                if key not in lookup or not lookup[key]["after"]:
                    continue
                size = float(b["area"][i] * b["height"][i])
                if size > 0:
                    total[key] += size
                    if removed[i]:
                        lost[key] += size
        outgoing = {k: round(1000 * lookup[k]["after"] * v / total[k]) for k, v in lost.items()}
        outgoing = {k: v for k, v in outgoing.items() if v}
        need = sum(outgoing.values())
        incoming = Counter()
        extra = {}
        candidates = []
        for i, row in enumerate(rows):
            c = lookup[row[1]]
            if reject[i] or row[8] >= 8 or not c["coastSafe"] or c["after"] <= 0 or c["id"] in lost:
                continue
            if self.edge.query([row[5], row[6]])[0] < 350:
                continue
            roof = buildings[i][0][-1][0].area
            if roof >= 100:
                candidates.append((not c["nearRail"], c.get("rail_distance", 1e6), -roof, i))
        floor_area = 0.0
        per_person = next(
            d["style"]["floor_m2_per_person"]
            for d in json.loads((ROOT / "data/styles/seattle.json").read_text())["designs"]
            if d["design"] == "compact_sponge"
        )
        candidates.sort()
        for step in (1, 2):
            for *_, i in candidates:
                if not need:
                    break
                row = rows[i]
                if row[8] >= 8:
                    continue
                tiers, base, height, family, seed = buildings[i]
                p, lo, hi = tiers[-1]
                take = min(need, int(p.area * 0.8 / per_person * 1000))
                if not take:
                    continue
                tiers[-1] = (p, lo, hi + 3.2)
                buildings[i] = (tiers, base, height + 3.2, family, seed)
                row[3] = round(height + 3.2, 3)
                row[8] += 1
                extra[i] = step
                incoming[row[1]] += take
                floor_area += p.area
                need -= take
        if need:
            raise ValueError(f"Insufficient safe inland floor area for {need / 1000} residents")
        keep = np.flatnonzero(~reject)
        infill = architecture["infillFootprints"]
        architecture["infillFootprints"] = {str(j): infill[str(i)] for j, i in enumerate(keep) if rows[i][0] is None}
        architecture["addedLevels"] = {str(j): extra[i] for j, i in enumerate(keep) if i in extra}
        architecture["retiredSources"] = [r[0] for i, r in enumerate(rows) if reject[i] and r[0] is not None]
        architecture["retiredContext"] = np.flatnonzero(was_shared & removed).tolist()
        architecture["portSources"] = np.flatnonzero(maritime).tolist()
        for c in cells:
            k = c["id"]
            c["coastResidents"] = round(c["after"] + (incoming[k] - outgoing.get(k, 0)) / 1000, 3)
            if k in lost or k in incoming:
                c.update(
                    buildings=0,
                    modelFootprint=0.0,
                    modelFloors=0,
                    architecture="Inland housing addition" if k in incoming else "Waterfront setback",
                )
        for i in keep:
            row = rows[i]
            c = lookup[row[1]]
            if row[1] in lost or row[1] in incoming:
                c["buildings"] += 1
                c["modelFootprint"] += row[4]
                c["modelFloors"] = max(c["modelFloors"], row[8])
        architecture["buildings"] = [rows[i] for i in keep]
        buildings[:] = [buildings[i] for i in keep]
        current = architecture["buildings"]
        s = architecture["summary"]
        s.update(
            types=dict(Counter(r[2] for r in current)),
            replacements=len(current) - len(architecture["infillFootprints"]),
            infill=len(architecture["infillFootprints"]),
            footprintM2=round(sum(t[0][0].area for t, *_ in buildings), 2),
            volumeM3=round(float(volume[keep].sum() + floor_area * 3.2), 2),
            removedOriginals=int(removed.sum()),
            medianHeightM=float(np.median([r[3] for r in current])),
        )
        self.stats.update(
            netReceivingPopulation=round(sum(max(0, c["coastResidents"] - c["before"]) for c in cells)),
            removedMasses=int(reject.sum()),
            retainedPortSheds=int(maritime.sum()),
            relocated=sum(outgoing.values()) / 1000,
            addedFloorM2=round(floor_area, 2),
            inlandBuildings=len(extra),
            inlandCells=len(incoming),
            floorM2PerPerson=per_person,
            residentialShare=0.8,
            removedByCell={k: v / 1000 for k, v in outgoing.items()},
            addedByCell={k: v / 1000 for k, v in incoming.items()},
        )
        if g.intersects(self.reserve, plates[keep]).any() or sum(incoming.values()) != sum(outgoing.values()):
            raise ValueError("Coastal clearance or population balance failed")
