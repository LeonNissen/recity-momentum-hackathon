"""Rendered frontage must remain connected beyond the finite terrain raster."""

from functools import partial
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import shapely as g

sys.path.insert(0, str(Path(__file__).parent))
from model3d.check_spatial import access, layers, projected  # noqa: E402
from model3d.future_glb import CityFile  # noqa: E402
from model3d.future_landscape import Drape  # noqa: E402
from model3d.future_space import Mesh  # noqa: E402
from model3d.future_spatial import draw_paths  # noqa: E402


class Flat:
    coeff = np.eye(2) / 5

    @staticmethod
    def terms(x, y):
        return np.column_stack([y, x])


class EdgePaths(unittest.TestCase):
    def test_context_street_frontage_survives_dem_clipping(self):
        x, y = np.meshgrid(np.arange(0, 11, 5.0), np.arange(0, 11, 5.0))
        drape = Drape(dict(xy=np.stack([x, y], axis=2), z=np.zeros_like(x)), Flat())
        path = g.box(9, 4, 15, 6)
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            for preserve in [False, True]:
                city, mesh = CityFile(), Mesh()
                self.addCleanup(city.data.close)
                mesh.flat("Homes", g.box(7, 4, 9, 6), 2, 0x999999)
                mesh.flush(partial(city.emit, "plan"))
                mesh.flat("Streets", g.box(14, 3, 16, 7), 0, 0x999999)
                mesh.flush(partial(city.emit, "shared"))
                if preserve:
                    self.assertEqual(draw_paths(drape, mesh, [path]), 1)
                else:
                    drape.draw(mesh, [path], "Paths", 0.14, 0xE6CC9D)
                mesh.flush(partial(city.emit, "plan"))
                city.save(folder / "seattle-2080.glb", dict(planId="synthetic"))
                city.data.close()
                (folder / "seattle-plan.json").write_text("{}")
                if preserve:
                    access(folder)
                    rendered = g.union_all(np.concatenate([
                        p for layer, batches in layers(folder, "plan") if layer == "Paths"
                        for p in projected(batches)
                    ]))
                    expected = g.Polygon(np.asarray(path.exterior.coords) * [1, -1])
                    self.assertLess(rendered.symmetric_difference(expected).area, 1e-6)
                else:
                    with self.assertRaisesRegex(ValueError, "walk components lack a street"):
                        access(folder)


if __name__ == "__main__":
    unittest.main()
