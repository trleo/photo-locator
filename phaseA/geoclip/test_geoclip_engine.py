"""Pure tests for geoclip_engine.py. No torch, no model, no network."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from geoclip_engine import (haversine_km, rank_candidates,
                            score_against_reference)


class TestHaversine(unittest.TestCase):
    def test_same_point_is_zero(self):
        self.assertAlmostEqual(haversine_km(23.709, 90.404, 23.709, 90.404), 0.0)

    def test_badamtoli_to_kolkata_is_about_245km(self):
        d = haversine_km(23.709, 90.404, 22.585, 88.341)
        self.assertTrue(230 < d < 260, d)

    def test_badamtoli_to_rank4_is_about_6km(self):
        d = haversine_km(23.709, 90.404, 23.758, 90.419)
        self.assertTrue(4 < d < 8, d)


class TestRankCandidates(unittest.TestCase):
    def test_sorts_by_probability_descending(self):
        c = rank_candidates([
            {"lat": 1.0, "lon": 2.0, "probability": 0.03},
            {"lat": 3.0, "lon": 4.0, "probability": 0.13},
        ])
        self.assertEqual(c[0]["lat"], 3.0)
        self.assertEqual(c[0]["band"], "strong")
        self.assertEqual(c[1]["band"], "weak")

    def test_every_candidate_is_marked_generator_only(self):
        c = rank_candidates([{"lat": 1.0, "lon": 2.0, "probability": 0.5}])
        self.assertEqual(c[0]["role"], "candidate_generator_only")
        self.assertIn("not proof", c[0]["note"])

    def test_very_weak_band(self):
        c = rank_candidates([{"lat": 1.0, "lon": 2.0, "probability": 0.01}])
        self.assertEqual(c[0]["band"], "very_weak")


class TestScoreAgainstReference(unittest.TestCase):
    def test_closest_distance(self):
        c = rank_candidates([
            {"lat": 22.585, "lon": 88.341, "probability": 0.13},
            {"lat": 23.758, "lon": 90.419, "probability": 0.03},
        ])
        scored, closest = score_against_reference(c, 23.709, 90.404)
        self.assertAlmostEqual(closest, 5.7, delta=0.5)
        self.assertAlmostEqual(scored[0]["distance_km"], 245.2, delta=1.0)


if __name__ == "__main__":
    unittest.main()
