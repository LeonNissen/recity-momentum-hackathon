"""Real development-data future perturbation; no model inference or test-year read."""

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import unittest

import numpy as np
import pandas as pd

from hazard_ml.extreme_water import history


HERE = Path(__file__).resolve().parent


class CausalInputs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = history.raw_frame(HERE.parent / 'historical_data', 2020)
        cls.original = history.series_frame(cls.raw)
        cls.origin = pd.Timestamp('2020-02-01T12:00:00Z')
        cls.mutated_raw = cls.raw.copy()
        for column in cls.mutated_raw:
            cls.mutated_raw.loc[cls.origin:, column] += 1000.
        cls.mutated = history.series_frame(cls.mutated_raw)

    def test_neural_history_and_known_future_inputs_unchanged(self):
        origins = pd.DatetimeIndex([self.origin])
        original = history.origin_inputs(self.original, origins)[0]
        mutated = history.origin_inputs(self.mutated, origins)[0]
        self.assertEqual(original['target'].shape, (512,))
        np.testing.assert_array_equal(original['target'], mutated['target'])
        for category in ('past_covariates', 'future_covariates'):
            self.assertEqual(set(original[category]), set(mutated[category]))
            for name in original[category]:
                np.testing.assert_array_equal(original[category][name], mutated[category][name])
        self.assertEqual(set(original['future_covariates']), set(history.KNOWN))
        self.assertTrue(set(history.WEATHER).isdisjoint(original['future_covariates']))

    def test_lightgbm_features_and_fixed_baselines_unchanged(self):
        origins = pd.DatetimeIndex([self.origin])
        for horizon in history.HORIZONS:
            original = history.old.water_features(self.raw, horizon)
            mutated = history.old.water_features(self.mutated_raw, horizon)
            for name in ('gauge_only', 'gauge_weather'):
                np.testing.assert_array_equal(original[0][name].loc[origins].to_numpy(),
                                              mutated[0][name].loc[origins].to_numpy())
            np.testing.assert_array_equal(original[2].loc[origins].to_numpy(),
                                          mutated[2].loc[origins].to_numpy())
            np.testing.assert_array_equal(original[5].loc[origins].to_numpy(),
                                          mutated[5].loc[origins].to_numpy())

    def test_selection_year_changes_do_not_enter_training_items(self):
        original = history.training_items(self.original)
        mutated = history.training_items(self.mutated)
        self.assertEqual(len(original), 4)
        self.assertEqual(sum(len(r['target']) for r in original), 35064)
        for left, right in zip(original, mutated):
            np.testing.assert_array_equal(left['target'], right['target'])
            for name in left['past_covariates']:
                np.testing.assert_array_equal(left['past_covariates'][name], right['past_covariates'][name])


if __name__ == '__main__':
    program = unittest.main(exit=False)
    result = program.result
    receipt = {'created_utc': datetime.now(timezone.utc).isoformat(),
               'history_source_sha256': hashlib.sha256(Path(history.__file__).read_bytes()).hexdigest(),
               'development_maximum_year_opened': 2020,
               'forecast_origin_utc': '2020-02-01T12:00:00Z',
               'perturbation': 'Add1000toeveryobservedsourcecolumnfromorigininclusive; no model calls',
               'checked': ['512neuralpastvalues', 'pastcovariates', 'knownfuturecovariates',
                           'all3horizonGBMfeaturesandfixedbaselines', 'all4trainingyearitems35064hourstotal'],
               'tests_run': result.testsRun, 'failures': len(result.failures), 'errors': len(result.errors),
               'successful': result.wasSuccessful()}
    HERE.joinpath('causality_audit.json').write_text(json.dumps(receipt, indent=2) + '\n')
    raise SystemExit(not result.wasSuccessful())
