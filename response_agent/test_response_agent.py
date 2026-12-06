"""Fast tests on synthetic data: no downloads, no toolkit files, no model weights.

    uv run python -m unittest discover -s response_agent        (from the repo root: `make check`)
"""

import unittest

import numpy as np
import pandas as pd

import agent
import forecast
import impact
import rules
import run
import tide


def synthetic_level(days: int = 800, surge_at: int | None = None) -> pd.Series:
    index = pd.date_range("2000-01-01", periods=days * 24, freq="h", tz="UTC")
    hours = np.arange(len(index))
    level = 2.0 + 0.6 * np.cos(np.deg2rad(tide.SPEEDS["M2"]) * hours) + 0.2 * np.cos(np.deg2rad(tide.SPEEDS["K1"]) * hours + 1.0)
    if surge_at is not None:
        level = level + 0.5 * np.exp(-0.5 * ((hours - surge_at) / 12.0) ** 2)
    return pd.Series(level, index=index)


class TideTest(unittest.TestCase):
    def test_fit_recovers_a_pure_tide_from_the_year_before(self):
        parts = tide.decompose(synthetic_level())
        second_year = parts[parts.index.year == 2001]
        self.assertLess(second_year["residual"].abs().max(), 0.01)

    def test_first_year_has_no_tide_because_nothing_lies_before_it(self):
        parts = tide.decompose(synthetic_level())
        self.assertTrue(parts.loc[parts.index.year == 2000, "tide"].isna().all())

    def test_a_surge_stays_in_the_residual(self):
        at = 500 * 24
        parts = tide.decompose(synthetic_level(surge_at=at))
        self.assertAlmostEqual(parts["residual"].iloc[at], 0.5, delta=0.03)


class FeatureTest(unittest.TestCase):
    def test_features_use_nothing_after_the_origin(self):
        parts = tide.decompose(synthetic_level(surge_at=500 * 24))
        before = forecast.features(parts)
        changed = parts.copy()
        cut = 450 * 24
        changed.iloc[cut + 1 :, changed.columns.get_loc("residual")] = 9.0
        after = forecast.features(changed)
        pd.testing.assert_frame_equal(before.iloc[: cut + 1], after.iloc[: cut + 1])

    def test_usable_origins_skip_gaps(self):
        parts = tide.decompose(synthetic_level())
        parts.iloc[600 * 24, parts.columns.get_loc("residual")] = np.nan
        origins = forecast.usable_origins(parts, "2001-06-01", "2002-03-01", 1)
        gap = parts.index[600 * 24]
        self.assertNotIn(gap, origins)
        self.assertNotIn(gap - pd.Timedelta(hours=5), origins)  # the gap lies in its next 24 hours
        self.assertNotIn(gap + pd.Timedelta(hours=100), origins)  # the gap lies in its 512-hour context
        self.assertIn(gap + pd.Timedelta(hours=forecast.CONTEXT + 1), origins)


class ImpactTest(unittest.TestCase):
    def test_low_ground_floods_only_when_connected_to_the_sea(self):
        elev = np.array(
            [
                [0.0, 0.5, 3.0, 0.5],
                [0.0, 1.0, 3.0, 0.5],
                [0.0, 2.0, 3.0, 3.0],
            ]
        )
        sea = np.zeros_like(elev, dtype=bool)
        sea[:, 0] = True
        level = impact.flood_level_raster(elev, sea)
        self.assertEqual(level[0, 0], -1.0)
        self.assertAlmostEqual(float(level[0, 1]), 0.5)
        self.assertAlmostEqual(float(level[2, 1]), 2.0)
        self.assertAlmostEqual(float(level[0, 3]), 3.0)  # the basin behind the ridge floods when the ridge does
        self.assertAlmostEqual(float(level[0, 2]), 3.0)

    def test_ring_area(self):
        ring = [[0, 0], [0.001, 0], [0.001, 0.001], [0, 0.001], [0, 0]]
        area, lon, lat = impact.ring_area_centroid(ring, 0.0)
        self.assertAlmostEqual(area, 111.32 * 110.574, delta=1.0)


class RulesTest(unittest.TestCase):
    def setUp(self):
        self.zone = rules.Asset("zone", "zone 1", 2.0, lead_h=2.0)

    def test_waits_while_the_water_is_far_away(self):
        path = [1.0] * 10 + [2.1] * 14  # crossing in 11 hours, the zone needs 2 + slack 2
        self.assertEqual(rules.decide(0, 1.0, path, [self.zone], set()), [])

    def test_acts_inside_lead_plus_slack(self):
        path = [1.0] * 3 + [2.1] * 21  # crossing in 4 hours
        done: set[str] = set()
        actions = rules.decide(5, 1.0, path, [self.zone], done)
        self.assertEqual([(a.reason, a.expected_in_h) for a in actions], [("forecast", 4)])
        self.assertEqual(rules.decide(6, 1.0, path, [self.zone], done), [])  # ordered once

    def test_acts_on_the_observed_level_when_the_forecast_missed(self):
        actions = rules.decide(0, 2.05, [1.0] * 24, [self.zone], set())
        self.assertEqual(actions[0].reason, "observed")

    def test_gaps_in_the_forecast_are_not_a_crossing(self):
        self.assertIsNone(rules.first_crossing([float("nan"), 1.0], 0.5 + 1))
        self.assertEqual(rules.first_crossing([float("nan"), 3.0], 2.0), 2)

    def test_outcomes(self):
        self.assertEqual(rules.outcome(3, 6, 2.0), "in time")
        self.assertEqual(rules.outcome(5, 6, 2.0), "late")
        self.assertEqual(rules.outcome(None, 6, 2.0), "missed")
        self.assertEqual(rules.outcome(3, None, 2.0), "false alarm")
        self.assertEqual(rules.outcome(None, None, 2.0), "not needed")

    def test_all_clear_needs_level_and_forecast_below(self):
        self.assertTrue(rules.all_clear(1.0, [1.2, 1.4], 1.5))
        self.assertFalse(rules.all_clear(1.0, [1.2, 1.6], 1.5))
        self.assertFalse(rules.all_clear(1.6, [1.2, 1.4], 1.5))


