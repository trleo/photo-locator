"""Tests for the navigation stream (Phase A/B).

Stdlib unittest only, no network, no model calls. Run from the
photo-locator-mvp folder:
    python3 -m unittest discover -s phaseA/navigation/tests -v
"""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
from PIL import Image

import geometry
import osm_segments as osm
import streetview_scoring as sv

NAV = Path(__file__).resolve().parents[1]


def make_image(path, size=(120, 80), top_colour=(90, 140, 220),
               bottom_colour=(120, 80, 40), split=0.4):
    """Synthetic photo: blue sky on top, rock/ground below."""
    img = Image.new("RGB", size)
    px = img.load()
    split_row = int(size[1] * split)
    for y in range(size[1]):
        for x in range(size[0]):
            px[x, y] = top_colour if y < split_row else bottom_colour
    img.save(path)
    return path


class TestAliases(unittest.TestCase):
    def test_all_spellings_canonicalise(self):
        cases = {
            "Badamtali": "Badamtoli", "badamtoli": "Badamtoli",
            "Komlapur": "Kamalapur ICD", "Kamlapur": "Kamalapur ICD",
            "Kamalapur station": "Kamalapur ICD",
            "Kawran Bazar": "Karwan Bazar", "Karwan": "Karwan Bazar",
            "Babu Bazar": "Babubazar", "Shambazar": "Shyambazar",
            "Waizghat": "Wiseghat", "Farashganj": "Shyambazar",
        }
        for raw, expected in cases.items():
            self.assertEqual(osm.canonical_name(raw), expected, raw)

    def test_unknown_name_is_none(self):
        self.assertIsNone(osm.canonical_name("Nowhere Market"))
        self.assertIsNone(osm.canonical_name(""))

    def test_segment_for_name(self):
        self.assertEqual(osm.segment_for_name("Badamtali"), "seg-badamtoli-core")
        self.assertEqual(osm.segment_for_name("Komlapur"), "cmp-kamalapur-icd")
        self.assertEqual(osm.segment_for_name("Kawran Bazar"), "cmp-karwan-bazar")
        self.assertIsNone(osm.segment_for_name("Paris"))


class TestAtlasData(unittest.TestCase):
    def test_every_market_segment_has_a_source(self):
        atlas = osm.load_atlas()
        self.assertEqual(atlas["version"], "2.0.0")
        self.assertTrue(atlas["segments"])
        for seg in atlas["segments"]:
            self.assertTrue(seg.get("sources"),
                            f"{seg['id']} has no source")
            for src in seg["sources"]:
                self.assertTrue(src["url"].startswith("https://"),
                                f"{seg['id']} source is not https: {src['url']}")
                self.assertTrue(src.get("supports"),
                                f"{seg['id']} source has no supports note")
            for field in ("bbox", "trade", "commodities", "trading_times",
                          "truck_origin", "building_types", "river_rail",
                          "road_side", "osm_fingerprint", "separators"):
                self.assertIn(field, seg, f"{seg['id']} missing {field}")
            osm.validate_bbox(seg["bbox"])

    def test_corridor_has_three_segments(self):
        atlas = osm.load_atlas()
        corridor = [s for s in atlas["segments"]
                    if s["id"].startswith("seg-")]
        self.assertEqual([s["id"] for s in corridor],
                         ["seg-sadarghat-wiseghat", "seg-badamtoli-core",
                          "seg-babubazar-bridge"])

    def test_cliff_atlas_is_comparators_only(self):
        with open(NAV / "coastal_cliff_atlas_v1.json", encoding="utf-8") as fh:
            atlas = json.load(fh)
        self.assertEqual(atlas["version"], "1.0.0")
        self.assertEqual(len(atlas["viewpoints"]), 3)
        for row in atlas["viewpoints"]:
            self.assertEqual(row["status"], "comparator_only")
            self.assertTrue(row.get("sources"),
                            f"{row['id']} has no source")
            for field in ("rock_type", "colour", "cliff_form",
                          "shoreline_shape", "vegetation",
                          "known_viewpoints", "discriminators", "falsifiers"):
                self.assertIn(field, row, f"{row['id']} missing {field}")
        # No ground-truth / claimed-location field anywhere in the file.
        self.assertNotIn("ground_truth", json.dumps(atlas))
        self.assertNotIn("claimed_location", json.dumps(atlas))
        self.assertIn("none of them is claimed to be the true location",
                      atlas["note"].lower())


