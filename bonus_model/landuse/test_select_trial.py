import unittest

from select_trial import MODELS, choose, reporting_thresholds


class SelectionTests(unittest.TestCase):
    def reports(self):
        return [{'setup': {'model': MODELS[i // 2], 'seed': i % 2,
                           'fresh_test_evaluated': False, 'test_images_opened': 0, 'smoke': False},
                 'validation_metrics': {'macro_f1': i / 10, 'accuracy': i / 10, 'samples': 2},
                 'validation_examples': [{'split': 'val', 'id': j} for j in (0, 1)]} for i in range(6)]

    def test_selects_validation_winner_without_test_metrics(self):
        self.assertEqual(choose(self.reports(), {0, 1})['setup'], self.reports()[5]['setup'])

    def test_rejects_test_exposure_and_incomplete_trials(self):
        reports = self.reports()
        reports[0]['setup']['test_images_opened'] = 1
        with self.assertRaises(ValueError):
            choose(reports, {0, 1})
        with self.assertRaises(ValueError):
            choose(self.reports()[:5], {0, 1})

    def test_rejects_smoke_missing_duplicate_or_wrong_validation_sites(self):
        for change in ('smoke', 'missing', 'duplicate', 'wrong', 'count'):
            reports = self.reports()
            if change == 'smoke':
                reports[0]['setup']['smoke'] = True
            elif change == 'missing':
                reports[0]['validation_examples'].pop()
            elif change in ('duplicate', 'wrong'):
                reports[0]['validation_examples'][1]['id'] = 0 if change == 'duplicate' else 2
            else:
                reports[0]['validation_metrics']['samples'] = 1
            with self.subTest(change=change), self.assertRaises(ValueError):
                choose(reports, {0, 1})

    def test_cutoff_discards_low_score_false_positive(self):
        examples = [{'truth': 'park', 'prediction': 'park', 'confidence': .99 - i / 100} for i in range(9)]
        examples += [{'truth': 'other', 'prediction': 'park', 'confidence': .8},
                     {'truth': 'other', 'prediction': 'park', 'confidence': .1}]
        thresholds, evidence = reporting_thresholds(examples, ['park', 'construction_site'])
        self.assertEqual(thresholds['park'], .8)
        self.assertEqual(evidence['park']['selected'], 10)
        self.assertAlmostEqual(evidence['park']['precision'], .9)
        self.assertIsNone(thresholds['construction_site'])


if __name__ == '__main__':
    unittest.main()
