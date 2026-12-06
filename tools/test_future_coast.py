"""Regression checks for the Seattle-only physical waterfront."""

import unittest
from types import SimpleNamespace

import numpy as np
import shapely as g
from scipy.spatial import cKDTree

from model3d.future_coast import Coast, tiles
from model3d.prepare_coast import ORIGIN


class Waterfront(unittest.TestCase):
    def test_survey_keeps_harbor_island_and_opens_channels(self):
        xy = np.array([[[-9000, 14200], [9000, 14200]], [[-9000, -14200], [9000, -14200]]], float)
        coast = Coast(dict(xy=xy), ORIGIN)
        self.assertTrue(coast.water.is_valid)
        self.assertFalse(coast.water.contains(g.Point(-714, -3082)))
        self.assertTrue(coast.water.contains(g.Point(-1390, -3140)))
        self.assertTrue(coast.water.contains(g.Point(193, 7860)))
        self.assertTrue(coast.water.contains(g.Point(6035, 1572)))
        self.assertGreater(coast.bank.length, 150000)
        self.assertFalse(coast.belt.intersects(coast.port.buffer(-1)))
        self.assertTrue(coast.reserve.covers(coast.water.buffer(30)))
        with self.assertRaises(ValueError):
            Coast(dict(xy=xy), [0, 0])

    def test_cut_follows_survey_and_interpolates_slope(self):
        c = Coast.__new__(Coast)
        c.water = g.box(-10, -10, 2, 12)
        c.port = g.Polygon()
        c.sea = tiles(c.water, 5)
        c.edge = cKDTree(g.get_coordinates(c.water.boundary.segmentize(1)))
        c.swale = np.zeros((2, 2))
        c.context = np.ones((2, 2))
        c.origin = np.asarray(ORIGIN)
        c.surface = SimpleNamespace(terms=lambda x, y: np.c_[x, y], coeff=np.eye(2))
        batches = []

        def emit(name, v, f, color):
            if name == "Plan ground":
                self.assertTrue((color[:, 1] > color[:, 0]).all())
                batches.extend(v[f])

        c.ground(
            np.array([[0.0, 0.0, 1.0], [8.0, 0.0, 9.0], [0.0, 8.0, 1.0]]),
            np.array([[0, 1, 2]]),
            np.full((3, 3), 128),
            emit,
        )
        v = np.asarray(batches)
        self.assertAlmostEqual(g.union_all(g.polygons(v[:, :, :2])).area, 18)
        np.testing.assert_allclose(v[:, :, 2], v[:, :, 0] + 1)
        self.assertGreaterEqual(v[:, :, 0].min(), 2)

    def test_high_lake_does_not_lift_inland_valley_or_road_clearance(self):
        c = Coast.__new__(Coast)
        c.water = g.box(-20, -50, 8, 100)
        c.basins = [(c.water, 120)]
        c.stats = {}
        c.port = c.belt = g.Polygon()
        x, y = np.meshgrid(np.arange(8) * 17, np.arange(3) * 25)
        t = dict(xy=np.stack([x, y], axis=2), wet=x == 0, z=np.full(x.shape, 20.0))
        result = c.grade(t, SimpleNamespace())
        self.assertEqual(result["water_level"][1, 1], 120)
        self.assertEqual(result["z"][1, -1], 20)
        self.assertLess(result["water_level"][1, -1] + 4, 20)

    def test_isolated_paths_need_a_dry_unobstructed_street_connection(self):
        c = Coast.__new__(Coast)
        c.stats = {}
        c.extent = g.box(-50, -50, 250, 250)
        c.port = g.Polygon()
        street = g.box(0, -10, 240, 0)
        path = g.union_all([g.box(x, 35, x + 5, 60) for x in (10, 75, 160)])
        c.water = g.box(70, 10, 90, 20)
        obstacles = g.STRtree([g.box(155, 10, 175, 20)])
        joined = c.connect_paths(path, [street], obstacles)
        self.assertTrue(joined.intersects(street))
        self.assertTrue(joined.contains(g.Point(12, 40)))
        self.assertFalse(joined.contains(g.Point(77, 40)))
        self.assertFalse(joined.contains(g.Point(162, 40)))
        self.assertEqual(c.stats["pathConnections"], 1)

    def test_tiles_preserve_holes(self):
        p = g.box(-12, -9, 23, 31).difference(g.box(-2, -3, 5, 7))
        self.assertAlmostEqual(g.union_all(tiles(p, 8)).symmetric_difference(p).area, 0)

    def test_capacity_moves_only_to_screened_inland_storeys(self):
        from affine import Affine
        from model3d.future_architecture import FIELDS

        c = Coast.__new__(Coast)
        c.water = g.box(-100, -100, 0, 100)
        c.reserve = c.water.buffer(35)
        c.port = g.Polygon()
        c.edge = cKDTree([[0, 0]])
        c.stats = {}
        # A corner intrudes into the setback even though the centroid is outside.
        shapes = [g.box(32, 0, 48, 16), g.box(500, 0, 520, 20), g.box(800, 0, 820, 20)]
        cells = [dict(id=str(i), before=2, after=2, coastSafe=i == 2, nearRail=True) for i in range(3)]
        b = dict(
            xy=np.concatenate([np.array(p.exterior.coords)[:4] for p in shapes]),
            start=np.arange(0, 13, 4),
            area=g.area(shapes),
            height=np.full(3, 9.6),
        )
        rows = [
            [i, str(i), "Timber row", 9.6, p.area, p.centroid.x, p.centroid.y, 0.0, 3] for i, p in enumerate(shapes)
        ]
        buildings = [([(p, 0.0, 9.6)], 0.0, 9.6, "Timber row", i) for i, p in enumerate(shapes)]
        audit = dict(fields=FIELDS, buildings=rows, infillFootprints={}, summary={})
        c.housing(
            b, cells, np.ones(3, bool), buildings, audit, SimpleNamespace(inverse=lambda xy: xy.T), Affine.identity()
        )
        self.assertEqual([r["coastResidents"] for r in cells], [0, 2, 4])
        self.assertEqual([r[8] for r in audit["buildings"]], [3, 4])
        self.assertAlmostEqual(buildings[-1][0][-1][2], 12.8)
        self.assertEqual(c.stats["addedFloorM2"], 400)
        self.assertEqual(c.stats["removedByCell"], {"0": 2})

    def test_retired_grassland_home_counts_towards_inland_replacement(self):
        from affine import Affine
        from model3d.future_architecture import FIELDS

        c = Coast.__new__(Coast)
        c.water = g.box(-100, -100, 0, 100)
        c.reserve = c.water.buffer(35)
        c.port = g.Polygon()
        c.edge = cKDTree([[0, 0]])
        c.stats = {}
        # Two equal original homes occupy one grassland cell. Only one is in the reserve.
        shapes = [g.box(x, 10, x + 20, 30) for x in (5, 55, 600)]
        cells = [
            dict(id="r0c0", before=4, after=4, grassland=True, coastSafe=False),
            dict(id="r0c6", before=1, after=1, grassland=False, coastSafe=True, nearRail=True),
        ]
        b = dict(
            xy=np.concatenate([np.array(p.exterior.coords)[:4] for p in shapes]),
            start=np.arange(0, 13, 4),
            area=g.area(shapes),
            height=np.full(3, 9.6),
        )
        rows = [[2, "r0c6", "Timber row", 9.6, 400, 610, 20, 0.0, 3]]
        buildings = [([(shapes[2], 0.0, 9.6)], 0.0, 9.6, "Timber row", 2)]
        audit = dict(fields=FIELDS, buildings=rows, infillFootprints={}, summary={})
        removed = np.array([False, False, True])
        c.housing(b, cells, removed, buildings, audit, SimpleNamespace(inverse=lambda xy: xy.T), Affine.scale(100))
        self.assertEqual(audit["retiredContext"], [0])
        self.assertEqual([r["coastResidents"] for r in cells], [2, 3])
        self.assertEqual(c.stats["addedByCell"], {"r0c6": 2})
