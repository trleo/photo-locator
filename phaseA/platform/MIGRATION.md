# SQLite → PostgreSQL + PostGIS migration note (Platform stream)

Phase A ships SQLite because it is the only database that works in
this VM today with zero new services: stdlib `sqlite3`, one file
(`data/photo-locator.db`), WAL mode, no server to run. The plan's
target is PostgreSQL + PostGIS (sections 3.1, 7.1). This note is the
migration contract so the move is a backend swap, not a rewrite.

## What does NOT change

* The `Store` public method names (`create_job`, `get_deep_job`,
  `log_step`, `record_model_call`, `enqueue_deep`, `claim_next`,
  `requeue_interrupted`, `health_snapshot`, …). The FastAPI
  transport calls these, never raw SQL.
* The public JSON shapes (`to_public_job`, `to_public_deep_job`).
* The queue semantics: one deep job running at a time per worker,
  claim is atomic, interrupted jobs are requeued on startup.

## Table-by-table mapping

| SQLite (now) | PostgreSQL + PostGIS (target) |
|---|---|
| `jobs` | same columns; `latitude`/`longitude` kept as REAL, plus a generated `geom geography(Point, 4326)` column built from them (only when both are non-null). `clues_json` TEXT → `clues JSONB`. |
| `deep_jobs` | same; `conclusion` TEXT unchanged. |
| `deep_steps` | `id` INTEGER PK → `BIGSERIAL`; `output_json` → `output JSONB`. The `UNIQUE (deep_job_id, name)` upsert becomes `ON CONFLICT ... DO UPDATE` (same SQL, native in Postgres). |
| `evidence`, `hypotheses` | `reasons_json` → `reasons JSONB`. |
| `candidates` | `matches_json`/`mismatches_json` → JSONB; add `geom geography(Point, 4326)` for radius queries ("candidates within 200 m of the pin"). `score` stays REAL — it is a geometric score, never a model 0–10. |
| `model_calls` | same; token counts BIGINT; `cost_usd NUMERIC(12,6)` instead of REAL (money must not be a float). |
| `queue_items` | same; `claim_next` becomes `SELECT ... FOR UPDATE SKIP LOCKED` — the correct Postgres form of the atomic claim, replacing the SQLite lock + `rowcount` check. |
| `server_events` | same; add a BRIN index on `created_at` if the table grows. |
| `meta` | same key/value table; `schema_version` continues to gate startup. |

## Things SQLite cannot do that Postgres will

1. **Concurrent writers from multiple processes.** SQLite + WAL
   handles one API process + one worker process, but two API
   replicas would serialize on the file lock. Postgres is required
   before any second replica or a separate worker host.
2. **Geography queries.** "Candidates within 200 m", "atlas
   segments intersecting this bbox" — PostGIS `ST_DWithin` /
   `ST_Intersects`. SQLite stores lat/lon as plain numbers; any
   radius math in Phase A must be done in Python and labelled
   approximate.
3. **Advisory locks / `SKIP LOCKED`.** Needed for multi-worker
   claims; the single-worker SQLite claim is correct for Phase A
   only because there is exactly one worker.
4. **JSONB indexing.** Candidate/hypothesis filtering by JSON
   fields at scale.

## Migration steps (when the deployment decision is made)

1. Provision Postgres 16 + PostGIS on the deployment host
   (Railway/Render persistent container, per the plan — Vercel
   does not fit). Note: this VM already has a Postgres 16
   cluster (`pg_lsclusters`: 16/main, port 5432) but it is **down**
   and was not started by this stream; starting a database server
   is a deployment action, not a code action.
2. Create the schema with the same table/column names as above.
3. Copy data: `sqlite3 data/photo-locator.db .dump` → translate
   (or a small `migrate.py` using both drivers) — row counts are
   tiny in Phase A, so a dump-and-load is fine.
4. Point the store at Postgres (new `PostgresStore` implementing
   the same methods), run the full test suite against it, then
   flip the transport. Keep the SQLite file as the rollback.
5. Re-run Gate A after the flip: restart survival, queue
   recovery, partial report on model failure.

## What is deliberately NOT in Phase A

* No PostGIS queries, no radius math in SQL, no second worker,
  no connection pooling. If a later stream needs any of those,
  that is the migration trigger — not a reason to bolt it onto
  SQLite now.
