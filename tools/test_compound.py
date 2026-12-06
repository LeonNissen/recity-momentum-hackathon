import unittest

import numpy as np
from scipy.sparse import csr_matrix

import compound


class Compound(unittest.TestCase):
    def test_overlap_and_candidate_closure_count_in_replay(self):
        # Sites 0 and 1 share the middle cell. Candidate 2 reaches everyone
        # but closes in the worst pair. Candidate 3 survives and covers two.
        reach = csr_matrix([[1, 1, 0, 0], [0, 1, 1, 0], [1, 1, 1, 1], [1, 1, 0, 1]])
        closed = {"a": np.array([True, False, True, False]),
                  "b": np.array([False, True, False, False]),
                  "c": np.zeros(4, bool)}
        result, best = compound.search(reach, np.array([10, 20, 5, 100]), np.array([0, 1]), closed)
        self.assertEqual(best, 3)
        self.assertEqual(result["already_outside"], 100)
        self.assertEqual(result["single_losses"], {"a": 10, "b": 5, "c": 0})
        self.assertEqual(result["pairs"][0], {"hazards": ["a", "b"], "closed": 2,
                                            "lost": 35, "remaining": 5, "restored": 30})
        self.assertEqual(len(result["pairs"]), 3)

    def test_no_addition_when_every_site_closes(self):
        masks = {name: np.ones(2, bool) for name in ("a", "b")}
        result, best = compound.search(csr_matrix([[1], [1]]), np.array([7]), np.array([0]), masks)
        self.assertIsNone(best)
        self.assertEqual(result["pairs"][0]["remaining"], 7)
