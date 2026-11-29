"""Deterministic tests for checklist_v2.py — no model, no network.

Run from the project root:
    python3 -m unittest discover -s phaseA/perception -v
or from this folder:
    python3 -m unittest test_checklist_v2 -v
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from checklist_v2 import (build_checklist_v2, build_missing_evidence_v2,
                          classify_scene_type, shadow_assessment,
                          sun_altitude_degrees)

# Scene fixture from the cliff test photo, as recorded by the app
# (2026-10-30). True location is UNREVEALED; this fixture uses only
# the recorded scene, never a place name.
CLIFF_DESC = ("layered pale-yellow/orange/white stratified rock foreground, "
              "taller brownish-grey layered cliff on the right, deep blue "
              "ocean to horizon, white waves at cliff base, small low "
              "green shrubs, bright clear blue sky with wispy clouds, "
              "short shadows, no buildings, no vehicles, no signs or text")

MARKET_DESC = ("fruit market auction, porters, lungi, covered van with "
               "hand-painted lettering, guardrail, lamp pole, unfinished "
               "concrete shell, tiled checkered walkway, containers, "
               "tall white multi-storey apartment, clear blue sky")
MARKET_OCR = "ফলের বাজার\nFollow\nLike 109\nAdd a comment"


class TestClassify(unittest.TestCase):
    def test_cliff_is_coast(self):
        result = classify_scene_type(CLIFF_DESC, "", "")
        self.assertEqual(result["scene_type"], "coast")
        self.assertGreater(result["scores"]["coast"],
                           result["scores"]["market"])

    def test_market_is_market(self):
        result = classify_scene_type(MARKET_DESC, MARKET_OCR, "")
        self.assertEqual(result["scene_type"], "market")

    def test_empty_is_unknown(self):
        result = classify_scene_type("", "", "")
        self.assertEqual(result["scene_type"], "unknown")

    def test_street_and_building(self):
        self.assertEqual(
            classify_scene_type("busy street intersection with traffic "
                                "lights and crosswalk", "", "")["scene_type"],
            "street")
        self.assertEqual(
            classify_scene_type("stone cathedral facade with tall tower",
                                "", "")["scene_type"], "building")


class TestChecklist(unittest.TestCase):
    def test_cliff_gets_geology_points_not_one(self):
        result = build_checklist_v2(CLIFF_DESC, "", "")
        points = [i["point"] for i in result["items"]]
        self.assertEqual(result["scene_type"], "coast")
        # v5 captured only 1 point for this photo; v2 must capture many.
        self.assertGreaterEqual(len(result["items"]), 7)
        self.assertTrue(any("layering" in p for p in points))
        self.assertTrue(any("colour" in p for p in points))
        self.assertTrue(any("Cliff height" in p for p in points))
        self.assertTrue(any("Shoreline" in p for p in points))
        self.assertTrue(any("Ocean" in p for p in points))
        self.assertTrue(any("shrubs" in p.lower() for p in points))
        self.assertTrue(any("No buildings" in p for p in points))

    def test_cliff_has_no_market_points(self):
        result = build_checklist_v2(CLIFF_DESC, "", "")
        points = [i["point"] for i in result["items"]]
        self.assertFalse(any("market" in p.lower() for p in points))
        self.assertFalse(any("commodity" in p.lower() for p in points))

    def test_market_keeps_market_points(self):
        result = build_checklist_v2(MARKET_DESC, MARKET_OCR, "")
        points = [i["point"] for i in result["items"]]
        self.assertEqual(result["scene_type"], "market")
        self.assertTrue(any("Fruit-market trade" in p for p in points))
        self.assertTrue(any("Clothing" in p for p in points))
        self.assertTrue(any("Vehicles" in p for p in points))
        self.assertTrue(any("Bengali" in p for p in points))
        self.assertTrue(any("EXCLUDED" in p for p in points))

    def test_unknown_falls_back_to_whole_scene(self):
        result = build_checklist_v2("a photo of something", "", "")
        self.assertEqual(result["scene_type"], "unknown")
        self.assertEqual(len(result["items"]), 1)
        self.assertIn("as a whole", result["items"][0]["point"])


class TestMissingEvidence(unittest.TestCase):
    def _v5_gate(self):
        return {"pass": False, "marker": None, "candidate": None,
                "confidence": "low", "evidence_types": [],
                "missing": ["a legible market-specific sign, street name, "
                            "or market name in the photo (generic 'Fruit "
                            "Market' does not count)",
                            "a street-view / Mapillary composition match "
                            "for the candidate road",
                            "a second frame or original video frame showing "
                            "a commodity crate, price board, or sign"]}

    def test_coast_wording_is_generic(self):
        missing = build_missing_evidence_v2(self._v5_gate(), [],
                                            scene_type="coast")
        joined = " ".join(missing).lower()
        self.assertNotIn("market-specific", joined)
        self.assertNotIn("commodity crate", joined)
        self.assertNotIn("candidate road", joined)
        self.assertTrue(any("coastal feature" in m for m in missing))
        self.assertTrue(any("coastline" in m for m in missing))

    def test_market_wording_is_kept_for_market(self):
        missing = build_missing_evidence_v2(self._v5_gate(), [],
                                            scene_type="market")
        joined = " ".join(missing).lower()
        self.assertIn("market-specific", joined)
        self.assertIn("commodity crate", joined)

    def test_street_wording_is_generic(self):
        missing = build_missing_evidence_v2(self._v5_gate(), [],
                                            scene_type="street")
        joined = " ".join(missing).lower()
        self.assertNotIn("market-specific", joined)
        self.assertNotIn("commodity crate", joined)
        self.assertTrue(any("candidate place" in m for m in missing))

    def test_gate_pass_returns_empty(self):
        self.assertEqual(build_missing_evidence_v2({"pass": True}, [],
                                                   scene_type="coast"), [])

    def test_scene_type_inferred_when_not_supplied(self):
        missing = build_missing_evidence_v2(self._v5_gate(), [],
                                            description=CLIFF_DESC)
        self.assertTrue(any("coastal" in m.lower() for m in missing))


class TestShadow(unittest.TestCase):
    def test_screenshot_refused(self):
        result = shadow_assessment(True, "clean_side_on", True,
                                   is_screenshot=True)
        self.assertFalse(result["allowed"])
        self.assertIn("screenshot", result["reason"].lower())

    def test_no_trusted_time_refused(self):
        result = shadow_assessment(False, "clean_side_on", True)
        self.assertFalse(result["allowed"])

    def test_no_clean_reference_refused(self):
        result = shadow_assessment(True, "partial", True)
        self.assertFalse(result["allowed"])
        result = shadow_assessment(True, "none", True)
        self.assertFalse(result["allowed"])

    def test_allowed_only_when_all_conditions_hold(self):
        result = shadow_assessment(True, "clean_side_on", True)
        self.assertTrue(result["allowed"])
        # tan(alt) = H/L: H == L -> 45 degrees.
        self.assertAlmostEqual(sun_altitude_degrees(1.0, 1.0), 45.0,
                               places=5)


if __name__ == "__main__":
    unittest.main()
