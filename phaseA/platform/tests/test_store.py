"""Phase A platform tests: SQLite store + queue/worker.

Pure, no network, no model, no Postgres/Redis/FastAPI. Run from the
project root:
    python3 -m unittest discover -s phaseA/platform/tests -v
or from this folder with the platform folder on sys.path.
"""
import os
import sys
import tempfile
import threading
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from deep_queue import (  # noqa: E402
    JobTimeoutError,
    run_job_once,
    run_step_with_timeout,
    StepTimeoutError,
    worker_loop,
)
from store import Store, to_public_deep_job, to_public_job  # noqa: E402


def _store():
    tmp = tempfile.mkdtemp(prefix="pl-platform-test-")
    return Store(os.path.join(tmp, "test.db"))


class StoreJobTests(unittest.TestCase):
    def setUp(self):
        self.s = _store()

    def tearDown(self):
        self.s.close()

    def test_schema_version(self):
        self.assertEqual(self.s.schema_version(), 1)

    def test_job_round_trip_and_public_view_strips_secrets(self):
        self.s.create_job("abc123", filename="photo.jpg",
                          upload_path="/srv/secret/abc123.jpg",
                          sha256="deadbeef")
        job = self.s.update_job(
            "abc123", status="done", source="exif", latitude=-34.213,
            longitude=151.029, confidence="high", can_identify=True,
            clues=["GPS coordinates embedded in the photo"],
            reasoning="EXIF GPS, no AI needed.",
        )
        self.assertEqual(job["status"], "done")
        self.assertTrue(job["can_identify"])
        public = self.s.get_job("abc123")
        self.assertNotIn("upload_path", public)
        self.assertNotIn("sha256", public)
        self.assertEqual(public["latitude"], -34.213)
        self.assertEqual(public["clues"],
                         ["GPS coordinates embedded in the photo"])

    def test_job_survives_restart(self):
        """Gate A core: a new Store on the same file sees the old job."""
        self.s.create_job("restart1", filename="a.jpg")
        self.s.update_job("restart1", status="done", source="model")
        path = str(self.s.path)
        self.s.close()
        reopened = Store(path)
        try:
            job = reopened.get_job("restart1")
            self.assertIsNotNone(job)
            self.assertEqual(job["status"], "done")
            self.assertEqual(job["source"], "model")
        finally:
            reopened.close()

    def test_unknown_job_is_none(self):
        self.assertIsNone(self.s.get_job("nope"))
        self.assertIsNone(self.s.get_deep_job("nope"))


class StoreDeepTests(unittest.TestCase):
    def setUp(self):
        self.s = _store()
        self.s.create_job("fast1", filename="a.jpg")
        self.s.create_deep_job("deep1", source_job_id="fast1")

    def tearDown(self):
        self.s.close()

    def test_steps_evidence_hypotheses_candidates_round_trip(self):
        self.s.log_step("deep1", "exif-check", "ok", "no GPS",
                        duration_ms=12)
        self.s.log_step("deep1", "ocr-text", "ok", "no text",
                        duration_ms=900)
        # Re-logging a step replaces it, never duplicates it.
        self.s.log_step("deep1", "ocr-text", "failed", "empty content",
                        duration_ms=901)
        self.s.add_evidence("deep1", "Bengali script on truck", kind="note")
        self.s.set_hypotheses("deep1", [
            {"place": "Royal National Park headlands",
             "country": "Australia", "confidence": "low",
             "reasons": ["sandstone cliffs"],
             "resolved": {"latitude": -34.213, "longitude": 151.029}},
        ])
        self.s.set_candidates("deep1", [
            {"name": "Wedding Cake Rock", "area": "Royal National Park",
             "latitude": -34.213, "longitude": 151.029,
             "source": "atlas", "score": None, "matches": ["sandstone"]},
        ])
        self.s.update_deep_job("deep1", status="done",
                               conclusion="region only", confidence="low",
                               can_pinpoint=False)
        deep = self.s.get_deep_job("deep1")
        self.assertEqual([s["name"] for s in deep["steps"]],
                         ["exif-check", "ocr-text"])
        self.assertEqual(deep["steps"][1]["status"], "failed")
        self.assertEqual(deep["evidence"], ["Bengali script on truck"])
        self.assertEqual(deep["hypotheses"][0]["place"],
                         "Royal National Park headlands")
        self.assertEqual(deep["hypotheses"][0]["resolved"]["latitude"],
                         -34.213)
        self.assertEqual(deep["candidates"][0]["name"], "Wedding Cake Rock")
        self.assertEqual(deep["conclusion"], "region only")
        self.assertNotIn("upload_path", str(deep))

    def test_partial_report_survives_failure(self):
        # Gate A: a failed deep job keeps the steps written so far.
        self.s.log_step("deep1", "exif-check", "ok", "no GPS")
        self.s.log_step("deep1", "ocr-text", "failed", "empty content")
        self.s.update_deep_job("deep1", status="failed",
                               error="Model returned empty content.")
        deep = self.s.get_deep_job("deep1")
        self.assertEqual(deep["status"], "failed")
        self.assertEqual(len(deep["steps"]), 2)
        self.assertEqual(deep["error"], "Model returned empty content.")


