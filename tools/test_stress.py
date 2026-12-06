"""Tests for tools/stress.py on a hand-made strip of cells, without the toolkit files."""

from __future__ import annotations

import unittest

import numpy as np

import rehousing
from stress import TIERS, check, margin, tier_shares

# One row of five cells, west to east: flooded, dry, dry, dry, wildland edge. The last column is outside the city.
INSIDE = np.array([[True, True, True, True, True, False]])
BANDS = {
    "flood_river:in_zone": np.array([[0.4, 0.0, 0.0, 0.0, 0.0, np.nan]]),  # no data outside the city
    "flood_coast": np.zeros((1, 6)),
    "wildfire:in_zone": np.array([[0.0, 0.0, 0.0, 0.0, 1.0, 0.0]]),
    "liquefaction:in_zone": np.array([[1.0, 0.0, 0.0, np.nan, 0.0, 0.0]]),
    "liquefaction:moderate": np.array([[0.0, 0.7, 0.0, np.nan, 0.0, 0.0]]),
    "landslide:in_zone": np.zeros((1, 6)),
    "landslide:low": np.array([[0.0, 0.0, 0.5, 0.0, 0.0, 0.0]]),
}


class Tiers(unittest.TestCase):
    def test_margin_grows_one_cell_in_every_direction(self):
        mask = np.zeros((3, 3), bool)
        mask[1, 1] = True
        self.assertTrue(margin(mask).all())
        self.assertEqual(int(margin(np.zeros((3, 3), bool)).sum()), 0)

    def test_every_tier_has_a_share_per_city_cell(self):
        shares = tier_shares(BANDS, INSIDE)
        self.assertEqual(set(shares), set(TIERS))
        np.testing.assert_allclose(shares["flood_margin"], [1, 1, 0, 0, 0])
        np.testing.assert_allclose(shares["flood_whole_cell"], [1, 0, 0, 0, 0])  # 0.4 of the cell floods: all of it counts
        np.testing.assert_allclose(shares["wildfire_margin"], [0, 0, 0, 1, 1])
        np.testing.assert_allclose(shares["liquefaction_lower"], [1, 0.7, 0, 0, 0])  # no data counts as outside
        np.testing.assert_allclose(shares["landslide_lower"], [0, 0, 0.5, 0, 0])

    def test_a_tier_holds_only_when_nobody_arrives_on_it(self):
        shares = tier_shares(BANDS, INSIDE)
        today = np.array([100.0, 0.0, 0.0, 0.0, 0.0])
        beside_the_flood = check(today, np.array([0.0, 100.0, 0.0, 0.0, 0.0]), shares)
        self.assertFalse(beside_the_flood["flood_margin"]["holds"])  # out of the zone, but against its edge
        self.assertAlmostEqual(beside_the_flood["flood_margin"]["arriving"], 100.0)
        self.assertAlmostEqual(beside_the_flood["liquefaction_lower"]["arriving"], 70.0)
        clear = check(today, np.array([0.0, 0.0, 100.0, 0.0, 0.0]), shares)
        self.assertTrue(clear["flood_margin"]["holds"])
        self.assertTrue(clear["wildfire_margin"]["holds"])
        self.assertFalse(clear["landslide_lower"]["holds"])
        self.assertAlmostEqual(clear["flood_margin"]["residents_plan"], 0.0)


class MarginRule(unittest.TestCase):
    def test_edge_margin_is_the_union_of_the_two_margin_tiers(self):
        shares = tier_shares(BANDS, INSIDE)
        inputs = {"shape": INSIDE.shape, "inside": INSIDE,
                  "shares": {"flood_river": BANDS["flood_river:in_zone"][INSIDE], "flood_coast": BANDS["flood_coast"][INSIDE],
                             "wildfire": BANDS["wildfire:in_zone"][INSIDE]}}
        expected = (shares["flood_margin"] > 0) | (shares["wildfire_margin"] > 0)
        np.testing.assert_array_equal(rehousing.edge_margin(inputs, 1), expected)
        np.testing.assert_array_equal(rehousing.edge_margin(inputs, 0), [True, False, False, False, True])


if __name__ == "__main__":
    unittest.main()
