"""Tests of tools/protect.py on a hand-made strip of cells: refuge reach and the wildfire edge ring (#i65)."""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import protect  # noqa: E402


def strip(flood, fire, plan, wild):
    """One row of 100 m cells, all inside the city, all buildable."""
    n = len(plan)
    zero = np.zeros(n)
    shares = {"flood_river": np.array(flood, float), "flood_coast": zero, "landslide": zero, "liquefaction": zero,
              "wildfire": np.array(fire, float)}
    inputs = {"shape": (1, n), "inside": np.ones((1, n), bool), "shares": shares, "homes_ha": np.ones(n),
              "built": zero, "area_ha": np.ones(n)}
    return protect.measure(inputs, np.array(plan, float), np.array(wild, float))


class RefugeReach(unittest.TestCase):
    def test_share_within_400_m_counts_residents_not_cells(self):
        # flood covers cells 0 to 6, cell 7 is dry: cells 3..6 are within 400 m, cells 0..2 are not
        result = strip(flood=[1] * 7 + [0], fire=[0] * 8, plan=[30, 0, 0, 0, 0, 0, 10, 50], wild=[0] * 8)
        river = result["reach"]["flood_river"]
        self.assertEqual(river["residents"], 40)
        self.assertEqual(river["within_reach"], 10)
        self.assertAlmostEqual(river["share_within_reach"], 0.25)
        self.assertEqual(river["farthest_m"], 700)
        self.assertAlmostEqual(river["mean_m"], (30 * 700 + 10 * 100) / 40)
        self.assertEqual(result["refuge_cells"], 1)

    def test_partly_flooded_cell_counts_its_share_and_nobody_left_gives_none(self):
        result = strip(flood=[0.5, 0], fire=[0, 0], plan=[20, 5], wild=[0, 0])
        self.assertEqual(result["reach"]["flood_river"]["residents"], 10)
        self.assertEqual(result["reach"]["flood_river"]["share_within_reach"], 1.0)
        self.assertIsNone(result["reach"]["landslide"]["share_within_reach"])
        self.assertEqual(result["reach"]["any_ground_zone"]["residents"], 10)


class WildfireEdge(unittest.TestCase):
    def test_ring_is_empty_wild_cells_touching_settled_fire_cells(self):
        # cell 0 wild and empty beside settled cell 1; cell 2 settled, away from wild; cell 4 wild but touches no settled cell
        result = strip(flood=[0] * 5, fire=[1, 1, 1, 0, 0], plan=[0, 40, 60, 0, 0], wild=[0.8, 0, 0, 0, 1.0])["wildfire"]
        self.assertEqual(result["ring_cells"], 1)
        self.assertAlmostEqual(result["ring_ha"], 0.8)
        self.assertEqual(result["residents"], 100)
        self.assertEqual(result["residents_beside_ring"], 40)
        self.assertAlmostEqual(result["share_beside_ring"], 0.4)

    def test_no_residents_in_the_zone_gives_no_ring(self):
        result = strip(flood=[0, 0], fire=[1, 1], plan=[0, 0], wild=[1, 1])["wildfire"]
        self.assertEqual((result["ring_cells"], result["residents"], result["share_beside_ring"]), (0, 0, None))


if __name__ == "__main__":
    unittest.main()
