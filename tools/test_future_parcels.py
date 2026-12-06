"""Seattle proposal parcel ownership, replacement capacity and regression gates."""

import unittest
from types import SimpleNamespace

import numpy as np
import shapely as g
from scipy.spatial import cKDTree

from model3d.future_parcels import conflicts, fit, refit_tiers, replace_floor_area
from model3d.future_space import retained_shapes


class Parcels(unittest.TestCase):
    def test_shared_wall_and_courtyard_are_legal(self):
        lot = g.box(0, 0, 40, 40).difference(g.box(8, 8, 32, 32))
        shapes = np.array([lot, g.box(40, 0, 55, 20), g.box(10, 10, 30, 30)])
        result, _ = fit(shapes, [0, 1, 2], 1)
        self.assertTrue(g.equals_exact(shapes, result, 0).all())

    def test_contained_duplicate_and_partial_crossing_in_each_class(self):
        shapes = np.array([g.box(0, 0, 20, 20), g.box(2, 2, 4, 4), g.box(15, 0, 35, 20), g.box(30, 0, 50, 20)])
        result, counts = fit(shapes, [0, 1, 2, 3], 2)
        self.assertEqual([counts[k]["pairs"] for k in ("retained", "mixed", "rebuilt")], [1, 1, 1])
        self.assertTrue(result[0].equals(shapes[0]))
        self.assertTrue(result[1].is_empty)
        self.assertGreater(result[2].area, 200)
        self.assertEqual(len(conflicts(result)[0]), 0)
        self.assertEqual(shapes[2].area, 400)
        again, _ = fit(result, [0, 1, 2, 3], 2)
        self.assertTrue(g.equals_exact(result, again, 0).all())

    def test_priority_beats_order_and_every_tier_fits(self):
        shapes = np.array([g.box(0, 0, 30, 20), g.box(15, 0, 40, 20)])
        result, _ = fit(shapes, [1, 0], 0)
        self.assertTrue(result[1].equals(shapes[1]))
        tiers = refit_tiers([(shapes[0], 0, 6), (g.box(19, 4, 26, 15), 6, 12)], result[0])
        self.assertEqual(tiers[-1][2], 12)
        self.assertTrue(all(not p.intersects(result[1]) for p, _, _ in tiers))

    def test_fitted_retained_outline_leaves_source_coordinates_intact(self):
        xy = np.array([[0, 0], [5, 0], [5, 5], [0, 5]], float)
        b = dict(xy=xy.copy(), start=np.array([0, 4]), fitted={0: g.box(1, 1, 4, 4)})
        self.assertEqual(retained_shapes(b, np.array([False]))[0].area, 9)
        np.testing.assert_array_equal(b["xy"], xy)

    def test_share_one_safe_storey_without_counting_coastal_additions(self):
        coast = SimpleNamespace(edge=cKDTree([[0, 0]]))
        cells = {k: dict(x=500, y=0, coastSafe=k != "unsafe", coastResidents=10) for k in ("a", "b", "unsafe")}
        rows = [
            [i, k, "Timber row", 9.6, 100, x, 0, 0, 3]
            for i, (k, x) in enumerate([("unsafe", 500), ("a", 120), ("a", 505), ("b", 600)])
        ]
        buildings = [([(g.box(x, 0, x + 10, 10), 0, 9.6)], 0, 9.6, "Timber row", i) for i, _, _, _, _, x, *_ in rows]
        extra, transfers = replace_floor_area({"a": 60, "b": 35}, cells, rows, buildings, range(4), {2}, coast)
        self.assertEqual(extra, {"3": 100})
        self.assertEqual(sum(t[2] for t in transfers), 95)
        self.assertEqual([r[8] for r in rows], [3, 3, 3, 4])
        self.assertAlmostEqual(buildings[-1][0][-1][2], 12.8)

    def test_no_loss_needs_no_host_but_uncovered_loss_stops_export(self):
        cells = {"a": dict(coastResidents=10)}
        args = (cells, [], [], [], set(), None)
        self.assertEqual(replace_floor_area({}, *args), ({}, []))
        with self.assertRaisesRegex(ValueError, "No eligible inland"):
            replace_floor_area({"a": 5}, *args)

    def test_export_check_rejects_duplicates_before_roof_union(self):
        from model3d.check_future import check_parcels

        plate = g.box(0, 0, 10, 10)
        with self.assertRaisesRegex(ValueError, "Overlapping proposed buildings"):
            check_parcels([plate, plate], np.array([], dtype=object), {"retained": {}}, None, None)
