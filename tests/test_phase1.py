"""Phase 1 (v5) deterministic tests — no model, no network, no manual work.

Run with `python3 -m unittest discover -s tests -v` from the project root.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from deep import (DHAKA_MARKET_ATLAS, atlas_match, build_forensic_checklist,
                  build_falsification_table, build_missing_evidence,
                  city_level_reject, evaluate_pinpoint_gate,
                  separate_evidence_layers)


class TestPhase1(unittest.TestCase):
    def test_evidence_layers_separate_ui(self):
        layers = separate_evidence_layers(
            "Follow\nLike 109\nAdd a comment\nফলের বাজার\ntiled walkway")
        self.assertIn("Follow", layers["ui"])
        self.assertIn("Add a comment", layers["ui"])
        self.assertIn("tiled walkway", layers["scene"])
        self.assertIn("ফলের বাজার", layers["post"])

    def test_checklist_expanded(self):
        items = build_forensic_checklist(
            "lungi porter, covered van with hand-painted lettering, "
            "guardrail, lamp pole, unfinished concrete shell",
            "", "")
        points = [i["point"] for i in items]
        self.assertTrue(any("Clothing" in p for p in points))
        self.assertTrue(any("Vehicles" in p for p in points))
        self.assertTrue(any("Road furniture" in p for p in points))
        self.assertTrue(any("unfinished" in p.lower() for p in points))

    def test_city_level_reject_mumbai_bengali(self):
        self.assertIsNotNone(city_level_reject("Mumbai", "India", True))
        self.assertIsNone(city_level_reject("Mumbai", "India", False))
        self.assertIsNone(city_level_reject("Kolkata", "India", True))

    def test_atlas_known_and_generic_marker(self):
        self.assertEqual(atlas_match("Badamtali")["name"], "Badamtoli")
        self.assertIsNone(atlas_match("Unknown Market"))
        # Generic "Fruit Market" must not pass the gate as a marker.
        gate = evaluate_pinpoint_gate("Fruit Market", "fruit auction", [], [])
        self.assertFalse(gate["pass"])
        self.assertIsNone(gate["marker"])

    def test_gate_pass_marker_osm_trade(self):
        candidates = [{"name": "Badamtoli Fruit Market", "latitude": 23.71,
                       "longitude": 90.41, "area": "Badamtoli, Dhaka, Bangladesh",
                       "segment": "Badamtoli"}]
        gate = evaluate_pinpoint_gate(
            "Badamtoli market sign", "fruit auction from vans",
            candidates, [])
        self.assertTrue(gate["pass"])
        self.assertEqual(gate["confidence"], "medium")
        self.assertIn("trade_pattern", gate["evidence_types"])

    def test_gate_fail_many_matches(self):
        candidates = [
            {"name": "Badamtoli Market A", "latitude": 23.71, "longitude": 90.41,
             "area": "Badamtoli, Dhaka, Bangladesh"},
            {"name": "Badamtoli Market B", "latitude": 23.72, "longitude": 90.42,
             "area": "Badamtoli, Dhaka, Bangladesh"},
        ]
        gate = evaluate_pinpoint_gate(
            "Badamtoli", "fruit auction", candidates, [])
        self.assertFalse(gate["pass"])

    def test_gate_fail_contradicting_satellite(self):
        candidates = [{"name": "Badamtoli Fruit Market", "latitude": 23.71,
                       "longitude": 90.41, "area": "Badamtoli, Dhaka, Bangladesh"}]
        gate = evaluate_pinpoint_gate(
            "Badamtoli", "fruit auction", candidates,
            [{"candidate": "Badamtoli Fruit Market", "score": 1}])
        self.assertFalse(gate["pass"])

    def test_falsification_and_missing(self):
        table = build_falsification_table(
            [{"place": "Badamtoli", "country": "Bangladesh"}],
            ["Mumbai, India — rejected"], [])
        self.assertEqual(table[0]["status"], "retained")
        self.assertEqual(table[1]["status"], "rejected")
        gate = evaluate_pinpoint_gate("", "fruit auction", [], [])
        self.assertTrue(build_missing_evidence(gate, []))

    def test_atlas_bboxes_are_corridor_ranges(self):
        for row in DHAKA_MARKET_ATLAS:
            lat_min, lon_min, lat_max, lon_max = row["bbox"]
            self.assertLess(lat_min, lat_max)
            self.assertLess(lon_min, lon_max)
            self.assertTrue(23.0 < lat_min < 24.0)
            self.assertTrue(90.0 < lon_min < 91.0)


if __name__ == "__main__":
    unittest.main()
