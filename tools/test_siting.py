"""Tests of the siting tool (#i17) on hand-made points. Run: uv run python -m unittest tools/test_siting.py"""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import siting  # noqa: E402

# five demand cells on a line, 100 m apart; candidates stand on the same five points
XY = np.column_stack([np.arange(5) * 100.0, np.zeros(5)])
RESIDENTS = np.array([10.0, 0.0, 50.0, 0.0, 30.0])


class Greedy(unittest.TestCase):
    def test_takes_the_site_that_adds_most_first_and_never_counts_a_resident_twice(self):
        reach = siting.reach_matrix(XY, XY, 100.0)
        picks = siting.greedy_cover(reach, RESIDENTS, max_sites=5)
        self.assertEqual([p["candidate"] for p in picks], [3, 0])  # cell 3 reaches 50 + 30, then only cell 0's 10 are left
        self.assertEqual([p["adds"] for p in picks], [80.0, 10.0])
        self.assertEqual(siting.greedy_cover(reach, RESIDENTS, max_sites=1)[0]["within_reach"], 80.0)

    def test_stops_at_the_target_share(self):
        reach = siting.reach_matrix(XY, XY, 100.0)
        self.assertEqual(len(siting.greedy_cover(reach, RESIDENTS, max_sites=5, target_share=0.6)), 1)

    def test_a_site_below_the_minimum_gain_is_not_taken(self):
        reach = siting.reach_matrix(XY, XY, 100.0)
        self.assertEqual(len(siting.greedy_cover(reach, RESIDENTS, max_sites=5, min_gain=40.0)), 1)

    def test_spacing_keeps_sites_apart(self):
        reach = siting.reach_matrix(XY, XY, 0.0)  # each site covers its own cell only
        picks = siting.greedy_cover(reach, RESIDENTS, max_sites=5, xy=XY, spacing_m=250.0)
        self.assertEqual([p["candidate"] for p in picks], [2])  # cells 0 and 4 are 200 m from cell 2


class Load(unittest.TestCase):
    def test_each_resident_goes_to_the_nearest_site_within_reach(self):
        load = siting.nearest_load(XY[[0, 3]], XY, RESIDENTS, 150.0)
        self.assertEqual(load.tolist(), [10.0, 80.0])

    def test_a_resident_out_of_reach_is_nobody_s_load(self):
        self.assertEqual(siting.nearest_load(XY[[0]], XY, RESIDENTS, 150.0).tolist(), [10.0])


class Shade(unittest.TestCase):
    def test_counts_residents_on_cells_with_little_tree_cover(self):
        out = siting.shade_proxy(np.array([0.0, 0.5, 0.05, 0.2, 0.3]), RESIDENTS)
        self.assertEqual(out["residents_on_low_tree_cells"], 60.0)
        self.assertEqual(out["cells"], 2)


if __name__ == "__main__":
    unittest.main()
