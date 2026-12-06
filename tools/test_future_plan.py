"""Integration checks on Seattle's actual solver grid and the browser/Blender export contract."""

import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from model3d.future_glb import CityFile  # noqa: E402
from model3d.future_plan import ROOT, check_footprints, read_plan  # noqa: E402
from model3d.prep import Projector  # noqa: E402


class FuturePlan(unittest.TestCase):
    def test_whole_grid_includes_origins_and_preserves_heritage(self):
        cells, changed, summary, _ = read_plan(Projector(32610, -122.342, 47.6076))
        metadata = json.loads((ROOT / "data/shapes/seattle-compact_sponge.geojson").read_text())["metadata"]
        self.assertEqual(len(cells), metadata["cells_in_city"])
        self.assertTrue(summary["emptyHazardZones"])
        rules = json.loads((ROOT / "data/styles/seattle.json").read_text())["styles"]["compact_sponge"]
        self.assertEqual(summary["excludeGrassland"], rules.get("exclude_grassland", False))
        land = json.loads((ROOT / "data/landcarbon/seattle.json").read_text())["styles"]["compact_sponge"]
        self.assertEqual(land["biomass"]["open_ground_built_on_ha"], 0.)
        self.assertFalse(any(c["grassland"] and c["kind"] == "new homes" for c in changed))
        self.assertEqual(len({c["id"] for c in cells}), len(cells))
        self.assertEqual(sum(c["held"] for c in cells), summary["held"])
        self.assertGreater(summary["held"], 0)
        self.assertFalse(any(c["held"] for c in changed))
        self.assertAlmostEqual(sum(c["after"] for c in cells), metadata["residents"], delta=0.01)
        leaving = sum(max(0, round(c["before"], 3) - c["after"]) for c in cells)
        self.assertAlmostEqual(leaving, summary["moved"], delta=1)
        restored = [c for c in changed if c["measure"]]
        self.assertTrue(all(c["after"] < c["before"] for c in restored))
        self.assertLess(sum(c["after"] > 0 for c in restored), 0.01 * len(restored))
        self.assertGreater(summary["housed"], summary["moved"])

    def test_missing_or_missized_housing_fails(self):
        target = [dict(id="r1c2", kind="new homes", built=800)]
        for wrong in [{}, {"r1c2": 750}, {"r1c2": 800, "extra": 1}]:
            with self.assertRaises(ValueError):
                check_footprints(target, wrong)

    def test_glb_preserves_phase_and_rotates_north_to_negative_z(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "city.glb"
            model = CityFile()
            model.emit("plan", "Homes", [[0, 0, 1], [2, 0, 2], [2, 5, 3]], np.array([[0, 1, 2]]), 0xFFCC88)
            model.save(path, {"planId": "test"})
            blob = path.read_bytes()
            magic, version, size, length = struct.unpack_from("<4sIII", blob)
            self.assertEqual((magic, version, size), (b"glTF", 2, len(blob)))
            doc = json.loads(blob[20 : 20 + length])
            self.assertEqual(doc["nodes"][0]["extras"]["phase"], "plan")
            pos = doc["accessors"][doc["meshes"][0]["primitives"][0]["attributes"]["POSITION"]]
            self.assertEqual(pos["min"], [0, 1, -5])
            self.assertEqual(pos["max"], [2, 3, 0])
