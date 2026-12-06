"""Independent stock arithmetic and saved-plan invariants for #i128."""

import json
import unittest

import calllog
import citybench
import landcarbon_commitments as commitments
from test_landcarbon import CANOPY, city
import landcarbon

ROOT = citybench.repo_root()
SOURCE = json.loads((ROOT / commitments.SOURCE).read_text())


class SoilProxy(unittest.TestCase):
    def test_sealing_and_two_unsealing_uses_have_independent_stock_changes(self):
        land = landcarbon.account(**city(), green_reserve=0.0, canopy_share=CANOPY)
        soil = commitments.soil_account(land, SOURCE)
        # 0.5 ha trees, 0.5 ha grass, 3 ha artificial; no credit for future canopy.
        self.assertAlmostEqual(soil["today_t_c"], 323.4)
        # Grass sealed -2.1, park unsealed +1.68, wetland unsealed +6.18 t C.
        self.assertAlmostEqual(soil["change_t_c"], 5.76)
        self.assertAlmostEqual(soil["after_t_c"], 329.16)
        self.assertAlmostEqual(sum(soil["cover_after_ha"].values()), 4.0)
        self.assertEqual(soil["cover_after_ha"]["tree cover"], 0.5)

    def test_unmapped_cover_fails_instead_of_silently_omitting_carbon(self):
        land = landcarbon.account(**city(), green_reserve=0.0, canopy_share=CANOPY)
        land["city"]["cover_ha"]["unrecognised"] = 1.0
        with self.assertRaises(KeyError):
            commitments.soil_account(land, SOURCE)

    def test_open_water_is_excluded_and_not_counted_as_carbon_free_soil(self):
        land = landcarbon.account(**city(), green_reserve=0.0, canopy_share=CANOPY)
        land["city"]["cover_ha"]["water"] = 7.0
        soil = commitments.soil_account(land, SOURCE)
        self.assertEqual(soil["excluded_ha"]["water"], 7.0)
        self.assertAlmostEqual(soil["today_t_c"], 323.4)


class SavedCommitments(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.summary = json.loads((ROOT / "data/landcarbon/commitments/seattle-compact_sponge.json").read_text())
        cls.layer = json.loads((ROOT / cls.summary["planting"]["layer"]).read_text())
        cls.land = json.loads((ROOT / "data/landcarbon/seattle.json").read_text())["styles"]["compact_sponge"]
        cls.plan = json.loads((ROOT / "data/styles/seattle-compact_sponge.geojson").read_text())

    def test_cells_match_saved_plan_and_never_allocate_wetland_trees(self):
        def geom(f):
            return json.dumps(f["geometry"], sort_keys=True)

        saved = {geom(f): f["properties"]["kind"] for f in self.plan["features"]}
        seen = set()
        for feature in self.layer["features"]:
            g, props = geom(feature), feature["properties"]
            self.assertNotIn(g, seen)
            seen.add(g)
            self.assertEqual(saved[g], "new homes" if props["origin"] == "reserve in new districts" else "park")
            self.assertEqual(props["target_year"], 2050)
            self.assertGreater(props["canopy_ha"], 0)
        self.assertEqual(len(seen), self.summary["planting"]["cells"])

    def test_cell_sums_preserve_original_canopy_and_biomass_commitment(self):
        features = self.layer["features"]
        ha = sum(f["properties"]["canopy_ha"] for f in features)
        biomass = sum(f["properties"]["biomass_t_c_at_target"] for f in features)
        reserve = sum(f["properties"]["canopy_ha"] for f in features if f["properties"]["origin"] == "reserve in new districts")
        self.assertAlmostEqual(ha, self.land["tree_cover"]["planted_potential_ha"])
        self.assertAlmostEqual(biomass, self.land["biomass"]["planting_potential_mgc"])
        self.assertAlmostEqual(reserve, self.land["new_homes"]["reserved_for_trees_ha"])

    def test_soil_transitions_preserve_area_and_existing_footprint_totals(self):
        soil = self.summary["soil"]
        self.assertEqual(soil, commitments.soil_account(self.land, SOURCE))
        self.assertAlmostEqual(sum(soil["cover_today_ha"].values()), sum(soil["cover_after_ha"].values()))
        transitions = soil["transitions"]
        self.assertAlmostEqual(sum(t["ha"] for t in transitions if t["to"] == "artificial"), self.land["soil"]["newly_sealed_ha"])
        self.assertAlmostEqual(sum(t["ha"] for t in transitions if t["from"] == "artificial"), self.land["soil"]["unsealed_ha"])

    def test_own_receipt_hashes_the_layer_and_backs_every_new_shown_number(self):
        records = calllog.load_records(ROOT)
        index = calllog.number_index(records)
        by_id = {r["id"]: r for r in records}
        for key, value, _ in commitments.own_numbers(self.summary):
            self.assertTrue(calllog.same_value(index[key]["value"], json.loads(value)), key)
            record = by_id[index[key]["record"]]
            self.assertEqual(record["kind"], "own")
            self.assertIn("our assumed UNCCD", record["step"])
            sources = {s["path"]: s["sha256"] for s in record["sources"]}
            layer = self.summary["planting"]["layer"]
            self.assertEqual(sources[layer], calllog.sha256_of(ROOT / layer))
        for _, number in calllog.used_numbers(self.layer):
            self.assertTrue(calllog.same_value(number["value"], index[number["receipt"]]["value"]))


if __name__ == "__main__":
    unittest.main()
