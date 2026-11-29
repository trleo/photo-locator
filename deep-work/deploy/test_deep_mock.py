"""Standalone deep-job tests — MOCK ONLY, NOT the merged MVP implementation.

This file defines, in this file only, a small deep-job state machine that
mirrors the design the merged deep feature is expected to follow (see
deep-test-plan.md in this folder):

  * one deep job at a time (a second start is "busy", mirroring the
    MVP fast path's HTTP 429 for a second upload);
  * terminal states: done / failed / rate_limited / timed_out;
  * a step may fail without inventing a location — the job still finishes
    with whatever evidence it actually has;
  * coordinates are NEVER returned on weak evidence. A result that
    supplies coordinates with low confidence, missing evidence, or an
    evidence score below the threshold has its coordinates stripped and
    is reported as unidentified, not as a pin.

It deliberately does NOT import app.py (whose deep code does not exist
yet), does NOT read any admin config, does NOT use any API key, and
makes no real network calls except to a local mock model server started
by the tests themselves.

Run from this folder:
    python3 -m unittest test_deep_mock -v
Or from the project root:
    python3 -m unittest discover -s deep-work/deploy -v
"""

import json
import re
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# ---------------------------------------------------------------------------
# Mock deep-job state machine (test double only)
# ---------------------------------------------------------------------------

TERMINAL_STATES = {"done", "failed", "rate_limited", "timed_out"}
# Evidence score at or above this, plus high confidence, is required before
# coordinates may be returned at all.
EVIDENCE_THRESHOLD = 0.7
STEP_NAMES = [
    "exif_recheck",
    "clue_extraction",
    "hypothesis",
    "osm_candidates",
    "sun_shadow",
    "terrain_skyline",
    "evidence_review",
]


class BusyError(Exception):
    """A deep job is already running; the caller should get a 429-style reply."""


class RateLimitedError(Exception):
    """The model/provider answered 429."""


class IllegalTransitionError(ValueError):
    """An attempt to move a job to a state its current state forbids."""


class DeepStep:
    def __init__(self, name):
        self.name = name
        self.status = "queued"  # queued | running | done | failed | skipped
        self.detail = ""

    def to_dict(self):
        return {"name": self.name, "status": self.status, "detail": self.detail}


class DeepJob:
    def __init__(self, job_id, source_job_id, timeout_seconds=3600):
        self.job_id = job_id
        self.source_job_id = source_job_id
        self.timeout_seconds = timeout_seconds
        self.status = "queued"
        self.steps = [DeepStep(name) for name in STEP_NAMES]
        self.result = None
        self.error = ""
        self.started_at = None

    # -- transitions ------------------------------------------------------
    def _transition(self, new_status):
        allowed = {
            "queued": {"running", "failed"},
            "running": {"done", "failed", "rate_limited", "timed_out"},
        }
        if self.status in TERMINAL_STATES:
            raise IllegalTransitionError(
                f"job {self.job_id} is terminal ({self.status}); cannot go to {new_status}"
            )
        if new_status not in allowed.get(self.status, set()):
            raise IllegalTransitionError(
                f"job {self.job_id}: {self.status} -> {new_status} is not allowed"
            )
        self.status = new_status

    def step(self, name):
        for s in self.steps:
            if s.name == name:
                return s
        raise KeyError(name)

    def run_step(self, runner, name, timeout_seconds=60):
        """Run one named step through a script runner.

        A script failure marks only that step failed; the job keeps going.
        A script timeout marks the whole job timed_out (the merged worker
        must then release the queue slot — see DeepQueue.release).
        """
        s = self.step(name)
        s.status = "running"
        try:
            out = runner.run(name, timeout_seconds=timeout_seconds)
            s.status = "done"
            s.detail = out
            return out
        except TimeoutError:
            s.status = "failed"
            s.detail = "script timed out"
            self._transition("timed_out")
            self.error = f"step {name} timed out"
            raise
        except Exception as exc:  # noqa: BLE001 - mock runner failure modes
            s.status = "failed"
            s.detail = str(exc)
            return None

    def check_timeout(self, now=None):
        """Move a running, over-budget job to timed_out. Returns True if it did."""
        if self.status != "running" or self.started_at is None:
            return False
        if (now if now is not None else time.time()) - self.started_at > self.timeout_seconds:
            self._transition("timed_out")
            self.error = "deep job exceeded its time budget"
            return True
        return False

    def mark_rate_limited(self, error="provider rate limit (429)"):
        self._transition("rate_limited")
        self.error = error

    def mark_failed(self, error):
        self._transition("failed")
        self.error = error

    # -- result gating: the "never invent coordinates" rule ----------------
    @staticmethod
    def finalize_result(result):
        """Return a sanitised copy of a deep result.

        Coordinates survive ONLY if all of these hold:
          * confidence == "high"
          * evidence is a non-empty list
          * evidence_strength >= EVIDENCE_THRESHOLD
          * latitude/longitude are in range
        Otherwise coordinates are stripped, can_pinpoint is False, and the
        reason is recorded. This is the rule the merged code must also
        enforce, at the boundary where a model/script result becomes a
        user-visible answer — never trust the model to self-enforce it.
        """
        out = dict(result or {})
        lat, lon = out.get("latitude"), out.get("longitude")
        evidence = out.get("evidence") or []
        strength = out.get("evidence_strength", 0) or 0
        in_range = (
            isinstance(lat, (int, float)) and isinstance(lon, (int, float))
            and -90 <= lat <= 90 and -180 <= lon <= 180
        )
        strong = (
            out.get("confidence") == "high"
            and bool(evidence)
            and strength >= EVIDENCE_THRESHOLD
            and in_range
        )
        if strong:
            out["can_pinpoint"] = True
            out.pop("coordinates_withheld", None)
        else:
            if lat is not None or lon is not None:
                out["coordinates_withheld"] = "weak evidence"
            out["latitude"] = None
            out["longitude"] = None
            out["can_pinpoint"] = False
        return out

    def mark_done(self, result):
        self.result = self.finalize_result(result)
        self._transition("done")

    def to_dict(self):
        return {
            "job_id": self.job_id,
            "source_job_id": self.source_job_id,
            "status": self.status,
            "steps": [s.to_dict() for s in self.steps],
            "result": self.result,
            "error": self.error,
        }


