"""Deep-job worker for the v6 backend.

The runner signature matches ``deep_queue.run_job_once``:
``runner(deep_job_id, store)``. The worker:

1. loads the source fast job from the store (upload path, server-side only);
2. runs the legacy v5 ``deep.run_deep`` pipeline (forensic rules and
   gate unchanged — the plan says keep ``deep.py``'s pure functions),
   with a model caller injected that captures usage and enforces the
   per-step timeout (120 s) and the retry budget (max 1, transient
   only) from the model-cost stream;
3. persists every step to SQLite live via the ``on_step`` callback,
   so a crash or a timeout leaves a partial report, never a bare error;
4. runs the verification pipeline in AUDIT mode (verification.py):
   no real pair has passed yet, so it records the known failure and
   the job falls back to a ranked lead, never a pinpoint;
5. writes the cost summary from the store (tokens/cost only when
   the provider reported them — never invented).

The 300 s overall deadline is enforced by ``deep_queue`` around
this runner, not here. A timeout therefore marks the job failed
with its partial steps intact.
"""
import sys
import time
from pathlib import Path

# MVP root: backend/ -> v6/ -> phaseA/ -> photo-locator-mvp/.
# parents[0] is the immediate parent, so the MVP root is parents[2].
MVP_ROOT = Path(__file__).resolve().parents[2]


def load_deep_module():
    """Import the legacy v5 deep module (read-only use)."""
    if str(MVP_ROOT) not in sys.path:
        sys.path.insert(0, str(MVP_ROOT))
    import deep as deep_module
    return deep_module


def make_model_caller(store, deep_job_id, cfg, base_caller):
    """Wrap a model caller with usage capture + per-step timeout.

    ``base_caller`` is ``deep.call_model`` (or a test fake). The
    wrapper runs it with the 120 s step timeout, classifies failures
    with the model-cost rules, retries transient failures once, and
    records every call (including empty/rate-limited ones) in the
    store. The wrapped caller must return the raw model text, as
    ``deep.call_model`` does; usage capture needs the response body,
    which the legacy caller does not return, so token counts stay
    unknown for legacy calls and cost is reported as unknown rather
    than invented. The v6 fast path (model_client) captures usage
    directly; the deep path inherits this limitation until deep.py
    itself returns usage — recorded honestly here.
    """
    from deep_queue import DEFAULT_STEP_TIMEOUT_S, run_step_with_timeout
    from model_cost import classify_model_error, should_retry

    def caller(base_url, model, token, messages, **kwargs):
        attempts = 0
        while True:
            started = time.time()
            try:
                text = run_step_with_timeout(
                    base_caller, DEFAULT_STEP_TIMEOUT_S,
                    base_url, model, token, messages, **kwargs)
                store.record_model_call(
                    step="deep-model", model=model, provider="tokenharbor",
                    status="ok", duration_ms=int((time.time() - started) * 1000),
                    deep_job_id=deep_job_id)
                return text
            except Exception as exc:
                duration_ms = int((time.time() - started) * 1000)
                message = str(exc)
                kind = classify_model_error(None, message)["kind"]
                if "429" in message:
                    kind = "rate_limited"
                elif "empty content" in message.lower():
                    kind = "empty_content"
                status = kind if kind in ("rate_limited", "empty_content") else "failed"
                store.record_model_call(
                    step="deep-model", model=model, provider="tokenharbor",
                    status=status, duration_ms=duration_ms,
                    error=message[:500], deep_job_id=deep_job_id)
                attempts += 1
                if not should_retry(kind, attempts):
                    raise
    return caller


