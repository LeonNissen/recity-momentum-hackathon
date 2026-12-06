"""Tests of the land account (#i96): the rules on a hand-made city, and the written file against the call log."""

import json
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import calllog  # noqa: E402
import citybench  # noqa: E402
import landcarbon  # noqa: E402

ROOT = citybench.repo_root()
CANOPY = {"park": 0.3, "forest": 1.0, "wetland": 0.0}


def city():
    """Four cells of 1 ha. 0: half trees, half grass, receives homes. 1: all built-up, receives homes.
    2: built-up, emptied to park. 3: built-up in the flood plain, emptied to wetland."""
    zeros = np.zeros(4)
    cover = {"tree cover": np.array([0.5, 0, 0, 0]), "grassland": np.array([0.5, 0, 0, 0]),
             "built-up": np.array([0, 1.0, 1.0, 1.0]), "water": zeros.copy(), "bare": zeros.copy()}
    return {"area_ha": np.ones(4), "cover": cover, "biomass": np.array([40.0, 0.0, 0.0, np.nan]),
            "homes_ha": np.array([0.5, 1.0, 1.0, 1.0]),  # the solver never offers tree cover
            "grown": np.array([True, True, False, False]), "emptied": np.array([False, False, True, True]),
            "freed_m2": np.array([0, 0, 4000.0, 2000.0]), "use": np.array(["park", "park", "park", "wetland"])}


class Account(unittest.TestCase):
    def run_account(self, reserve=0.0, **change):
        return landcarbon.account(**{**city(), **change}, green_reserve=reserve, canopy_share=CANOPY)

    def test_new_homes_are_split_by_class_and_never_take_tree_cover(self):
        d = self.run_account()
        self.assertAlmostEqual(d["new_homes"]["built_on_ha"], 1.5)
        self.assertAlmostEqual(d["new_homes"]["built_on_by_class_ha"]["grassland"], 0.5)
        self.assertAlmostEqual(d["new_homes"]["built_on_by_class_ha"]["built-up"], 1.0)
        self.assertNotIn("tree cover", d["new_homes"]["built_on_by_class_ha"])
        self.assertEqual(d["tree_cover"]["cleared_ha"], 0.0)
        self.assertAlmostEqual(d["tree_cover"]["after_ha"], d["tree_cover"]["today_ha"])
        self.assertAlmostEqual(d["new_homes"]["tree_cover_inside_cells_ha"], 0.5)

    def test_biomass_lost_is_the_cells_biomass_by_the_vegetated_share_built_on(self):
        d = self.run_account()
        # cell 0: 40 Mg C on 1 ha of vegetated ground, 0.5 ha of it (the grass) built on: 20 lost, although the trees hold it
        self.assertAlmostEqual(d["biomass"]["lost_upper_bound_mgc"], 20.0)
        self.assertAlmostEqual(d["biomass"]["after_mgc"], 20.0)
        self.assertAlmostEqual(d["soil"]["newly_sealed_ha"], 0.5)
        self.assertAlmostEqual(d["soil"]["built_on_already_built_up_ha"], 1.0)

    def test_building_on_built_up_ground_loses_no_biomass(self):
        d = self.run_account(grown=np.array([False, True, False, False]))
        self.assertEqual(d["biomass"]["lost_upper_bound_mgc"], 0.0)
        self.assertEqual(d["soil"]["newly_sealed_ha"], 0.0)

    def test_built_up_only_in_a_mixed_cell_preserves_vegetation(self):
        cover = dict(city()["cover"], **{"built-up": np.array([.25, 1., 1., 1.]),
                                        "grassland": np.array([.25, 0., 0., 0.])})
        d = self.run_account(cover=cover, homes_ha=np.array([.25, 1., 1., 1.]), receiving_classes=("built-up",))
        self.assertEqual(d["new_homes"]["built_on_by_class_ha"]["built-up"], 1.25)
        self.assertEqual(d["new_homes"]["built_on_by_class_ha"]["grassland"], 0.)
        self.assertEqual(d["biomass"]["lost_upper_bound_mgc"], 0.)
        self.assertEqual(d["soil"]["newly_sealed_ha"], 0.)

    def test_reserve_lowers_what_is_built_on_and_counts_as_planting(self):
        d = self.run_account(reserve=0.2)
        self.assertAlmostEqual(d["new_homes"]["built_on_ha"], 1.2)
        self.assertAlmostEqual(d["new_homes"]["reserved_for_trees_ha"], 0.3)
        self.assertAlmostEqual(d["biomass"]["lost_upper_bound_mgc"], 16.0)
        # planting: the reserve, plus 30% of the 0.4 ha that become park; nothing on the 0.2 ha of wetland
        self.assertAlmostEqual(d["tree_cover"]["planted_potential_ha"], 0.3 + 0.12)

    def test_freed_land_is_split_by_use_and_planting_is_a_potential_outside_after(self):
        d = self.run_account()
        self.assertAlmostEqual(d["emptied"]["freed_built_by_use_ha"]["park"], 0.4)
        self.assertAlmostEqual(d["emptied"]["freed_built_by_use_ha"]["wetland"], 0.2)
        self.assertAlmostEqual(d["soil"]["unsealed_ha"], 0.6)
        self.assertAlmostEqual(d["tree_cover"]["planted_potential_ha"], 0.12)
        # the city's own density: 40 Mg C on 0.5 ha of tree cover = 80 Mg C per ha
        self.assertAlmostEqual(d["biomass"]["mgc_per_ha_of_tree_cover_today"], 80.0)
        self.assertAlmostEqual(d["biomass"]["planting_potential_mgc"], 0.12 * 80.0)
        self.assertAlmostEqual(d["biomass"]["after_mgc"], d["biomass"]["today_mgc"] - d["biomass"]["lost_upper_bound_mgc"])

    def test_cells_without_a_biomass_value_are_counted_not_guessed(self):
        d = self.run_account()
        self.assertEqual(d["biomass"]["city_cells_without_value"], 1)
        self.assertIsNone(d["soil"]["carbon"])

    def test_non_tree_biomass_stays_in_city_total_but_not_tree_density(self):
        d = self.run_account(biomass=np.array([40.0, 500.0, 20.0, np.nan]))["biomass"]
        self.assertEqual(d["today_mgc"], 560.0)
        self.assertEqual(d["cells_with_tree_cover_and_value"], 1)
        self.assertEqual(d["mgc_per_ha_of_tree_cover_today"], 80.0)
        self.assertAlmostEqual(d["planting_potential_mgc"], 0.12 * 80.0)
        self.assertAlmostEqual(d["with_planting_at_maturity_mgc"], d["after_mgc"] + 0.12 * 80.0)

    def test_no_measured_tree_biomass_gives_zero_density(self):
        d = self.run_account(biomass=np.array([np.nan, 500.0, 20.0, 0.0]))["biomass"]
        self.assertEqual(d["mgc_per_ha_of_tree_cover_today"], 0.0)
        self.assertEqual(d["planting_potential_mgc"], 0.0)


