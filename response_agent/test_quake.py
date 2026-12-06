"""Tests of the quake response (#i81). Run: uv run python -m unittest test_quake.py"""

import unittest

import numpy as np

import quake


class Seconds(unittest.TestCase):
    def test_latencies_come_off_the_warning_and_never_go_below_zero(self):
        self.assertEqual(quake.usable_seconds(10.0), 7.0)
        self.assertEqual(quake.usable_seconds(2.0), 0.0)

    def test_a_train_brakes_linearly_and_stops(self):
        self.assertEqual(quake.train_speed_kmh(0.0), 80.0)
        self.assertAlmostEqual(quake.train_speed_kmh(10.0), 80.0 - 1.3 * 10 * 3.6)
        self.assertEqual(quake.train_speed_kmh(60.0), 0.0)

    def test_nothing_is_finished_without_warning_and_everything_with_the_megathrust(self):
        table = quake.seconds_table()
        self.assertEqual(table["seattle_fault"]["best"]["finished"], [])
        self.assertEqual(table["cascadia_m9"]["typical"]["not_finished"], [])
        self.assertIn("stop_trains", table["deep_intraslab"]["best"]["not_finished"])
        self.assertIn("announce", table["deep_intraslab"]["typical"]["finished"])

    def test_the_replay_ends_with_the_shaking_and_names_what_is_unfinished(self):
        events = quake.replay("deep_intraslab", "typical")
        self.assertEqual(events[0]["t_s"], 0.0)
        self.assertEqual(events[-1]["event"], "strong shaking starts")
        self.assertIn("stop_trains", events[-1]["unfinished"])
        self.assertTrue(all(a["t_s"] <= b["t_s"] for a, b in zip(events, events[1:])))


class Triage(unittest.TestCase):
    def test_most_residents_first_and_days_from_the_buildings_done(self):
        out = quake.triage_queue(np.array([5.0, 0.0, 50.0, 20.0]), np.array([10, 99, 10, 15]), per_day=10)
        self.assertEqual(out["order"].tolist(), [2, 3, 0])
        self.assertEqual(out["done_day"].tolist(), [1.0, 3.0, 4.0])
        self.assertEqual((out["cells"], out["buildings"], out["days_to_inspect_all"]), (3, 35, 4.0))
        self.assertEqual(out["days_until_half_the_residents_are_cleared"], 1.0)

    def test_an_empty_zone_needs_no_days(self):
        self.assertEqual(quake.triage_queue(np.zeros(3), np.ones(3), 10)["days_to_inspect_all"], 0.0)


class Shore(unittest.TestCase):
    def test_land_inside_the_city_next_to_water(self):
        water = np.array([[1.0, 0.2, 0.0, 0.0], [1.0, 0.6, 0.0, 0.0]])
        inside = np.array([[True, True, True, True], [True, True, True, False]])
        self.assertEqual(quake.shore_cells(water, inside).tolist(), [[False, True, True, False], [False, False, True, False]])


if __name__ == "__main__":
    unittest.main()
