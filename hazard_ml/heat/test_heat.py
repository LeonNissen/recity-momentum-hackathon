import json
from pathlib import Path
import tempfile
import unittest

from prepare import spatial_group
from train import run_trial


class HeatIsolationTests(unittest.TestCase):
    def test_grid_split_is_fixed_and_boundary_has_exclusion_buffer(self):
        group, split, inside = spatial_group(-122.45, 47.45)
        self.assertFalse(inside)
        self.assertEqual((group, split, inside), spatial_group(-122.45, 47.45))
        self.assertIn(split, ('train', 'val', 'test'))

    def test_trial_refuses_test_or_shared_group_before_fitting(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            p = root / 'data.json'
            p.write_text(json.dumps({'rows': [{'split': 'test'}]}))
            with self.assertRaisesRegex(ValueError, 'test data'):
                run_trial(p, 7, 0, root / 'out')
            p.write_text(json.dumps({'rows': [{'split': 'train', 'group': 'same'},
                                               {'split': 'val', 'group': 'same'}]}))
            with self.assertRaisesRegex(ValueError, 'group leakage'):
                run_trial(p, 7, 0, root / 'out')


if __name__ == '__main__':
    unittest.main()