WRITTEN = sorted((ROOT / "data" / "landcarbon").glob("*.json"))


@unittest.skipUnless(WRITTEN, "data/landcarbon/ not written")
class WrittenFiles(unittest.TestCase):
    def test_every_logged_number_is_the_one_in_the_file(self):
        index = calllog.number_index(calllog.load_records(ROOT))
        for path in WRITTEN:
            data = json.loads(path.read_text())
            for name, d in data["styles"].items():
                numbers = landcarbon.own_numbers(data["key"], name, d)
                self.assertGreater(len(numbers), 25)
                for key, value, _ in numbers:
                    self.assertIn(key, index, "rerun tools/landcarbon.py --write --log")
                    self.assertTrue(calllog.same_value(json.loads(value), index[key]["value"]), key)

    def test_today_is_the_toolkits_and_soil_carbon_is_not_served(self):
        for path in WRITTEN:
            data = json.loads(path.read_text())
            toolkit = landcarbon.toolkit_today(data["key"], ROOT)
            self.assertEqual(toolkit, data["toolkit_today"])
            for d in data["styles"].values():
                self.assertAlmostEqual(d["biomass"]["today_mgc"] / toolkit["biomass_carbon_t"], 1.0, places=3)
                self.assertEqual(d["tree_cover"]["cleared_ha"], 0.0)
                self.assertIsNone(d["soil"]["carbon"])


if __name__ == "__main__":
    unittest.main()
