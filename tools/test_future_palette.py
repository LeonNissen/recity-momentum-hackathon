"""Finish selection, shared material pipeline and actual facade depth contracts."""

import copy
import json
import struct
import sys
import tempfile
import unittest
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image
from shapely import Polygon

sys.path.insert(0, str(Path(__file__).parent))
from model3d import future_palette as palette  # noqa: E402
from model3d.future_architecture import Meshes, massing, render  # noqa: E402
from model3d.future_glb import CityFile  # noqa: E402
from model3d.future_materials import maps as base_maps  # noqa: E402


class DistrictFinishes(unittest.TestCase):
    def test_render_audits_final_positions_after_an_external_spatial_refit(self):
        p = Polygon([(0, 0), (40, 0), (40, 20), (0, 20)])
        buildings = [(massing(p, 24, "Mixed-use podium"), 0, 24, "Mixed-use podium", 1)]
        before = palette.audit(buildings)
        moved = Polygon([(5000, 0), (5040, 0), (5040, 20), (5000, 20)])
        buildings[0] = (massing(moved, 24, "Mixed-use podium"), 0, 24, "Mixed-use podium", 1)
        actual = render(buildings, lambda x, y: 0 * x, lambda *args, **kwargs: None)
        self.assertEqual(actual, palette.audit(buildings))
        self.assertNotEqual(set(actual["districts"]), set(before["districts"]))

    def test_all_families_and_treatments_are_used_deterministically_without_mutating_input(self):
        buildings = []
        for i in range(1200):
            x, y = (i % 40) * 170, (i // 40) * 170
            p = Polygon([(x, y), (x + 30, y), (x + 30, y + 20), (x, y + 20)])
            buildings.append((massing(p, 24, "Mixed-use podium"), 0, 24, "Mixed-use podium", i))
        original = copy.deepcopy(buildings)
        audit = palette.audit(buildings)
        self.assertEqual(audit, palette.audit(buildings))
        self.assertEqual(buildings, original)
        self.assertEqual(audit["buildings"], 1200)
        self.assertEqual(len(audit["families"]), 7)
        self.assertEqual(audit["treatmentCount"], 21)
        self.assertEqual(sum(audit["families"].values()), 1200)
        self.assertAlmostEqual(sum(audit["shares"].values()), 1, places=5)
        self.assertGreater(len(audit["districts"]), 8)
        # Different district themes produce visibly different distributions.
        proportions = [max(v.values()) / sum(v.values()) for v in audit["districts"].values() if sum(v.values()) > 20]
        self.assertGreater(max(proportions), 0.4)

    def test_every_finish_embeds_shared_roughness_and_normal_maps_and_finite_uvs(self):
        with tempfile.TemporaryDirectory() as tmp:
            model = CityFile()
            for name, source, _ in palette.FINISHES:
                albedo, orm, normal = palette.material_maps("2080 " + name)
                self.assertEqual((orm, normal), base_maps(source)[1:])
                self.assertEqual(Image.open(BytesIO(albedo)).size, (512, 512))
                model.emit("plan", "Rebuilt palette " + name, [[0, 0, 0], [3, 0, 0], [3, 0, 6]],
                           [[0, 1, 2]], 0xF0E0D0, uv=np.array([[0, 0], [1, 0], [1, 1]]))
            path = Path(tmp) / "facades.glb"
            model.save(path, {"planId": "palette-test"})
            payload = path.read_bytes()
            size = struct.unpack_from("<I", payload, 12)[0]
            doc = json.loads(payload[20:20 + size])
            materials = doc["materials"][1:]
            self.assertEqual(len(materials), 7)
            self.assertEqual(len(doc["images"]), 21)
            for material in materials:
                self.assertIn("normalTexture", material)
                self.assertIn("metallicRoughnessTexture", material["pbrMetallicRoughness"])

    def test_balconies_have_parallax_and_stay_below_actual_tier_top(self):
        p = Polygon([(0, 0), (40, 0), (40, 20), (0, 20)])
        tiers = massing(p, 24, "Mixed-use podium")
        finish = palette.finish_for(p, "Mixed-use podium", 1)
        finish["treatment"] = 1
        mesh = Meshes()
        palette.facade(mesh, tiers, 2, 24, "Mixed-use podium", 1, finish, "browser")
        self.assertIn("Rebuilt reveals", mesh.layers)
        self.assertIn("Rebuilt shopfronts", mesh.layers)
        vertices = np.concatenate([batch[0] for batches in mesh.layers.values() for batch in batches])
        self.assertTrue(np.isfinite(vertices).all())
        self.assertGreater(np.max(np.abs(vertices[:, 1] - 10)), 10.8)
        self.assertLessEqual(vertices[:, 2].max(), 26.13)
        # Keep the browser decoration bounded even on a very large parcel.
        self.assertLess(len(vertices), 450)
        # Occupied surfaces remain solely the original architecture's domain.
        self.assertTrue(all(name.startswith("Rebuilt ") for name in mesh.layers))


if __name__ == "__main__":
    unittest.main()
