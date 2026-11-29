#!/usr/bin/env python3
"""Photo Locator — Phase A deep-job queue + worker (Platform stream).

Replaces the current shape in ``app.py``:

* today: ``POST /api/deep`` checks a module-global lock, returns 429
  if anything is running, otherwise starts a daemon thread that runs
  the whole deep investigation inline. If the server dies, the job
  is gone; if the model hangs, the thread hangs with it.
* Phase A: ``POST /api/deep`` writes the job + a queue row to the
  SQLite store and returns immediately with the deep job id. A
  separate worker process (or thread) claims one item at a time,
  runs it with a hard overall deadline, and writes every step to the
  store as it happens, so a failure still leaves a partial report.

This module is transport-free: it does not know HTTP, and it does not
import ``app`` or ``deep``. The caller injects a ``runner`` — a
function ``runner(deep_job_id, store, on_step)`` that performs one
deep investigation. In production the runner wraps
``deep_module.run_deep``; in tests it is a fake. That split is what
makes the queue testable without a network or a model.

Timeouts (plan sections 4, 6, 8)
---------------------------------
* Per model/script call: 60 s for geo-sleuth scripts (today's
  ``timeout_per_script``), 120 s for a model call — enforced by the
  runner / ``deep.py``, not here.
* Per deep job (overall deadline): 300 s. The plan's deep-path
  target is < 5 minutes for 90% of jobs, with a hard timeout and a
  partial report. ``run_step_with_timeout`` is the primitive the
  runner uses to enforce a per-step budget; the worker enforces the
  overall budget by running the whole job in a thread and joining
  with the deadline.
* A timeout is a *result*, not a crash: the job is marked failed
  with error ``"Deep job timed out after Ns; partial results below"``
  and whatever steps were already stored stay stored. The UI must
  show that partial report, not a bare error (Gate A).

Retry budget: max 1 attempt by default (plan section 6: retry max 1).
An interrupted job is requeued on startup only while attempts remain;
see ``Store.requeue_interrupted``.
"""

import concurrent.futures
import threading
import time

DEFAULT_JOB_TIMEOUT_S = 300          # 5 minutes, plan section 8
DEFAULT_STEP_TIMEOUT_S = 120         # matches the model-call timeout
DEFAULT_POLL_INTERVAL_S = 2.0
WORKER_ID_PREFIX = "worker"


class StepTimeoutError(TimeoutError):
    """A single step exceeded its time budget."""


class JobTimeoutError(TimeoutError):
    """The whole deep job exceeded its overall deadline."""


def run_step_with_timeout(fn, timeout_s=DEFAULT_STEP_TIMEOUT_S, *args, **kwargs):
    """Run ``fn(*args, **kwargs)`` with a hard timeout.

    Returns fn's return value. Raises StepTimeoutError on timeout.
    Uses a one-shot thread pool; the timed-out call may keep running
    in its thread, so ``fn`` must be safe to abandon (no shared
    mutable state that a second run would corrupt). Model calls and
    geo-sleuth script runs satisfy that: they are side-effect free
    apart from writing their own step row.
    """
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(fn, *args, **kwargs)
        try:
            return future.result(timeout=timeout_s)
        except concurrent.futures.TimeoutError:
            raise StepTimeoutError(
                f"Step timed out after {timeout_s}s"
            ) from None


