"""Check site geometry, modelling boundaries and source joins against the Seattle exports."""

import json
import math
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent))
from model3d.future_sites import ROOT, read_sites  # noqa: E402
from model3d.prep import Projector  # noqa: E402


class FutureSites(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.project = Projector(32610, -122.342, 47.6076)
        cls.sites = read_sites(cls.project)
        cls.by_id = {s["id"]: s for s in cls.sites}

    def test_records_are_portable_and_point_coordinates_are_projected(self):
        self.assertEqual(json.loads(json.dumps(self.sites, allow_nan=False)), self.sites)
        self.assertEqual(len(self.by_id), len(self.sites))
        self.assertTrue({"shelter", "stop", "grid", "flair"} <= {s["kind"] for s in self.sites})
        for kind, path in (("shelter", "data/siting/seattle-shelters.geojson"),
                           ("stop", "data/siting/seattle-stops.geojson"),
                           ("dock", "response_agent/results/seattle/quake_docks.geojson"),
                           ("slope", "response_agent/results/seattle/slopes.geojson")):
            group = [s for s in self.sites if s["kind"] == kind]
            features = json.loads((ROOT / path).read_text())["features"]
            self.assertEqual({s["id"] for s in group}, {f["id"] for f in features})
        for site in self.sites:
            self.assertTrue(site["name"] and site["details"])
            self.assertTrue((ROOT / site["source"]).is_file())
            if "x" in site:
                x, y = self.project(site["lon"], site["lat"])
                self.assertEqual((site["x"], site["y"]), (x, y))

    def test_hash_inputs_include_settings_and_joins(self):
        sources = {"other-input"}
        self.assertEqual(read_sites(self.project, sources=sources), self.sites)
        expected = {
            s[key] for s in self.sites for key in ("source", "location_source", "assessment_source") if key in s
        }
        expected.update(
            {
                "other-input",
                "data/siting/seattle.json",
                "response_agent/results/seattle/quake.json",
                "response_agent/results/seattle/landslide.json",
                "response_agent/results/seattle/quake_docks.geojson",
                "response_agent/results/seattle/slopes.geojson",
            }
        )
        self.assertEqual(sources, expected)

    def test_reach_is_distinct_from_capacity_and_slopes_reference_shelters(self):
        for site in self.sites:
            if site["kind"] not in ("shelter", "stop", "dock"):
                continue
            self.assertEqual(site["reach_m"], {"shelter": 800, "stop": 500, "dock": 3000}[site["kind"]])
            self.assertGreaterEqual(site["residents_within_reach"], 0)
            self.assertNotIn("capacity", site)
            if site["kind"] == "dock":
                self.assertIn("liquefaction", site["details"])
        for site in self.sites:
            if site["kind"] == "slope":
                shelter = self.by_id[site["shelter"]]
                self.assertEqual(shelter["kind"], "shelter")
                distance = math.hypot(shelter["x"] - site["x"], shelter["y"] - site["y"])
                self.assertAlmostEqual(distance / 1000, site["shelter_km"], delta=0.02)

    def test_flair_preserves_candidate_geometry_and_original_alignment(self):
        flair = [s for s in self.sites if s["kind"] == "flair"]
        self.assertEqual({s["id"] for s in flair if "x" in s and s["verdict"] == "pass"}, {"F03", "F06", "F16", "F17"})
        self.assertEqual(self.by_id["F05"]["verdict"], "fail")
        self.assertEqual(self.by_id["F07"]["verdict"], "fail")
        self.assertEqual(self.by_id["F15"]["verdict"], "reported")
        line = self.by_id["F08"]
        self.assertEqual(line["verdict"], "reported")
        self.assertEqual(line["line"], [[self.by_id[k]["x"], self.by_id[k]["y"]] for k in ("F05", "F06", "F07")])
        self.assertTrue(self.by_id["F13"]["empty_only"])
        self.assertEqual(self.by_id["F13"]["cells"], 0)
        self.assertIn("polygon", self.by_id["F13"])
        for site in flair:
            if any(k in site for k in ("line", "polygon", "derive", "heritage")):
                self.assertNotIn("x", site)
                self.assertNotIn("y", site)

    def test_grid_joins_only_selected_districts_to_reference_substations(self):
        design = json.loads((ROOT / "data/hazards/seattle/grid_design.json").read_text())["design"]
        stations = [s for s in self.sites if s["kind"] == "grid"]
        self.assertEqual([s["index"] for s in stations], design["microgrid_index"])
        self.assertEqual([s["name"] for s in stations], design["microgrids"])
        self.assertAlmostEqual(sum(s["battery_mwh"] for s in stations), design["battery_mwh_total"], delta=0.4)
        self.assertTrue(all("today" in s["details"] for s in stations))

    def test_refuse_stale_substation_join(self):
        original = Path.read_text

        def read(path):
            text = original(path)
            if path.name == "grid_outage.json":
                data = json.loads(text)
                data["inputs"]["substations"] = "different export"
                return json.dumps(data)
            return text

        with patch.object(Path, "read_text", read), self.assertRaisesRegex(ValueError, "different substation"):
            read_sites(self.project)
