"""v6 backend tests — pure, no network, no torch, no model calls.

Run from the backend folder with the venv:
    venv/bin/python -m unittest discover -s tests -v

The API tests use FastAPI's TestClient (in-memory transport).
The EXIF test builds its own JPEG with piexif (test-only dep);
its coordinates are made up (23.7083, 90.4028) and are not a real
photo location.
"""
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))

from PIL import Image  # noqa: E402

import piexif  # noqa: E402
from config import config_status, save_admin_config  # noqa: E402
from model_client import (KNOWN_INCLUDED_MODELS, parse_model_json,  # noqa: E402
                          preflight_for_call)
from model_cost import (classify_model_error, estimate_cost, job_cost,  # noqa: E402
                        over_budget, parse_usage, should_retry,
                        step_budgets)
from verification import (KNOWN_MARKET_PAIR_FAILURE, audit_verification,  # noqa: E402
                          gate_decision, geometric_pass,
                          plan_reference_frames)


def make_jpeg(with_gps=False):
    img = Image.new("RGB", (64, 64), "red")
    buf = io.BytesIO()
    if with_gps:
        exif_dict = {"GPS": {
            piexif.GPSIFD.GPSLatitudeRef: "N",
            piexif.GPSIFD.GPSLatitude: ((23, 1), (42, 1), (30, 1)),
            piexif.GPSIFD.GPSLongitudeRef: "E",
            piexif.GPSIFD.GPSLongitude: ((90, 1), (24, 1), (10, 1)),
        }}
        img.save(buf, format="JPEG", exif=piexif.dump(exif_dict))
    else:
        img.save(buf, format="JPEG")
    return buf.getvalue()


class TestModelJson(unittest.TestCase):
    def test_plain_json(self):
        self.assertEqual(parse_model_json('{"a": 1}'), {"a": 1})

    def test_fenced_json(self):
        self.assertEqual(parse_model_json('```json\n{"a": 1}\n```'), {"a": 1})

    def test_trailing_text(self):
        out = parse_model_json('{"a": 1} some notes afterwards')
        self.assertEqual(out, {"a": 1})

    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            parse_model_json("   ")

    def test_non_json_raises(self):
        with self.assertRaises(ValueError):
            parse_model_json("no json here at all")


class TestModelCostRules(unittest.TestCase):
    def test_classify_402_not_in_plan(self):
        self.assertEqual(classify_model_error(402, "model_not_in_plan")["kind"],
                         "not_in_plan")
        self.assertFalse(classify_model_error(402)["retry"])

    def test_classify_429_never_retries(self):
        self.assertEqual(classify_model_error(429)["kind"], "rate_limited")
        self.assertFalse(should_retry("rate_limited", 0))

    def test_empty_content_never_retries(self):
        self.assertEqual(classify_model_error(None, "empty content")["kind"],
                         "empty_content")
        self.assertFalse(should_retry("empty_content", 0))

    def test_transient_retries_once(self):
        self.assertTrue(should_retry("transient", 0))
        self.assertTrue(should_retry("transient", 1))
        self.assertFalse(should_retry("transient", 2))

    def test_step_budgets_fit_300s(self):
        budgets = step_budgets()
        # Steps sum to 235 s, plus 40 s reserve = 275 s, inside the
        # 300 s budget with 25 s slack. (The model-cost docstring
        # says 260 s; the values sum to 235 s — the values rule.)
        self.assertEqual(sum(budgets.values()), 235)
        self.assertLessEqual(sum(budgets.values()) + 40, 300)

    def test_parse_usage_none_when_absent(self):
        self.assertIsNone(parse_usage({}))
        self.assertIsNone(parse_usage({"usage": {}}))
        self.assertEqual(parse_usage(
            {"usage": {"prompt_tokens": 10, "completion_tokens": 5,
                       "total_tokens": 15}})["total_tokens"], 15)

    def test_estimate_cost_boost(self):
        cost = estimate_cost(1_000_000, 1_000_000, 0.20, 1.00, boost=2.0)
        self.assertEqual(cost["list_cost_usd"], 1.2)
        self.assertEqual(cost["allowance_charge_usd"], 0.6)
        self.assertEqual(job_cost([cost, cost])["calls"], 2)
        self.assertTrue(over_budget(2.50, 2.50))
        self.assertFalse(over_budget(2.49, 2.50))

    def test_preflight_known_models(self):
        ok, _ = preflight_for_call("glm-5.3-flash")
        self.assertTrue(ok)
        ok, _ = preflight_for_call("gemini-3.8-flash")
        self.assertFalse(ok)
        ok, _ = preflight_for_call("some-unknown-model-xyz")
        self.assertFalse(ok)
        self.assertIn("glm-5.3-flash", KNOWN_INCLUDED_MODELS)


