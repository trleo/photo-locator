"""OpenAI-compatible vision-model client for the v6 backend.

Wires the model-cost stream into real calls (the gap the stream
audited: v5 ``call_model`` discarded ``body["usage"]``, so the app
could not report tokens or cost at all).

Rules (plan section 6, model-cost stream):
* No model call may set a coordinate. Models propose, code disposes.
* Timeout per call (default 45 s fast, 120 s deep step) and a hard
  per-step budget from ``model_cost.step_budgets``.
* Max 1 retry, transient transport/5xx only. 402, 429 and empty
  content are never retried; empty content is a logged model
  failure, not a retry loop.
* Usage is captured with ``parse_usage`` and recorded in the store
  via ``store.record_model_call``. When the provider reports no
  usage, tokens and cost stay ``None`` — never invented.
* A model that fails the Agent Pass preflight is never called.
"""
import json
import re
import time
import urllib.error
import urllib.request

from model_cost import (DEEP_BUDGET_SECONDS, FAST_BUDGET_SECONDS,
                        classify_model_error, estimate_cost, parse_usage,
                        preflight_model, should_retry, step_budgets)

BROWSER_USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) "
    "AppleWebKit/537.36 Chrome/120 Safari/537.36"
)

SYSTEM_PROMPT = (
    "You identify where a photo was taken. Answer ONLY with JSON, no other text. "
    "Keys: location_name (string or null), country (string or null), "
    "city (string or null), area (string or null), latitude (number or null), "
    "longitude (number or null), confidence ('low'|'medium'|'high'), "
    "can_identify (boolean), clues (array of short strings), reasoning (string). "
    "If you cannot reliably identify the location, set can_identify=false, "
    "latitude/longitude=null, confidence='low', and say what would help. "
    "Never invent a precise street address or coordinates you are not confident about."
)

FAST_TIMEOUT_S = 45
DEEP_STEP_TIMEOUT_S = 120

# Models verified in this project (2026-11-29) as included in the
# user's TokenHarbor Agent Pass. GLM 5.3 Flash is the configured
# model and was proven working live; the others are the Pass's
# listed flash models. The model-cost stream's preflight needs
# live price data to decide, so this list is the fallback when no
# prices are supplied — a model here is callable, a model on the
# known-excluded list is not, and anything else is unconfirmed.
KNOWN_INCLUDED_MODELS = frozenset({
    "glm-5.3-flash", "gpt-5.6-luna", "mimo-v2.5-pro",
    "qwen3.8-flash", "deepseek-v4.1-flash", "mimo-v2.6-flash",
})


def preflight_for_call(model, price_in_per_m=None, price_out_per_m=None):
    """Preflight for a real call: known-included first, then the
    model-cost rule with prices, then the known-excluded list.
    Returns (ok, reason)."""
    from model_cost import AGENT_PASS_EXCLUDED_KNOWN, preflight_model

    if model in AGENT_PASS_EXCLUDED_KNOWN:
        return False, (f"Model '{model}' is not included in the Agent Pass. "
                       "Use an included model or upgrade / top up first.")
    if model in KNOWN_INCLUDED_MODELS:
        return True, "Model is included in the Agent Pass (verified in this project)."
    return preflight_model(model, price_in_per_m, price_out_per_m)


def image_to_base64_jpeg(path):
    """Base64 JPEG of an image, long edge capped at 1024 (v5 rule:
    some proxies count image data very heavily)."""
    import base64
    import io

    from PIL import Image

    with Image.open(path) as img:
        img = img.convert("RGB")
        img.thumbnail((1024, 1024))
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=85)
        return base64.b64encode(buf.getvalue()).decode()


