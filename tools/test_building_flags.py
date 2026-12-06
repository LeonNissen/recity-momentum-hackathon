"""Tests of the per-building exposure (#i48) on a hand-made grid. Run: uv run python -m unittest tools/test_building_flags.py"""

import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import rasterio

sys.path.insert(0, str(Path(__file__).resolve().parent))
import building_flags  # noqa: E402

CELL = 0.0001  # degrees; the grid starts at lon 0, lat 1 and runs east and south
TRANSFORM = rasterio.Affine(CELL, 0.0, 0.0, 0.0, -CELL, 1.0)


def square(col: float, row: float, size: float) -> dict:
    """A square footprint whose corner sits at (col, row) in cells, `size` cells wide."""
    west, north = col * CELL, 1.0 - row * CELL
    east, south = west + size * CELL, north - size * CELL
    return {"type": "Polygon", "coordinates": [[[west, north], [east, north], [east, south], [west, south], [west, north]]]}


class FootprintCells(unittest.TestCase):
    def setUp(self):
        self.zone = np.zeros((10, 10), bool)
        self.zone[:, :2] = True  # the two western columns are in the zone

    def count(self, squares):
        geometries = [square(*s) for s in squares]
        return building_flags.footprint_cells(geometries, {"flood": self.zone}, TRANSFORM)

    def test_touch_and_majority_differ_on_the_edge(self):
        # cols 1.1 to 4.9: touches columns 1 to 4, one of four in the zone; cols 6.1 to 7.9: outside
        drawn = self.count([(1.1, 1.1, 3.8), (6.1, 1.1, 1.8), (0.1, 5.1, 1.8)])
        touch, majority = building_flags.flags(drawn["cells"], drawn["in_zone"]["flood"])
        self.assertEqual(touch.tolist(), [True, False, True])
        self.assertEqual(majority.tolist(), [False, False, True])
        self.assertEqual(drawn["cells"].tolist(), [16, 4, 4])
        self.assertEqual(drawn["in_zone"]["flood"].tolist(), [4, 0, 4])

    def test_a_footprint_smaller_than_a_cell_still_gets_its_cell(self):
        drawn = self.count([(0.4, 0.4, 0.2)])
        self.assertEqual(drawn["cells"].tolist(), [1])
        self.assertEqual(drawn["in_zone"]["flood"].tolist(), [1])

    def test_two_footprints_on_one_cell_both_count_it(self):
        drawn = self.count([(0.2, 0.2, 0.6), (0.1, 0.1, 0.8)])
        self.assertEqual(drawn["cells"].tolist(), [1, 1])
        self.assertEqual(drawn["in_zone"]["flood"].tolist(), [1, 1])

    def test_a_footprint_off_the_grid_is_in_no_zone(self):
        drawn = self.count([(20.1, 20.1, 1.0)])
        touch, majority = building_flags.flags(drawn["cells"], drawn["in_zone"]["flood"])
        self.assertEqual((touch.tolist(), majority.tolist()), ([False], [False]))


class Mosaic(unittest.TestCase):
    def test_two_strips_with_one_shared_row_make_one_grid(self):
        with tempfile.TemporaryDirectory() as folder:
            paths = []
            for name, top_row, values in (("north", 0, [[1, 0], [0, 0], [np.nan, 1]]), ("south", 2, [[np.nan, 1], [0, 1]])):
                path = Path(folder) / f"{name}.tif"
                transform = rasterio.Affine(CELL, 0.0, 0.0, 0.0, -CELL, 1.0 - top_row * CELL)
                data = np.array(values, "float32")
                with rasterio.open(path, "w", driver="GTiff", height=data.shape[0], width=2, count=1, dtype="float32",
                                   crs="EPSG:4326", transform=transform, nodata=np.nan) as dst:
                    dst.write(data, 1)
                    dst.set_band_description(1, "flood:in_zone")
                paths.append(path)
            zones, transform = building_flags.mosaic(paths, {"flood": "flood:in_zone"})
        self.assertEqual(zones["flood"].astype(int).tolist(), [[1, 0], [0, 0], [0, 1], [0, 1]])  # unknown counts as outside
        self.assertAlmostEqual(transform.f, 1.0)
        self.assertAlmostEqual(transform.c, 0.0)


if __name__ == "__main__":
    unittest.main()