class TestVerification(unittest.TestCase):
    def test_geometric_pass_thresholds(self):
        self.assertTrue(geometric_pass(12, 20, 2.0, True))
        self.assertFalse(geometric_pass(11, 20, 2.0, True))   # too few
        self.assertFalse(geometric_pass(5, 16, 0.051, False))  # degenerate
        # LoFTR on the market pair: 14 inliers but ratio 0.163 < 0.25.
        self.assertFalse(geometric_pass(14, 86, 2.9, True))
        self.assertFalse(geometric_pass(20, 40, 3.5, True))  # reproj too big

    def test_gate_needs_two_evidence_types(self):
        gate = gate_decision({"geoclip_candidate": True})
        self.assertFalse(gate["pass"])
        self.assertEqual(gate["decision"], "ranked_lead")
        gate = gate_decision({"geoclip_candidate": True,
                              "geometric_match": True},
                             marker="Badamtoli")
        self.assertTrue(gate["pass"])
        self.assertEqual(gate["decision"], "pinpoint")
        gate = gate_decision({})
        self.assertEqual(gate["decision"], "refusal")

    def test_audit_mode_never_pinpoints(self):
        report = audit_verification()
        self.assertFalse(report["wired"])
        self.assertEqual(report["mode"], "audit")
        self.assertFalse(report["gate"]["pass"])
        self.assertEqual(report["known_failure"]["matches"], 16)
        self.assertEqual(report["known_failure"]["inliers"], 5)
        self.assertEqual(KNOWN_MARKET_PAIR_FAILURE["pass"], False)

    def test_plan_reference_frames_clamps_radius(self):
        plans = plan_reference_frames(
            [{"rank": 1, "lat": 23.7, "lon": 90.4, "probability": 0.03}])
        self.assertEqual(plans[0]["mapillary"]["radius"], 50)
        self.assertEqual(plans[0]["mapillary"]["limit"], 5)
        self.assertEqual(plan_reference_frames([{"lat": None, "lon": None}]), [])


