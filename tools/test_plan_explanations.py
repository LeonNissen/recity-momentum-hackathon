"""Committed evidence must stay tied to the current plan, source rasters and district audit (#i206)."""
import csv
import json
import unittest
from pathlib import Path

import numpy as np
import rasterio

import plan_explanations as why

ROOT = Path(__file__).resolve().parents[1]


class PlanExplanationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / why.OUTPUT).read_text())
        cls.cells = {r[0]: dict(zip(cls.data["fields"], r)) for r in cls.data["cells"]}

    def test_all_evidence_inputs_match_current_files(self):
        for path, sha in self.data["sources"].items():
            with self.subTest(path=path):
                self.assertEqual(why.digest(ROOT / path), sha, "Rerun tools/plan_explanations.py")

    def test_every_cell_population_matches_saved_raster(self):
        cells = list(self.cells.values())
        rows, cols = [c["row"] for c in cells], [c["col"] for c in cells]
        with rasterio.open(ROOT / why.PLAN) as src:
            np.testing.assert_array_equal([c["today"] for c in cells], src.read(1)[rows, cols])
            np.testing.assert_array_equal([c["after"] for c in cells], src.read(2)[rows, cols])
            self.assertEqual(len(cells), int(np.isfinite(src.read(1)).sum()))

    def test_hazard_values_and_shares_match_exact_source_bands(self):
        cells = list(self.cells.values())
        rows, cols = [c["row"] for c in cells], [c["col"] for c in cells]
        cached = {}
        for band, info in self.data["bandSources"].items():
            if info["path"] not in cached:
                with rasterio.open(ROOT / info["path"]) as src:
                    cached[info["path"]] = dict(zip(src.descriptions, src.read(masked=True).astype(float).filled(np.nan)))
        for i, hazard in enumerate(self.data["hazards"]):
            for band, values in [(why.citybench.ZONE_BANDS[hazard], [c["zoneShares"][i] for c in cells])]:
                info = self.data["bandSources"][band]
                np.testing.assert_array_equal(np.array(values, dtype=float), cached[info["path"]][band][rows, cols])
            for j, band in enumerate(self.data["classBands"][hazard]):
                info = self.data["bandSources"][band]
                np.testing.assert_array_equal(np.array([c["layerClasses"][i][j] for c in cells], dtype=float),
                                              cached[info["path"]][band][rows, cols])
            if hazard in self.data["bandSources"]:
                info = self.data["bandSources"][hazard]
                np.testing.assert_array_equal(np.array([c["layerValues"][i] for c in cells], dtype=float),
                                              cached[info["path"]][hazard][rows, cols])

    def test_all_district_flows_and_receiving_budgets_match_csv(self):
        with (ROOT / why.PROOF / "od.csv").open() as stream:
            original = list(csv.DictReader(stream))
        self.assertEqual(len(self.data["flows"]), len(original))
        for flow, row in zip(self.data["flows"], original):
            for k, v in flow.items():
                self.assertEqual(v, float(row[k]))
        with (ROOT / why.PROOF / "receiving.csv").open() as stream:
            for row in csv.DictReader(stream):
                cell_id = f"r{row['row']}c{row['col']}"
                for key, value in self.data["receiving"][cell_id].items():
                    self.assertEqual(value, float(row[key]))

    def test_demo_cases_and_zero_scored_residents(self):
        empty, receive, kept = (self.cells[k] for k in ("r121c125", "r144c142", "r149c139"))
        self.assertGreater(empty["today"], 0)
        self.assertEqual(empty["after"], 0)
        self.assertEqual(empty["zoneShares"][self.data["hazards"].index("landslide")], 1)
        self.assertGreater(receive["after"], receive["today"])
        self.assertEqual(kept["today"], kept["after"])
        self.assertEqual(kept["kind"], "kept")
        for cell in self.cells.values():
            if any(s is not None and s > 0 for s in cell["zoneShares"]):
                self.assertEqual(cell["after"], 0)
