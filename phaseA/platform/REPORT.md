# Phase A — Platform stream report

Owner: Platform stream engineer. Folder: `phaseA/platform/`
(only this folder was touched; `app.py`, `deep.py` and every other
stream's files were read, never edited). Date: 2026-11-29.
Plan reference: `HEAD-PROGRAMMER-PLAN.md` sections 3 (target stack),
7 (reliability) and 8 (Phase A, Gate A).

## What was built

| File | What it is |
|---|---|
| `store.py` | SQLite persistence module, stdlib `sqlite3` only. Tables: `jobs`, `deep_jobs`, `deep_steps`, `evidence`, `hypotheses`, `candidates`, `model_calls`, `queue_items`, `server_events`, `meta`. WAL mode, foreign keys on, one lock, one connection shared by API + worker threads. Public views (`to_public_job`, `to_public_deep_job`) strip server paths and never contain a token. Costs recorded per model call; unknown cost stays NULL, never invented as 0. `requeue_interrupted()` is the crash-recovery primitive: running deep jobs go back to `queued` (or `failed` when attempts are exhausted), interrupted fast jobs become `failed` instead of spinning forever. |
| `deep_queue.py` | SQLite-backed deep-job queue + worker loop. `POST /api/deep` contract (in the module docstring): enqueue and return immediately with the id — never run the investigation in the request handler, never 429 because another job is running. One job at a time per worker, atomic claim, FIFO. Overall job deadline 300 s (plan: deep < 5 min, partial report on timeout), per-step timeout helper `run_step_with_timeout`. The runner is injected, so the queue is testable with a fake and no network/model. Named `deep_queue.py`, not `queue.py`, because a local `queue.py` shadows the stdlib `queue` module and breaks `concurrent.futures` (found by a failing test, fixed by the rename). |
| `supervise.sh` | Plain nohup-style supervisor loop (executable). Restarts `python3 app.py --port 8001` with exponential backoff (5→60 s), logs to `logs/server-YYYY-MM-DD.log` (repo convention), records start/crash/stop events in the store, and **stops itself** after `MAX_RESTARTS_PER_HOUR` (default 6) restarts — >3 restarts/day is a bug to fix, not a routine to accept. Smoke-tested with a crashing command: 2 restarts, backoff, stop at cap, exit 1, 5 server events recorded. |
| `photo-locator.service` | systemd unit for the deployment host only (Railway/Render container or an approved Linux host). |
| `RUNBOOK.md` | Startup order (open store → record start → crash recovery → start worker → serve), supervisor usage, systemd install steps, and a 4-step hand verification of Gate A. |
| `logging_spec.md` | JSONL structured logging: required fields, the full event catalogue (`job.*`, `deep.*`, `model.call`, `model.empty`, `queue.requeued`, `supervisor.*`), per-step timing, model-call counts and cost-per-job accounting, and a never-log list (tokens, keys, base64 image data, full prompts, people). |
| `health_spec.md` | `GET /api/health` target shape: `db`, `schema_version`, `queue_depth`, `queue` counts, `last_successful_deep_run`, `last_deep_status`, `restarts_today`, `model_configured`, `uptime_s`; 503 when the DB is down; health never triggers a model or network call. `GET /api/status` extended with `queue_depth`, backwards compatible. |
| `MIGRATION.md` | SQLite → PostgreSQL + PostGIS contract: table-by-table mapping (JSON→JSONB, `cost_usd` REAL→NUMERIC, lat/lon→`geography(Point,4326)`, claim→`SELECT ... FOR UPDATE SKIP LOCKED`), what SQLite cannot do (multi-process writers, geography queries, multi-worker claims), and the 5 migration steps. |
| `tests/test_store.py` | 16 tests, pure, no network: job round-trip + restart survival, deep steps/evidence/hypotheses/candidates round-trip, partial report on failure, cost accounting, queue FIFO/claim/idempotent enqueue, crash recovery, restart counting, health snapshot, worker success/failure/timeout, step timeout. **16/16 pass in ~2.1 s** (`python3 -m unittest discover -s phaseA/platform/tests`). |

## Verified by running, not by assertion

* Tests: 16/16 pass, ~2.1 s, no network.
* End-to-end demo (temp DB, fake runner): worker completes a deep
  job (`done`, queue `{'done': 1}`, cost 0.001); a second job
  claimed then "killed" is requeued on reopen
  (`{'requeued': ['demo-deep2'], 'failed': []}`, status `queued`,
  `queue_depth` 1). Health snapshot returns the specified fields.
* Supervisor smoke test: crashing command, cap 2 → 2 restarts with
  backoff, stop, exit 1, log lines correct, events in the store.
* `python3 -m py_compile` clean on `store.py`, `deep_queue.py`,
  `tests/test_store.py`; `bash -n` clean on `supervise.sh`.

## Environment findings (recorded honestly)

* **Postgres is NOT running.** `psql` 16.15 exists and a cluster
  `16/main` exists on port 5432, but `pg_lsclusters` says `down`
  and `systemctl is-active postgresql` says `inactive`. It was not
  started: starting a database server is a deployment action, and
  Phase A ships SQLite precisely so no server is needed yet.
* **Redis is not installed** (`redis-cli` not found). The queue in
  this stream is SQLite-backed by design; Redis + RQ is the
  deployment target in MIGRATION.md.
* **FastAPI / uvicorn are not installed** in system Python, and
  system `pip install --dry-run fastapi uvicorn` is refused by
  PEP 668 (externally managed environment). FastAPI **does**
  install cleanly in a throwaway venv: `fastapi 0.165.0`, uvicorn
  imports fine (venv deleted after the check). The FastAPI
  transport therefore needs a project venv, not a system pip install.
* **OpenCV is not installed** (not this stream's scope; geometry
  stream's problem, recorded so nobody assumes it).
* No API key was read at any point (`data/admin_config.json` was
  never opened). No file outside `phaseA/platform/` was modified.

## What is ready to merge

* `store.py` + `deep_queue.py` + tests: ready for review. The merge
  itself is the wiring job in `app.py` (open the store at startup,
  run `requeue_interrupted()`, replace the `_jobs`/`_deep_jobs`
  dicts with store reads/writes, route `/api/deep` through the
  queue, extend `/api/health` per `health_spec.md`). That wiring
  was deliberately **not** done here: this stream owns only its own
  folder, and touching the live server without a merge decision
  would risk the running MVP. Estimated wiring: a focused half-day,
  plus re-running the existing 13/13 MVP tests against it.
* `logging_spec.md` / `health_spec.md` / `MIGRATION.md` / `RUNBOOK.md`:
  ready to adopt as contracts for the other streams.

## What is still blocked / not done

1. **Merge wiring into `app.py`** (above) — needs a parent-agent
   merge decision; not started, by design.
2. **FastAPI transport** — needs a project venv + the wiring in (1);
   no FastAPI code was written, because the plan's Phase A order is
   persistence first, transport second, and the transport cannot be
   verified against the live server from this folder alone.
3. **Postgres + PostGIS** — needs a deployment-host decision
   (Railway/Render account, still unapproved) and the migration in
   MIGRATION.md. Local cluster exists but is down; do not treat
   "psql exists" as "Postgres is running".
4. **Supervisor installation** — `supervise.sh` and
   `photo-locator.service` are **delivered, not installed**. No cron
   job, no systemd unit, no background process was created. The
   2026-11-16 decision declining a local auto-restart check stands;
   installing supervision on this VM needs an explicit go-ahead.
   Persistence + crash recovery (this stream) are the part that was
   *not* declined, and they are what makes a restart harmless.
5. **Health polling by the supervisor** — the loop watches the
   process exit code, not `/api/health`. Polling health is a
   deployment-host follow-up (systemd `ExecStartPost` / Railway
   health check).
6. **Gate A is not closed by this stream alone.** It closes when
   the merge wiring in (1) lands, the existing 13/13 tests still
   pass, and the hand verification in RUNBOOK.md (kill mid-deep-run
   → restart → partial job still readable → requeued job completes)
   is performed against the live server.

## Known limitations (found while building)

* `supervise.sh:record_event` builds a Python one-liner with shell
  interpolation; a command string containing a single quote would
  break the event recording (swallowed, never fatal to the loop).
  Fix at merge time by passing the detail through an environment
  variable or a temp file instead of interpolation.
* `run_step_with_timeout` abandons a timed-out step's thread; the
  `ThreadPoolExecutor` shutdown still waits for it. Callers must
  keep step functions abandon-safe and tests must keep the
  overrun short (documented in the test).
* SQLite `claim_next` is correct for exactly one worker. A second
  worker process needs the Postgres `SKIP LOCKED` claim in
  MIGRATION.md — do not run two workers against the SQLite file.
