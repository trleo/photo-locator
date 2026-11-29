# Model / Cost Stream — Phase A Report

**Stream:** Model / Cost (Phase A, Head Programmer plan §6)
**Date:** 2026-11-29
**Folder:** `~/workspace/photo-locator-mvp/phaseA/model-cost/`
**Files:** `model_cost.py` (pure functions, no network, no secrets),
`tests/test_model_cost.py` (25 tests, stdlib only, no network)
**Tests:** 25/25 pass (`python3 -m unittest discover -s tests`)
**Scope kept:** this stream touched nothing outside its own folder.
No change to `app.py`, `deep.py`, or any other stream's files.
No API key is reproduced anywhere in this folder or report.

## 1. Where the model stands today (audit, from code read 2026-11-29)

- Configured model: **glm-5.3-flash** on TokenHarbor
  (`https://tokenharbor.ai/v1/chat/completions`), set 2026-11-29.
- Before that, **Gemini 3.8 Flash was rejected with HTTP 402
  `model_not_in_plan`**: not included in the user's Agent Pass.
  Nothing was charged; the Pass itself is fine. That failure is now
  a named error kind in this spec, with a preflight check that would
  have stopped the call before it happened (§5).
- Before that, the free OpenRouter model (`nvidia/nemotron-3.5-super-vl:free`)
  returned **empty content twice** on the cliff photo (fast jobs
  `7a300abe0cd8`, `916c53976776`). Empty content is treated in this
  spec as a logged model failure, never a retry loop (§3).
- `deep.py` `call_model()` defaults to **timeout=120s per call**,
  `max_tokens=1500`, no retry budget in code, and **discards
  `body["usage"]`** — so today the app cannot report tokens or cost
  per job at all. That is the single biggest cost-logging gap, and
  the platform stream must wire `parse_usage()` in (§4).
- A deep job makes up to ~5 model calls (OCR, clues, hypotheses,
  hypothesis repair, satellite scoring) plus OSM script calls at
  90s each. At 120s per call that alone can exceed 10 minutes, which
  is why deep runs took tens of minutes. The step budget in §3 caps
  a deep job at 300s total.

## 2. Model tiering spec

| Tier | Use | Model today | Cost target (plan §6) |
|---|---|---|---|
| Fast | EXIF, OCR triage, scene parse, one location estimate | glm-5.3-flash (Agent Pass, boosted 2x) | $0.01–0.05 / photo |
| Deep | Hypothesis generation ONLY — candidate generator, never judge | glm-5.3-flash (same model) | $0.20–1.00 / photo |
| Judge | Never a model | Code: hard filters, atlas, pinpoint gate, geometry (when built) | $0 |
| Retrieval / OCR | Embeddings, real OCR | CLIP + PaddleOCR / Tesseract, local (not in stack yet) | Compute only |

Rules, all enforced in `model_cost.py` or by the wiring notes below:

1. **No model call may set a coordinate.** Models propose place
   names; code (Nominatim/OSM/atlas/gate) disposes. The fast
   endpoint's coordinate today comes from the model's own estimate
   and must be labelled as such in the UI — it is a model answer,
   not a gated pinpoint. Only the deep gate may claim a pinpoint.
2. **One model does not do every job.** Today GLM 5.3 Flash is both
   fast and deep tier because no stronger vision model is inside the
   Agent Pass. That is a stated limitation, not a design choice:
   the deep tier upgrades only when the Pass upgrades (Office Pass
   adds Claude Sonnet 5.5 by name — see §5). Do not "try harder with
   the same model" and call it a stronger tier.
3. **OCR today is still a model call.** It is triage, not a marker.
   A word counts as a marker only when a real OCR ensemble (2+
   engines agreeing, per-word confidence) says so — a future
   perception-stream deliverable. Until then, OCR text from the
   model is evidence, not proof.
4. **Ensemble stays skipped on TokenHarbor.** The v5 ensemble is
   OpenRouter-only (`google/gemma-4-26b-a4b-it:free`) and is skipped
   in code when the base URL is not OpenRouter. Do not re-enable it
   by pointing a second TokenHarbor model at it without a cost line.
5. **Satellite model scoring is removed as an evidence step.**
   A model 0–10 score per candidate (current `deep.py` step) is
   never verification (plan §4 step 6, §13). Satellite images may
   still be fetched for the human report; they are not scored by a
   model, and the score must not appear in the gate's evidence.
6. **Every model call carries:** model name, step name, timeout,
   max_tokens, started_at, duration, HTTP status, usage (when
   reported), and outcome kind. All of it goes to the job log.

## 3. Timeout, retry, and the 5-minute deep budget

### Retry rules (`classify_model_error`, `should_retry`)