class StoreCostTests(unittest.TestCase):
    def setUp(self):
        self.s = _store()

    def tearDown(self):
        self.s.close()

    def test_model_call_counts_and_cost(self):
        self.s.record_model_call(step="ocr-text", model="glm-5.3-flash",
                                 provider="tokenharbor", status="ok",
                                 prompt_tokens=1200, completion_tokens=80,
                                 cost_usd=0.001, duration_ms=1500,
                                 job_id="j1", deep_job_id="d1")
        self.s.record_model_call(step="detailed-clue-extraction",
                                 model="glm-5.3-flash",
                                 provider="tokenharbor", status="empty",
                                 duration_ms=900, job_id="j1",
                                 deep_job_id="d1")
        counts = self.s.model_call_counts(job_id="j1", deep_job_id="d1")
        self.assertEqual(counts["calls"], 2)
        self.assertEqual(counts["ok_calls"], 1)
        self.assertEqual(counts["empty_calls"], 1)
        self.assertEqual(counts["prompt_tokens"], 1200)
        self.assertAlmostEqual(counts["cost_usd"], 0.001)
        self.assertAlmostEqual(
            self.s.total_cost_for_job(job_id="j1", deep_job_id="d1"), 0.001)

    def test_unknown_cost_is_not_invented(self):
        self.s.record_model_call(step="ocr-text", model="some-free-model",
                                 status="ok", cost_usd=None)
        counts = self.s.model_call_counts()
        self.assertEqual(counts["calls"], 1)
        # SUM over a single NULL cost is NULL -> reported as 0 by the
        # counts helper, but the row itself keeps NULL: check directly.
        row = self.s._conn.execute(
            "SELECT cost_usd FROM model_calls").fetchone()
        self.assertIsNone(row["cost_usd"])


class StoreQueueTests(unittest.TestCase):
    def setUp(self):
        self.s = _store()
        self.s.create_job("fast1", filename="a.jpg")
        self.s.create_deep_job("deep1", source_job_id="fast1")
        self.s.create_deep_job("deep2", source_job_id="fast1")

    def tearDown(self):
        self.s.close()

    def test_enqueue_claim_complete_one_at_a_time(self):
        self.s.enqueue_deep("deep1")
        self.s.enqueue_deep("deep2")
        self.assertEqual(self.s.queue_depth(), 2)
        first = self.s.claim_next("worker-1")
        self.assertEqual(first, "deep1")  # FIFO
        self.assertEqual(self.s.queue_depth(), 1)
        # A second claim takes the next item, not the same one.
        second = self.s.claim_next("worker-1")
        self.assertEqual(second, "deep2")
        self.assertIsNone(self.s.claim_next("worker-1"))
        self.s.complete_queue_item("deep1", status="done")
        self.s.complete_queue_item("deep2", status="done")
        self.assertEqual(self.s.queue_status().get("done"), 2)
        self.assertIsNotNone(self.s.last_successful_deep_run())

    def test_enqueue_is_idempotent(self):
        self.s.enqueue_deep("deep1")
        self.s.enqueue_deep("deep1")
        self.assertEqual(self.s.queue_depth(), 1)

    def test_crash_recovery_requeues_running_jobs(self):
        # max_attempts=2: the claim is attempt 1, so an interruption
        # still leaves one attempt and the job is requeued, not failed.
        # (With the default max_attempts=1 the same interruption
        # correctly marks the job failed instead of looping forever.)
        self.s.enqueue_deep("deep1", max_attempts=2)
        self.s.enqueue_deep("deep2")
        self.assertEqual(self.s.claim_next("worker-1"), "deep1")
        # Simulate a server death: close without completing anything.
        path = str(self.s.path)
        self.s.close()
        reopened = Store(path)
        try:
            result = reopened.requeue_interrupted()
            self.assertEqual(result["requeued"], ["deep1"])
            self.assertEqual(reopened.queue_depth(), 2)
            deep = reopened.get_deep_job("deep1")
            self.assertEqual(deep["status"], "queued")
            # And the interrupted fast job is marked failed, not left spinning.
            reopened.create_job("fast2")
            reopened._conn.execute(
                "UPDATE jobs SET status='processing' WHERE job_id='fast2'")
            reopened._conn.commit()
            reopened.requeue_interrupted()
            self.assertEqual(reopened.get_job("fast2")["status"], "failed")
        finally:
            reopened.close()

    def test_restart_counting(self):
        self.s.record_server_event("started", "boot")
        self.s.record_server_event("restarted", "crash, exit 1")
        self.assertEqual(self.s.restart_count_today(), 2)

    def test_health_snapshot(self):
        self.s.enqueue_deep("deep1")
        snap = self.s.health_snapshot(model_configured=True)
        self.assertTrue(snap["ok"])
        self.assertEqual(snap["db"], "sqlite")
        self.assertEqual(snap["queue_depth"], 1)
        self.assertTrue(snap["model_configured"])
        self.assertNotIn("api_key", str(snap))


