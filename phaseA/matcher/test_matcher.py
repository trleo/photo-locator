"""Pure tests for matcher.py — no torch, no weights, no network.

Run from the project root or this folder with system python3:
    python3 -m unittest discover -s phaseA/matcher -p "test_*.py" -v
The heavy Matcher methods are not exercised here; they are covered
by run_match.py / run_loftr_verify.py, which need the venv.
"""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from matcher import MIN_INLIERS, passes_thresholds, summarise  # noqa: E402


class TestThresholds(unittest.TestCase):
    def test_pass_rule(self):
        self.assertTrue(passes_thresholds(12, 20, 2.0, True))
        self.assertTrue(passes_thresholds(911, 914, 2.7, True))

    def test_too_few_inliers(self):
        # The real market pair: 5 inliers, ratio 0.312, valid model
        # would still fail on the inlier count.
        self.assertFalse(passes_thresholds(5, 16, 0.05, True))

    def test_ratio_too_low(self):
        # The real LoFTR market pair: 14 inliers but ratio 0.163.
        self.assertFalse(passes_thresholds(14, 86, 2.97, True))

    def test_reproj_too_high(self):
        self.assertFalse(passes_thresholds(50, 60, 3.5, True))

    def test_invalid_model(self):
        self.assertFalse(passes_thresholds(50, 60, 1.0, False))

    def test_zero_matches(self):
        self.assertFalse(passes_thresholds(0, 0, float("inf"), False))

    def test_boundary(self):
        self.assertTrue(passes_thresholds(12, 48, 3.0, True))
        self.assertFalse(passes_thresholds(12, 49, 3.0, True))


class TestSummarise(unittest.TestCase):
    def test_summary_text(self):
        r = {"matches": 16,
             "verification": {"inliers": 5, "total": 16,
                              "inlier_ratio": 0.312, "reproj_px": 0.051,
                              "pass": False}}
        s = summarise(r)
        self.assertIn("16 matches", s)
        self.assertIn("5/16 inliers", s)
        self.assertIn("pass=False", s)

    def test_summary_no_verification(self):
        self.assertIn("0 matches", summarise({"matches": 0}))


class TestModuleConstants(unittest.TestCase):
    def test_thresholds_match_navigation_stream(self):
        self.assertEqual(MIN_INLIERS, 12)
        from matcher import MAX_REPROJ_PX, MIN_INLIER_RATIO
        self.assertEqual(MIN_INLIER_RATIO, 0.25)
        self.assertEqual(MAX_REPROJ_PX, 3.0)


if __name__ == "__main__":
    unittest.main()
