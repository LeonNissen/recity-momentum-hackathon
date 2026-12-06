"""Independent hand-constructed audit cases, separate from implementation-owned tests."""

import unittest

from hazard_ml.extreme_water.events import HOUR, evaluate, reference_events


class AdversarialAudit(unittest.TestCase):
    def setUp(self):
        self.truth = {h * HOUR: 0. for h in range(-100, 301)}
        self.first, self.last = 0, 200 * HOUR

    def row(self, origin, value, h=6):
        target = (origin + h) * HOUR
        return {'origin': origin * HOUR, 'target': target,
                'actual': self.truth[target], 'prediction': value}

    def score(self, rows, threshold=1., cadence=1):
        return evaluate(self.truth, rows, threshold, 6, 0., cadence, self.first, self.last)

    def test_threshold_equality_is_positive(self):
        self.truth[20 * HOUR] = 1.
        result = self.score([self.row(14, 1.)])
        self.assertEqual(result['point']['tp'], 1)
        self.assertEqual(result['event']['lead_hours'], [6.])

    def test_nan_threshold_cannot_make_all_observations_safe(self):
        self.truth[20 * HOUR] = 2.
        with self.assertRaises(ValueError):
            self.score([self.row(14, 2.)], threshold=float('nan'))

    def test_overlapping_declared_warning_intervals_rejected(self):
        with self.assertRaises(ValueError):
            self.score([self.row(10, 2.), self.row(11, 2.)], cadence=3)

    def test_cross_period_event_is_not_an_independent_new_event(self):
        self.truth[-30 * HOUR] = self.truth[10 * HOUR] = 2.
        result = self.score([self.row(4, 2.)])
        self.assertEqual(result['point']['tp'], 1)
        self.assertTrue(result['events'][0]['left_censored'])
        self.assertEqual(result['event']['covered_complete_events'], 0)
        self.assertIsNone(result['event']['advance_recall'])

    def test_missing_reference_hour_marks_episode_incomplete(self):
        self.truth[20 * HOUR] = 2.
        del self.truth[19 * HOUR]
        result = self.score([self.row(14, 2.)])
        self.assertEqual(result['point']['tp'], 1)
        self.assertFalse(result['events'][0]['complete'])
        self.assertEqual(result['event']['unevaluable_events'], 1)
        self.assertIsNone(result['event']['detection_recall'])

    def test_right_censored_event_is_retained_but_not_scored_complete(self):
        self.truth[195 * HOUR] = self.truth[210 * HOUR] = 2.
        result = self.score([self.row(189, 2.)])
        self.assertTrue(result['events'][0]['right_censored'])
        self.assertEqual(result['event']['reference_events'], 1)
        self.assertEqual(result['event']['complete_reference_events'], 0)

    def test_gap_boundary_is_exactly_48_hours(self):
        self.truth[20 * HOUR] = self.truth[68 * HOUR] = 2.
        self.assertEqual(len(reference_events(self.truth, 1., self.first, self.last)), 1)
        self.truth[68 * HOUR] = 0.
        self.truth[69 * HOUR] = 2.
        self.assertEqual(len(reference_events(self.truth, 1., self.first, self.last)), 2)

    def test_mixed_alert_episode_preserves_point_false_alarms(self):
        self.truth[20 * HOUR] = 2.
        result = self.score([self.row(14, 2.), self.row(20, 2.)])
        self.assertEqual(result['point']['tp'], 1)
        self.assertEqual(result['point']['fp'], 1)
        self.assertEqual(result['event']['alert_episodes'], 1)
        self.assertEqual(result['event']['false_alarm_episodes'], 0)

    def test_no_events_is_undefined_recall_not_success(self):
        result = self.score([self.row(14, 0.)])
        self.assertIsNone(result['point']['recall'])
        self.assertIsNone(result['event']['detection_recall'])
        self.assertIsNone(result['event']['false_alarm_episode_fraction'])

    def test_nonfinite_target_is_never_a_negative(self):
        self.truth[20 * HOUR] = float('nan')
        with self.assertRaises(ValueError):
            self.score([self.row(14, 2.)])

    def test_peak_plateau_is_not_a_forecast_timing_error(self):
        self.truth[20 * HOUR] = self.truth[21 * HOUR] = 2.
        result = self.score([self.row(15, 2.)])
        self.assertEqual(result['events'][0]['predicted_peak_timing_error_hours'], 0.)


if __name__ == '__main__':
    unittest.main()
