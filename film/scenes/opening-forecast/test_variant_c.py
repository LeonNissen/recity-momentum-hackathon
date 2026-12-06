"""Scientific/source invariants of the film's frozen example, using actual data."""

from datetime import datetime, timedelta
import unittest

import numpy as np

from evidence import BASE, read_csv
from variant_c import forecast, load_evidence_c, revealed_hour


class HistoricalFan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.evidence = load_evidence_c()

    def test_matches_committed_replay_at_all_declared_horizons(self):
        origin = datetime.fromisoformat(self.evidence["origin_utc"])
        for name, column in (("chronos2_finetuned", 2), ("chronos2_native_q90", 3)):
            row = next(r for r in read_csv(BASE / "historical_results/year-2022" / f"{name}.csv.gz")
                       if datetime.fromisoformat(r["origin_utc"]) == origin)
            for anchor in self.evidence["fan_anchors"][1:]:
                hour = anchor[0]
                self.assertLess(abs(anchor[column]-float(row[f"prediction_h{hour}"])), .000001)
                self.assertEqual(datetime.fromisoformat(row[f"target_h{hour}_utc"]),
                                 origin+timedelta(hours=hour))

    def test_history_stops_before_issue_and_uses_actual_three_channels(self):
        origin = datetime.fromisoformat(self.evidence["origin_utc"])
        self.assertEqual(datetime.fromisoformat(self.evidence["past"][-1][""]), origin-timedelta(hours=1))
        for row in self.evidence["past"]:
            self.assertLess(datetime.fromisoformat(row[""]), origin)
            for channel in ("level", "wind_speed", "pressure"):
                self.assertTrue(np.isfinite(float(row[channel])))

    def test_genuine_ordered_and_widening_quantiles(self):
        widths = []
        for hour, low, median, high in self.evidence["fan_anchors"][1:]:
            self.assertLess(low, median)
            self.assertLess(median, high)
            source = self.evidence["quantile_extraction"]["quantiles"][hour]
            self.assertEqual([low, median, high], [source[f"q{q}"] for q in (.1, .5, .9)])
            widths.append(high-low)
        self.assertEqual(widths, sorted(widths))
        self.assertGreater(widths[-1], 2*widths[0])

    def test_warning_is_first_upper_threshold_contact(self):
        when = self.evidence["warning_reveal_seconds"]
        self.assertLess(forecast(self.evidence, when-.001)[-1].max(), self.evidence["threshold"])
        self.assertGreaterEqual(forecast(self.evidence, when)[-1].max(), self.evidence["threshold"])
        self.assertLess(4.3, when)
        self.assertLess(when, 5.7)

    def test_both_durations_keep_all_three_beats(self):
        self.assertLess(revealed_hour(4.5), 6)
        self.assertEqual(revealed_hour(7), 6)
        # Both compact cuts preserve the source progression and a warning hold
        for seconds in (3, 4):
            warning_time = self.evidence["warning_reveal_seconds"]*seconds/8
            self.assertGreater(warning_time, 1.6)
            self.assertGreater(seconds-warning_time, .7)


if __name__ == "__main__":
    unittest.main()
