"""Check report arithmetic on a known held-out confusion matrix."""

import unittest

from train import GROUP_NAMES, metrics


class MetricTests(unittest.TestCase):
    def test_missed_construction_is_counted_against_precision_and_recall(self):
        result = metrics([0, 1, 2, 3, 4], [0, 0, 2, 3, 4], GROUP_NAMES)
        self.assertEqual(result['samples'], 5)
        self.assertAlmostEqual(result['accuracy'], 0.8)
        self.assertAlmostEqual(result['per_class']['building']['precision'], 0.5)
        self.assertEqual(result['per_class']['construction_site']['support'], 1)
        self.assertEqual(result['per_class']['construction_site']['recall'], 0)
        self.assertAlmostEqual(result['macro_f1'], (2 / 3 + 3) / 5)

    def test_unpredicted_classes_have_defined_scores(self):
        result = metrics([0, 1, 1], [0, 0, 0], GROUP_NAMES)
        self.assertEqual(result['per_class']['construction_site']['precision'], 0)
        self.assertEqual(result['per_class']['park']['support'], 0)
        self.assertAlmostEqual(result['macro_f1'], 0.25)


if __name__ == '__main__':
    unittest.main()
