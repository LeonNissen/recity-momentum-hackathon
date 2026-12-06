import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import rasterio

sys.path.insert(0, str(Path(__file__).resolve().parent / "hazards"))
import sponge  # noqa: E402


class SpongeTests(unittest.TestCase):
    def test_mixed_receiving_cell_offers_only_built_up_ground_after_reserve(self):
        # One quarter built-up, the rest grass/trees: the old whole-cell sizing
        # wrongly allocated storage facilities across the vegetation as well.
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            (root / "data/styles").mkdir(parents=True)
            polygon = [[[0, 1], [.001, 1], [.001, .999], [0, .999], [0, 1]]]
            feature = {"geometry": {"type": "Polygon", "coordinates": polygon},
                       "properties": {"kind": "new homes", "residents": 20}}
            (root / "data/styles/seattle-compact_sponge.geojson").write_text(json.dumps({"features": [feature]}))
            (root / "data/styles/seattle.json").write_text(json.dumps({"shared": {"receiving_classes": ["built-up"]},
                "styles": {"compact_sponge": {"green_reserve": .1}}}))
            agent = root / "agentic/runs/seattle-20261205-230256"
            agent.mkdir(parents=True)
            (agent / "state.json").write_text('{"projects": []}')
            plan = sponge.common.Grid({"population_today": np.array([[1.]]), "population_plan": np.array([[20.]])},
                                     rasterio.Affine(.001, 0, 0, 0, -.001, 1), [])
            land = SimpleNamespace(sources=[], onto=lambda p, band: np.array([[.25 if band == "land_cover:built-up" else 0.]]))
            with patch.object(sponge.common, "ROOT", root), patch.object(sponge.common, "read_grid", return_value=land):
                grid, ledger = sponge.prepare({"key": "seattle", "grid_100m_land": "fixture"}, plan)
            self.assertAlmostEqual(grid["street"][0, 0], .2 * .15 * .3 * .25 * .9)
            self.assertAlmostEqual(grid["court"][0, 0], .1 * .3 * .25 * .9)
            self.assertAlmostEqual(grid["infiltration_area"][0, 0], .3 * .25 * .9)
            self.assertEqual(ledger["receiving_allocation_basis"], "permitted built-up receiving ground after reserve")

    def test_saved_experiments_use_the_active_shown_plan(self):
        root = Path(__file__).resolve().parents[1]
        expected = hashlib.sha256((root / "data/styles/seattle-compact_sponge.geojson").read_bytes()).hexdigest()
        folder = root / "data/hazards/seattle"
        saved = json.loads((folder / "sponge_streets.json").read_text())
        self.assertEqual(saved["shown_plan_sha256"], expected,
                         "stale sponge streets: replay cloudburst baseline and sponge_streets.py --log on the active plan")
        for mode in ("control", "storage", "infiltration", "full"):
            with self.subTest(mode=mode):
                experiment = json.loads((folder / f"sponge_{mode}.json").read_text())
                self.assertEqual(experiment["retention"]["shown_plan_sha256"], expected)

    def test_dimensions_count_voids_and_limit_restored_area(self):
        np.testing.assert_allclose(sponge.dimensions("new homes", 10000), (90., 300., 0., .3))
        self.assertEqual(sponge.dimensions("wetland", 10000, 20000), (0., 0., 1500., 0.))
        self.assertEqual(sponge.dimensions("park", 10000, 0), (0., 0., 0., 0.))

    def test_capture_is_local_finite_and_conserves_water(self):
        depth = np.array([.4, .2, .1])
        stored = np.zeros(3)
        before = depth.sum()
        lost = sponge.capture(depth, stored, np.array([.1, 0., .3]), np.zeros(3), 30, floor=0)
        np.testing.assert_allclose(depth, [.3, .2, 0.])
        np.testing.assert_allclose(stored, [.1, 0., .1])
        self.assertAlmostEqual(depth.sum() + stored.sum() + lost, before)

    def test_infiltration_cannot_create_water_or_exceed_rate(self):
        depth, stored = np.array([.02, 0.]), np.array([.01, .01])
        before = depth.sum() + stored.sum()
        lost = sponge.capture(depth, stored, np.array([.1, .1]), np.array([.001, .001]), 20, floor=0)
        self.assertAlmostEqual(lost, .03)
        self.assertAlmostEqual(depth.sum() + stored.sum() + lost, before)
        self.assertTrue(np.all(depth >= 0) and np.all(stored >= 0))

    def test_full_storage_does_not_protect_surface_without_infiltration(self):
        depth, stored = np.array([.4]), np.array([.1])
        sponge.capture(depth, stored, np.array([.1]), np.zeros(1), 30)
        np.testing.assert_allclose(depth, [.4])
