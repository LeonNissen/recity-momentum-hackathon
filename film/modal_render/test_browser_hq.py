"""No GPU calls: verify frame coverage and bounded compute before submission."""
import unittest

from film.modal_render.browser_hq_app import capture_plan


class BrowserRenderGuards(unittest.TestCase):
    def test_complete_coverage_once_for_every_supported_shard_count(self):
        for count in range(1,81):
            ranges, _, cost = capture_plan(False,count,180,0,3600,60,'L40S')
            self.assertEqual([i for a,b in ranges for i in range(a,b)],list(range(3600)))
            self.assertLess(cost,20)

    def test_recovery_uses_global_movie_frame_indices(self):
        ranges, _, _ = capture_plan(False,2,600,300,900,3)
        self.assertEqual(ranges,[(300,600),(600,900)])

    def test_longer_bundled_route_has_exact_declared_coverage(self):
        ranges, _, _ = capture_plan(False,60,450,0,5400,30,'L40S',5400)
        self.assertEqual([i for a,b in ranges for i in range(a,b)],list(range(5400)))

    def test_invalid_or_over_budget_submission_is_refused(self):
        for args in [(False,81,1200,0,3600,60),(False,1,1201,0,3600,20),
                     (False,2,600,0,1,20),(False,1,600,-1,90,20),
                     (False,12,1200,0,3600,1),(True,1,600,0,3600,.1),
                     (False,1,600,0,3600,236)]:
            with self.subTest(args=args),self.assertRaises(ValueError):
                capture_plan(*args)

    def test_proof_is_exactly_six_seconds_and_has_shorter_timeout(self):
        ranges, timeout, cost = capture_plan(True,12,1200,0,3600,1)
        self.assertEqual(ranges,[(180,181)])
        self.assertEqual(timeout,480)
        self.assertLess(cost,1)