class DeepQueue:
    """One deep job at a time, mirroring the MVP's one-photo-at-a-time rule."""

    def __init__(self):
        self._lock = threading.Lock()
        self.current = None

    def try_start(self, job):
        with self._lock:
            if self.current is not None:
                raise BusyError("a deep job is already running")
            job.started_at = time.time()
            job._transition("running")
            self.current = job
            return job

    def release(self, job):
        with self._lock:
            if self.current is job:
                self.current = None


class FakeScriptRunner:
    """Stand-in for geo-sleuth scripts: name -> (exit_code, stdout, delay_s)."""

    def __init__(self, outputs):
        self.outputs = outputs

    def run(self, name, timeout_seconds=60):
        exit_code, stdout, delay = self.outputs.get(name, (0, "ok", 0))
        if delay > timeout_seconds:
            raise TimeoutError(f"{name} exceeded {timeout_seconds}s")
        if exit_code != 0:
            raise RuntimeError(f"{name} failed with exit code {exit_code}")
        return stdout


def parse_model_response(status_code, body_text):
    """Mirror app.py's model-response handling, including the 429 mapping.

    429 -> RateLimitedError (must become a rate_limited job, not failed).
    Non-200 -> RuntimeError. Malformed JSON -> ValueError, and the caller
    must never turn that into a location.
    """
    if status_code == 429:
        raise RateLimitedError("provider rate limit (429)")
    if status_code != 200:
        raise RuntimeError(f"model API returned HTTP {status_code}")
    text = (body_text or "").strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except Exception:
        m = re.search(r"\{.*\}", text, re.DOTALL)
        if m:
            return json.loads(m.group(0))
        raise ValueError("model did not return JSON")


# ---------------------------------------------------------------------------
# Mock model HTTP server (local only, no real provider, no key)
# ---------------------------------------------------------------------------

