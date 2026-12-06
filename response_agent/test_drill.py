"""Tests of the weekly drill (#i82). Run: uv run python -m unittest test_drill.py"""

import datetime
import unittest

import drill

DAY = datetime.date(2026, 12, 5)
SLOPES = [{"id": "L001", "residents_plan": 100.0, "steward": "Ada Park", "last_inspection": "2026-10-01", "shelter": "S01", "shelter_km": 0.4},
          {"id": "L002", "residents_plan": 40.0, "steward": "steward of slope L002, to be named by the city", "last_inspection": None,
           "shelter": "S02", "shelter_km": 1.2}]


class Checks(unittest.TestCase):
    def test_a_stale_rain_record_fails(self):
        self.assertEqual(drill.rain_fresh("2026-12-04", DAY)["status"], "pass")
        self.assertEqual(drill.rain_fresh("2026-11-22", DAY)["status"], "fail")

    def test_placeholder_stewards_and_missing_inspections_are_listed(self):
        self.assertEqual(drill.stewards_named(SLOPES)["failed"], ["L002"])
        self.assertEqual(drill.inspections_current(SLOPES, DAY, 365)["failed"], ["L002"])
        self.assertEqual(drill.inspections_current(SLOPES[:1], DAY, 30)["status"], "fail")
        self.assertEqual(drill.stewards_named(SLOPES[:1])["status"], "pass")

    def test_a_slope_beyond_the_shelter_reach_fails_with_its_residents(self):
        out = drill.shelters_in_reach(SLOPES, 800.0)
        self.assertEqual(out["failed"], ["L002 (1.20 km)"])
        self.assertIn("40 residents", out["measured"])

    def test_room_is_untested_without_capacities_and_fails_when_too_small(self):
        sites = [{"id": "S01", "residents_nearest_plan": 500.0, "zone_share_max": 0.0}]
        self.assertEqual(drill.shelters_have_room(sites)["status"], "untested")
        self.assertEqual(drill.shelters_have_room([sites[0] | {"capacity": 400}])["failed"], ["S01"])
        self.assertEqual(drill.shelters_have_room([sites[0] | {"capacity": 600}])["status"], "pass")
        self.assertEqual(drill.shelters_on_safe_ground([sites[0] | {"zone_share_max": 0.2}])["failed"], ["S01"])

    def test_a_quake_without_warning_and_an_action_without_assets_fail(self):
        seconds = {"a": {"title": "under the city", "best": {"usable_s": 0.0}}, "b": {"title": "far", "best": {"usable_s": 40.0}}}
        self.assertEqual(drill.warning_before_shaking(seconds)["failed"], ["under the city"])
        actions = {"announce": {"assets": None}, "close_gas_valves": {"assets": None}, "stop_trains": {"assets": "rail"}}
        self.assertEqual(drill.actions_have_assets(actions)["failed"], ["close_gas_valves"])

    def test_power_fails_when_a_substation_stands_in_the_zone(self):
        compound = {"landslide": {"off": ["A"], "substations_in_zone": 1, "residents_dark": 10, "residents_dark_plan": 5},
                    "liquefaction": {"off": [], "substations_in_zone": 0, "residents_dark": 0, "residents_dark_plan": 0}}
        self.assertEqual(drill.power_holds(compound, "landslide")["status"], "fail")
        self.assertEqual(drill.power_holds(compound, "liquefaction")["status"], "pass")

    def test_a_city_without_any_chain_fails_on_every_file_and_still_reports(self):
        out = drill.run("nowhere", DAY, "landslide")
        self.assertEqual(out["summary"]["fail"], 6)
        self.assertEqual(out["summary"]["untested"], 2)
        self.assertEqual(out["next_drill"], "2026-12-12")


if __name__ == "__main__":
    unittest.main()
