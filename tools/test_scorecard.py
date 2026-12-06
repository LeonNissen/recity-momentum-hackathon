"""Tests for tools/scorecard.py: the pieces that do not need the toolkit files."""

from __future__ import annotations

import unittest

import numpy as np

from scorecard import distance_m, load_constants, roof_shading, share_within


class Distance(unittest.TestCase):
    def test_metres_on_a_lon_lat_grid(self):
        mask = np.zeros((5, 5), bool)
        mask[2, 2] = True
        area = np.full((5, 5), 0.8)  # 80 m wide, 100 m tall cells
        d = distance_m(mask, area)
        self.assertAlmostEqual(d[2, 2], 0.0)
        self.assertAlmostEqual(d[0, 2], 200.0)  # two cells north
        self.assertAlmostEqual(d[2, 4], 160.0)  # two cells east

    def test_no_target_is_infinitely_far(self):
        self.assertTrue(np.isinf(distance_m(np.zeros((2, 2), bool), np.ones((2, 2)))).all())

    def test_share_within(self):
        people = np.array([10.0, 30.0, 60.0])
        self.assertAlmostEqual(share_within(people, np.array([0.0, 300.0, 301.0]), 300.0), 0.4)


class Shading(unittest.TestCase):
    def test_kwh_per_m2_through_the_air_conditioner(self):
        c = load_constants()
        result = roof_shading(1_000_000.0, 100.0, c, cop=4.2)
        self.assertAlmostEqual(result["thermal_gwh_per_year"], 5.91)
        self.assertAlmostEqual(result["electricity_gwh_per_year"], 5.91 / 4.2)
        self.assertAlmostEqual(result["share_of_cooling_electricity"], 5.91 / 4.2 / 100.0)

    def test_every_constant_has_a_status_and_a_source_or_the_assumption_label(self):
        import json
        from scorecard import CONSTANTS_FILE
        for name, entry in json.loads(CONSTANTS_FILE.read_text()).items():
            self.assertIn(entry["status"], ("sourced", "derived", "assumption"), name)
            if entry["status"] != "assumption":
                self.assertTrue(entry["url"] and entry["quote"], name)


if __name__ == "__main__":
    unittest.main()
