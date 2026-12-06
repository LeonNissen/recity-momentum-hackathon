"""Geometry contracts for the Queen Anne proposal, in local metres."""

import unittest

import numpy as np
import shapely as g

from model3d import queen_anne as park
from model3d.future_space import Index


class QueenAnne(unittest.TestCase):
    def test_lakes_have_islands_and_respect_exclusions(self):
        reserve = g.box(-1560, 3520, -1510, 3550)
        outside = g.box(0, 0, 40, 40)
        water = park.waterways(park.EXTENT, [outside], Index([reserve]))
        self.assertTrue(water[0].equals(outside))
        self.assertEqual(sum(len(p.interiors) for p in water), 3)
        for p in water[1:]:
            self.assertTrue(park.EXTENT.covers(p))
            self.assertGreater(p.distance(reserve), 3)
        self.assertGreater(max(p.area for p in water), 50000)

    def test_trails_reach_street_via_each_other(self):
        street = g.box(-2020, 3170, -2000, 3200)
        routes = park.network(park.EXTENT, Index([street]), Index([]))
        self.assertGreater(len(routes), 5)
        self.assertTrue(any(p.is_ring for p, w in routes))
        paths = g.union_all([p.buffer(w / 2) for p, w in routes])
        self.assertTrue(all(p.intersects(street) for p in g.get_parts(paths)))
        self.assertEqual(park.network(park.EXTENT, Index([]), Index([])), [])

    def test_short_gate_link_respects_retained_buildings(self):
        # The east trail ends just short of this street. Its link should disappear
        # when a retained footprint occupies the gap.
        street = g.box(-1490, 3085, -1470, 3090)
        home = g.box(-1495, 3096, -1465, 3104)
        anchor = g.box(-2020, 3170, -2000, 3200)

        def touches(blockers):
            routes = park.network(park.EXTENT, Index([street, anchor]), Index(blockers))
            return any(line.intersects(street) for line, _ in routes)

        self.assertTrue(touches([]))
        self.assertFalse(touches([home]))

    def test_crown_clearance_includes_the_overhead_card(self):
        site = g.box(0, 0, 100, 100)
        points = np.array([[10, 10], [11, 10], [50, 50], [-20, 30]])
        np.testing.assert_array_equal(
            park.inside_crowns(site, points, np.array([9, 8, 12, 2])), [False, True, True, False]
        )

    def test_woodland_and_open_meadow(self):
        # Compare whole stands so a single gap between trees cannot determine the result.
        offsets = np.mgrid[-50:51:5, -50:51:5].reshape(2, -1).T
        self.assertGreater(park.habitat(offsets + [-2320, 3860]).mean(), 0.8)
        self.assertLess(park.habitat(offsets + [-1750, 3200]).mean(), 0.15)

    def test_grading_is_local_and_does_not_mutate_the_survey(self):
        class Surface:
            z = np.full((2, 2), 110.0)

            def ground(self, x, y):
                return np.full(np.broadcast(x, y).shape, 110.0)

        t = dict(xy=np.array([[[-1710, 3600], [-1700, 3600]], [[-1720, 3600], [0, 0]]]), z=Surface.z)
        original = Surface()
        model, delta = park.grade(t, original, park.EXTENT, Index([g.Point(-1880, 3600)]))
        self.assertAlmostEqual(model.z[0, 0], 105.0)
        self.assertEqual(delta[1, 1], 0)
        np.testing.assert_array_equal(original.z, 110.0)
        _, blocked = park.grade(t, original, park.EXTENT, Index([g.Point(-1710, 3600)]))
        np.testing.assert_array_equal(blocked, 0)