class TestOverpass(unittest.TestCase):
    BBOX = [23.708, 90.400, 23.720, 90.412]

    def test_query_builds(self):
        ql = osm.overpass_query(self.BBOX, '["amenity"="marketplace"]')
        self.assertIn("23.708,90.4,23.72,90.412", ql)
        self.assertIn('["amenity"="marketplace"]', ql)
        self.assertIn("[out:json]", ql)
        self.assertIn("timeout:60", ql)

    def test_bbox_too_wide_rejected(self):
        with self.assertRaises(ValueError):
            osm.validate_bbox([23.0, 90.0, 24.5, 91.0])
        with self.assertRaises(ValueError):
            osm.validate_bbox([23.72, 90.4, 23.708, 90.412])  # inverted

    def test_segment_queries_tagged(self):
        atlas = osm.load_atlas()
        seg = osm.segment_by_id(atlas, "seg-badamtoli-core")
        queries = osm.build_segment_queries(seg)
        self.assertEqual(len(queries), 3)
        self.assertTrue(all(q["segment_id"] == "seg-badamtoli-core"
                            for q in queries))
        rail = osm.build_segment_queries(
            osm.segment_by_id(atlas, "cmp-kamalapur-icd"), evidence="rail")
        self.assertEqual(len(rail), 1)
        self.assertIn("railway", rail[0]["tag_filter"])

    def test_queries_for_names_skips_unknown_and_dedupes(self):
        atlas = osm.load_atlas()
        queries = osm.queries_for_names(atlas, ["Badamtali", "Badamtoli",
                                                "Nowhere Market", "Kawran Bazar"])
        seg_ids = {q["segment_id"] for q in queries}
        self.assertEqual(seg_ids, {"seg-badamtoli-core", "cmp-karwan-bazar"})

    def test_round_robin_represents_every_segment(self):
        by_seg = {
            "seg-badamtoli-core": [{"id": f"b{i}"} for i in range(20)],
            "cmp-karwan-bazar": [{"id": f"k{i}"} for i in range(20)],
            "seg-babubazar-bridge": [{"id": f"bb{i}"} for i in range(20)],
        }
        out = osm.round_robin(by_seg, cap=20)
        self.assertEqual(len(out), 20)
        # First three must come from three different segments (interleaved).
        def seg_of(item_id):
            return {"b": "badamtoli", "k": "karwan", "bb": "babubazar"}[
                "bb" if item_id.startswith("bb") else item_id[0]]
        self.assertEqual(len({seg_of(o["id"]) for o in out[:3]}), 3)
        # Every segment is represented, unlike the old flat-cap bug.
        self.assertTrue(any(o["id"].startswith("bb") for o in out))
        self.assertTrue(any(o["id"].startswith("k") for o in out))

    def test_nominatim_url_and_rate_limiter(self):
        url = osm.nominatim_url("Badamtoli, Dhaka")
        self.assertTrue(url.startswith(osm.NOMINATIM_ENDPOINT))
        self.assertIn("Badamtoli", url)
        limiter = osm.RateLimiter(min_interval_s=1.0)
        self.assertEqual(limiter.wait_seconds(now=100.0), 0.0)
        limiter.record(now=100.0)
        self.assertAlmostEqual(limiter.wait_seconds(now=100.4), 0.6)
        self.assertEqual(limiter.wait_seconds(now=101.5), 0.0)

    def test_geometry_fingerprint_is_a_filter(self):
        atlas = osm.load_atlas()
        seg = osm.segment_by_id(atlas, "cmp-kamalapur-icd")
        fp = osm.geometry_fingerprint(seg)
        self.assertTrue(any("railway" in f for f in fp))
        self.assertTrue(any("must NOT have" in f for f in fp))


