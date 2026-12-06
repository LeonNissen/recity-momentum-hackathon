"""Physical proposal regression fixtures, in local metres."""

import unittest

import numpy as np
import shapely as g

from model3d.future_network import ease_edges, ribbons
from model3d.future_parks import boardwalks, commons, crosswalks
from model3d.future_ring import Mesh as Timber
from model3d.future_space import Index, Mesh


def flat(x, y):
    return np.zeros_like(x, dtype=float)


def street():
    return dict(
        road_verts=np.array([[x, y, 0.17] for y in (3.1, -3.1) for x in (-20, 0, 20)], float),
        road_quads=np.array([[3, 4, 1, 0], [4, 5, 2, 1]]),
        road_group=np.ones(2, int),
        road_width=np.full(2, 7.0),
        green=np.zeros(2, bool),
    )


class Parks(unittest.TestCase):
    def test_boardwalk_requires_water_two_landings_clear_approaches_and_grade(self):
        bed = g.box(-9, -40, 9, 40)
        roads = [g.box(-38, -50, -34, 50), g.box(34, -50, 38, 50)]
        for destinations, obstacles, ground, count in [
            (roads, [], flat, 1),
            (roads[:1], [], flat, 0),
            (roads, [g.box(14, -12, 16, 12)], flat, 0),
            (roads, [], lambda x, y: x * 0.18, 0),
        ]:
            timber, stats = Timber(), {}
            spans = boardwalks([bed], Index(destinations), Index(obstacles), Index(roads), ground, timber, stats)
            self.assertEqual(len(spans), count)
            self.assertEqual(bool(timber.n), bool(count))
            self.assertEqual(len(stats["boardwalks"]), count)

    def test_garden_requires_neighbours_and_clear_ground(self):
        walk = g.box(-18, -1, 18, 1)
        homes = [g.box(i * 6, 25, i * 6 + 4, 31) for i in range(6)]
        for neighbours, obstacles, count in [(homes, [], 1), ([], [], 0), (homes, [walk.buffer(20)], 0)]:
            stats = {}
            pads = commons([walk], Index(neighbours), Index([]), Index(obstacles), flat, Timber(), stats)
            self.assertEqual(len(pads), count)
            if count:
                self.assertTrue(walk.intersects(pads[0]))
                self.assertEqual(stats["commons"][0]["kind"], "garden")

    def test_crosswalk_needs_two_kerbs_and_avoids_rail(self):
        walks = [g.box(-16, 3, -7, 7), g.box(-16, -7, -7, -3)]
        for paths, obstacles, count in [(walks, [], 1), (walks[:1], [], 0), (walks, [g.box(-20, -1, 0, 1)], 0)]:
            marks = crosswalks(street(), np.zeros(2, bool), paths, Index(obstacles), Mesh())
            self.assertEqual(len(marks), count)

    def test_corner_shift_preserves_ends_and_respects_opposite_barrier(self):
        wall = g.STRtree([g.box(-1, 2.8, 1, 7)])
        for barriers, count in [([], 2), ([g.box(-2, -6, 2, -3.25)], 0)]:
            data = street()
            changed = ease_edges(data, np.ones(2, bool), wall, g.STRtree(barriers), flat)
            self.assertEqual(len(changed), count)
            np.testing.assert_array_equal(data["road_verts"][[0, 2, 3, 5]], street()["road_verts"][[0, 2, 3, 5]])
            if count:
                self.assertFalse(len(wall.query(ribbons(data, "road")[0], predicate="intersects")[0]))

    def test_landings_follow_rendered_road_grade(self):
        from model3d.future_parks import landing_heights

        data = street()
        v = data["road_verts"]
        v[:, 2] = 8 + v[:, 0] * 0.05
        height = landing_heights(data, np.zeros(2, bool), np.ones(2, bool))
        np.testing.assert_allclose(height(np.array([[-10, 3.1], [15, -3.1]])), [7.515, 8.765])

    def test_high_approach_rejects_otherwise_flat_crossing(self):
        bed = g.box(-9, -40, 9, 40)
        roads = Index([g.box(-38, -50, -34, 50), g.box(34, -50, 38, 50)])
        sites = boardwalks([bed], roads, Index([]), roads, flat, Timber(), {}, landings=lambda _: [0.2, 6])
        self.assertFalse(sites)