| Failure | Kind | Retry? |
|---|---|---|
| HTTP 402 `model_not_in_plan` | not_in_plan | Never. Stop, name an included model. |
| HTTP 429 | rate_limited | Never. Log it, degrade to partial result. The free tier proved 429s recur; retrying burns the budget. |
| Empty content / no usable text | empty_content | Never. It is a *result* (model failure), logged, and the pipeline moves on. |
| Transport timeout, connection error, HTTP 5xx | transient | **Once only** (max 1 retry), then stop. |
| HTTP 400 | bad_request | Never. |
| Anything else | unknown | Never. |

`should_retry(kind, attempts)` returns true only for `transient`
with attempts ≤ 1. There is no retry loop anywhere in this spec.

### Per-step timeout budget (`step_budgets`, total 300s)

| Step | Budget | Notes |
|---|---|---|
| ocr-text | 30s | One call, max_tokens 1500 |
| detailed-clue-extraction | 45s | One call |
| region-hypotheses | 60s | One call |
| hypothesis-repair | 30s | Second call only if the first is malformed |
| osm-candidates | 60s | **All** OSM/Overpass work, total, not per hypothesis |
| pinpoint-gate | 5s | Code only, no model call |
| final-report | 5s | Code only, no model call |
| Reserve | 40s | |
| **Total** | **275s used, 300s cap** | |

Enforcement: `budget_exceeded(elapsed)` is checked after every
step. When it fires, the job stops and returns a **partial report**
with the steps completed, the step that timed out, and the missing
evidence — never a bare error and never a silent overrun.
Fast jobs get a 60s budget (one call at 45s timeout + overhead);
the cliff fast retest took ~20s, inside it.

Note for the platform stream: `call_model()`'s 120s default must
be replaced by the per-step timeout passed in by the caller. A
single global timeout cannot express this budget.

## 4. Cost-per-job logging design

### What is logged per call

```json
{"step": "ocr-text", "model": "glm-5.3-flash",
 "started_at": "...", "duration_ms": 18000, "http_status": 200,
 "outcome": "ok",
 "usage": {"prompt_tokens": 1200, "completion_tokens": 300,
           "total_tokens": 1500},
 "cost": {"list_cost_usd": 0.00042, "allowance_charge_usd": 0.00021,
          "boost": 2.0}}
```

### What is logged per job

```json
{"job_id": "...", "tier": "fast",
 "calls": 1, "total_cost": {"list_cost_usd": 0.00042,
 "allowance_charge_usd": 0.00021},
 "budget_usd": 0.05, "over_budget": false,
 "allowance_window_remaining_usd": 2.49}
```

### Functions (`model_cost.py`)

- `parse_usage(body)` — extracts `prompt_tokens` /
  `completion_tokens` / `total_tokens` from an OpenAI-compatible
  response. Returns `None` when the provider reports no usage.
  **Wiring gap:** current `call_model()` discards the body after
  reading `choices[0]`; the platform stream must capture usage
  before returning the text.
- `estimate_cost(prompt, completion, price_in_per_m, price_out_per_m, boost)` —
  list cost and allowance charge. Prices are parameters, read from
  the live TokenHarbor pricing page at runtime; **no price is
  hardcoded from memory**. Boost 2.0 means the call counts at half
  its list price against the allowance.
- `job_cost(call_costs)` — sums per-call costs into a job total.
- `over_budget(spent, budget)` — when true, the job stops with a
  partial report.
- `allowance_window_remaining(window_usd, spent)` — dollars left in
  the current window.

### Allowance note (Agent Pass, as stated by the user and by TokenHarbor)

- $10 per 4-week cycle, released as **$2.50 per 7-day window**;
  unused allowance does not carry forward.
- GLM 5.3 Flash is **boosted 2x**: it counts at 50% against the
  allowance, so a $2.50 window buys up to ~$5.00 of GLM list-price
  value.
- At the plan's fast-tier target of $0.01–0.05 per photo (list
  price), one $2.50 window covers roughly 50–250 fast photos at
  list price, or roughly double that with the 2x boost. That is an
  estimate from the plan's cost targets, not a measured figure —
  measured figures appear only once `parse_usage()` is wired in.

### Worked example — the actual GLM cliff retest (no new model calls made)

- Fast job `22a2e672854a`, cliff photo, done in ~20s, medium
  confidence, location "Wedding Cake Rock area, Royal National
  Park south of Sydney, Australia" — the first non-empty fast
  result on this photo (the free model had failed twice with
  empty content).
- **Token counts for this job are unknown**, because the current
  `call_model()` discards usage. That is exactly the gap §4 closes.
  No token number is invented here.
