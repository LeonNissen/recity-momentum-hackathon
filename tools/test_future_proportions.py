"""Regression cases for Proposed height limits and replacement capacity."""

import unittest
from types import SimpleNamespace

import numpy as np
import shapely as g
from shapely.affinity import rotate

from model3d.check_proportions import balance, check_caps
from model3d.future_proportions import allocate, capacity_loss, envelope, high_ground, limit, shorten, width


class Proportions(unittest.TestCase):
    def test_long_and_hollow_sites_cannot_use_bounding_box_width(self):
        strip = rotate(g.box(0, 0, 2, 80), 37)
        court = g.box(0, 0, 50, 50).difference(g.box(3, 3, 47, 47))
        narrow, hollow = width([strip, court])
        self.assertAlmostEqual(narrow, 2, delta=0.16)
        self.assertLess(hollow, 4)
        self.assertLess(limit(narrow), 4)

    def test_setback_limits_shaft_and_drops_unusable_finish(self):
        tiers = [(g.box(0, 0, 40, 40), 0, 12), (g.box(1, 1, 3, 20), 12, 100)]
        cap = envelope(tiers, [40, 2], 0, True)
        self.assertLess(cap, 16)
        self.assertEqual(shorten(tiers, cap, 0), tiers[:1])

    def test_uphill_grade_includes_intermediate_edge_points(self):
        plate = g.box(0, 0, 24, 4)
        surface = SimpleNamespace(ground=lambda x, y: 12 - abs(x - 12))
        (plinth,) = high_ground([plate], surface)
        self.assertEqual(plinth, 12)
        tiers = [(plate, 0, 60)]
        cap = envelope(tiers, [4], plinth)
        self.assertAlmostEqual(shorten(tiers, cap, plinth)[0][2], 18.4)

    def test_narrow_shed_gets_no_residential_credit(self):
        plate = g.box(0, 0, 2, 10)
        before = [(plate, 0, 6.4)]
        after = [(plate, 0, 3.2)]
        self.assertAlmostEqual(capacity_loss(before, after, 2), 40)
        self.assertAlmostEqual(capacity_loss(before, after, 4), 20)

    def test_hosts_share_spare_area_but_cannot_double_count(self):
        cells = {k: dict(x=0, y=0, nearRail=False) for k in "ab"}
        hosts = [(3, "a", 0, 0, 100, 2)]
        loss = {"a": 120, "b": 70}
        levels, transfers = allocate(loss, hosts, cells)
        self.assertEqual(levels, {"3": 2})
        data = dict(transfers=transfers, lostByCell=loss)
        balance(data, loss, {"3": 200})
        with self.assertRaisesRegex(ValueError, "counted twice"):
            balance(data, loss, {"3": 180})
        with self.assertRaisesRegex(ValueError, "Insufficient"):
            allocate({"a": 201}, hosts, cells)

    def test_search_expands_when_nearest_hosts_are_full(self):
        cells = {"a": dict(x=0, y=0, nearRail=False)}
        hosts = [(i, "a", i, 0, 100, 1) for i in range(65)]
        levels, _ = allocate({"a": 6500}, hosts, cells)
        self.assertEqual(len(levels), 65)

    def test_roof_check_rejects_misplaced_elevation(self):
        plates = [g.box(0, 0, 5, 5)]

        def triangles(*args):
            yield np.array([[[1, 7, -1], [2, 7, -1], [2, 7, -2]]])

        check_caps(plates, np.array([7]), None, None, "roof", triangles)
        with self.assertRaisesRegex(ValueError, "missing roof"):
            check_caps(plates, np.array([9]), None, None, "roof", triangles)


if __name__ == "__main__":
    unittest.main()
