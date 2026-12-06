import unittest

import numpy as np
import shapely as g

from model3d import ring_clearance as rc
from model3d.check_ring import vehicle_clearance


def ground(x, y):
    return np.zeros_like(x, dtype=float)


class RingClearanceTest(unittest.TestCase):
    def test_terminal_fits_between_samples_without_losing_named_station(self):
        from types import SimpleNamespace
        from model3d.ring_rail import fit_terminals

        xy = np.column_stack([np.arange(0.0, 601, 6), np.zeros(101)])
        zones = SimpleNamespace(
            clear=lambda p: np.isin(p[:, 0], [60, 360, 543]) & (p[:, 1] > 0),
            heritage=lambda p: np.zeros(len(p), bool),
        )
        space = SimpleNamespace(
            tops=lambda p, gap: np.full(len(p), -np.inf),
            street_walk=lambda foot, radius: g.LineString([foot, foot + [0, 10]]),
            pavement_height=lambda point, expected: expected - 0.025,
        )
        track, stops = fit_terminals(space, zones, xy, [("local", np.array([360, 5]))], ground)
        self.assertEqual([track[i, 0] for i, *_ in stops], [60, 360, 543])
        self.assertEqual([s[3] for s in stops], [None, "local", None])

    def test_midspan_wall_across_tile_edge_raises_both_ends(self):
        wall = np.array([[[350, 2, 0], [350, 2, 39], [350, 4, 39]]])
        space = rc.Space([("wall", wall)])
        xy = np.array([[340, 0], [360, 0], [380, 0]])
        z = rc.profile(space, ground, xy, 3, 16)
        self.assertTrue(np.all(z[:2] >= 46))
        self.assertTrue(np.all(np.abs(np.diff(z)) <= 1.101))

    def test_reservations_and_water_are_distinct(self):
        water = np.array([[[-2, -2, 0], [-2, 2, 0], [3, 0, 0]]])
        space = rc.Space([("Ponds", water)])
        point = [g.Point(0, 0)]
        self.assertEqual(space.tops(point)[0], 0)
        self.assertFalse(np.isfinite(space.tops(point, allow_water=True)[0]))
        space.reserve(point, 12)
        self.assertEqual(space.tops(point, allow_water=True)[0], 12)
        space.reserve(point, 25)
        self.assertEqual(space.tops(point)[0], 25)

    def test_occupied_plot_moves_or_is_omitted(self):
        space = rc.Space([])
        space.reserve([g.box(-4, -4, 4, 4)], 50)
        self.assertIsNone(rc.fit(space, np.zeros(2), 8, 5, 4, ground))
        lot = rc.fit(space, np.zeros(2), 8, 5, 24, ground)
        self.assertGreater(lot[4].distance(g.box(-4, -4, 4, 4)), 0.6)

    def test_loop_grade_and_seam(self):
        xy = np.array([[0, 0], [100, 0], [100, 100], [0, 100], [0, 0]])
        floor = np.array([15, 60, 25, 15, 20])
        z = rc.smooth_grade(xy, floor, loop=True)
        self.assertAlmostEqual(z[0], z[-1])
        self.assertTrue(np.all(z >= floor))
        self.assertLessEqual(abs(np.diff(z)).max(), 5.5 + 1e-8)

    def test_solid_station_is_rejected_but_canopy_clears(self):
        line = [{"kind": "sky", "pts": [[0, 0, 10], [50, 0, 10]]}]
        roof = np.array([[[20, -3, 16], [20, 3, 16], [24, 0, 16]]])
        vehicle_clearance(line, [("canopy", roof)])
        with self.assertRaises(ValueError):
            vehicle_clearance(line, [("wall", roof - [0, 0, 4])])


class PassengerTest(unittest.TestCase):
    def test_crossing_at_another_height_is_not_a_transfer(self):
        from model3d.check_ring import passenger_network

        stations = [dict(id=str(x), x=x, y=5, z=0, sky=True) for x in (45, 155)]
        lines = [
            dict(kind="sky", pts=[[x, 0, 20] for x in (0, 45, 155, 200)], stops=[45, 155], stationIds=["45", "155"])
        ]
        for x in (45, 155):
            lines.append(dict(kind="transfer", pts=[[x, 0, 20], [x, 5, 0], [x, 5, -18]]))
        lines.append(dict(kind="tunnel", pts=[[45, 5, -18], [45, -10, -18]]))
        passenger_network(lines, stations)
        lines[-1]["pts"][0][2] -= 1
        with self.assertRaisesRegex(ValueError, "Disconnected"):
            passenger_network(lines, stations)
        lines.pop()
        lines[0]["stops"][0] = 9
        with self.assertRaisesRegex(ValueError, "terminal"):
            passenger_network(lines, stations)

    def test_access_splits_a_sloped_bore_at_its_actual_depth(self):
        from model3d.ring_rail import access_node

        lines = [dict(kind="tunnel", pts=[[0, 0, -10], [100, 0, -20]])]
        point = access_node(lines, np.array([25, 5]), [np.array([300, 0, -10])])
        np.testing.assert_allclose(point, [25, 0, -12.5])
        self.assertEqual(lines[0]["pts"][1], point.tolist())

    def test_walk_meets_sloped_street_and_cannot_cross_water(self):
        road = np.array([[[10, -4, 2], [10, 4, 4], [18, 0, 3]]], float)
        space = rc.Space([("Streets", road)])
        walk = space.street_walk(np.zeros(2))
        self.assertEqual(walk.coords[-1], (10, 0))
        self.assertAlmostEqual(space.pavement_height(np.array(walk.coords[-1]), 0), 3)
        self.assertFalse(np.isfinite(space.tops([walk], allow_paving=True)[0]))
        water = np.array([[[4, -100, 0], [4, 100, 0], [8, 0, 0]]])
        blocked = rc.Space([("Streets", road), ("Ponds", water)])
        self.assertIsNone(blocked.street_walk(np.zeros(2), radius=25))

    def test_unused_bore_tail_ends_at_last_transfer(self):
        from model3d.ring_rail import trim_bores

        lines = [
            dict(kind="tunnel", pts=[[x, 0, -10] for x in range(5)]),
            dict(kind="transfer", pts=[[1, 0, 0], [1, 0, -10]]),
            dict(kind="transfer", pts=[[3, 0, 0], [3, 0, -10]]),
        ]
        trim_bores(lines)
        self.assertEqual(lines[0]["pts"], [[1, 0, -10], [2, 0, -10], [3, 0, -10]])
