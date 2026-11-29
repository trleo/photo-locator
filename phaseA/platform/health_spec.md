# Photo Locator — Phase A health endpoint spec (Platform stream)

## Current state (v5, before this stream merges)

`GET /api/health` returns `{"ok": true}` and nothing else. It cannot
tell a supervisor, a user, or a test whether the database is up,
whether deep jobs are stuck, or when the last deep run succeeded.
`GET /api/status` returns only `{"busy": bool}`.

## Target: `GET /api/health`

Response (200, JSON, no secrets, no tokens, no paths):

```json
{
  "ok": true,
  "version": "phase-a-sqlite/1",
  "db": "sqlite",
  "schema_version": 1,
  "queue_depth": 0,
  "queue": {"queued": 0, "running": 0, "done": 3, "failed": 1},
  "last_successful_deep_run": 1764400000.0,
  "last_deep_status": "done",
  "restarts_today": 1,
  "model_configured": true,
  "uptime_s": 3600
}
```

Field rules:

| Field | Meaning | Source |
|---|---|---|
| `ok` | `true` only if the DB answers AND the queue table is readable. If the DB is down, return 503 with `{"ok": false, "error": "..."}` — a health endpoint that always says ok is worse than none. | `Store.health_snapshot()` |
| `db` | `"sqlite"` now; `"postgres"` after the migration (see MIGRATION.md). The value is the backend name, not a connection string. | store |
| `schema_version` | integer from the `meta` table. A mismatch between code and DB is a startup error, not a silent drift. | store |
| `queue_depth` | number of `queue_items` with status `queued`. | `Store.queue_depth()` |
| `queue` | counts by queue status. A `running` item older than the job timeout (300 s) is a stuck job and should be flagged by the worker's crash recovery, not hidden. | `Store.queue_status()` |
| `last_successful_deep_run` | epoch seconds of the last deep job completed with status `done`, or `null` if none yet. | `meta.last_successful_deep_run` |
| `last_deep_status` | status of the most recent finished deep job (`done` / `failed`), or `null`. Lets a monitor distinguish "no jobs yet" from "jobs keep failing". | deep_jobs, latest finished |
| `restarts_today` | `server_events` count of `started`/`restarted` since UTC midnight. >3 in a day is a bug (plan section 7.5). | `Store.restart_count_today()` |
| `model_configured` | whether base URL + model are configured (same as `/api/config` `configured`). Does NOT reveal the model name's provider key or any token. | config status |
| `uptime_s` | seconds since this process started. | process start time |

## `GET /api/status` (extended, backwards compatible)

```json
{"busy": false, "queue_depth": 0}
```

`busy` keeps today's meaning (a job is currently running).
`queue_depth` is added; existing clients ignore unknown fields.

## Health checks by the supervisor

* The supervisor (`supervise.sh`) does NOT poll `/api/health` in
  Phase A — it watches the process exit code, which is the reliable
  signal on this VM. Polling health is a deployment-host feature
  (systemd `ExecStartPost` / Railway health check) and is listed
  as a follow-up in REPORT.md.
* A daily check (not a user-facing nag) reads `restarts_today` from
  the log/store. If it exceeds 3, that is filed as a bug, not
  accepted as routine.

## What health must never do

* Never trigger a model call, an OSM query, or any network call.
  Health is a read of local state only; a health check that can
  fail because a provider is slow is a broken health check.
* Never return a token, a key, a file path, or a photo.
