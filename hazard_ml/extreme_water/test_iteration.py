"""Leakage, alignment, frozen-source and upper-policy failure checks."""

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from hazard_ml.extreme_water import iteration as it


def cohort(predictions, actual=None):
    actual = actual if actual is not None else [1.] * len(predictions)
    return [{'origin': i * 3600, 'target': (i + 6) * 3600, 'prediction': p, 'actual': y}
            for i, (p, y) in enumerate(zip(predictions, actual))]


class IterationChecks(unittest.TestCase):
    def test_real_selection_export_uses_selected_trial_neural_receipts(self):
        models, hashes = it.load_year(2020)
        self.assertEqual(len(models['chronos2_finetuned'][6]), 8653)
        self.assertEqual(len(models['chronos2_native_q90'][24]), 8653)
        self.assertTrue(any('trials/chronos2' in path for path in hashes))

    def test_convex_endpoints_and_misaligned_reference_rejection(self):
        a, b = cohort([1., 2.]), cohort([3., 4.])
        self.assertEqual(it.blend(a, b, 1), a)
        self.assertEqual(it.blend(a, b, 0), b)
        b[1]['actual'] = 2.
        with self.assertRaisesRegex(ValueError, 'cohorts'):
            it.blend(a, b, .5)
        with self.assertRaises(ValueError):
            it.blend(a, a, 1.1)

    def test_mae_and_surge_objectives_can_disagree_without_test_data(self):
        # Nine ordinary hours prefer the neural forecast; the one surge prefers trees.
        y = [1.] * 9 + [3.]
        neural, tree, tide = cohort([1.] * 10, y), cohort([1.3] * 9 + [3.], y), cohort([0.] * 10, y)
        ordinary = it.select_weight(neural, tree, tide, 'mae')
        surge = it.select_weight(neural, tree, tide, 'surge_weighted_mae')
        self.assertEqual(ordinary['neural_weight'], 1.)
        self.assertEqual(surge['neural_weight'], 0.)

    def test_selection_reads_only_2020_and_calibration_reads_only_2021(self):
        rows = cohort([1., 1.1])
        models = {name: {h: rows for h in it.HORIZONS} for name in it.INPUTS}
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            it.register(out)
            with patch.object(it, 'load_year', return_value=(models, {})) as read:
                it.select(out)
                read.assert_called_once_with(2020)
            with patch.object(it, 'load_year', return_value=(models, {})) as read:
                it.calibrate(out)
                read.assert_called_once_with(2021)
            with self.assertRaises(FileExistsError):
                it.register(out)

    def test_year_and_exact_horizon_reject_calibration_contamination(self):
        origin = it.seconds('2021-01-01T00:00:00Z')
        row = {'origin': origin, 'target': origin + 6 * 3600, 'actual': 1., 'prediction': 1.}
        it.require_year(row, 2021, 6)
        with self.assertRaisesRegex(ValueError, 'year'):
            it.require_year(row, 2020, 6)
        with self.assertRaisesRegex(ValueError, 'horizon'):
            it.require_year({**row, 'target': origin + 7 * 3600}, 2021, 6)

    def test_changed_frozen_source_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            it.register(out)
            protocol = json.loads((out / 'protocol.json').read_text())
            protocol['source_sha256']['events.py'] = 'wrong'
            (out / 'protocol.json').write_text(json.dumps(protocol))
            with self.assertRaisesRegex(ValueError, 'source changed'):
                it.select(out)

    def test_raw_upper_band_does_not_turn_into_a_median(self):
        rows = [{'actual': 2., 'prediction': 1.8}, {'actual': 2., 'prediction': 1.9}]
        self.assertAlmostEqual(it.events.calibrate(rows)['margin_m'], .2)
        self.assertEqual(it.events.calibrate([{'actual': 1., 'prediction': 2.}])['margin_m'], 0.)


if __name__ == '__main__':
    unittest.main()