class _MockModelHandler(BaseHTTPRequestHandler):
    mode = "ok"  # set by tests: ok | rate_limited | malformed

    def log_message(self, *args):
        pass

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        self.rfile.read(length)
        if self.mode == "rate_limited":
            body = json.dumps({"error": "rate limit"}).encode()
            self.send_response(429)
        elif self.mode == "malformed":
            body = b"this is not json at all"
            self.send_response(200)
        else:
            inner = {
                "location_name": "Mock Bay", "latitude": 1.0, "longitude": 2.0,
                "confidence": "low", "can_identify": False,
            }
            body = json.dumps({
                "choices": [{"message": {"content": json.dumps(inner)}}],
            }).encode()
            self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def _post_to_mock_model(port):
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}/v1/chat/completions",
        data=json.dumps({"model": "mock", "messages": []}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, resp.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestDeepTransitions(unittest.TestCase):
    def test_queued_to_running_to_done(self):
        job = DeepJob("d1", "fast1")
        queue = DeepQueue()
        queue.try_start(job)
        self.assertEqual(job.status, "running")
        job.mark_done({"latitude": None, "longitude": None, "confidence": "low",
                       "evidence": [], "evidence_strength": 0})
        queue.release(job)
        self.assertEqual(job.status, "done")
        self.assertIsNone(job.result["latitude"])
        self.assertFalse(job.result["can_pinpoint"])

    def test_terminal_state_is_immutable(self):
        job = DeepJob("d1", "fast1")
        queue = DeepQueue()
        queue.try_start(job)
        job.mark_done({})
        with self.assertRaises(IllegalTransitionError):
            job.mark_failed("too late")
        with self.assertRaises(IllegalTransitionError):
            job._transition("running")

    def test_illegal_transition_from_queued(self):
        job = DeepJob("d1", "fast1")
        with self.assertRaises(IllegalTransitionError):
            job.mark_done({})  # queued -> done is not a legal jump

    def test_one_deep_at_a_time(self):
        queue = DeepQueue()
        first = DeepJob("d1", "fast1")
        second = DeepJob("d2", "fast2")
        queue.try_start(first)
        with self.assertRaises(BusyError):
            queue.try_start(second)
        self.assertEqual(second.status, "queued")
        # The first job's slot is still held; the second must not have run.
        self.assertIs(queue.current, first)

    def test_second_deep_allowed_after_first_finishes(self):
        queue = DeepQueue()
        first = DeepJob("d1", "fast1")
        second = DeepJob("d2", "fast2")
        queue.try_start(first)
        first.mark_done({})
        queue.release(first)
        queue.try_start(second)
        self.assertEqual(second.status, "running")

    def test_rate_limited_releases_slot_and_preserves_log(self):
        queue = DeepQueue()
        job = DeepJob("d1", "fast1")
        queue.try_start(job)
        job.step("osm_candidates").status = "done"
        job.step("osm_candidates").detail = "12 candidates"
        job.mark_rate_limited()
        queue.release(job)
        self.assertEqual(job.status, "rate_limited")
        self.assertEqual(job.step("osm_candidates").detail, "12 candidates")
        # A new deep job may now start; the UI must say "wait", not "failed".
        queue.try_start(DeepJob("d2", "fast2"))

    def test_timeout_transitions_and_releases_slot(self):
        queue = DeepQueue()
        job = DeepJob("d1", "fast1", timeout_seconds=10)
        queue.try_start(job)
        job.started_at = time.time() - 11  # simulate a long-running job
        self.assertTrue(job.check_timeout())
        self.assertEqual(job.status, "timed_out")
        queue.release(job)
        self.assertIsNone(queue.current)

    def test_not_yet_over_budget_does_not_time_out(self):
        job = DeepJob("d1", "fast1", timeout_seconds=3600)
        queue = DeepQueue()
        queue.try_start(job)
        self.assertFalse(job.check_timeout())
        self.assertEqual(job.status, "running")


class TestDeepEvidenceGating(unittest.TestCase):
    def test_weak_evidence_strips_coordinates(self):
        result = DeepJob.finalize_result({
            "latitude": 20.62, "longitude": 92.32, "confidence": "low",
            "evidence": ["yellow building", "sea"], "evidence_strength": 0.3,
        })
        self.assertIsNone(result["latitude"])
        self.assertIsNone(result["longitude"])
        self.assertFalse(result["can_pinpoint"])
        self.assertEqual(result["coordinates_withheld"], "weak evidence")

    def test_empty_evidence_strips_coordinates(self):
        result = DeepJob.finalize_result({
            "latitude": 20.62, "longitude": 92.32, "confidence": "high",
            "evidence": [], "evidence_strength": 0.9,
        })
        self.assertIsNone(result["latitude"])
        self.assertFalse(result["can_pinpoint"])

    def test_medium_confidence_below_threshold_strips(self):
        result = DeepJob.finalize_result({
            "latitude": 20.62, "longitude": 92.32, "confidence": "medium",
            "evidence": ["resort on OSM"], "evidence_strength": 0.6,
        })
        self.assertIsNone(result["latitude"])
        self.assertFalse(result["can_pinpoint"])

    def test_out_of_range_coordinates_stripped(self):
        result = DeepJob.finalize_result({
            "latitude": 200.0, "longitude": 92.32, "confidence": "high",
            "evidence": ["x"], "evidence_strength": 0.95,
        })
        self.assertIsNone(result["latitude"])
        self.assertFalse(result["can_pinpoint"])

    def test_strong_evidence_keeps_coordinates(self):
        result = DeepJob.finalize_result({
            "latitude": 20.62, "longitude": 92.32, "confidence": "high",
            "evidence": ["OSM resort matches building + shoreline bearing"],
            "evidence_strength": 0.85,
        })
        self.assertEqual(result["latitude"], 20.62)
        self.assertEqual(result["longitude"], 92.32)
        self.assertTrue(result["can_pinpoint"])
        self.assertNotIn("coordinates_withheld", result)

    def test_no_coordinates_is_not_an_error(self):
        result = DeepJob.finalize_result({
            "latitude": None, "longitude": None, "confidence": "low",
            "evidence": ["generic tropical resort"], "evidence_strength": 0.2,
        })
        self.assertIsNone(result["latitude"])
        self.assertFalse(result["can_pinpoint"])
        # No coordinates were supplied, so there is nothing to "withhold".
        self.assertNotIn("coordinates_withheld", result)


class TestDeepScriptsAndModel(unittest.TestCase):
    def test_script_failure_marks_step_only_and_job_continues(self):
        job = DeepJob("d1", "fast1")
        queue = DeepQueue()
        queue.try_start(job)
        runner = FakeScriptRunner({"osm_candidates": (1, "", 0)})
        self.assertIsNone(job.run_step(runner, "osm_candidates"))
        self.assertEqual(job.step("osm_candidates").status, "failed")
        self.assertEqual(job.status, "running")  # job is NOT failed by one step
        job.mark_done({"latitude": None, "longitude": None, "confidence": "low",
                       "evidence": ["clue extraction only"], "evidence_strength": 0.2})
        self.assertEqual(job.status, "done")

    def test_script_timeout_becomes_job_timeout(self):
        job = DeepJob("d1", "fast1")
        queue = DeepQueue()
        queue.try_start(job)
        runner = FakeScriptRunner({"terrain_skyline": (0, "ok", 120)})
        with self.assertRaises(TimeoutError):
            job.run_step(runner, "terrain_skyline", timeout_seconds=5)
        self.assertEqual(job.status, "timed_out")
        queue.release(job)
        self.assertIsNone(queue.current)

    def test_malformed_model_json_never_becomes_a_location(self):
        with self.assertRaises(ValueError):
            parse_model_response(200, "this is not json at all")
        # A caller that catches that error must fail the job, not invent.
        job = DeepJob("d1", "fast1")
        queue = DeepQueue()
        queue.try_start(job)
        try:
            parse_model_response(200, "this is not json at all")
        except ValueError as exc:
            job.mark_failed(str(exc))
        self.assertEqual(job.status, "failed")
        self.assertIsNone(job.result)

    def test_429_maps_to_rate_limited_not_failed(self):
        with self.assertRaises(RateLimitedError):
            parse_model_response(429, '{"error": "rate limit"}')
        job = DeepJob("d1", "fast1")
        queue = DeepQueue()
        queue.try_start(job)
        try:
            parse_model_response(429, '{"error": "rate limit"}')
        except RateLimitedError as exc:
            job.mark_rate_limited(str(exc))
        self.assertEqual(job.status, "rate_limited")
        self.assertNotEqual(job.status, "failed")


class TestMockModelServer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), _MockModelHandler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def test_mock_ok_response_parses(self):
        _MockModelHandler.mode = "ok"
        code, body = _post_to_mock_model(self.port)
        parsed = parse_model_response(code, body)
        # The mock returns a low-confidence, unidentified answer; the
        # gating rule must still strip any coordinates it might carry.
        self.assertEqual(parsed["choices"][0]["message"]["content"][:1], "{")

    def test_mock_rate_limited_response_maps(self):
        _MockModelHandler.mode = "rate_limited"
        code, body = _post_to_mock_model(self.port)
        with self.assertRaises(RateLimitedError):
            parse_model_response(code, body)

    def test_mock_malformed_response_is_rejected(self):
        _MockModelHandler.mode = "malformed"
        code, body = _post_to_mock_model(self.port)
        with self.assertRaises(ValueError):
            parse_model_response(code, body)


if __name__ == "__main__":
    unittest.main()