class ReplayTest(unittest.TestCase):
    def test_amplify_lifts_the_peak_to_the_worst_case(self):
        tide_now = np.sin(np.arange(48) / 2.0)
        surge = 0.3 * np.exp(-0.5 * ((np.arange(48) - 30) / 5.0) ** 2)
        factor = run.amplify(tide_now, surge, 2.5)
        self.assertAlmostEqual(float((tide_now + factor * surge).max()), 2.5, places=4)

    def test_perfect_forecast_orders_in_time_and_a_blind_one_is_late(self):
        hours = 60
        truth = np.concatenate([np.full(30, 0.5), np.linspace(0.5, 3.0, 20), np.full(10, 3.0)])
        ahead = np.stack([np.concatenate([truth[i + 1 : i + 25], np.full(max(0, i + 25 - hours), truth[-1])]) for i in range(hours)])
        assets = [rules.Asset("zone", "zone 1", 2.0, 2.0, {"residents": 100})]
        seen = run.replay(truth, ahead, assets)
        blind = run.replay(truth, np.zeros_like(ahead), assets)
        self.assertEqual(seen["rows"][0]["outcome"], "in time")
        self.assertEqual(blind["rows"][0]["outcome"], "late")
        self.assertEqual(run.tally(seen["rows"])["residents"], {"in time": 100})


class AgentTest(unittest.TestCase):
    def setUp(self):
        shelter = {"name": "shelter 3", "lon": 1.0, "lat": 2.0, "capacity": 600, "residents_assigned_all_zones": 900, "over_capacity": True}
        self.timeline = {
            "scenario": {"worst_case_level_m": 2.5},
            "actions": [
                {"kind": "zone", "target": "zone 1", "hour": 20, "time_utc": "t", "trigger": "forecast", "forecast_water_in_h": 4,
                 "facts": {"residents": 1200, "walk_p90_min": 25, "shelters": [shelter]}},
                {"kind": "roads", "target": "roads at 1.0 m", "hour": 22},
            ],  # fmt: skip
            "open_cases_for_the_agent": [
                {"case": "shelter over capacity", "target": "shelter 3 of zone 1", "facts": shelter},
                {"case": "residents without a walking route on the mapped roads", "target": "zone 1", "residents": 7},
            ],
        }
        self.cases, self.orders = agent.cases(self.timeline), agent.orders(self.timeline)

    def test_without_a_model_every_case_gets_its_rule_default(self):
        out = agent.settle(self.cases, self.orders, self.timeline["scenario"], None)
        self.assertEqual([d["chosen"] for d in out["decisions"]], ["open_and_report", "order_and_flag"])
        self.assertEqual(out["messages"][0]["written_by"], "template")
        self.assertIn("4 hours", out["messages"][0]["text"])

    def test_redirect_is_only_offered_when_the_other_shelters_have_room(self):
        self.assertNotIn("redirect_overflow", [o["id"] for o in self.cases[0]["options"]])
        self.assertEqual(self.cases[0]["facts"]["overflow"], 300)

    def test_an_option_that_is_not_on_the_list_falls_back_to_the_default(self):
        answer = {"decisions": [{"case_id": 1, "option": "build_a_dam", "reason": "x"},
                                {"case_id": 2, "option": "pickup_before_closure", "reason": "7 residents, roads close at hour 22"}],
                  "messages": [], "briefing": None}  # fmt: skip
        out = agent.settle(self.cases, self.orders, self.timeline["scenario"], answer)
        self.assertEqual(out["decisions"][0]["chosen"], "open_and_report")
        self.assertEqual(out["decisions"][1]["chosen"], "pickup_before_closure")
        self.assertTrue(out["decisions"][1]["differs_from_rule_default"])
        self.assertEqual(out["replaced_by_the_checks"]["options_not_on_the_list"], 1)

    def test_a_message_with_an_invented_number_is_replaced_by_the_template(self):
        good = {"decisions": [], "briefing": None, "messages": [{"target": "zone 1", "text": "Leave within 4 hours for shelter 3."}]}
        bad = {"decisions": [], "briefing": None, "messages": [{"target": "zone 1", "text": "Leave within 9 hours for shelter 3."}]}
        self.assertEqual(agent.settle(self.cases, self.orders, {}, good)["messages"][0]["written_by"], agent.MODEL)
        out = agent.settle(self.cases, self.orders, {}, bad)
        self.assertEqual(out["messages"][0]["written_by"], "template")
        self.assertEqual(out["replaced_by_the_checks"]["texts_with_unknown_numbers"], 1)

    def test_numbers_are_compared_by_value_not_by_spelling(self):
        self.assertEqual(agent.number_tokens("3,606 residents, 2.50 m."), {"3606", "2.5"})


if __name__ == "__main__":
    unittest.main()
