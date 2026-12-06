"""Tests of the landslide guardian (#i80) on hand-made rain. Run: uv run python -m unittest test_landslide.py"""

import unittest

import numpy as np
import pandas as pd

import landslide
import rain


def series(values: list[float], first: str = "2000-01-01") -> pd.Series:
    return pd.Series(values, index=pd.date_range(first, periods=len(values), freq="D"), dtype=float)


class Threshold(unittest.TestCase):
    def test_p3_is_the_last_three_days_and_p15_the_fifteen_before(self):
        frame = landslide.cumulative(series([1.0] * 15 + [10.0, 20.0, 30.0]))
        self.assertEqual(frame["p3"].iloc[-1], 60.0)
        self.assertEqual(frame["p15"].iloc[-1], 15.0)
        self.assertAlmostEqual(frame["margin"].iloc[-1], 60.0 - (88.9 - 0.67 * 15.0))

    def test_no_tier_before_eighteen_days_of_record(self):
        frame = landslide.tiers(series([50.0] * 17), 20.0)
        self.assertEqual(set(frame["tier"]), {"none"})

    def test_the_line_in_mm_matches_the_report_in_inches(self):
        self.assertAlmostEqual(landslide.CT_INTERCEPT_MM, 3.5 * 25.4)
        self.assertAlmostEqual(landslide.id_line_mm(24) / 24, 3.257 * 24 ** -1.13 * 25.4, places=2)


class Tiers(unittest.TestCase):
    def tier(self, last_days: list[float], before: float = 0.0) -> str:
        return landslide.tiers(series([before] * 15 + last_days), 20.0)["tier"].iloc[-1]

    def test_dry_ground_and_little_rain_is_no_tier(self):
        self.assertEqual(self.tier([0.0, 10.0, 10.0]), "none")

    def test_within_one_wet_day_of_the_line_is_a_watch(self):
        self.assertEqual(self.tier([30.0, 30.0, 15.0]), "watch")  # 75 mm of 88.9

    def test_over_the_line_is_an_advisory(self):
        self.assertEqual(self.tier([20.0, 15.0, 15.0], before=4.0), "advisory")  # 50 mm over 88.9 - 0.67 * 60 = 48.7

    def test_wet_ground_lowers_the_line(self):
        self.assertEqual(self.tier([10.0, 10.0, 10.0], before=6.0), "advisory")  # 88.9 - 0.67 * 90 = 28.6

    def test_over_the_line_with_a_very_wet_day_is_evacuate(self):
        self.assertEqual(self.tier([20.0, 20.0, 60.0]), "evacuate")

    def test_a_very_wet_day_under_the_line_is_not(self):
        self.assertEqual(self.tier([0.0, 0.0, 70.0]), "watch")

    def test_soaked_ground_without_rain_is_not_exceeded(self):
        self.assertEqual(self.tier([0.0, 0.0, 0.0], before=10.0), "watch")

    def test_an_evacuation_holds_while_three_days_stay_wet_and_ends_after(self):
        frame = landslide.tiers(series([4.0] * 15 + [20.0, 20.0, 60.0, 5.0, 5.0, 0.0, 0.0]), 20.0)
        self.assertEqual(frame["tier"].iloc[-5:].tolist(), ["evacuate", "evacuate", "evacuate", "advisory", "advisory"])


class Backtest(unittest.TestCase):
    def test_counts_days_and_landslides_per_tier(self):
        frame = landslide.tiers(series([0.0] * 15 + [30.0, 30.0, 30.0, 0.0] + [0.0] * 347), 20.0)
        slides = pd.Series({pd.Timestamp("2000-01-18"): 4, pd.Timestamp("2000-06-01"): 1})
        out = landslide.backtest(frame, slides)
        self.assertEqual(out["landslides"], 5)
        self.assertEqual(out["ct_exceeded"]["landslide_days"], 1)
        self.assertEqual(out["ct_exceeded"]["share_of_landslides_caught"], 0.8)
        self.assertEqual(out["ct_exceeded"]["days_with_3_or_more_caught"], 1)
        self.assertEqual((out["ct_exceeded"]["episodes"], out["ct_exceeded"]["episodes_with_a_watch_or_alert_the_day_before"]), (1, 0))
        self.assertEqual(out["tiers"]["none"]["landslides"], 1)


class Register(unittest.TestCase):
    def test_never_inspected_and_too_old_are_overdue(self):
        today = pd.Timestamp("2026-12-05")
        self.assertTrue(landslide.is_overdue(None, today))
        self.assertTrue(landslide.is_overdue("2025-11-01", today))
        self.assertFalse(landslide.is_overdue("2026-10-01", today))

    def test_orders_escalate_overdue_slopes_largest_first(self):
        slopes = [{"id": "L001", "residents_plan": 10.0, "steward": "a", "last_inspection": None},
                  {"id": "L002", "residents_plan": 90.0, "steward": "b", "last_inspection": None},
                  {"id": "L003", "residents_plan": 50.0, "steward": "c", "last_inspection": "2026-11-01"}]
        orders = landslide.orders_for("watch", slopes, pd.Timestamp("2026-12-05"))
        self.assertEqual(orders[0]["residents"], 150)
        self.assertEqual([o["slope"] for o in orders[1:]], ["L002", "L001"])
        self.assertEqual(landslide.orders_for("none", slopes, pd.Timestamp("2026-12-05")), [])


class Slopes(unittest.TestCase):
    def test_touching_cells_form_one_slope_with_its_roads_and_nearest_shelter(self):
        plan = np.zeros((4, 6))
        plan[0, 0], plan[1, 1], plan[3, 5] = 30.0, 10.0, 5.0
        roads = np.zeros((4, 6), bool)
        roads[1, 1] = True
        cols, rows = np.meshgrid(np.arange(6), np.arange(4))
        shelters = [{"id": "S01", "lon": 0.0, "lat": 0.0}, {"id": "S02", "lon": 5.0, "lat": -3.0}]
        out = landslide.group_slopes(plan, plan * 2, roads, cols.astype(float), -rows.astype(float), shelters)
        self.assertEqual([(s["id"], s["cells"], s["residents_plan"], s["road_cells"], s["shelter"]) for s in out],
                         [("L001", 2, 40.0, 1, "S01"), ("L002", 1, 5.0, 0, "S02")])
        self.assertEqual(out[0]["residents_today"], 80.0)
        self.assertAlmostEqual(out[0]["lon"], 0.25)


class Table(unittest.TestCase):
    def test_reads_dates_after_the_table_heading_only(self):
        text = ("Table 1.  1978-2003 database of 577 Seattle landslides ....18\n published 01/02/03\n"
                "Table 1. 1978-2003 database of 577 Seattle landslides\n 656  03/20/78  Dexter\n A5  12/17/79 x\n 7  12/17/79 y\n 9 01/05/02 z\n")
        self.assertEqual(dict(rain.usgs_table_1(text)), {"1978-03-20": 1, "1979-12-17": 2, "2002-01-05": 1})


if __name__ == "__main__":
    unittest.main()