def run_job_once(store, deep_job_id, runner, worker_id="worker-1",
                 job_timeout_s=DEFAULT_JOB_TIMEOUT_S):
    """Claim-free single execution of one queued deep job.

    Used by the worker loop after ``claim_next`` and directly by
    tests. Assumes the queue row is already 'running' (claimed).
    Writes the final status to both the deep job and the queue row.
    Never raises: every failure path is recorded in the store.
    """
    started = time.time()
    try:
        result = _run_with_deadline(
            runner, (deep_job_id, store), job_timeout_s
        )
    except JobTimeoutError:
        store.update_deep_job(
            deep_job_id,
            status="failed",
            error=f"Deep job timed out after {job_timeout_s}s;"
                  " partial results below.",
        )
        store.complete_queue_item(
            deep_job_id, status="failed",
            error=f"timeout after {job_timeout_s}s",
        )
        return {"deep_job_id": deep_job_id, "status": "failed",
                "error": "timeout", "partial": True}
    except Exception as exc:  # runner failure: partial report, not a crash
        store.update_deep_job(
            deep_job_id, status="failed", error=str(exc)[:500]
        )
        store.complete_queue_item(
            deep_job_id, status="failed", error=str(exc)[:500]
        )
        return {"deep_job_id": deep_job_id, "status": "failed",
                "error": str(exc)[:500], "partial": True}

    # Runner finished: honour the status it recorded, defaulting to done.
    deep = store.get_deep_job(deep_job_id, public=False) or {}
    status = deep.get("status") or "done"
    if status in ("done", "failed"):
        store.complete_queue_item(
            deep_job_id,
            status=status,
            error=deep.get("error", ""),
        )
    else:
        # Runner left the job in a non-terminal state (e.g. it only
        # wrote steps). Close it as done so the queue does not stick.
        store.update_deep_job(deep_job_id, status="done")
        store.complete_queue_item(deep_job_id, status="done")
        status = "done"
    return {"deep_job_id": deep_job_id, "status": status,
            "duration_ms": int((time.time() - started) * 1000),
            "result": result}


def _run_with_deadline(fn, args, timeout_s):
    """Run fn(*args) in a thread; raise JobTimeoutError past the deadline."""
    done = threading.Event()
    box = {}

    def _target():
        try:
            box["value"] = fn(*args)
        except Exception as exc:  # noqa: BLE001 - re-raised in the caller
            box["error"] = exc
        finally:
            done.set()

    thread = threading.Thread(target=_target, daemon=True)
    thread.start()
    if not done.wait(timeout=timeout_s):
        raise JobTimeoutError(f"job exceeded {timeout_s}s")
    if "error" in box:
        raise box["error"]
    return box.get("value")


def worker_loop(store, runner, worker_id="worker-1", stop_event=None,
                poll_interval_s=DEFAULT_POLL_INTERVAL_S,
                job_timeout_s=DEFAULT_JOB_TIMEOUT_S,
                max_jobs=None):
    """Claim and run queued deep jobs, one at a time, until stopped.

    ``max_jobs`` is a test hook (None = run forever). Returns the
    number of jobs processed. Idle polls sleep ``poll_interval_s``;
    the loop never busy-spins. A KeyboardInterrupt / stop_event ends
    the loop cleanly — a job already running is left 'running' in
    the store and is requeued by the next startup's crash recovery.
    """
    stop = stop_event or threading.Event()
    processed = 0
    while not stop.is_set():
        deep_job_id = store.claim_next(worker_id)
        if deep_job_id is None:
            stop.wait(poll_interval_s)
            continue
        run_job_once(store, deep_job_id, runner, worker_id=worker_id,
                     job_timeout_s=job_timeout_s)
        processed += 1
        if max_jobs is not None and processed >= max_jobs:
            return processed
    return processed


# ----------------------------------------------------------------------
# API contract for the transport layer (what app.py / FastAPI must do).
# This is a spec, not code that runs here — see health_spec.md.
# ----------------------------------------------------------------------
API_CONTRACT = """
POST /api/deep
  Body:    {"job_id": "<fast job id>"}
  On success (202): {"deep_job_id": "<id>", "status": "queued"}
  Behaviour: create the deep job row + queue row in the store, then
  return immediately. NEVER run the investigation in the request
  handler. NEVER return 429 because another job is running — the
  queue is the waiting room; the user-visible rule stays "one photo
  at a time" only in the sense that one deep job runs at a time,
  while others wait visibly queued.
  If the source photo file is missing: 404, as today.

GET /api/deep/<deep_job_id>
  Returns the stored public deep job, including steps written so
  far, hypotheses, candidates, evidence, conclusion, and a
  cost summary (see logging_spec.md). A job that timed out returns
  status "failed" WITH its partial steps — never a bare error.

GET /api/deep/<deep_job_id>/report
  Printable report built from the stored job, identical in content
  to today's deep_report_html, but read from the store so it works
  after a restart.

GET /api/health  — see health_spec.md
GET /api/status  — {"busy": <bool>, "queue_depth": <int>}
"""