class QueueWorkerTests(unittest.TestCase):
    def setUp(self):
        self.s = _store()
        self.s.create_job("fast1", filename="a.jpg")

    def tearDown(self):
        self.s.close()

    def _fake_runner(self, deep_job_id, store):
        store.log_step(deep_job_id, "exif-check", "ok", "no GPS",
                       duration_ms=5)
        store.log_step(deep_job_id, "ocr-text", "ok", "no text",
                       duration_ms=10)
        store.update_deep_job(deep_job_id, status="done",
                              conclusion="region only")
        return {"ok": True}

    def test_worker_processes_one_job_and_records_partial_on_error(self):
        self.s.create_deep_job("deep1", source_job_id="fast1")
        self.s.create_deep_job("deep2", source_job_id="fast1")
        self.s.enqueue_deep("deep1")
        self.s.enqueue_deep("deep2")

        def failing_runner(deep_job_id, store):
            store.log_step(deep_job_id, "exif-check", "ok", "no GPS")
            raise RuntimeError("Model returned empty content.")

        stop = threading.Event()
        worker_loop(self.s, self._fake_runner, worker_id="w1",
                    stop_event=stop, poll_interval_s=0.05, max_jobs=1)
        self.assertEqual(self.s.get_deep_job("deep1")["status"], "done")
        # Second job, run through the failing runner directly.
        claimed = self.s.claim_next("w1")
        self.assertEqual(claimed, "deep2")
        out = run_job_once(self.s, "deep2", failing_runner, worker_id="w1")
        self.assertEqual(out["status"], "failed")
        deep = self.s.get_deep_job("deep2")
        self.assertEqual(deep["status"], "failed")
        self.assertEqual(len(deep["steps"]), 1)  # partial report kept
        self.assertIn("empty content", deep["error"])

    def test_job_timeout_produces_partial_report(self):
        self.s.create_deep_job("deep1", source_job_id="fast1")
        self.s.enqueue_deep("deep1")
        claimed = self.s.claim_next("w1")
        self.assertEqual(claimed, "deep1")

        def slow_runner(deep_job_id, store):
            store.log_step(deep_job_id, "exif-check", "ok", "no GPS")
            time.sleep(2)

        out = run_job_once(self.s, "deep1", slow_runner, job_timeout_s=1)
        self.assertEqual(out["status"], "failed")
        self.assertTrue(out["partial"])
        deep = self.s.get_deep_job("deep1")
        self.assertEqual(len(deep["steps"]), 1)
        self.assertIn("timed out", deep["error"])

    def test_run_step_with_timeout(self):
        self.assertEqual(run_step_with_timeout(lambda: 42, timeout_s=5), 42)
        with self.assertRaises(StepTimeoutError):
            # NOTE: the executor's shutdown waits for the abandoned
            # thread, so keep this sleep short or the suite gets slow.
            run_step_with_timeout(lambda: time.sleep(1), timeout_s=0.2)


if __name__ == "__main__":
    unittest.main()
