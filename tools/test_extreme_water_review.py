"""Gallery membership and asset boundaries, independent of model quality."""

import json
from pathlib import Path
import tempfile
import unittest

from build_extreme_water_review import export_extreme_water


class ExtremeWaterExport(unittest.TestCase):
    def fixture(self, folder):
        data = {'protocol_sha256': 'frozen', 'datasets': [{'id': 'fixed', 'reports': [
            {'model': 'fixed_model', 'horizon_hours': 6, 'threshold_name': 'minor', 'policy': 'median',
             'evaluation': {'events': [{'id': 'event1'}]}}], 'event_plots': [
            {'id': 'event1', 'horizon_hours': 6, 'threshold_name': 'minor', 'image': 'plot.svg'}]}]}
        (folder / 'plot.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg"/>')
        source = folder / 'data.json'
        source.write_text(json.dumps(data))
        return source, data

    def test_exports_complete_event_gallery(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            source, data = self.fixture(root)
            self.assertEqual(export_extreme_water(source, root / 'out'), 1)
            self.assertEqual(json.loads((root / 'out/data.json').read_text()), data)
            self.assertEqual((root / 'out/plot.svg').read_bytes(), (root / 'plot.svg').read_bytes())

    def test_missing_event_is_rejected(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            source, data = self.fixture(root)
            data['datasets'][0]['event_plots'] = []
            source.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, 'every reference event'):
                export_extreme_water(source, root / 'out')

    def test_source_asset_cannot_escape_review_folder(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            nested = root / 'review'
            nested.mkdir()
            source, data = self.fixture(nested)
            (root / 'outside.svg').write_text('outside review')
            data['datasets'][0]['event_plots'][0]['image'] = '../outside.svg'
            source.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, 'escapes'):
                export_extreme_water(source, root / 'out')


if __name__ == '__main__':
    unittest.main()
