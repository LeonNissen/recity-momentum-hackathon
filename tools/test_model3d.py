"""The parts of the 3D model prep that need no data and no Blender."""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent / "model3d"))
import prep  # noqa: E402
import shots  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from model3d import future_ring  # noqa: E402


class Model3dTest(unittest.TestCase):
    def test_densify_keeps_ends_and_shortens_segments(self):
        line = np.array([[0.0, 0.0], [1.0, 0.0]])
        out = prep.densify(line, 0.25)
        self.assertEqual(len(out), 5)
        np.testing.assert_allclose(out[0], line[0])
        np.testing.assert_allclose(out[-1], line[-1])

    def test_fill_nearest(self):
        a = np.array([[1.0, 0.0, 0.0, 4.0]])
        out = prep.fill_nearest(a, a == 0)
        np.testing.assert_allclose(out, [[1.0, 1.0, 4.0, 4.0]])

    def test_grid_samples_cell_centres(self):
        grid = prep.Grid(np.array([[1.0, 2.0], [3.0, 4.0]]), west=10.0, north=50.0, res=1.0)
        lon, lat = grid.lonlat()
        np.testing.assert_allclose(grid.sample(lon, lat), grid.a)

    def test_every_road_class_has_a_group(self):
        self.assertEqual(set(prep.ROAD_WIDTH), set(prep.ROAD_GROUP))

    def test_shots_name_known_looks(self):
        for name, shot in shots.SHOTS.items():
            self.assertIn(shot["look_name"], shots.LOOKS, name)
            self.assertGreaterEqual(len(shot["keys"]), 2, name)
        keys = {"sky", "sun_azimuth", "night", "edge_glow", "trails", "window_light", "exposure", "haze", "haze_colour", "sky_strength"}
        for name, look in shots.LOOKS.items():
            self.assertLessEqual(keys, set(look), name)

    def test_story_cut_reads_exposure_from_the_results_file(self):
        import tempfile

        import film
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "exposure.csv"
            path.write_text("city,design,hazard,residents_today,residents_after\n"
                            "seattle,compact_sponge,landslide,149575.2,6052.2\nseattle,other,landslide,1,1\nseattle,compact_sponge,hot_days,0,\n")
            exposed = film.exposure(path)
        self.assertEqual(exposed, {"landslide": (149575.2, 6052.2)})
        spec = film.story_clips({"redesign": {"residents_in_new_homes": 5, "cells_park": 1, "cells_wetland": 2}}, exposed)
        self.assertEqual([c["file"] for c in spec], ["story_morning.mp4", "story_turn.mp4", "story_wave.mp4", "story_rise.mp4", "story_slopes.mp4"])
        self.assertIn("149,575 today, 6,052 in the plan", spec[4]["sub"])
        self.assertIn("timing assumed", spec[2]["sub"])  # the label the flood wave must carry (#i111)
        self.assertNotIn("Residents", spec[2]["sub"])  # no flood row, no number

    def test_film_titles_carry_the_model_numbers(self):
        import film

        meta = {"buildings": {"footprints": 300606, "share_measured": 0.6719},
                "redesign": {"cells_new_homes": 2514, "residents_in_new_homes": 278125, "cells_park": 9091, "cells_wetland": 1399}}
        spec = film.clips(meta)
        self.assertEqual([c["file"] for c in spec], ["film_today.mp4", "film_flood.mp4", "film_plan.mp4"])
        self.assertIn("300,606 buildings", spec[0]["sub"])
        self.assertIn("67%", spec[0]["sub"])
        self.assertIn("2,514 cells of new homes for 278,125 residents, 10,490 cells of park and wetland", spec[2]["sub"])
        self.assertNotIn(",", film.escape("a, b").replace("\\,", ""))
        for c in spec:
            self.assertIn(c["file"].removesuffix(".mp4"), shots.SHOTS)


class RingCityTest(unittest.TestCase):
    def test_box_and_ribbon_are_closed_indexed_meshes(self):
        mesh = future_ring.Mesh()
        mesh.box(0, 0, 0, 3, 4, 2, 0.5, 0x808080)
        mesh.ribbon(np.array([[0.0, 0.0], [10.0, 0.0], [20.0, 5.0]]), np.array([5.0, 6.0, 7.0]), 4, 1, 0x808080)
        v, f = np.vstack(mesh.v), np.vstack(mesh.f)
        self.assertEqual(f.min(), 0)
        self.assertEqual(f.max(), len(v) - 1)
        self.assertEqual(len(np.vstack(mesh.c)), len(v))

    def test_runs_find_consecutive_true_values(self):
        flag = np.array([0, 1, 1, 0, 1, 0, 1, 1], bool)
        self.assertEqual(future_ring._runs(flag), [(1, 3), (4, 5), (6, 8)])

    def test_every_line_stop_is_a_plan_stop(self):
        import json

        root = Path(__file__).resolve().parents[1]
        features = json.loads((root / "data/siting/seattle-stops.geojson").read_text())["features"]
        stops = {f["id"]: f["geometry"]["coordinates"] for f in features}
        for name, chain in future_ring.LINES.items():
            route = future_ring._chain(chain, stops)
            self.assertGreaterEqual(len(route), 2, name)
            self.assertLessEqual(set(route), stops.keys(), name)
            self.assertTrue(all(a != b for a, b in zip(route, route[1:])), name)

    def test_line_uses_locations_after_stops_are_renumbered(self):
        stops = {"T01": future_ring.ANCHORS["T02"], "T02": future_ring.ANCHORS["T01"]}
        self.assertEqual(future_ring._chain("T01 T01 T02", stops), ["T02", "T01"])


if __name__ == "__main__":
    unittest.main()