class TestStoreAndQueue(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        from store import Store
        self.store = Store(Path(self.tmp.name) / "test.db")

    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()

    def test_job_persists_and_hides_path(self):
        self.store.create_job("abc123", filename="p.jpg",
                              upload_path="/secret/p.jpg", sha256="deadbeef")
        public = self.store.get_job("abc123", public=True)
        self.assertEqual(public["status"], "processing")
        self.assertNotIn("upload_path", public)
        self.assertNotIn("sha256", public)
        self.store.set_extra("abc123", "fast", "sha256", "deadbeef")
        self.assertEqual(self.store.get_extras("abc123", "fast")["sha256"],
                         "deadbeef")

    def test_requeue_interrupted(self):
        # max_attempts=2: one claim uses attempt 1, so a crash
        # requeues instead of failing (with the default max 1, an
        # interrupted job is marked failed — that is the design).
        self.store.create_deep_job("deep1", source_job_id=None)
        self.store.enqueue_deep("deep1", max_attempts=2)
        claimed = self.store.claim_next("w1")
        self.assertEqual(claimed, "deep1")
        self.assertEqual(self.store.queue_depth(), 0)
        result = self.store.requeue_interrupted()
        self.assertEqual(result["requeued"], ["deep1"])
        self.assertEqual(self.store.queue_depth(), 1)

    def test_model_call_costs_stay_unknown_when_unreported(self):
        self.store.record_model_call(step="fast-locate", model="glm-5.3-flash",
                                     status="ok", job_id="abc123")
        counts = self.store.model_call_counts(job_id="abc123")
        self.assertEqual(counts["calls"], 1)
        self.assertEqual(counts["cost_usd"], 0)  # no cost rows => 0 summed
        self.assertEqual(self.store.total_cost_for_job(job_id="abc123"), 0.0)


class TestApi(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os_env = {"V6_DISABLE_WORKER": "1"}
        import os
        self._old_env = dict(os.environ)
        os.environ.update(os_env)
        from fastapi.testclient import TestClient
        from main import create_app
        self.client = TestClient(
            create_app(data_dir=Path(self.tmp.name), run_worker=False))

    def tearDown(self):
        import os
        os.environ.clear()
        os.environ.update(self._old_env)
        self.tmp.cleanup()

    def test_health_and_status(self):
        health = self.client.get("/api/health")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.json()["db"], "sqlite")
        self.assertEqual(health.json()["queue_depth"], 0)
        self.assertFalse(self.client.get("/api/status").json()["busy"])

    def test_admin_config_save_and_preflight(self):
        resp = self.client.post("/api/admin/config", json={
            "base_url": "https://tokenharbor.ai/v1/chat/completions",
            "model": "glm-5.3-flash", "api_key": ""})
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.json()["configured"])
        self.assertTrue(resp.json()["preflight_ok"])
        self.assertNotIn("api_key", resp.json())
        cfg = self.client.get("/api/config").json()
        self.assertEqual(cfg["model"], "glm-5.3-flash")
        bad = self.client.post("/api/admin/config", json={
            "base_url": "https://x.example/v1", "model": "gemini-3.8-flash"})
        self.assertEqual(bad.status_code, 200)  # saved, but flagged
        self.assertFalse(bad.json()["preflight_ok"])

    def test_locate_no_gps_no_model_needs_model(self):
        resp = self.client.post(
            "/api/locate",
            files={"photo": ("photo.jpg", make_jpeg(), "image/jpeg")})
        self.assertEqual(resp.status_code, 200)
        job_id = resp.json()["job_id"]
        job = self.client.get(f"/api/job/{job_id}").json()
        self.assertEqual(job["status"], "needs_model")
        self.assertNotIn("upload_path", job)
        self.assertIsNotNone(job.get("sha256"))

    def test_locate_gps_fast_path(self):
        resp = self.client.post(
            "/api/locate",
            files={"photo": ("photo.jpg", make_jpeg(with_gps=True),
                             "image/jpeg")})
        self.assertEqual(resp.status_code, 200)
        job_id = resp.json()["job_id"]
        job = self.client.get(f"/api/job/{job_id}").json()
        self.assertEqual(job["status"], "done")
        self.assertEqual(job["source"], "exif")
        self.assertAlmostEqual(job["latitude"], 23.708333, places=4)
        self.assertAlmostEqual(job["longitude"], 90.402778, places=4)
        self.assertEqual(job["confidence"], "high")
        self.assertEqual(job["cost"]["calls"], 0)

    def test_locate_invalid_file(self):
        resp = self.client.post(
            "/api/locate",
            files={"photo": ("photo.txt", b"not an image", "text/plain")})
        self.assertEqual(resp.status_code, 400)

    def test_deep_enqueue_and_report(self):
        up = self.client.post(
            "/api/locate",
            files={"photo": ("photo.jpg", make_jpeg(), "image/jpeg")})
        job_id = up.json()["job_id"]
        missing = self.client.post("/api/deep", json={"job_id": "nope"})
        self.assertEqual(missing.status_code, 404)
        deep = self.client.post("/api/deep", json={"job_id": job_id})
        self.assertEqual(deep.status_code, 202)
        self.assertEqual(deep.json()["status"], "queued")
        deep_id = deep.json()["deep_job_id"]
        got = self.client.get(f"/api/deep/{deep_id}").json()
        self.assertEqual(got["status"], "queued")
        self.assertEqual(got["source"], "deep")
        report = self.client.get(f"/api/deep/{deep_id}/report")
        self.assertEqual(report.status_code, 200)
        self.assertIn("Deep investigation report (v6)", report.text)
        self.assertEqual(self.client.get("/api/status").json()["queue_depth"], 1)
        self.assertEqual(self.client.get("/api/deep/nope").status_code, 404)


