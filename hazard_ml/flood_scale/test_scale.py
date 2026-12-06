import importlib.util
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import torch

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location('larger_radar', HERE / 'train.py')
scale = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(scale)
SPEC = importlib.util.spec_from_file_location('fresh_radar', HERE / 'fresh_prepare.py')
fresh = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fresh)


class ScaleTests(unittest.TestCase):
    def test_fresh_sampling_is_metadata_only_later_than_original_sources(self):
        protocol = json.loads((HERE / 'protocol.json').read_text())
        rows = protocol['fresh_dataset']['tiles']
        self.assertEqual(len(rows), 233)
        self.assertEqual(len({r['tile_id'] for r in rows}), 233)
        self.assertEqual(len({r['ems_code'] for r in rows}), 15)
        self.assertTrue(all(r['sentinel_date'] >= '2021' for r in rows))

    def test_geometry_exclusion_uses_area_intersection(self):
        self.assertTrue(fresh.overlaps((0, 0, 2, 2), (1, 1, 3, 3)))
        self.assertFalse(fresh.overlaps((0, 0, 1, 1), (1, 1, 2, 2)))
        self.assertFalse(fresh.overlaps((0, 0, 1, 1), (2, 2, 3, 3)))

    def test_architectures_are_larger_and_preserve_native_tile_size(self):
        torch.set_num_threads(2)
        for name in scale.MODELS:
            model = scale.make_model(name, pretrained=False).eval()
            self.assertGreater(sum(p.numel() for p in model.parameters()), 26_000_000)
            with torch.no_grad():
                output = model(torch.zeros(1, 2, 128, 128))
            self.assertEqual(tuple(output.shape), (1, 1, 128, 128))
            self.assertTrue(torch.isfinite(output).all())

    def test_remote_modal_import_does_not_derive_local_repository_root(self):
        app = SimpleNamespace(function=lambda **kwargs: lambda f: f, local_entrypoint=lambda: lambda f: f)
        fake = SimpleNamespace(App=lambda name: app, is_local=lambda: False,
                               Volume=SimpleNamespace(from_name=lambda *a, **k: None),
                               Image=SimpleNamespace(debian_slim=lambda **k: SimpleNamespace(apt_install=lambda *a: None)))
        with patch.dict('sys.modules', {'modal': fake}):
            namespace = {'__file__': '/root/modal_job.py', '__name__': 'remote_test'}
            exec(compile((HERE / 'modal_job.py').read_text(), '/root/modal_job.py', 'exec'), namespace)
        self.assertIn('prepare_fresh', namespace)

    def test_freeze_requires_all_four_trials_before_accessing_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(ValueError, 'All four'):
                scale.freeze(root, root / 'selection.json', root / 'protocol.json', root / 'old.json', root / 'fresh.json')

    def test_fresh_final_once_marker_precedes_first_new_array_access(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'manifest.json').write_text(json.dumps({'samples': []}))
            protocol = root / 'protocol.json'
            protocol.write_text('{}')
            checkpoint, baseline = root / 'new.pt', root / 'old.pt'
            checkpoint.write_bytes(b'new')
            baseline.write_bytes(b'old')
            selection = root / 'selection.json'
            selection.write_text(json.dumps({'frozen': True, 'protocol_sha256': scale.base.sha(protocol),
                                             'checkpoint_sha256': scale.base.sha(checkpoint),
                                             'baseline_checkpoint_sha256': scale.base.sha(baseline),
                                             'fresh_manifest_sha256': scale.base.sha(root / 'manifest.json')}))
            def fail(*args):
                self.assertTrue((root / 'fresh-final-started.json').exists())
                raise RuntimeError('Before reading fresh arrays')
            with patch.object(scale.base, 'load_arrays', side_effect=fail) as access:
                with self.assertRaisesRegex(RuntimeError, 'fresh arrays'):
                    scale.final(root, root / 'final', selection, checkpoint, baseline, protocol)
                with self.assertRaises(FileExistsError):
                    scale.final(root, root / 'final', selection, checkpoint, baseline, protocol)
                self.assertEqual(access.call_count, 1)


if __name__ == '__main__':
    unittest.main()
