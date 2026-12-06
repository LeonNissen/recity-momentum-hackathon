import hashlib
import json
import unittest

import numpy as np

import phasing


class PhasingTests(unittest.TestCase):
    def test_saved_phases_use_the_active_shown_plan(self):
        source = phasing.ROOT / "data/styles/seattle-compact_sponge.geojson"
        saved = json.loads((phasing.ROOT / "data/phasing/seattle.json").read_text())
        self.assertEqual(saved["shown_plan"], str(source.relative_to(phasing.ROOT)))
        self.assertEqual(saved["shown_plan_sha256"], hashlib.sha256(source.read_bytes()).hexdigest(),
                         "stale phasing: replay tools/phasing.py on the active plan")

    def test_risk_first_conservation_and_exact_end(self):
        today = np.array([100., 100., 50., 0.])
        plan = np.array([0., 0., 50., 200.])
        shares = {h: np.zeros(4) for h in phasing.HAZARDS}
        shares["flood_river"] = np.array([1., 0.1, 0., 0.])
        rows, order = phasing.stage(today, plan, shares, np.array([2, 1, 3, 4]), [(2026, 0), (2036, .25), (2080, 1)])
        self.assertEqual([s["district"] for s in order], [2, 1])
        self.assertEqual(rows[1]["flood_river"], 60.)
        self.assertTrue(all(r["residents_city"] == 250 for r in rows))
        self.assertEqual(rows[-1]["flood_river"], 0)

    def test_refuse_lost_residents(self):
        with self.assertRaises(ValueError):
            phasing.stage(np.array([100.]), np.array([0.]), {}, np.array([1]))

    def test_no_moves(self):
        today = np.array([10.])
        shares = {h: np.ones(1) for h in phasing.HAZARDS}
        rows, order = phasing.stage(today, today, shares, np.array([1]))
        self.assertEqual(order, [])
        self.assertEqual(rows[-1]["flood_river"], 10)