class _FakeDeepJob:
    def __init__(self, job_id, source_job_id):
        self.job_id = job_id
        self.source_job_id = source_job_id
        self.status = "processing"

    def to_public_dict(self):
        return {
            "status": "done",
            "steps": [{"name": "exif-check", "status": "ok",
                       "detail": "fake step", "duration_ms": 1}],
            "hypotheses": [{"place": "Badamtoli", "country": "Bangladesh",
                            "confidence": "low", "reasons": ["test"],
                            "resolved": {"latitude": 23.709,
                                         "longitude": 90.404}}],
            "candidates": [], "evidence": ["test evidence"],
            "conclusion": "test conclusion", "latitude": None,
            "longitude": None, "confidence": "low", "can_pinpoint": False,
            "error": "", "scene_type": "market",
            "pinpoint_gate": {"pass": False},
            "missing_evidence": ["a marker"], "falsification_table": [],
            "evidence_layers": {}, "forensic_checklist": [],
            "forensic_rejections": [], "ranked_candidates": [],
            "leading_candidate": None, "verifications": [],
        }


class _FakeDeepModule:
    def create_deep_job(self, source_job_id, upload_path):
        return _FakeDeepJob("x", source_job_id)

    def call_model(self, *args, **kwargs):
        return "{}"

    def run_deep(self, job, **kwargs):
        job.status = "done"
        cb = job.__dict__.get("on_step")
        if cb:
            cb(job)
        return job


class TestWorker(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.data_dir = Path(self.tmp.name)
        from store import Store
        self.store = Store(self.data_dir / "test.db")

    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()

    def test_worker_persists_fake_deep_run(self):
        from config import save_config
        # Local throwaway config in the tmp dir only (no real token).
        save_config(self.data_dir, {
            "base_url": "https://tokenharbor.ai/v1", "model": "glm-5.3-flash",
            "api_key": ""})
        photo = self.data_dir / "photo.jpg"
        photo.write_bytes(make_jpeg())
        self.store.create_job("fast1", filename="photo.jpg",
                              upload_path=str(photo), sha256="x")
        self.store.create_deep_job("deep1", source_job_id="fast1")
        from worker import run_deep_v6
        result = run_deep_v6("deep1", self.store, data_dir=self.data_dir,
                             deep_module=_FakeDeepModule())
        self.assertEqual(result["status"], "done")
        deep = self.store.get_deep_job("deep1", public=True)
        self.assertEqual(deep["status"], "done")
        self.assertEqual(deep["conclusion"], "test conclusion")
        extras = self.store.get_extras("deep1", "deep")
        self.assertEqual(extras["scene_type"], "market")
        self.assertFalse(extras["verification"]["wired"])
        self.assertEqual(extras["verification"]["mode"], "audit")
        self.assertIn("cost", extras)

    def test_worker_missing_photo_fails_cleanly(self):
        self.store.create_job("fast2", filename="gone.jpg",
                              upload_path="/no/such/file.jpg", sha256="x")
        self.store.create_deep_job("deep2", source_job_id="fast2")
        from worker import run_deep_v6
        result = run_deep_v6("deep2", self.store, data_dir=self.data_dir,
                             deep_module=_FakeDeepModule())
        self.assertEqual(result["status"], "failed")

    def test_queue_timeout_leaves_partial_report(self):
        import time
        from deep_queue import run_job_once

        self.store.create_deep_job("deep3", source_job_id=None)
        self.store.enqueue_deep("deep3")
        self.store.claim_next("w1")
        self.store.log_step("deep3", "exif-check", "ok", detail="ran")

        def slow_runner(deep_job_id, store):
            time.sleep(5)
            return {}

        result = run_job_once(self.store, "deep3", slow_runner,
                              job_timeout_s=1)
        self.assertEqual(result["status"], "failed")
        self.assertTrue(result["partial"])
        deep = self.store.get_deep_job("deep3", public=True)
        self.assertEqual(len(deep["steps"]), 1)  # partial steps survive
        self.assertIn("timed out", deep["error"])


if __name__ == "__main__":
    unittest.main()