def run_deep_v6(deep_job_id, store, data_dir=None, deep_module=None):
    """Run one queued deep job. Never raises; failures are recorded."""
    from config import load_config
    from verification import audit_verification

    data_dir = Path(data_dir) if data_dir else Path(__file__).resolve().parent / "data"
    cfg = load_config(data_dir)
    source = store.get_deep_job(deep_job_id, public=False) or {}
    source_job_id = source.get("source_job_id")
    fast = store.get_job(source_job_id, public=False) if source_job_id else None
    upload_path = (fast or {}).get("upload_path") or ""
    if not upload_path or not Path(upload_path).is_file():
        store.update_deep_job(deep_job_id, status="failed",
                              error="Photo file for that job is no longer available.")
        return {"deep_job_id": deep_job_id, "status": "failed"}
    if deep_module is None:
        try:
            deep_module = load_deep_module()
        except Exception as exc:
            store.update_deep_job(deep_job_id, status="failed",
                                  error=f"Deep module not available: {exc}")
            return {"deep_job_id": deep_job_id, "status": "failed"}
    if not cfg.get("base_url") or not cfg.get("model"):
        store.update_deep_job(deep_job_id, status="needs_model",
                              error="No AI model configured. Set one in /admin first.")
        return {"deep_job_id": deep_job_id, "status": "needs_model"}

    def on_step(job):
        try:
            public = job.to_public_dict()
            for step in public.get("steps") or []:
                store.log_step(deep_job_id, step.get("name"), step.get("status"),
                               detail=step.get("detail") or "",
                               output=step.get("output"),
                               duration_ms=step.get("duration_ms"))
            store.set_hypotheses(deep_job_id, public.get("hypotheses") or [])
            store.set_candidates(deep_job_id, public.get("candidates") or [])
        except Exception:
            pass

    try:
        job = deep_module.create_deep_job(source_job_id, upload_path)
        job.job_id = deep_job_id
        job.__dict__["on_step"] = on_step
        scripts_dir = MVP_ROOT / "geo-sleuth" / "skills" / "geo-sleuth" / "scripts"
        satellite_dir = data_dir / "satellite"
        satellite_dir.mkdir(parents=True, exist_ok=True)
        caller = make_model_caller(store, deep_job_id, cfg, deep_module.call_model)
        deep_module.run_deep(
            job, base_url=cfg["base_url"], model=cfg["model"],
            token=cfg.get("api_key", ""), scripts_dir=scripts_dir,
            model_caller=caller, timeout_per_script=60,
            satellite_dir=satellite_dir)
        public = job.to_public_dict()
    except Exception as exc:
        store.update_deep_job(deep_job_id, status="failed", error=str(exc)[:500])
        return {"deep_job_id": deep_job_id, "status": "failed",
                "error": str(exc)[:500], "partial": True}

    # Persist the finished run, then the v6 audit stage.
    for step in public.get("steps") or []:
        store.log_step(deep_job_id, step.get("name"), step.get("status"),
                       detail=step.get("detail") or "",
                       output=step.get("output"),
                       duration_ms=step.get("duration_ms"))
    for line in public.get("evidence") or []:
        store.add_evidence(deep_job_id, line)
    store.set_hypotheses(deep_job_id, public.get("hypotheses") or [])
    store.set_candidates(deep_job_id, public.get("candidates") or [])
    store.set_extra(deep_job_id, "deep", "scene_type", public.get("scene_type") or "unknown")
    store.set_extra(deep_job_id, "deep", "scene_classification",
                    public.get("scene_classification"))
    store.set_extra(deep_job_id, "deep", "pinpoint_gate", public.get("pinpoint_gate") or {})
    store.set_extra(deep_job_id, "deep", "missing_evidence",
                    public.get("missing_evidence") or [])
    store.set_extra(deep_job_id, "deep", "falsification_table",
                    public.get("falsification_table") or [])
    store.set_extra(deep_job_id, "deep", "evidence_layers",
                    public.get("evidence_layers") or {})
    store.set_extra(deep_job_id, "deep", "forensic_checklist",
                    public.get("forensic_checklist") or [])
    store.set_extra(deep_job_id, "deep", "forensic_rejections",
                    public.get("forensic_rejections") or [])
    store.set_extra(deep_job_id, "deep", "ranked_candidates",
                    public.get("ranked_candidates") or public.get("candidates") or [])
    store.set_extra(deep_job_id, "deep", "leading_candidate",
                    public.get("leading_candidate"))
    store.set_extra(deep_job_id, "deep", "verifications",
                    public.get("verifications") or [])
    # Verification audit: no live stages run here (no network in the
    # audit itself); it records the known failure and the gate.
    verification = audit_verification()
    store.set_extra(deep_job_id, "deep", "verification", verification)
    store.set_extra(deep_job_id, "deep", "geoclip_candidates", [])
    store.set_extra(deep_job_id, "deep", "mapillary_images", [])
    counts = store.model_call_counts(deep_job_id=deep_job_id)
    cost = {
        "calls": counts.get("calls", 0),
        "ok_calls": counts.get("ok_calls", 0),
        "empty_calls": counts.get("empty_calls", 0),
        "rate_limited_calls": counts.get("rate_limited_calls", 0),
        "failed_calls": counts.get("failed_calls", 0),
        "prompt_tokens": counts.get("prompt_tokens") or None,
        "completion_tokens": counts.get("completion_tokens") or None,
        "cost_usd": counts.get("cost_usd") or None,
        "allowance_charge_usd": counts.get("cost_usd") or None,
        "list_cost_usd": counts.get("cost_usd") or None,
        "duration_ms": counts.get("duration_ms") or None,
        "note": ("Token counts are null because the legacy deep caller "
                 "does not return response usage; they are unknown, "
                 "never invented."),
    }
    store.set_extra(deep_job_id, "deep", "cost", cost)
    status = public.get("status") or "done"
    store.update_deep_job(
        deep_job_id, status=status,
        conclusion=public.get("conclusion") or "",
        latitude=public.get("latitude"), longitude=public.get("longitude"),
        confidence=public.get("confidence") or "low",
        can_pinpoint=bool(public.get("can_pinpoint")),
        error=public.get("error") or "")
    return {"deep_job_id": deep_job_id, "status": status}
