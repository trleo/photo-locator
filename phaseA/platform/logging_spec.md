# Photo Locator — Phase A logging spec (Platform stream)

One JSON object per line (JSONL). Human-readable enough to `tail`,
machine-readable enough to count. This spec is the contract the
transport (stdlib `app.py` today, FastAPI later) and the worker must
both follow; a log line that does not follow it is a bug.

## 1. Files

* Server log: `logs/server-YYYY-MM-DD.log` (existing repo convention,
  UTC date). One file per day; never truncate a live day file.
* The supervisor (`supervise.sh`) appends to the same file, with
  `[supervisor]` in the message.
* Job cost / model-call records live in the SQLite store
  (`model_calls` table), not only in the log — the log is for
  humans, the store is for the health endpoint and the report.
* Retention: keep 30 days of logs. Uploads auto-delete is a Phase F
  task; logs are small text and are not user photos.

## 2. Line format

```json
{"ts":"2026-11-29T07:00:00Z","level":"INFO","event":"job.done",
 "job_id":"22a2e672854a","deep_job_id":null,"step":null,
 "duration_ms":20417,"model":null,"tokens":null,"cost_usd":null,
 "detail":"fast job done, source=model, confidence=medium"}
```

Required fields on every line: `ts` (UTC, ISO 8601, `Z`), `level`
(`DEBUG|INFO|WARN|ERROR`), `event`, `detail` (short, plain text).
Optional fields are present as `null` when not applicable, so a
parser never has to guess whether a field exists.

## 3. Event catalogue

| Event | Level | When | Extra fields |
|---|---|---|---|
| `server.started` | INFO | process starts, after crash recovery | `restarts_today`, `requeued` (list from `requeue_interrupted`) |
| `server.stopped` | INFO | clean shutdown | — |
| `job.created` | INFO | upload accepted | `job_id`, `sha256` (first 12 chars only), `filename` |
| `job.done` | INFO | fast job finished (any terminal status) | `job_id`, `duration_ms`, `source`, `confidence` |
| `job.failed` | ERROR | fast job failed / rate_limited | `job_id`, `duration_ms`, `error` (first 200 chars) |
| `deep.queued` | INFO | deep job enqueued, API returned | `deep_job_id`, `source_job_id`, `queue_depth` |
| `deep.started` | INFO | worker claimed the job | `deep_job_id`, `attempts` |
| `deep.step` | DEBUG | every deep step completes | `deep_job_id`, `step`, `status`, `duration_ms` |
| `deep.done` | INFO | deep job terminal (done) | `deep_job_id`, `duration_ms`, `can_pinpoint`, `confidence` |
| `deep.failed` | ERROR | deep job terminal (failed/timeout) | `deep_job_id`, `duration_ms`, `error`, `partial` (bool: steps were stored) |
| `model.call` | DEBUG | every model call returns or fails | `step`, `model`, `provider`, `duration_ms`, `status` (`ok|empty|rate_limited|failed`), `prompt_tokens`, `completion_tokens`, `cost_usd` |
| `model.empty` | WARN | model returned empty content | `step`, `model` — empty content is a *result*, logged, not retried in a loop |
| `queue.requeued` | WARN | startup crash recovery requeued jobs | `requeued` (list), `failed` (list) |
| `supervisor.restart` | WARN | supervisor restarts the server | `exit_code`, `backoff_s`, `restarts_this_hour` |
| `supervisor.stopped` | ERROR | restart cap reached, supervisor exits | `restarts_this_hour`, `cap` |

## 4. Per-step timing

Every deep step records `started_at`, `finished_at`, `duration_ms`
in the store (`deep_steps` table) and emits a `deep.step` line.
`duration_ms` is measured around the step's own work only (model
call + script run), not queue waiting time. Queue waiting time is
`started_at - enqueued_at` on the queue row.

## 5. Model call counts and cost per job

* Every model call writes one `model_calls` row (store) and one
  `model.call` log line, including failed and empty calls — a call
  that returned nothing still cost time, and may have cost money.
* `prompt_tokens` / `completion_tokens` come from the provider's
  usage object when present, else `null`. Never estimate tokens.
* `cost_usd` is computed from the provider's price for that model
  when the price is known (TokenHarbor prices are in the model-cost
  stream's tables); when unknown it is `null`, never 0 by invention.
  A call known to be free-tier is recorded as `0.0`.
* The report and `GET /api/deep/<id>` show a cost summary:
  `{"calls": N, "ok": N, "empty": N, "rate_limited": N,
    "failed": N, "prompt_tokens": N, "completion_tokens": N,
    "cost_usd": X|null, "duration_ms": N}`.
  A job that exceeds its budget stops with a partial report
  (plan section 6); the budget itself is a config value, not
  hard-coded here.
* Fast jobs (one model call) and deep jobs (many) are accounted
  separately but summed per photo: `Store.total_cost_for_job`
  covers both via `job_id` / `deep_job_id`.

## 6. What is NEVER logged

* API tokens / keys, `Authorization` headers, admin keys.
* Full upload paths in public output (the store keeps them; the
  public job dict strips them — see `store.to_public_job`).
* Photo contents, base64 image data, or full model prompts
  containing the image. Log the step name and the outcome, not
  the payload.
* Any person's name or face data from a photo (the product must
  not identify people; the log must not either).
