"""Adversarial checks on citywide replacement and the exported geometry contract."""

import copy
from collections import Counter
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from shapely import Polygon, box, union_all
from shapely.affinity import rotate

sys.path.insert(0, str(Path(__file__).parent))
from model3d.check_future import architecture_records, check_new_roofs, triangles  # noqa: E402
from model3d.future_glb import CityFile  # noqa: E402
from model3d.future_design import design  # noqa: E402
from model3d.future_architecture import (  # noqa: E402
    ACCESS_EXEMPT_CELLS,
    FAMILIES,
    grassland_retention,
    height_for,
    hosted_nearby,
    massing,
    render,
)


class Identity:
    def __invert__(self):
        return self

    def __matmul__(self, xy):
        return xy

    def inverse(self, xy):
        return xy[:, 0], xy[:, 1]


def fixture():
    cells = [
        dict(id=f"r0c{i}", after=10.0, before=8.0, built=0.4, held=False, measure="")
        for i in range(9)
    ]
    cells[6]["held"] = True
    cells[7].update(after=0, built=0, measure="park")
    cells[8].update(after=2, measure="wetland")
    centres = [(i + 0.5, 0.5) for i in range(10)] + [(-560.14, 1432.84)]
    xy = np.array([[(x - 0.2, y - 0.2), (x + 0.2, y - 0.2), (x + 0.2, y + 0.2), (x - 0.2, y + 0.2)] for x, y in centres])
    b = dict(xy=xy.reshape(-1, 2), start=np.arange(len(centres) + 1) * 4, height=np.full(len(centres), 5.0), base=np.full(len(centres), 1.0), top=np.full(len(centres), 6.0))
    fields = ["source", "cell", "type", "height", "area", "x", "y", "base", "levels"]
    rows = [[i, f"r0c{i}", FAMILIES[i % 6], height_for(cells[i], 5.0), 0.13, i + 0.5, 0.5, 1.0, 3] for i in [0, 1, 2, 3, 4, 5, 8]]
    return dict(fields=fields, buildings=rows), cells, b


