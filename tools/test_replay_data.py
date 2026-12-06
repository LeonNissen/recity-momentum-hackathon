"""Tests for build_replay_data.py (#i38): the replay's numbers and the gate on the call log."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_replay_data as replay_data  # noqa: E402

REPLAY = {
    "scenario": {"hours": 85, "worst_case_level_m": 2.5, "observed_surge_peak_m": 0.588, "surge_factor": 3.77, "storm_peak_utc": "2019-10-12 04:00:00+00:00"},
    "plan": {"shelters": 65},
    "series": [{"residents_under_water": 10}, {"residents_under_water": 40}, {"residents_under_water": 25}],
    "outcome": {
        "zone": {"in time": 3, "false alarm": 1},
        "substation": {"not needed": 2, "in time": 1},
        "roads": {"in time": 6},
        "residents": {"in time": 26552, "false alarm": 19280},
    },
    "sources": {"gauge, own data": {"station": "Kushimoto"}},
    "grid": {"bounds": [133.5, 33.5, 133.6, 33.6]},
}


class Numbers(unittest.TestCase):
    def test_every_outcome_gets_a_number_and_a_missing_one_is_zero(self):
        numbers = replay_data.numbers(REPLAY)
        self.assertEqual(numbers["replay.zone.in_time"], (3, None))
        self.assertEqual(numbers["replay.zone.late"], (0, None))
        self.assertEqual(numbers["replay.zone.false_alarm"], (1, None))
        self.assertEqual(numbers["replay.residents.false_alarm"], (19280, "residents"))
        self.assertEqual(numbers["replay.residents_under_water_peak"], (40, "residents"))
        self.assertEqual(numbers["replay.worst_case_level_m"], (2.5, "m"))
        self.assertEqual(len(numbers), 22)


class Build(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        source = self.root / "response_agent" / "results" / "kochi" / "twin"
        source.mkdir(parents=True)
        (source / "replay.json").write_text(json.dumps(REPLAY))
        (source / "flood_level.png").write_bytes(b"png")
        (source / "roads.geojson").write_text("{}")
        self.city = {"id": "kochi"}
        self.logged = {f"kochi.{key}": {"value": value} for key, (value, _) in replay_data.numbers(REPLAY).items()}

    def tearDown(self):
        self.tmp.cleanup()

    def test_a_city_without_an_export_gets_no_replay(self):
        self.assertIsNone(replay_data.build(self.root, {"id": "lisbon"}, self.root / "out" / "lisbon", {}))

    def test_files_are_copied_and_described(self):
        info = replay_data.build(self.root, self.city, self.root / "out" / "kochi", self.logged)
        self.assertEqual(info["file"], "kochi/replay/replay.json")
        self.assertEqual(info["hours"], 85)
        self.assertEqual(info["gauge"], "Kushimoto")
        for name in replay_data.FILES:
            self.assertTrue((self.root / "out" / "kochi" / "replay" / name).is_file())

    def test_a_number_that_is_not_logged_or_differs_stops_the_build(self):
        with self.assertRaises(SystemExit) as missing:
            replay_data.build(self.root, self.city, self.root / "out" / "kochi", {})
        self.assertIn("is not in the call log", str(missing.exception))
        self.logged["kochi.replay.residents.in_time"] = {"value": 1}
        with self.assertRaises(SystemExit) as changed:
            replay_data.build(self.root, self.city, self.root / "out" / "kochi", self.logged)
        self.assertIn("is 1 in the call log", str(changed.exception))


if __name__ == "__main__":
    unittest.main()
