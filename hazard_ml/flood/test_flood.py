import importlib.util
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import torch

SPEC = importlib.util.spec_from_file_location('flood_train', Path(__file__).with_name('train.py'))
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class FloodTests(unittest.TestCase):
    def test_invalid_labels_never_count_as_water_or_dry(self):
        score = MODULE.metrics(np.array([-1, 0, 1, 1]), np.array([True, True, True, False]))
        self.assertEqual(score['valid_pixels'], 3)
        self.assertEqual((score['tp'], score['fp'], score['fn'], score['tn']), (1, 1, 1, 0))
        self.assertAlmostEqual(score['water_iou'], 1 / 3)

    def test_no_positive_prediction_reports_no_precision(self):
        score = MODULE.metrics(np.array([0, 1]), np.array([False, False]))
        self.assertIsNone(score['precision'])
        self.assertEqual(score['recall'], 0)

    def test_masked_loss_ignores_invalid_logit(self):
        y = torch.tensor([[-1, 1]])
        self.assertEqual(float(MODULE.masked_loss(torch.tensor([[-90., 2.]]), y)),
                         float(MODULE.masked_loss(torch.tensor([[90., 2.]]), y)))

    def test_rejects_shared_event_before_images_open(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = {'samples': [{'id': 'a', 'event': 'Bolivia', 'split': 'train'},
                                    {'id': 'b', 'event': 'Bolivia', 'split': 'test'},
                                    {'id': 'c', 'event': 'India', 'split': 'val'}]}
            path = root / 'manifest.json'
            path.write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError, 'isolation'):
                MODULE.manifest_at(root, MODULE.sha(path))

    def test_two_channel_model_preserves_pixel_dimensions(self):
        torch.set_num_threads(2)
        model = MODULE.make_model('scratch').eval()
        with torch.no_grad():
            result = model(torch.zeros(1, 2, 64, 64))
        self.assertEqual(tuple(result.shape), (1, 1, 64, 64))
        self.assertTrue(torch.isfinite(result).all())

    def test_modal_import_at_remote_root_needs_no_local_parent_directory(self):
        app = SimpleNamespace(function=lambda **kwargs: lambda function: function,
                              local_entrypoint=lambda: lambda function: function)
        fake = SimpleNamespace(App=lambda name: app, is_local=lambda: False,
                               Volume=SimpleNamespace(from_name=lambda *args, **kwargs: None),
                               Image=SimpleNamespace(debian_slim=lambda **kwargs: None))
        source = Path(__file__).with_name('modal_job.py').read_text()
        with patch.dict('sys.modules', {'modal': fake}):
            namespace = {'__file__': '/root/modal_job.py', '__name__': 'remote_test'}
            exec(compile(source, '/root/modal_job.py', 'exec'), namespace)
        self.assertIn('trial', namespace)

    def test_final_marker_survives_failure_and_blocks_second_test_access(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            checkpoint = root / 'model.pt'
            checkpoint.write_bytes(b'fixed-checkpoint')
            selection = root / 'selection.json'
            selection.write_text(json.dumps({'frozen': True, 'checkpoint_sha256': MODULE.sha(checkpoint),
                                             'manifest_sha256': 'dataset'}))
            def fail_before_images(*args):
                self.assertTrue((root / 'final-started.json').exists())
                raise RuntimeError('image access failed')
            with patch.object(MODULE, 'manifest_at', return_value={'samples': []}), \
                    patch.object(MODULE, 'load_arrays', side_effect=fail_before_images) as access:
                with self.assertRaisesRegex(RuntimeError, 'image access failed'):
                    MODULE.final(root, root / 'final', selection, checkpoint)
                with self.assertRaises(FileExistsError):
                    MODULE.final(root, root / 'final', selection, checkpoint)
                self.assertEqual(access.call_count, 1)

    def test_freeze_rejects_smoke_and_wrong_validation_identity(self):
        for failure in ('smoke', 'wrong_id'):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                identities = {f'India_{i}' for i in range(68)}
                for model in MODULE.MODELS:
                    for seed in (0, 1):
                        folder = root / f'{model}-seed{seed}'
                        folder.mkdir()
                        report = {'setup': {'pretraining': model, 'seed': seed, 'manifest_sha256': 'dataset',
                                            'smoke': failure == 'smoke' and model == 'scratch' and seed == 0,
                                            'test_chips_opened': 0, 'validation_chips': 68},
                                  'validation_chips': [{'id': name} for name in identities]}
                        if failure == 'wrong_id' and model == 'scratch' and seed == 0:
                            report['validation_chips'][0]['id'] = 'India_not_in_manifest'
                        (folder / 'validation.json').write_text(json.dumps(report))
                with self.assertRaises(ValueError):
                    MODULE.freeze(root, 'dataset', root / 'selection.json', identities)


if __name__ == '__main__':
    unittest.main()