class TestStreetViewScoring(unittest.TestCase):
    def test_score_pano_counts_and_unknowns(self):
        ps = sv.score_pano("p1", "Test", {"tall_white_tower": True,
                                          "lamp_pole_wires": True,
                                          "tarp_shack_row": False},
                           capture_date="2025-11")
        self.assertEqual(ps["score"], 2)
        self.assertEqual(len(ps["elements_unknown"]), 3)
        self.assertFalse(ps["stale"])

    def test_stale_pano_flagged(self):
        ps = sv.score_pano("p1", "Test", {}, capture_date="2013-04")
        self.assertTrue(ps["stale"])

    def test_pass_rule_needs_score_and_margin(self):
        def pano(corr, score, date="2025-11"):
            obs = {}
            for i, eid in enumerate(sv.ELEMENT_IDS):
                obs[eid] = i < score
            return sv.score_pano(f"{corr}-{score}", corr, obs,
                                 capture_date=date)
        # 4/6 vs 1/6: margin 3 -> pass.
        verdict = sv.evaluate_corridors(
            [pano("A", 4), pano("B", 1), pano("C", 0)])
        self.assertTrue(verdict["pass"])
        self.assertEqual(verdict["winner"], "A")
        # 3/6 vs 2/6: margin 1 -> no pass.
        verdict = sv.evaluate_corridors([pano("A", 3), pano("B", 2)])
        self.assertFalse(verdict["pass"])
        # 2/6 best -> no pass even with a margin.
        verdict = sv.evaluate_corridors([pano("A", 2), pano("B", 0)])
        self.assertFalse(verdict["pass"])

    def test_phase0_regression_is_no_match(self):
        verdict = sv.evaluate_phase0()
        self.assertFalse(verdict["pass"])
        self.assertEqual(verdict["verdict"], "no_match")
        self.assertEqual(verdict["winner_score"], 1)
        self.assertEqual(len(verdict["ranked"]), 3)


class TestGeometry(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_skyline_profile_finds_horizon(self):
        path = make_image(str(self.dir / "coast.jpg"), split=0.4)
        rgb = geometry.load_rgb(path)
        profile = geometry.skyline_profile(rgb)
        self.assertEqual(len(profile), rgb.shape[1])
        # Horizon at 40% of height, allow smoothing slack.
        self.assertAlmostEqual(sum(profile) / len(profile), 0.4, delta=0.05)

    def test_profile_similarity_identical_and_different(self):
        p = [0.4] * 64
        self.assertGreater(geometry.profile_similarity(p, p)["score"], 0.99)
        q = [0.4 if i < 32 else 0.8 for i in range(64)]
        self.assertLess(geometry.profile_similarity(p, q)["score"], 0.85)

    def test_colour_bands_and_match(self):
        path = make_image(str(self.dir / "bands.jpg"),
                          top_colour=(90, 140, 220),
                          bottom_colour=(235, 230, 220), split=0.5)
        rgb = geometry.load_rgb(path)
        bands = geometry.colour_band_fractions(rgb)
        self.assertGreater(bands["sky_blue"], 0.2)
        self.assertGreater(bands["white_cream"], 0.2)
        result = geometry.band_match(
            bands, {"sky_blue": (0.2, 0.6), "white_cream": (0.2, 0.6),
                    "deep_blue_sea": (0.0, 0.1)})
        self.assertEqual(result["match_fraction"], 1.0)

    def test_footprint_iou(self):
        a = np.zeros((20, 20), dtype=bool)
        a[5:10, 5:10] = True
        self.assertAlmostEqual(geometry.footprint_iou(a, a.copy()), 1.0)
        # Different shape (a bar, not a square) scores low even after
        # centroid alignment, because this compares shape, not position.
        b = np.zeros((20, 20), dtype=bool)
        b[15:17, 10:20] = True
        self.assertLess(geometry.footprint_iou(a, b), 0.5)
        # Same shape, shifted: centroid alignment recovers it.
        c = np.zeros((20, 20), dtype=bool)
        c[7:12, 7:12] = True
        self.assertAlmostEqual(geometry.footprint_iou(a, c), 1.0)

    def test_verify_needs_two_independent_types(self):
        self.assertEqual(geometry.verify(
            {"marker_text": True, "geometric_match": True})["verdict"],
            "verified")
        self.assertEqual(geometry.verify(
            {"marker_text": True})["verdict"], "lead_only")
        self.assertEqual(geometry.verify({})["verdict"], "unverified")
        self.assertEqual(geometry.verify(
            {"marker_text": True, "geometric_match": True,
             "atlas_trade": False})["verdict"], "rejected")

    def test_opencv_status_is_recorded(self):
        self.assertFalse(geometry.OPENCV_STATUS["available"])
        self.assertTrue(geometry.OPENCV_STATUS["attempts"])
        design = geometry.verify_design()
        self.assertTrue(design["opencv_required"])
        self.assertIn("inlier_count", design["outputs"])


if __name__ == "__main__":
    unittest.main()
