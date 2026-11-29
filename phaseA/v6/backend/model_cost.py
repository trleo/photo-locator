"""Model tiering, timeout/retry, and cost rules for Photo Locator, Phase A.

Pure functions only: no network, no model calls, no config files, no
secrets. The app wires these into deep.py / app.py in the platform stream;
this module is the spec, executable and tested, not a second implementation
of call_model.

Current-state audit (2026-11-29, from deep.py / app.py as read):
- call_model() defaults to timeout=120s per call, max_tokens=1500, no
  retry budget, and DISCARDS body["usage"] -- so today the app cannot
  report tokens or cost per job at all. That is the first gap this
  module closes (parse_usage + estimate_cost).
- A deep job makes up to ~5 model calls (OCR, clues, hypotheses,
  hypothesis repair, satellite scoring) plus OSM script calls at 90s
  each. 5 x 120s alone can exceed 10 minutes, which is why deep runs
  took tens of minutes. The step budget below caps a deep job at 300s.
- Satellite scoring (a model 0-10 score per candidate) is REMOVED as
  an evidence step in this spec, per plan sections 4 step 6 and 13:
  a model score is never verification. Satellite images may still be
  fetched for the human report; they are not scored by a model.
- The ensemble second model is OpenRouter-only in v5 and is skipped
  on TokenHarbor. It stays skipped here.

Rules (plan section 6):
- No model call may set a coordinate. Models propose, code disposes.
- Empty content is a logged model failure, never a retry loop.
- Max 1 retry, and only for transient transport/5xx failures.
- Cost per job is logged and shown in the report; a job that would
  exceed its budget stops with a partial report, not a silent overrun.
"""

# ---------------------------------------------------------------- tiers

FAST_MODEL = "glm-5.3-flash"   # current configured model, TokenHarbor
DEEP_MODEL = "glm-5.3-flash"   # same model today: no stronger vision
                               # model is inside the user's Agent Pass.
                               # Upgrade path is Office Pass (see REPORT.md).

# Agent Pass inclusion rule, public TokenHarbor pricing rule:
# priced at or under $0.20 per 1M input tokens and $1 per 1M output
# tokens, plus named models even when priced above that.
AGENT_PASS_MAX_INPUT_PER_M = 0.20
AGENT_PASS_MAX_OUTPUT_PER_M = 1.00
AGENT_PASS_NAMED_INCLUDED = frozenset({"gpt-5.6-luna", "mimo-v2.5-pro"})

# Models that are NOT in the Agent Pass (need Office/Frontier Pass or
# pay-as-you-go top-up). Proven in this project, not guessed:
# gemini-3.8-flash -> HTTP 402 model_not_in_plan, 2026-11-29.
AGENT_PASS_EXCLUDED_KNOWN = frozenset({
    "gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.6-flash",
    "claude-sonnet-4.6", "claude-sonnet-5", "claude-sonnet-5.5",
    "claude-opus-5", "claude-opus-5.5", "claude-opus-4.8",
    "claude-fable-5", "claude-fable-5.1",
    "gpt-6-luna", "gpt-6-astra", "gpt-6-sol",
    "gpt-5.6-terra", "gpt-5.6-sol",
    "grok-4.5", "grok-4.6", "grok-4.7",
    "glm-5.3", "glm-5.1", "glm-5.2",
    "qwen3.8-max", "qwen4-max", "deepseek-v4-pro",
    "muse-spark-1-3",
})

MAX_RETRIES = 1            # total retries per call, transient only
DEEP_BUDGET_SECONDS = 300  # plan Gate: deep < 5 min for 90% of jobs
FAST_BUDGET_SECONDS = 60   # one call, 45s timeout + overhead

# Per-step timeout budget for a deep job. The values sum to 235s,
# plus 40s reserve = 275s inside the 300s budget (25s slack).
# (The original docstring said 260s; the values sum to 235s — the
# values rule. Corrected in the v6 copy, 2026-11-29.)
# OSM is capped as a whole, not per hypothesis; satellite model
# scoring is gone (see module docstring).
DEEP_STEP_BUDGETS = {
    "ocr-text": 30,
    "detailed-clue-extraction": 45,
    "region-hypotheses": 60,
    "hypothesis-repair": 30,   # second call when the first is malformed
    "osm-candidates": 60,      # all OSM/Overpass work, total
    "pinpoint-gate": 5,        # code only, no model call
    "final-report": 5,         # code only, no model call
}
DEEP_STEP_BUDGET_RESERVE = 40


# ------------------------------------------------------- error classes

def classify_model_error(status_code, message=""):
    """Classify a model-call failure. Returns a dict with kind, whether
    a retry is ever allowed, and the user-facing wording.

    Kinds:
      not_in_plan   HTTP 402 model_not_in_plan -- never retry, never
                    charge, switch model (proven: gemini-3.8-flash).
      rate_limited  HTTP 429 -- never retry in this app: the free tier
                    proved 429s recur and retrying burns the job's
                    whole budget. Log rate_limited, degrade to partial.
      empty_content model returned no usable text -- a RESULT (model
                    failure), not a retry loop. Log and move on.
      transient     transport timeout / connection error / HTTP 5xx --
                    the ONLY kind that may be retried, once.
      bad_request   HTTP 400 / malformed request -- never retry.
      unknown       anything else -- never retry.
    """
    msg = (message or "").lower()
    if status_code == 402 or "model_not_in_plan" in msg or "isn't included" in msg:
        return {"kind": "not_in_plan", "retry": False,
                "user_message": "This model is not included in your current "
                "TokenHarbor Pass. Switch to an included model; nothing was charged."}
    if status_code == 429 or "rate_limited" in msg:
        return {"kind": "rate_limited", "retry": False,
                "user_message": "The model provider is rate limiting requests. "
                "Try again later; the job keeps its partial result."}
    if "empty content" in msg or "no usable text" in msg:
        return {"kind": "empty_content", "retry": False,
                "user_message": "The model returned no usable text. This is a "
                "model failure, recorded as such; it is not retried."}
    if status_code is None or status_code >= 500 or "timed out" in msg \
            or "timeout" in msg or "connection" in msg:
        return {"kind": "transient", "retry": True,
                "user_message": "A temporary network or provider error. One "
                "retry is allowed."}
    if status_code == 400:
        return {"kind": "bad_request", "retry": False,
                "user_message": "The request to the model was rejected. Check "
                "the model name and prompt; this is not retried."}
    return {"kind": "unknown", "retry": False,
            "user_message": "The model call failed. It is not retried."}