def parse_model_json(text):
    """Parse a model reply the v5 way: strip fences, take the first
    complete JSON object. Raises ValueError on empty or non-JSON."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Model returned empty content. Please try again.")
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    try:
        result = json.loads(text)
        if isinstance(result, dict):
            return result
    except Exception:
        pass
    start = text.find("{")
    if start >= 0:
        try:
            result, _end = json.JSONDecoder().raw_decode(text[start:])
            if isinstance(result, dict):
                return result
        except Exception:
            pass
    raise ValueError(f"Model did not return JSON: {text[:500]}")


def call_chat_completions(base_url, model, token, messages,
                          timeout_s=FAST_TIMEOUT_S, max_tokens=1500):
    """One chat-completions call. Returns (body_dict, usage_or_None).

    Raises RuntimeError with a classified kind in the message:
    ``not_in_plan`` (402), ``rate_limited`` (429), ``empty_content``,
    ``transient`` (transport/5xx/timeout) or ``bad_request`` (400).
    """
    from config import normalise_base_url

    url = normalise_base_url(base_url) + "/chat/completions"
    payload = {
        "model": model,
        "temperature": 0.2,
        "max_tokens": max_tokens,
        "messages": messages,
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token or ''}",
            "User-Agent": BROWSER_USER_AGENT,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            body = json.loads(resp.read().decode())
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode(errors="ignore")[:500]
        kind = classify_model_error(exc.code, detail)["kind"]
        raise RuntimeError(f"Model API returned HTTP {exc.code} [{kind}]: {detail}")
    except Exception as exc:  # transport error / timeout
        kind = classify_model_error(None, str(exc))["kind"]
        raise RuntimeError(f"Model API call failed [{kind}]: {exc}")
    usage = parse_usage(body)
    try:
        text = body["choices"][0]["message"].get("content")
    except Exception:
        text = None
    if not isinstance(text, str) or not text.strip():
        raise RuntimeError("Model returned empty content [empty_content]. "
                           "Please try again.")
    return body, usage


def call_with_retry(base_url, model, token, messages, timeout_s=FAST_TIMEOUT_S,
                    max_tokens=1500):
    """Call with the retry budget: max 1 retry, transient only."""
    attempts = 0
    while True:
        try:
            return call_chat_completions(base_url, model, token, messages,
                                         timeout_s=timeout_s,
                                         max_tokens=max_tokens)
        except RuntimeError as exc:
            message = str(exc)
            kind = "transient"
            for candidate in ("not_in_plan", "rate_limited", "empty_content",
                              "transient", "bad_request", "unknown"):
                if f"[{candidate}]" in message:
                    kind = candidate
                    break
            attempts += 1
            if not should_retry(kind, attempts):
                raise
            # One retry, transient only. Any other kind re-raises above.


def locate_with_model(cfg, image_b64, store=None, job_id=None,
                      price_in_per_m=None, price_out_per_m=None,
                      boost=1.0):
    """Fast locate: one vision call for one photo.

    Returns (result_dict, cost_dict_or_None). The result is the v5
    JSON shape. The cost dict is None when the provider reported no
    usage or no prices were supplied — never invented.
    Raises RuntimeError on model failure (classified kind in message).
    """
    model = cfg.get("model") or ""
    ok, reason = preflight_for_call(model, price_in_per_m, price_out_per_m)
    if not ok:
        raise RuntimeError(f"Model not callable [not_in_plan]: {reason}")
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": [
            {"type": "text", "text": (
                "Where was this photo taken? Use visible signs, language, "
                "plates, architecture, vegetation, terrain and any other clues.")},
            {"type": "image_url", "image_url": {
                "url": f"data:image/jpeg;base64,{image_b64}"}},
        ]},
    ]
    started = time.time()
    try:
        _body, usage = call_with_retry(
            cfg["base_url"], model, cfg.get("api_key", ""), messages,
            timeout_s=FAST_TIMEOUT_S)
        status = "ok"
        error = ""
    except RuntimeError as exc:
        duration_ms = int((time.time() - started) * 1000)
        kind = "failed"
        for candidate in ("not_in_plan", "rate_limited", "empty_content",
                          "transient", "bad_request"):
            if f"[{candidate}]" in str(exc):
                kind = candidate if candidate in (
                    "rate_limited", "empty_content") else "failed"
                break
        if store is not None:
            store.record_model_call(step="fast-locate", model=model,
                                    provider="tokenharbor", status=kind,
                                    duration_ms=duration_ms, error=str(exc)[:500],
                                    job_id=job_id)
        raise
    duration_ms = int((time.time() - started) * 1000)
    cost = None
    if usage is not None and price_in_per_m is not None and price_out_per_m is not None:
        cost = estimate_cost(usage["prompt_tokens"], usage["completion_tokens"],
                             price_in_per_m, price_out_per_m, boost=boost)
    if store is not None:
        store.record_model_call(
            step="fast-locate", model=model, provider="tokenharbor",
            status="ok",
            prompt_tokens=usage["prompt_tokens"] if usage else None,
            completion_tokens=usage["completion_tokens"] if usage else None,
            cost_usd=cost["allowance_charge_usd"] if cost else None,
            duration_ms=duration_ms, job_id=job_id)
    return parse_model_json(_body["choices"][0]["message"]["content"]), cost


def deep_budget_summary():
    """The deep-job budget the worker enforces (model-cost stream)."""
    return {
        "total_seconds": DEEP_BUDGET_SECONDS,
        "fast_seconds": FAST_BUDGET_SECONDS,
        "step_budgets": step_budgets(),
        "reserve_seconds": 40,
    }
