"""Tests for tools/flair_sites.py: the verdict rules on a five-cell toy city."""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import flair_sites  # noqa: E402

ZERO = np.zeros(5)
SHARES = {z: ZERO.copy() for z in flair_sites.ZONES}
SHARES["flood_river"] = np.array([1.0, 0.0, 0.0, 0.0, 0.0])
SHARES["landslide"] = np.array([0.0, 0.5, 0.0, 0.0, 0.0])
TODAY = np.array([10.0, 20.0, 30.0, 0.0, 5.0])
PLAN = np.array([0.0, 20.0, 60.0, 0.0, 0.0])
BUILT = np.array([100.0, 200.0, 300.0, 0.0, 0.0])


def cells(*idx):
    mask = np.zeros(5, bool)
    mask[list(idx)] = True
    return mask


def site(use, answers=()):
    return {"id": "X", "concept": "test", "use": use, "answers": list(answers)}


class Verdict(unittest.TestCase):
    def test_zone_free_site_passes(self):
        r = flair_sites.check(site("occupied"), cells(2), SHARES, TODAY, PLAN, BUILT)
        self.assertEqual((r["verdict"], r["touches"]), ("pass", []))

    def test_unanswered_zone_fails(self):
        r = flair_sites.check(site("occupied"), cells(1, 2), SHARES, TODAY, PLAN, BUILT)
        self.assertEqual(r["verdict"], "fail")
        self.assertEqual(r["residents_plan_in_zone"], {"landslide": 10.0})

    def test_answered_zone_passes(self):
        r = flair_sites.check(site("homes", ["landslide"]), cells(1), SHARES, TODAY, PLAN, BUILT)
        self.assertEqual(r["verdict"], "pass")

    def test_homes_never_pass_in_a_flood_zone(self):
        r = flair_sites.check(site("homes", ["flood_river"]), cells(0), SHARES, TODAY, PLAN, BUILT)
        self.assertEqual(r["verdict"], "fail")

    def test_workplace_may_answer_a_flood(self):
        r = flair_sites.check(site("workplace", ["flood_river"]), cells(0), SHARES, TODAY, PLAN, BUILT)
        self.assertEqual(r["verdict"], "pass")

    def test_open_ground_with_residents_fails(self):
        self.assertEqual(flair_sites.check(site("open"), cells(2), SHARES, TODAY, PLAN, BUILT)["verdict"], "fail")
        self.assertEqual(flair_sites.check(site("open", ["flood_river"]), cells(0), SHARES, TODAY, PLAN, BUILT)["verdict"], "pass")

    def test_kept_homes_may_stay_in_an_answered_flood_zone(self):
        r = flair_sites.check(site("kept_homes", ["flood_river"]), cells(0), SHARES, TODAY, PLAN, BUILT)
        self.assertEqual(r["verdict"], "pass")

    def test_aerial_line_is_only_reported(self):
        r = flair_sites.check(site("aerial"), cells(0, 1, 2), SHARES, TODAY, PLAN, BUILT)
        self.assertEqual((r["verdict"], r["cells_clear"]), ("pass", 1))

    def test_counts_clear_cells_and_residents_on_the_rest(self):
        r = flair_sites.check(site("workplace", ["flood_river"]), cells(0, 1, 2), SHARES, TODAY, PLAN, BUILT)
        self.assertEqual((r["verdict"], r["cells_clear"], r["residents_plan_on_blocked_cells"]), ("fail", 2, 20.0))

    def test_site_outside_the_city_fails(self):
        self.assertEqual(flair_sites.check(site("occupied"), cells(), SHARES, TODAY, PLAN, BUILT)["verdict"], "fail")


if __name__ == "__main__":
    unittest.main()