def should_retry(kind, attempts_so_far):
    """True only for a transient failure inside the retry budget."""
    return kind == "transient" and attempts_so_far <= MAX_RETRIES


# ------------------------------------------------------------ budgets

def step_budgets(total_seconds=DEEP_BUDGET_SECONDS):
    """Return the per-step deep-job budget. Raises if the steps plus
    reserve would exceed the total budget."""
    total = sum(DEEP_STEP_BUDGETS.values()) + DEEP_STEP_BUDGET_RESERVE
    if total > total_seconds:
        raise ValueError(
            f"Step budgets ({total}s) exceed total budget ({total_seconds}s)")
    return dict(DEEP_STEP_BUDGETS)


def budget_exceeded(elapsed_seconds, total_seconds=DEEP_BUDGET_SECONDS):
    """True when a deep job has spent its budget: stop, partial report."""
    return elapsed_seconds >= total_seconds


# --------------------------------------------------------------- cost

def parse_usage(body):
    """Extract token usage from an OpenAI-compatible response body.
    Current call_model discards this -- the platform stream must wire
    it in. Returns None when the provider reports no usage."""
    if not isinstance(body, dict):
        return None
    usage = body.get("usage")
    if not isinstance(usage, dict):
        return None
    prompt = usage.get("prompt_tokens")
    completion = usage.get("completion_tokens")
    if prompt is None and completion is None:
        return None
    return {"prompt_tokens": int(prompt or 0),
            "completion_tokens": int(completion or 0),
            "total_tokens": int(usage.get("total_tokens")
                                or (prompt or 0) + (completion or 0))}


def estimate_cost(prompt_tokens, completion_tokens,
                  price_in_per_m, price_out_per_m, boost=1.0):
    """List-price cost in dollars for one call, and the amount charged
    against a boosted allowance. boost=2.0 (GLM 5.3 Flash on Agent Pass)
    means the call counts at half its list price against the allowance.
    Prices must be read from the live TokenHarbor pricing page at
    runtime; they are parameters here precisely so no price is hardcoded
    from memory."""
    if prompt_tokens < 0 or completion_tokens < 0:
        raise ValueError("Token counts cannot be negative")
    if boost <= 0:
        raise ValueError("Boost must be positive")
    list_cost = (prompt_tokens / 1_000_000 * price_in_per_m
                 + completion_tokens / 1_000_000 * price_out_per_m)
    return {"list_cost_usd": round(list_cost, 6),
            "allowance_charge_usd": round(list_cost / boost, 6),
            "boost": boost}


def job_cost(call_costs):
    """Sum per-call cost dicts (as returned by estimate_cost) into a
    per-job total, for the job log and the report."""
    return {"list_cost_usd": round(sum(
        c.get("list_cost_usd", 0.0) for c in call_costs), 6),
        "allowance_charge_usd": round(sum(
            c.get("allowance_charge_usd", 0.0) for c in call_costs), 6),
        "calls": len(call_costs)}


def over_budget(spent_allowance_usd, budget_usd):
    """True when a job's allowance charge has reached its budget: stop
    with a partial report, never silently overrun."""
    return spent_allowance_usd >= budget_usd


def allowance_window_remaining(window_usd, spent_allowance_usd):
    """Dollars left in the current allowance window (Agent Pass:
    $2.50 per 7-day window; unused does not carry forward)."""
    return round(max(0.0, window_usd - spent_allowance_usd), 6)


# --------------------------------------------------- pass membership

def is_model_in_agent_pass(model, price_in_per_m=None, price_out_per_m=None):
    """Apply the public Agent Pass rule. Returns True, False, or None
    (unknown: no price data, do not call blindly -- check the Plans
    page or ask the provider first). A model on the known-excluded
    list is False regardless of price data."""
    if model in AGENT_PASS_EXCLUDED_KNOWN:
        return False
    if model in AGENT_PASS_NAMED_INCLUDED:
        return True
    if price_in_per_m is None or price_out_per_m is None:
        return None
    return (price_in_per_m <= AGENT_PASS_MAX_INPUT_PER_M
            and price_out_per_m <= AGENT_PASS_MAX_OUTPUT_PER_M)


def preflight_model(model, price_in_per_m=None, price_out_per_m=None):
    """Check a model BEFORE any API call. Returns (ok, reason). A model
    that is not provably in the Pass must not be called: a 402 costs
    nothing, but it costs the user a failed job and a confusing error.
    This is the check that would have stopped the gemini-3.8-flash
    402 before it happened."""
    verdict = is_model_in_agent_pass(model, price_in_per_m, price_out_per_m)
    if verdict is True:
        return True, "Model is included in the Agent Pass."
    if verdict is False:
        return False, (f"Model '{model}' is not included in the Agent Pass. "
                       "Use an included model or upgrade / top up first.")
    return False, (f"No price data for model '{model}'; inclusion in the "
                   "Agent Pass is unconfirmed. Verify on the Plans page "
                   "before calling it.")
