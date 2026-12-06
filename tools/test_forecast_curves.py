import unittest

from forecast_curves import normalise, timestamp


class ForecastExportTests(unittest.TestCase):
    def data(self):
        return {'studies': {'water': {'horizons': {'6': {
            'origin_utc': ['2026-01-01T00:00:00Z'],
            'target_utc': ['2026-01-01T06:00:00Z'],
            'actual': [1.2], 'models': {'forecast': [1.1]}}}}}}

    def test_timezone_offsets_resolve_to_same_instant(self):
        self.assertEqual(timestamp('2026-01-01T00:00:00Z'), timestamp('2025-12-31T16:00:00-08:00'))
        with self.assertRaisesRegex(ValueError, 'timezone'):
            timestamp('2026-01-01T00:00:00')

    def test_export_checks_actual_horizon_not_just_array_lengths(self):
        data = self.data()
        data['studies']['water']['horizons']['6']['target_utc'] = ['2026-01-01T00:00:00Z']
        with self.assertRaisesRegex(ValueError, 'alignment'):
            normalise(data)

    def test_export_rejects_missing_prediction_or_nonfinite_measurement(self):
        data = self.data()
        data['studies']['water']['horizons']['6']['models']['forecast'] = []
        with self.assertRaisesRegex(ValueError, 'lengths'):
            normalise(data)
        data = self.data()
        data['studies']['water']['horizons']['6']['actual'] = [float('nan')]
        with self.assertRaisesRegex(ValueError, 'Nonfinite'):
            normalise(data)


if __name__ == '__main__':
    unittest.main()
