"""Recorded public NOAA responses exercise parsing, trained inference and JSON output."""

import copy
import gzip
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

import numpy as np
import pandas as pd

from hazard_ml import live_forecast as live

FIXTURES = Path(__file__).parent / "fixtures"


class LiveForecastTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.receipt = json.loads((FIXTURES / "receipt.json").read_text())
        cls.payloads = {}
        for product in ("water_level", "wind", "air_pressure"):
            with gzip.open(FIXTURES / f"{product}.json.gz", "rt") as handle:
                cls.payloads[product] = json.load(handle)

    def transport(self, url):
        self.assertIn(url, self.receipt["urls"])
        return copy.deepcopy(self.payloads[parse_qs(urlparse(url).query)["product"][0]])

    def test_recorded_fetch_to_real_models_to_json(self):
        result = live.forecast(self.receipt["issued_utc"], self.transport)
        expected = (.6375352464463235, .7951484334553771, .5196698318960596)
        self.assertEqual(result["history_hours"], 512)
        self.assertEqual(len(result["observed"]), 49)
        self.assertFalse(result["warning"])
        for row, value in zip(result["forecasts"], expected):
            self.assertAlmostEqual(row["level_m"], value, places=9)
            self.assertLess(row["lower_m"], value)
            self.assertGreater(row["upper_m"], value)
            self.assertEqual(pd.Timestamp(row["target_utc"]), pd.Timestamp(result["origin_utc"]) + pd.Timedelta(hours=row["horizon_hours"]))
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "live.json"
            live.atomic_write(target, result)
            self.assertEqual(json.loads(target.read_text()), result)
            self.assertEqual(len(list(Path(folder).iterdir())), 1)

    def test_unavailable_origin_hour_cannot_change_predictions(self):
        baseline = live.forecast(self.receipt["issued_utc"], self.transport)
        origin = pd.Timestamp(baseline["origin_utc"])
        def perturbed(url):
            payload = self.transport(url)
            for row in payload["data"]:
                if pd.Timestamp(row["t"], tz="UTC") >= origin:
                    for key in ("v", "s", "d"):
                        if key in row:
                            row[key] = "9999"
            return payload
        changed = live.forecast(self.receipt["issued_utc"], perturbed)
        self.assertEqual(baseline["forecasts"], changed["forecasts"])

    def test_no_key_correct_datum_and_no_unsupported_water_interval(self):
        for url in self.receipt["urls"]:
            params = parse_qs(urlparse(url).query)
            self.assertEqual(params["time_zone"], ["gmt"])
            self.assertEqual(params["units"], ["metric"])
            self.assertNotIn("key", params)
            if params["product"] == ["water_level"]:
                self.assertEqual(params["datum"], ["MSL"])
                self.assertNotIn("interval", params)
            else:
                self.assertEqual(params["interval"], ["h"])

    def test_exact_hours_not_average_and_training_wind_direction(self):
        payload = copy.deepcopy(self.payloads["water_level"])
        parsed = live.parse_response(payload, "water_level", "9447130")
        first = next(row for row in payload["data"] if row["t"].endswith(":00"))
        self.assertEqual(parsed.loc[pd.Timestamp(first["t"], tz="UTC"), "level"], float(first["v"]))
        wind = {"metadata": {"id": "9444900"}, "data": [{"t": "2026-12-06 17:00", "s": "5", "d": "90"}]}
        result = live.parse_response(wind, "wind", "9444900").iloc[0]
        self.assertAlmostEqual(result.wind_u, -5)
        self.assertAlmostEqual(result.wind_v, 0)

    def test_noaa_error_and_wrong_station_fail_closed(self):
        for payload in ({"error": {"message": "No data"}}, {"metadata": {"id": "WRONG"}, "data": [{}]}):
            with self.assertRaises(ValueError):
                live.parse_response(payload, "water_level", "9447130")

    def test_missing_anchor_and_stale_observation_rejected(self):
        for product, cutoff in (("wind", "2026-12-06 17:00"), ("water_level", "2026-12-06 14:00")):
            def missing(url):
                payload = self.transport(url)
                if parse_qs(urlparse(url).query)["product"] == [product]:
                    payload["data"] = [row for row in payload["data"] if row["t"] < cutoff]
                return payload
            with self.subTest(product=product), self.assertRaises(ValueError):
                live.forecast(self.receipt["issued_utc"], missing)

    def test_corrupt_checkpoint_rejected(self):
        original = live.sha
        for filename in ("h1.txt", "development-2025.json.gz"):
            with self.subTest(filename=filename), patch.object(live, "sha", side_effect=lambda path: "bad" if str(path).endswith(filename) else original(path)):
                with self.assertRaisesRegex(ValueError, "checkpoint|checksum"):
                    live.forecast(self.receipt["issued_utc"], self.transport)

    def test_no_nonfinite_json_or_overwrite_after_fetch_failure(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "live.json"
            target.write_text('{"original":true}')
            with self.assertRaises(ValueError):
                live.atomic_write(target, {"bad": np.nan})
            self.assertEqual(target.read_text(), '{"original":true}')
            with patch.object(live, "forecast", side_effect=ValueError("network outage")), patch.object(live, "OUTPUT", target), patch("sys.argv", ["live_forecast.py", "--write"]):
                self.assertEqual(live.main(), 1)
            self.assertEqual(target.read_text(), '{"original":true}')


if __name__ == "__main__":
    unittest.main()
