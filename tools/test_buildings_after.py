"""Tests of the building count after a style's plan (#i99): the rules on a hand-made city, the file against the log."""

import json
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import buildings_after  # noqa: E402
import calllog  # noqa: E402
import citybench  # noqa: E402

ROOT = citybench.repo_root()


def city():
    """Four cells. 0: flood, 100 residents, all leave. 1: flood, port without residents. 2: dry, receives the 100.
    3: half in the slide zone, 50 residents, 20 leave. Ten buildings of 100 m2: four on cell 0, two on 1, four on 3."""
    return {"cell": np.array([0, 0, 0, 0, 1, 1, 3, 3, 3, 3]),
            "touch": {"flood": np.array([1, 1, 1, 0, 1, 1, 0, 0, 0, 0], bool), "slide": np.array([0] * 6 + [1, 1, 0, 0], bool)},
            "shares": {"flood": np.array([1.0, 1.0, 0.0, 0.0]), "slide": np.array([0.0, 0.0, 0.0, 0.5])},
            "today": np.array([100.0, 0.0, 0.0, 50.0]), "plan": np.array([0.0, 0.0, 120.0, 30.0]),
            "built_today": np.array([400.0, 200.0, 0.0, 400.0]), "built_after": np.array([0.0, 200.0, 300.0, 240.0]),
            "footprint_m2": np.full(10, 100.0)}


class Account(unittest.TestCase):
    def setUp(self):
        self.r = buildings_after.account(**city())

    def test_buildings_leave_with_their_residents_and_empty_cells_keep_theirs(self):
        flood = self.r["rows"]["flood"]["cell_share"]
        self.assertEqual(flood["today"], 6.0)
        self.assertEqual(flood["leave"], 4.0)
        self.assertEqual(flood["stay_lived"], 0.0)
        self.assertEqual(flood["stay_empty"], 2.0)  # the port stays: the plan moves residents only
        self.assertEqual(flood["after"], 2.0)

    def test_a_thinned_cell_loses_the_share_of_buildings_its_residents_lose(self):
        slide = self.r["rows"]["slide"]["cell_share"]
        self.assertAlmostEqual(slide["today"], 2.0)  # four buildings on a cell half in the zone
        self.assertAlmostEqual(slide["leave"], 0.8)
        self.assertAlmostEqual(slide["stay_lived"], 1.2)

    def test_touch_counts_the_footprint_not_the_cell(self):
        flood = self.r["rows"]["flood"]["touch"]
        self.assertEqual(flood["today"], 5.0)  # one building on the flood cell does not touch the zone
        self.assertEqual(flood["leave"], 3.0)
        self.assertEqual(flood["stay_empty"], 2.0)

    def test_new_footprint_becomes_buildings_of_todays_mean_size_by_cell_share(self):
        self.assertAlmostEqual(self.r["new_footprint_m2"], 300.0)  # cell 2 only: cell 3 keeps 240 of 400 m2, nothing new
        self.assertAlmostEqual(self.r["city"]["new"], 3.0)
        self.assertEqual(self.r["rows"]["flood"]["cell_share"]["new"], 0.0)  # the receiving cell is dry
        moved_in = dict(city(), shares={"flood": np.array([1.0, 1.0, 0.25, 0.0]), "slide": np.array([0.0, 0.0, 0.0, 0.5])})
        self.assertAlmostEqual(buildings_after.account(**moved_in)["rows"]["flood"]["touch"]["new"], 0.75)

    def test_parts_add_up(self):
        for row in list(self.r["rows"].values()):
            for column in row.values():
                self.assertAlmostEqual(column["today"], column["leave"] + column["stay_lived"] + column["stay_empty"])
                self.assertAlmostEqual(column["after"], column["stay_lived"] + column["stay_empty"] + column["new"])
        c = self.r["city"]
        self.assertAlmostEqual(c["today"], 10.0)
        self.assertAlmostEqual(c["after"], 10.0 - 4.0 - 1.6 + 3.0)

    def test_vacated_heritage_is_retained_without_after_residents(self):
        inputs = city()
        inputs["held"] = np.array([True, False, False, False])
        inputs["built_after"][0] = 400.
        flood = buildings_after.account(**inputs)["rows"]["flood"]["cell_share"]
        self.assertEqual(flood["leave"], 0.)
        self.assertEqual(flood["stay_lived"], 0.)
        self.assertEqual(flood["stay_empty"], 6.)
        self.assertEqual(flood["after"], 6.)


WRITTEN = sorted((ROOT / "data" / "exposure").glob("*-buildings.json"))
WRITTEN = [p for p in WRITTEN if "--" in p.name]


@unittest.skipUnless(WRITTEN, "no data/exposure/<city>--<style>-buildings.json written")
class WrittenFiles(unittest.TestCase):
    def test_every_logged_number_is_the_one_in_the_file_and_today_is_the_exposure_counters(self):
        index = calllog.number_index(calllog.load_records(ROOT))
        for path in WRITTEN:
            r = json.loads(path.read_text())
            for key, value, _ in buildings_after.own_numbers(r):
                self.assertIn(key, index, "rerun tools/buildings_after.py --write --log")
                self.assertTrue(calllog.same_value(json.loads(value), index[key]["value"]), key)
            for hazard, row in r["rows"].items():
                logged = index[f"{r['key']}.exposure.{hazard}.buildings_today"]["value"]
                self.assertAlmostEqual(row["cell_share"]["today"], logged, delta=0.06, msg=hazard)
                self.assertLessEqual(row["cell_share"]["after"], row["cell_share"]["today"], hazard)


if __name__ == "__main__":
    unittest.main()
