"""Tests of the exposure counter on a hand-made 2 x 2 city. No toolkit data needed."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from rasterio.transform import from_origin

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exposure  # noqa: E402

CELL = 0.001  # degrees
TRANSFORM = from_origin(10.0, 50.0, CELL, CELL)  # west, north


def square(col: float, row: float, size: float = 0.0002, **props) -> dict:
    """A square building whose middle sits in grid cell (row, col)."""
    x, y = 10.0 + (col + 0.5) * CELL, 50.0 - (row + 0.5) * CELL
    h = size / 2
    ring = [[x - h, y - h], [x + h, y - h], [x + h, y + h], [x - h, y + h], [x - h, y - h]]
    return {"type": "Feature", "id": f"b{col}{row}{len(props)}{size}", "geometry": {"type": "Polygon", "coordinates": [ring]},
            "properties": props}


def city(tmp: Path) -> dict:
    """Cells: [[A, B], [C, outside]]. A is fully in the flood zone, B half, C not; C has no landslide data."""
    nan = np.nan
    bands = {
        "population": np.array([[100.0, 60.0], [40.0, nan]]),
        "built_surface": np.array([[1000.0, 600.0], [400.0, nan]]),
        "flood_river:in_zone": np.array([[1.0, 0.5], [0.0, nan]]),
        "landslide:in_zone": np.array([[0.0, 0.0], [nan, nan]]),
    }
    buildings = tmp / "buildings.geojson"
    features = [square(0, 0, height_m=3.0), square(0, 0, 0.0002, height_m=9.0, num_floors=None),  # A: 1 and 3 storeys
                square(1, 0), square(1, 1)]  # one in B, one outside the boundary; C has no footprint
    buildings.write_text(json.dumps({"type": "FeatureCollection", "features": features}))
    return {"city": {"key": "toy", "name": "Toy"}, "bands": bands, "inside": ~np.isnan(bands["population"]),
            "transform": TRANSFORM, "shape": (2, 2), "sources": [], "building_paths": [buildings], "building_call_ids": [],
            "reference": {"call_id": "0" * 16, "hazards": {
                "flood_river": {"residents_in_zone": 130.0, "built_m2_in_zone": 1300.0},
                "landslide": {"residents_in_zone": 0.0, "built_m2_in_zone": 0.0}}}}


class Geometry(unittest.TestCase):
    def test_area_of_a_square(self):
        feature = square(0, 0, 0.001)
        lon, lat, area = exposure.footprint(feature["geometry"])
        expected = (0.001 * 111_320.0 * np.cos(np.radians(lat))) * (0.001 * 111_132.0)
        self.assertAlmostEqual(area, expected, delta=expected * 1e-6)
        self.assertAlmostEqual(lon, 10.0005)

    def test_multipolygon_and_hole(self):
        a, b = square(0, 0, 0.001)["geometry"]["coordinates"], square(1, 0, 0.0005)["geometry"]["coordinates"]
        one = exposure.footprint({"type": "Polygon", "coordinates": a})[2]
        two = exposure.footprint({"type": "Polygon", "coordinates": b})[2]
        both = exposure.footprint({"type": "MultiPolygon", "coordinates": [a, b]})
        self.assertAlmostEqual(both[2], one + two, delta=1e-6)
        self.assertAlmostEqual(both[0], 10.0005)  # the point lies on the larger part
        hole = square(0, 0, 0.0005)["geometry"]["coordinates"][0]
        self.assertAlmostEqual(exposure.footprint({"type": "Polygon", "coordinates": [a[0], hole]})[2], one - two, delta=1e-3)
        self.assertIsNone(exposure.footprint({"type": "Point", "coordinates": [10, 50]}))

    def test_cell_index(self):
        index = exposure.cell_index(np.array([10.0005, 10.0015, 10.0005, 9.9, 10.0005]),
                                    np.array([49.9995, 49.9995, 49.9985, 49.9995, 51.0]), TRANSFORM, (2, 2))
        self.assertEqual(index.tolist(), [0, 1, 2, -1, -1])

    def test_floors(self):
        self.assertEqual(exposure.floors({"num_floors": 4, "height_m": 3}), 4)
        self.assertEqual(exposure.floors({"height_m": 10}), 3)
        self.assertEqual(exposure.floors({}), 1)


class Counting(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.data = city(Path(self.tmp.name))

    def tearDown(self):
        self.tmp.cleanup()

    def test_today(self):
        result = exposure.run(self.data)
        flood = result["today"]["hazards"]["flood_river"]
        self.assertAlmostEqual(flood["residents"], 100 * 1.0 + 60 * 0.5)
        self.assertAlmostEqual(flood["built_m2"], 1000 + 300)
        self.assertAlmostEqual(flood["buildings"], 2 * 1.0 + 1 * 0.5)
        self.assertEqual(result["buildings"]["in_file"], 4)
        self.assertEqual(result["buildings"]["inside_boundary"], 3)
        self.assertAlmostEqual(result["buildings"]["residents_on_cells_without_footprint"], 40.0)
        slide = result["today"]["hazards"]["landslide"]
        self.assertEqual(slide["residents"], 0.0)
        self.assertAlmostEqual(slide["not_modelled"]["residents"], 40.0)  # no data is never "outside the zone"
        self.assertTrue(all(row["within"] for row in result["check"]))
        self.assertAlmostEqual(result["today"]["any_zone_low"]["residents"], 130.0)

    def test_residents_follow_floor_area(self):
        b = exposure.read_buildings(self.data["building_paths"])
        cells = exposure.cells_of_buildings(self.data, b)
        self.assertAlmostEqual(cells["residents"][0], 25.0)  # one storey of four in cell A
        self.assertAlmostEqual(cells["residents"][1], 75.0)
        self.assertAlmostEqual(cells["residents"][2], 60.0)
        self.assertEqual(cells["residents"][3], 0.0)  # outside the boundary
        self.assertAlmostEqual(cells["residents"].sum() + cells["residents_on_cells_without_footprint"], 200.0)

    def test_check_fails_outside_the_tolerance(self):
        self.data["reference"]["hazards"]["flood_river"]["residents_in_zone"] = 140.0
        rows = {(r["hazard"], r["what"]): r for r in exposure.run(self.data)["check"]}
        self.assertFalse(rows[("flood_river", "residents")]["within"])
        self.assertTrue(rows[("flood_river", "built_m2")]["within"])
        self.assertIsNone(rows[("flood_river", "residents")]["explained"])
        self.data["reference"]["hazards"]["flood_river"]["unmodelled_resident_share"] = 0.3
        rows = {(r["hazard"], r["what"]): r for r in exposure.run(self.data)["check"]}
        self.assertIn("not modelled for 30%", rows[("flood_river", "residents")]["explained"])
        self.assertIn("check_city: 140", exposure.markdown("Toy", exposure.run(self.data), self.data["reference"]))

    def test_design_grid(self):
        import rasterio

        plan = Path(self.tmp.name) / "plan.tif"
        values = np.array([[20.0, 60.0], [120.0, np.nan]], dtype="float32")  # 80 residents leave A for C
        with rasterio.open(plan, "w", driver="GTiff", height=2, width=2, count=1, dtype="float32", crs="EPSG:4326",
                           transform=TRANSFORM, nodata=np.nan) as dst:
            dst.write(values, 1)
            dst.set_band_description(1, "population_plan")
        design = exposure.run(self.data, design_grid=plan, per_new_building=40.0)["design"]
        flood = {line["hazard"]: line for line in design["lines"]}["flood_river"]
        self.assertAlmostEqual(flood["residents_after"], 20 + 30)
        self.assertAlmostEqual(flood["buildings_after"], 2 * 0.2 + 0.5)  # A keeps a fifth of its buildings
        self.assertAlmostEqual(flood["built_m2_after"], 1000 * 0.2 + 300)
        self.assertEqual(flood["verdict"], "down")
        self.assertTrue(design["everyone_stays"]["holds"])
        self.assertAlmostEqual(design["after"]["total"]["buildings"], 0.4 + 1 + 80 / 40.0)
        self.assertAlmostEqual(design["after"]["total"]["built_m2"], 200 + 600 + 400 + 80 * 10.0)
        self.assertAlmostEqual(design["moved"], 80.0)
        self.assertEqual(design["rows_up"], [])
        self.assertEqual(design["city_wide_rows_up"], [])

    def test_a_city_wide_row_that_rises_is_listed_apart(self):
        # #i72: shaking holds every cell of the city, so no move can lower it. The plan of test_design_grid adds
        # buildings in total (8 new against 1.6 lost): the shaking row goes up without breaking the brief's test.
        import rasterio

        bands = self.data["bands"]
        bands["quake_pga:in_zone"] = np.where(np.isnan(bands["population"]), np.nan, 1.0)
        plan = Path(self.tmp.name) / "plan.tif"
        values = np.array([[20.0, 60.0], [120.0, np.nan]], dtype="float32")
        with rasterio.open(plan, "w", driver="GTiff", height=2, width=2, count=1, dtype="float32", crs="EPSG:4326",
                           transform=TRANSFORM, nodata=np.nan) as dst:
            dst.write(values, 1)
            dst.set_band_description(1, "population_plan")
        design = exposure.run(self.data, design_grid=plan, per_new_building=10.0)["design"]
        self.assertEqual(design["rows_up"], [])
        self.assertEqual(design["city_wide_rows_up"], ["quake_pga"])

    def test_design_geojson_round_trip_and_a_bad_design(self):
        today = Path(self.tmp.name) / "today.geojson"
        self.assertEqual(exposure.write_buildings(self.data, today), 4)  # 3 buildings and 1 placeholder for cell C
        same = exposure.run(self.data, design_geojson=today)["design"]
        self.assertEqual(same["placeholders"], 1)
        for line in same["lines"]:
            self.assertAlmostEqual(line["residents_after"], line["residents_today"], places=2)
            self.assertAlmostEqual(line["buildings_after"], line["buildings_today"], places=6)
            self.assertIn(line["verdict"], ("unchanged", "empty today"))
        self.assertTrue(same["everyone_stays"]["holds"])

        collection = json.loads(today.read_text())
        mover = next(f for f in collection["features"] if f["properties"].get("placeholder"))
        mover["properties"] = {"residents": mover["properties"]["residents"] + 5}  # now a building, 5 people too many
        mover["geometry"] = square(0, 0)["geometry"]  # and it stands in the flood zone
        worse = Path(self.tmp.name) / "worse.geojson"
        worse.write_text(json.dumps(collection))
        design = exposure.run(self.data, design_geojson=worse)["design"]
        self.assertEqual(design["rows_up"], ["flood_river"])
        self.assertFalse(design["everyone_stays"]["holds"])

    def test_verdicts(self):
        def line(r0, r1, b0, b1):
            return {"residents_today": r0, "residents_after": r1, "buildings_today": b0, "buildings_after": b1}

        self.assertEqual(exposure.verdict(line(100, 50, 10, 5)), "down")
        self.assertEqual(exposure.verdict(line(100, 50, 10, 11)), "up")
        self.assertEqual(exposure.verdict(line(100, 100, 10, 5)), "partly down")
        self.assertEqual(exposure.verdict(line(100, 100, 10, 10)), "unchanged")
        self.assertEqual(exposure.verdict(line(0, 0, 0, 0)), "empty today")
        self.assertEqual(exposure.verdict(line(100, 50, None, None)), "down")

    def test_csv_rows_and_markdown(self):
        result = exposure.run(self.data)
        rows = exposure.csv_rows("toy", None, result, self.data)
        self.assertEqual(set(rows[0]), set(exposure.CSV_FIELDS))
        self.assertEqual(rows[0]["check_city_residents_today"], 130.0)
        self.assertIn("River flood", exposure.markdown("Toy", result, self.data["reference"]))


class RealFiles(unittest.TestCase):
    """Today's count of a logged city against its logged check_city answer."""

    def test_miami_agrees_with_check_city(self):
        root = exposure.citybench.repo_root()
        data = exposure.load("miami", root)
        result = exposure.run(data)
        self.assertEqual(len(result["check"]), 14)
        self.assertTrue(all(row["within"] for row in result["check"]))
        self.assertIsNone(result["buildings"])  # no whole-city footprints logged for Miami
        self.assertIsNone(result["today"]["hazards"]["flood_coast"]["buildings"])

    def test_unknown_city(self):
        with self.assertRaises(SystemExit):
            exposure.load("atlantis", exposure.citybench.repo_root())


if __name__ == "__main__":
    unittest.main()
