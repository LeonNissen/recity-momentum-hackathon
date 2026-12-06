"""Tests of the pure parts of tools/escape.py (#i78): no data files."""

import importlib.util
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import escape  # noqa: E402

HAS_NETWORKX = importlib.util.find_spec("networkx") is not None


def square_with_a_dead_end():
    """A block (0-1-2-3-0) with a dead-end street 1-4-5 hanging off it; lon/lat near the equator."""
    d = 0.001
    loop = np.array([[0, 0], [d, 0], [d, d], [0, d], [0, 0]], dtype=float)
    stub = np.array([[d, 0], [2 * d, 0], [3 * d, 0]], dtype=float)
    return [loop, stub]


class StreetGraph(unittest.TestCase):
    def test_roads_meet_where_they_share_a_vertex(self):
        nodes, pairs, lengths = escape.street_graph(square_with_a_dead_end(), 0.0)
        self.assertEqual(len(nodes), 6)
        self.assertEqual(len(pairs), 6)  # four sides of the block, two segments of the dead end
        self.assertAlmostEqual(float(lengths.max()), 111.32, places=1)

    @unittest.skipUnless(HAS_NETWORKX, "networkx is installed only for the simulation runs")
    def test_a_dead_end_has_one_way_out_and_a_block_two(self):
        nodes, pairs, _ = escape.street_graph(square_with_a_dead_end(), 0.0)
        core = escape.two_way_nodes(len(nodes), pairs, np.zeros(len(nodes), bool))
        on_stub = nodes[:, 0] > 0.0015
        self.assertTrue(core[~on_stub].all())
        self.assertFalse(core[on_stub].any())

    @unittest.skipUnless(HAS_NETWORKX, "networkx is installed only for the simulation runs")
    def test_a_road_cut_at_the_boundary_is_not_a_dead_end(self):
        nodes, pairs, _ = escape.street_graph(square_with_a_dead_end(), 0.0)
        leaves_city = (nodes[:, 0] > 0.0025) | ((nodes[:, 0] == 0) & (nodes[:, 1] > 0))  # the end of the stub and one corner
        core = escape.two_way_nodes(len(nodes), pairs, leaves_city)
        self.assertTrue(core.all())

    def test_walk_is_the_shortest_path_to_any_source(self):
        nodes, pairs, lengths = escape.street_graph(square_with_a_dead_end(), 0.0)
        end = np.argmax(nodes[:, 0])
        sources = np.zeros(len(nodes), bool)
        sources[np.flatnonzero((nodes[:, 0] == 0) & (nodes[:, 1] == 0))] = True
        walk = escape.walk_m(len(nodes), pairs, lengths, sources)
        self.assertAlmostEqual(float(walk[end]), 3 * 111.32, places=0)
        self.assertTrue(np.isinf(escape.walk_m(len(nodes), pairs, lengths, np.zeros(len(nodes), bool))).all())


class Cells(unittest.TestCase):
    def test_a_cell_needs_a_good_node_within_reach(self):
        node_xy = np.array([[0.0, 0.0], [100.0, 0.0], [1000.0, 0.0]])
        good = np.array([False, True, True])
        has_road, two_ways = escape.cell_access(np.array([[0.0, 40.0], [0.0, 120.0], [500.0, 0.0]]), node_xy, good, 150.0)
        np.testing.assert_array_equal(has_road, [True, True, False])
        np.testing.assert_array_equal(two_ways, [True, False, False])

    def test_cell_walk_adds_the_straight_end(self):
        node_xy = np.array([[0.0, 0.0], [100.0, 0.0]])
        walk = escape.cell_walk(np.array([[0.0, 30.0], [900.0, 0.0]]), node_xy, np.array([200.0, 50.0]), 150.0)
        self.assertAlmostEqual(float(walk[0]), min(30.0 + 200.0, np.hypot(100.0, 30.0) + 50.0))
        self.assertTrue(np.isinf(walk[1]))

    def test_every_cell_falls_in_exactly_one_class(self):
        residents = np.array([10.0, 20.0, 30.0, 40.0])
        out = escape.classes(residents, np.array([True, True, False, True]), np.array([True, False, False, True]),
                             np.array([0.0, 100.0, 399.0, 401.0]))
        parts = ("two_ways_and_refuge", "one_way_out_only", "no_road_in_reach", "refuge_out_of_reach")
        self.assertEqual([out[p]["residents"] for p in parts], [10, 20, 30, 40])
        self.assertEqual(sum(out[p]["cells"] for p in parts), 4)
        self.assertEqual(out["share_with_two_ways_out"], 0.5)
        self.assertEqual(out["share_with_refuge_in_reach"], 0.6)


if __name__ == "__main__":
    unittest.main()