- **Illustrative arithmetic only** (labelled, not measured): a
  1024px JPEG vision call of this shape is typically ~1,200 input
  tokens + ~300 output tokens. At illustrative list prices of
  $0.20/1M in and $1.00/1M out, that is $0.00054 list, $0.00027
  charged against the allowance with the 2x boost — about 9,000
  such calls per $2.50 window. The real numbers must come from
  `parse_usage()` on the next run; if the measured cost is more
  than 10x this illustration, the tiering in §2 must be revisited,
  not the arithmetic.
- Deep job `e9020e41af71` on the same photo finished NOT
  pinpointed, low confidence, 0 OSM candidates. Its cost is also
  unmeasured today for the same reason; under the §3 budget it
  would be at most 4 model calls (OCR, clues, hypotheses, repair)
  plus OSM, with satellite model scoring removed.

## 5. Agent Pass models: included, suitable, and NOT included

Public rule (TokenHarbor Plans page): a Pass includes every model
priced at or under **$0.20 per 1M input tokens and $1 per 1M output
tokens**, plus named models even when priced above that. For the
Agent Pass the named models are **`gpt-5.6-luna` and
`mimo-v2.5-pro`**. Each Pass includes everything in the tiers below
it. `is_model_in_agent_pass()` and `preflight_model()` in
`model_cost.py` encode this rule; `preflight_model()` must be called
**before any API call**, so a 402 is never the way the user finds
out a model is excluded.

### Included and suitable for vision / OCR (Agent Pass)

| Model | Why it is in | Status |
|---|---|---|
| **glm-5.3-flash** | Priced inside the rule; **boosted 2x** | Current model. Proven working on the cliff photo. |
| gpt-5.6-luna | Included **by name** | Candidate. Vision-capable family; verify with one image call before relying on it. |
| qwen3.8-flash | Priced inside the rule; listed as a boosted Agent Pass model | Candidate. Flash-class vision; verify with one image call. |
| deepseek-v4.1-flash | Priced inside the rule; boosted 2x (1017 variant) | Candidate. Verify vision behaviour with one image call. |
| mimo-v2.6-flash | Priced inside the rule | Candidate. Verify with one image call. |
| mimo-v2.5-pro | Included **by name** | Candidate. Verify with one image call. |

"Candidate" means: the Pass includes it, but vision/OCR quality
on this app's prompts is unproven until one image call is run.
Do not swap the configured model on a catalogue claim alone.

### NOT included in the Agent Pass — do not configure these

| Model | Why not | What it needs |
|---|---|---|
| **gemini-3.8-flash** | Proven: HTTP 402 `model_not_in_plan`, 2026-11-29 | Office/Frontier Pass or top-up |
| gemini-3.7-flash, gemini-3.6-flash | Same family, priced above the rule | Office/Frontier Pass or top-up |
| claude-sonnet-4.6, claude-sonnet-5, **claude-sonnet-5.5** | Priced above the rule; Sonnet 5.5 is named for **Office Pass** | Office Pass |
| claude-opus-5, claude-opus-5.5, claude-opus-4.8, claude-fable-5/5.1 | Frontier-class pricing | Frontier Pass |
| gpt-6-luna, gpt-6-astra, gpt-6-sol, gpt-5.6-terra, gpt-5.6-sol | Priced above the rule (Terra is named for Office Pass) | Office/Frontier Pass or top-up |
| grok-4.5, grok-4.6, grok-4.7 | Priced above the rule (4.6/4.7 named for Office Pass) | Office Pass |
| glm-5.3, glm-5.1, glm-5.2 (non-flash) | Priced above the rule (GLM 5.3 named for Office Pass) | Office Pass |
| qwen3.8-max, qwen4-max, deepseek-v4-pro, muse-spark-1-3 | Named for Office Pass or above | Office Pass |

If the user ever wants Claude Sonnet or Gemini for the deep tier,
that is a Pass upgrade decision with a stated monthly cost — not a
config change to try quietly. The preflight check enforces this:
an unconfirmed or excluded model is refused before any call, with
a message naming the Pass and the included alternatives.

## 6. What the platform stream must wire in (handoff)

1. `call_model()`: accept a per-step `timeout`; capture
   `body["usage"]` via `parse_usage()` and return it with the text
   (or log it at the call site); classify failures with
   `classify_model_error()` and retry only per `should_retry()`.
2. Deep runner: enforce `step_budgets()` and stop on
   `budget_exceeded()` with a partial report; remove the satellite
   model-scoring call; log per-call and per-job cost via
   `estimate_cost()` / `job_cost()` and show it in the report.
3. Admin config save: run `preflight_model()` on the chosen model
   and refuse excluded/unconfirmed models with the included list.
4. Health endpoint: report configured model, its Pass status, and
   the current allowance window remaining (from logged spend).