class ArchitectureAudit(unittest.TestCase):
    def test_grassland_protects_crossing_parcels_but_allows_planned_removal(self):
        grassland = [box(1, 0, 2, 1)]
        originals = [box(0.1, 0, 1.1, 1), box(1.2, 0, 1.5, 1), box(2.1, 0, 2.5, 1)]
        retained = grassland_retention(originals, grassland, ["r0c0", "r0c1", "r0c2"], {"r0c1"})
        self.assertEqual(retained.tolist(), [True, False, False])

    def check(self, architecture, cells, b):
        return architecture_records(architecture, cells, b, Identity(), Identity())

    def test_every_eligible_source_once_with_heritage_restoration_and_boundary_exceptions(self):
        architecture, cells, b = fixture()
        originals = copy.deepcopy(cells)
        records, ids, needle, families = self.check(architecture, cells, b)
        self.assertEqual({r["source"] for r in records}, {0, 1, 2, 3, 4, 5, 8})
        self.assertEqual(len(families), 6)
        self.assertEqual(ids[8], "r0c8")
        self.assertEqual(np.flatnonzero(needle).tolist(), [10])
        self.assertEqual(cells, originals)

    def test_missing_duplicate_or_protected_source_cannot_be_hidden_by_city_total(self):
        for change in ("missing", "duplicate", "heritage", "empty", "outside"):
            with self.subTest(change=change):
                architecture, cells, b = fixture()
                if change == "missing":
                    architecture["buildings"].pop()
                elif change == "duplicate":
                    architecture["buildings"].append(architecture["buildings"][0].copy())
                else:
                    source = {"heritage": 6, "empty": 7, "outside": 9}[change]
                    architecture["buildings"].append([source, f"r0c{source}", "family 0", 8, 0.13, source + 0.5, 0.5, 1, 3])
                with self.assertRaises(ValueError):
                    self.check(architecture, cells, b)

    def test_wrong_cell_missing_infill_or_nonfinite_height_is_rejected(self):
        for change in ("cell", "infill", "nan", "shorter", "families", "terrain", "foundation", "height-rule"):
            with self.subTest(change=change):
                architecture, cells, b = fixture()
                if change == "cell":
                    architecture["buildings"][0][1] = "r0c1"
                elif change == "infill":
                    cells.append(dict(id="r1c0", after=12, before=0, built=0.4, held=False, measure=""))
                elif change == "nan":
                    architecture["buildings"][0][3] = float("nan")
                elif change == "shorter":
                    architecture["buildings"][0][3] = 4.0
                elif change == "terrain":
                    b["top"][0] = 40
                elif change == "foundation":
                    architecture["buildings"][0][7] = -30
                elif change == "height-rule":
                    architecture["buildings"][0][3] = 100
                else:
                    for row in architecture["buildings"]:
                        row[2] = "same block"
                with self.assertRaises(ValueError):
                    self.check(architecture, cells, b)

    def test_roof_audit_reads_exported_triangles_and_rejects_original_photo_roof_layer(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "city.glb"
            model = CityFile()
            v = [[0, 0, 8], [2, 0, 8], [2, 2, 8]]
            model.emit("plan", "Rebuilt roofs", v, [[0, 1, 2]], 0x989B7A)
            model.save(path, {"planId": "test"})
            self.assertEqual(check_new_roofs(path, "test", 2), (1, 2.0, 0.0))
            self.assertEqual(check_new_roofs(path, "test", Polygon([(0, 0), (2, 0), (2, 2)])), (1, 2.0, 0.0))
            with self.assertRaisesRegex(ValueError, "footprint differs"):
                check_new_roofs(path, "test", Polygon([(10, 0), (12, 0), (12, 2)]))
            self.assertEqual(list(triangles(path, "test", "Office facades", "shared")), [])
            with self.assertRaisesRegex(ValueError, "footprint differs"):
                check_new_roofs(path, "test", 20)
            with self.assertRaisesRegex(ValueError, "Different plan"):
                check_new_roofs(path, "other", 2)
            model = CityFile()
            model.emit("plan", "Seattle roofs", v, [[0, 1, 2]], 0x989B7A)
            model.save(path, {"planId": "test"})
            with self.assertRaisesRegex(ValueError, "Original roofs"):
                check_new_roofs(path, "test", 2)


class CitywideMassing(unittest.TestCase):
    def test_all_families_respect_rotated_concave_parcels_and_have_positive_occupied_tiers(self):
        # A street-facing L with a reentrant corner. The solver cell axes cannot
        # explain its 31-degree orientation or its missing northeast courtyard.
        parcel = rotate(Polygon([(0, 0), (50, 0), (50, 18), (21, 18), (21, 40), (0, 40)]), 31)
        self.assertGreaterEqual(len(FAMILIES), 6)
        signatures = set()
        for family in FAMILIES:
            with self.subTest(family=family):
                tiers = massing(parcel, 38.4, family)
                self.assertTrue(tiers)
                for poly, lo, hi in tiers:
                    self.assertTrue(poly.is_valid)
                    self.assertGreater(poly.area, 0)
                    self.assertTrue(parcel.buffer(1e-8).covers(poly))
                    self.assertGreater(hi, lo)
                    self.assertGreaterEqual(lo, 0)
                    self.assertLessEqual(hi, 38.4)
                self.assertAlmostEqual(tiers[0][1], 0)
                self.assertAlmostEqual(tiers[-1][2], 38.4)
                for (_, _, top), (_, bottom, _) in zip(tiers, tiers[1:]):
                    self.assertAlmostEqual(top, bottom)
                repeated = massing(parcel, 38.4, family)
                self.assertEqual([(p.wkb, lo, hi) for p, lo, hi in tiers], [(p.wkb, lo, hi) for p, lo, hi in repeated])
                signatures.add(tuple((round(p.area, 3), round(lo, 3), round(hi, 3)) for p, lo, hi in tiers))
        self.assertGreaterEqual(len(signatures), 5)

    def test_courtyard_is_an_actual_void_and_tower_steps_back_above_its_podium(self):
        parcel = Polygon([(0, 0), (60, 0), (60, 45), (0, 45)])
        court = massing(parcel, 25.6, "Courtyard block")
        self.assertGreater(len(court[0][0].interiors), 0)
        self.assertFalse(court[0][0].covers(parcel.centroid))
        tower = massing(parcel, 96, "Point tower")
        self.assertGreater(len(tower), 1)
        self.assertGreater(tower[0][0].area, tower[-1][0].area)

    def test_heights_respond_to_cell_arrivals_without_changing_planning_values(self):
        cell = dict(before=40, after=40, floors=8, built=2350)
        original = cell.copy()
        same = height_for(cell, 12.8)
        arrival = height_for(dict(cell, after=180), 12.8)
        loss = height_for(dict(cell, after=10), 12.8)
        self.assertGreater(same, 12.8)
        self.assertGreater(arrival, same)
        self.assertGreater(loss, 12.8)
        self.assertEqual(cell, original)

    def test_browser_and_film_have_identical_occupied_roof_projection_and_deterministic_geometry(self):
        buildings = []
        expected = []
        for i, family in enumerate(FAMILIES):
            x = i * 85
            parcel = Polygon([(x, 0), (x + 60, 0), (x + 60, 45), (x, 45)])
            height = 12.8 if family == "Timber row" else 38.4
            tiers = massing(parcel, height, family)
            expected.append(tiers[0][0])
            buildings.append((tiers, 8.0, height, family, i))

        def model(detail):
            meshes = {}

            def emit(name, v, f, colors, uv):
                self.assertTrue(np.isfinite(v).all())
                self.assertTrue(np.isfinite(uv).all())
                self.assertEqual(v.shape, colors.shape)
                self.assertEqual(uv.shape, (len(v), 2))
                self.assertTrue(((f >= 0) & (f < len(v))).all())
                meshes[name] = v, f, colors, uv

            render(buildings, lambda x, y: 0 * x, emit, detail=detail)
            return meshes

        def projection(meshes):
            polys = []
            for name in ("Rebuilt roofs", "Rebuilt terraces"):
                v, f, _, _ = meshes[name]
                faces = v[f].astype(float)
                a, b, c = faces.transpose(1, 0, 2)
                up = np.cross(b - a, c - a)[:, 2] > 1e-8
                polys.extend(Polygon(xy) for xy in faces[up, :, :2])
            return union_all(polys)

        browser, film = model("browser"), model("film")
        target = union_all(expected)
        self.assertLess(projection(browser).symmetric_difference(target).area, 0.01)
        self.assertLess(projection(film).symmetric_difference(target).area, 0.01)
        self.assertGreater(sum(len(f) for _, f, _, _ in film.values()), sum(len(f) for _, f, _, _ in browser.values()))
        second = model("browser")
        self.assertEqual(set(browser), set(second))
        for name in browser:
            for a, b in zip(browser[name], second[name]):
                np.testing.assert_array_equal(a, b)


def home(key, x=0, distance=35):
    return dict(
        id=key,
        x=x,
        y=0,
        width=67.0,
        depth=99.0,
        angle=0.13,
        kind="new homes",
        built=2350.0,
        floors=8,
        height=24.0,
        rail_distance=distance,
    )


def build(rows, ground=lambda x, y: np.full_like(x, 12.0)):
    meshes = {}

    def emit(name, v, f, color):
        meshes[name] = v[f]

    areas = design(rows, ground, emit)
    return areas, meshes


def roofs(mesh):
    a, b, c = mesh.transpose(1, 0, 2)
    area = np.cross(b - a, c - a)[:, 2] / 2
    return mesh[area > 0], area[area > 0]


class Architecture(unittest.TestCase):
    def test_station_court_keeps_true_polygon_area_height_and_lot(self):
        lot = home("near")
        areas, meshes = build([lot])
        top, area = roofs(meshes["Homes"])
        self.assertAlmostEqual(area.sum(), lot["built"])
        self.assertAlmostEqual(areas["near"], area.sum())
        self.assertGreater(len(top), 20)
        np.testing.assert_allclose(top[:, :, 2], 12 + lot["height"])
        c, s = np.cos(lot["angle"]), np.sin(lot["angle"])
        for name in ("Homes", "Facades", "Roof gardens", "Solar"):
            xy = meshes[name][:, :, :2] @ [[c, -s], [s, c]]
            self.assertTrue((np.abs(xy) <= [lot["width"] / 2, lot["depth"] / 2]).all(), name)

    def test_nearest_suitable_site_gets_court_and_both_keep_their_capacity(self):
        lots = [home("farther", x=100, distance=120), home("closest", distance=20)]
        areas, meshes = build(lots)
        self.assertEqual(set(areas), {"closest", "farther"})
        self.assertEqual(lots[1]["architecture"], "Station courtyard")
        self.assertEqual(lots[0]["architecture"], "Garden pavilions")
        top, area = roofs(meshes["Homes"])
        left = top[:, :, 0].mean(axis=1) < 50
        self.assertGreater(left.sum(), 20)
        self.assertEqual(lots[1]["buildings"], 1)
        self.assertEqual(lots[0]["buildings"], 8)
        self.assertAlmostEqual(area[left].sum(), 2350.0)
        self.assertAlmostEqual(area[~left].sum(), 2350.0)

    def test_steep_ground_or_distant_stop_uses_pavilions_without_losing_housing(self):
        for lot, ground in [(home("slope"), lambda x, y: 0.35 * x), (home("far", distance=450), lambda x, y: 0 * x)]:
            _, meshes = build([lot], ground)
            top, area = roofs(meshes["Homes"])
            self.assertEqual(lot["architecture"], "Garden pavilions")
            self.assertAlmostEqual(area.sum(), 2350.0)
            # Every solar panel slopes down toward the south, regardless of lot rotation.
            a, b, c = meshes["Solar"].transpose(1, 0, 2)
            normals = np.cross(b - a, c - a)
            self.assertTrue((normals[:, 1] < 0).all())

    def test_distributed_homes_have_open_passages_and_keep_solver_values(self):
        lot = dict(home("distributed", distance=650), before=40.2, after=175.8)
        source = lot.copy()
        _, meshes = build([lot])
        for key, value in source.items():
            self.assertEqual(lot[key], value)
        top, area = roofs(meshes["Homes"])
        self.assertAlmostEqual(area.sum(), lot["built"])
        np.testing.assert_allclose(top[:, :, 2], 12 + lot["height"])
        # Fans share one unique centre per pavilion. Measure their actual roof
        # bounds in the native parcel frame and require a gap between every pair.
        c, s = np.cos(lot["angle"]), np.sin(lot["angle"])
        local = top[:, :, :2] @ [[c, -s], [s, c]]
        centres, ids = np.unique(local[:, 2], axis=0, return_inverse=True)
        self.assertEqual(len(centres), 8)
        self.assertEqual(len(centres), lot["buildings"])
        self.assertTrue(np.all(np.ptp(centres, axis=0) > np.array([lot["width"], lot["depth"]]) * 0.38))
        bounds = [(local[ids == k].min(axis=(0, 1)), local[ids == k].max(axis=(0, 1))) for k in range(len(centres))]
        for i, (lo, hi) in enumerate(bounds):
            for a, b in bounds[:i]:
                self.assertGreater(np.max(np.maximum(lo - b, a - hi)), 3.0)

    def test_dense_sites_keep_their_plate_and_decks_inside_the_lot(self):
        for coverage in (0.17, 0.42, 0.56, 0.71, 0.82, 0.998, 1.0):
            with self.subTest(coverage=coverage):
                lot = home("lot", distance=500)
                lot["built"] = coverage * lot["width"] * lot["depth"]
                _, meshes = build([lot])
                _, area = roofs(meshes["Homes"])
                self.assertAlmostEqual(area.sum(), lot["built"])
                c, s = np.cos(lot["angle"]), np.sin(lot["angle"])
                for name in ("Homes", "Facades", "Roof gardens", "Solar"):
                    xy = meshes[name][:, :, :2] @ [[c, -s], [s, c]]
                    self.assertTrue((abs(xy) <= np.array([lot["width"], lot["depth"]]) / 2 + 1e-7).all(), name)



class AccessExemption(unittest.TestCase):
    """Only r59c154 may lack street access; every other cell, r75c153 and r79c153 included, still fails."""

    def cells(self, ids):
        return [dict(id=i, after=50.0 + n, built=300.0, held=False, x=float(n * 100), y=0.0) for n, i in enumerate(ids)]

    def test_exactly_one_named_cell(self):
        self.assertEqual(ACCESS_EXEMPT_CELLS, {"r59c154"})

    def test_exempt_cells_go_to_ledger_with_planned_residents(self):
        cells = self.cells(["r1c1", "r59c154"])
        missing, ledger = hosted_nearby(cells, {"r1c1"})
        self.assertEqual(missing, [])
        self.assertEqual(ledger, [dict(cell="r59c154", residents=51.0, host="r1c1", metres=100.0)])

    def test_any_other_unbuilt_cell_still_fails(self):
        cells = self.cells(["r1c1", "r59c154", "r75c153", "r79c153", "r2c2"])
        missing, ledger = hosted_nearby(cells, {"r1c1"})
        self.assertEqual(missing, ["r75c153", "r79c153", "r2c2"])
        self.assertEqual([e["cell"] for e in ledger], ["r59c154"])

    def unbuilt(self, cell_id):
        architecture, cells, b = fixture()
        cells.append(dict(id=cell_id, after=5.0, before=1.0, built=0.4, held=False, measure=""))
        return architecture, cells, b

    def test_checker_rejects_unbuilt_cell_outside_allowlist(self):
        architecture, cells, b = self.unbuilt("r5c5")
        with self.assertRaisesRegex(ValueError, "inhabited built cells without new buildings"):
            architecture_records(architecture, cells, b, Identity(), Identity())

    def test_checker_accepts_exempt_cell_only_with_matching_ledger(self):
        architecture, cells, b = self.unbuilt("r59c154")
        with self.assertRaisesRegex(ValueError, "without a hosting ledger"):
            architecture_records(architecture, cells, b, Identity(), Identity())
        records = [dict(zip(architecture["fields"], r)) for r in architecture["buildings"]]
        families = dict(Counter(r["type"] for r in records))
        architecture["summary"] = dict(types=families, replacements=len(records), infill=0, hostedNearby=[])
        with self.assertRaisesRegex(ValueError, "Hosting ledger differs"):
            architecture_records(architecture, cells, b, Identity(), Identity())
        architecture["summary"]["hostedNearby"] = [dict(cell="r59c154", residents=5.0, host="r0c0", metres=1.0)]
        architecture_records(architecture, cells, b, Identity(), Identity())


if __name__ == "__main__":
    unittest.main()
