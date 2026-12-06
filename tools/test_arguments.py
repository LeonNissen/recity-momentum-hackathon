"""The committed grader-guide arguments still follow from their inputs (#i215)."""

import json
import unittest

import arguments


class ArgumentsTest(unittest.TestCase):
    def test_committed_file_matches_inputs(self):
        committed = json.loads((arguments.ROOT / arguments.OUT).read_text())
        fresh = arguments.derive()
        self.assertEqual(committed["numbers"], fresh["numbers"])

    def test_every_number_has_formula_and_receipt(self):
        for name, n in arguments.derive()["numbers"].items():
            self.assertTrue(n["formula"], name)
            self.assertTrue(n["receipt"].startswith(arguments.PREFIX), name)


if __name__ == "__main__":
    unittest.main()
