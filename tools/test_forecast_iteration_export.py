import json
from pathlib import Path
import tempfile
import unittest

from build_extreme_water_review import export_iteration


class ForecastIterationExportTests(unittest.TestCase):
    def test_real_frozen_export_retains_all_90_comparisons_and_chain(self):
        source = Path(__file__).resolve().parents[1] / 'hazard_ml/extreme_water/iteration_results'
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / 'iteration.json'
            self.assertEqual(export_iteration(source, target), 90)
            result = json.loads(target.read_text())
            self.assertEqual(len(result['reports']), 90)
            self.assertEqual(len(result['source_sha256']), 6)
            rows = [row for row in result['reports'] if row['horizon_hours'] == 6 and row['threshold_name'] == 'minor' and row['policy'] == 'development_q90']
            tree = next(row for row in rows if row['model'] == 'lightgbm_weather')
            self.assertEqual(tree['evaluation']['event']['advance_warned_complete_events'], 8)
            self.assertEqual(tree['evaluation']['point']['fp'], 19)


if __name__ == '__main__':
    unittest.main()
