"""Hand-counted failures: low-tide matches, aliasing, late alerts and calibration leakage."""

import unittest

from hazard_ml.extreme_water.events import HOUR, calibrate, evaluate, reference_events


class WarningMetrics(unittest.TestCase):
    def setUp(self):
        self.truth = {h * HOUR: 0. for h in range(-100, 201)}
        self.first, self.last = 0, 100 * HOUR

    def row(self, origin, horizon, prediction):
        target = (origin + horizon) * HOUR
        return {'origin': origin * HOUR, 'target': target, 'actual': self.truth[target], 'prediction': prediction}

    def test_later_tide_hit_is_detection_but_not_advance_warning(self):
        self.truth[20 * HOUR] = self.truth[44 * HOUR] = 2.
        rows = [self.row(38, 6, 2.)]
        result = evaluate(self.truth, rows, 1., 6, 0., 1, self.first, self.last)
        self.assertEqual(result['event']['detected_complete_events'], 1)
        self.assertEqual(result['event']['advance_warned_complete_events'], 0)

    def test_warning_at_low_tide_inside_event_is_false(self):
        self.truth[20 * HOUR] = self.truth[44 * HOUR] = 2.
        rows = [self.row(14, 6, 0.), self.row(24, 6, 2.)]
        result = evaluate(self.truth, rows, 1., 6, 0., 1, self.first, self.last)
        self.assertEqual(result['point']['fp'], 1)
        self.assertEqual(result['event']['detected_complete_events'], 0)
        self.assertEqual(result['event']['false_alarm_episodes'], 1)

    def test_sampled_cohort_can_miss_all_real_high_water(self):
        self.truth[20 * HOUR] = 2.
        result = evaluate(self.truth, [self.row(12, 6, 0.)], 1., 6, 0., 3, self.first, self.last)
        self.assertEqual(result['event']['reference_events'], 1)
        self.assertEqual(result['event']['covered_complete_events'], 0)
        self.assertIsNone(result['point']['recall'])
        self.assertIsNone(result['event']['advance_recall'])

    def test_true_target_warning_has_actual_first_crossing_lead(self):
        self.truth[20 * HOUR] = self.truth[21 * HOUR] = 2.
        result = evaluate(self.truth, [self.row(15, 6, 2.)], 1., 6, 0., 3, self.first, self.last)
        self.assertEqual(result['event']['lead_hours'], [5.])
        self.assertEqual(result['event']['ready_events']['6'], 0)
        self.assertEqual(result['event']['warning_hours'], 3)

    def test_missing_context_and_period_edges_are_visible(self):
        self.truth[20 * HOUR] = 2.
        self.truth[-1 * HOUR] = None
        event = reference_events(self.truth, 1., self.first, self.last)[0]
        self.assertFalse(event['complete'])
        self.assertEqual(event['missing_context_hours'], 1)
        self.truth[-10 * HOUR] = 2.
        self.assertTrue(reference_events(self.truth, 1., self.first, self.last)[0]['left_censored'])

    def test_quantile_is_one_sided_empirical_and_does_not_mutate_input(self):
        rows = [{'actual': float(e), 'prediction': 0.} for e in range(10)]
        self.assertEqual(calibrate(rows)['margin_m'], 9.)
        self.assertEqual(calibrate([{'actual': 0., 'prediction': 1.}])['margin_m'], 0.)
        self.assertEqual(len(rows), 10)

    def test_reference_alignment_and_duplicate_origins_fail_closed(self):
        row = self.row(10, 6, 0.)
        with self.assertRaisesRegex(ValueError, 'Repeated'):
            evaluate(self.truth, [row, row], 1., 6, 0., 1, self.first, self.last)
        row['actual'] = 5.
        with self.assertRaisesRegex(ValueError, 'differs'):
            evaluate(self.truth, [row], 1., 6, 0., 1, self.first, self.last)


if __name__ == '__main__':
    unittest.main()
