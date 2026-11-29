#!/usr/bin/env python3
"""Photo Locator — Phase A persistence store (Platform stream).

SQLite-backed job store. Python standard library only (``sqlite3``);
no Postgres, no Redis, no FastAPI, no network. This is the Phase A
floor: a restart must not lose a job.

What it replaces
----------------
``app.py`` today keeps ``_jobs`` and ``_deep_jobs`` as in-memory dicts
and a module-global ``_current_job_id`` lock. Every VM restart (the
server dies roughly hourly in practice) wipes every job id, every
deep step, and every result. This store puts the same records on
disk, in ``data/photo-locator.db`` by default, and is the single
source of truth the API layer should read from / write to.

Design rules
------------
* One ``Store`` per process; a threading lock serialises writes.
  ``check_same_thread=False`` + WAL mode so the API thread and the
  worker thread can share one connection safely.
* Every write is a small transaction; a crash mid-write rolls back
  instead of corrupting the file.
* Public dicts returned here never contain an API token or a
  server-side upload path. ``upload_path`` and ``sha256`` are stored
  (the worker needs the path; the hash is the provenance record) but
  only ``to_public_job()`` / ``to_public_deep_job()`` leave this
  module, and they strip both.
* Costs are recorded per model call (``model_calls``) and summed per
  job. A cost of ``None`` means "unknown / not reported by the
  provider" — never invent a cost. The plan's budgets (fast
  $0.01–0.05/photo, deep $0.20–1.00/photo) are enforced by the
  caller, not by this module; see ``deep_queue.py``.
* Schema version lives in ``meta``. Migrations are additive
  (``ALTER TABLE ... ADD COLUMN`` guarded by a column check) so an
  old database file upgrades in place.

Postgres migration
------------------
See ``MIGRATION.md`` in this folder for the table-by-table mapping
to PostgreSQL + PostGIS. Nothing in this module's public API is
SQLite-specific: the method names are the contract the FastAPI
transport will keep when the backend changes.
"""

import json
import sqlite3
import threading
import time
from pathlib import Path

SCHEMA_VERSION = 1

_SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

-- Fast jobs: one row per uploaded photo (/api/locate).
CREATE TABLE IF NOT EXISTS jobs (
    job_id       TEXT PRIMARY KEY,
    filename     TEXT NOT NULL DEFAULT '',
    upload_path  TEXT NOT NULL DEFAULT '',   -- server-side only, never public
    sha256       TEXT NOT NULL DEFAULT '',   -- provenance hash of the upload
    status       TEXT NOT NULL DEFAULT 'processing',
    source       TEXT,                        -- exif | model | none
    location_name TEXT,
    country      TEXT,
    city         TEXT,
    area         TEXT,
    latitude     REAL,
    longitude    REAL,
    confidence   TEXT NOT NULL DEFAULT 'low',
    can_identify INTEGER NOT NULL DEFAULT 0,
    clues_json   TEXT NOT NULL DEFAULT '[]',
    reasoning    TEXT NOT NULL DEFAULT '',
    error        TEXT NOT NULL DEFAULT '',
    created_at   REAL NOT NULL,
    updated_at   REAL NOT NULL
);

-- Deep jobs: one row per deep investigation (/api/deep).
CREATE TABLE IF NOT EXISTS deep_jobs (
    deep_job_id  TEXT PRIMARY KEY,
    source_job_id TEXT,
    status       TEXT NOT NULL DEFAULT 'queued',
    conclusion   TEXT NOT NULL DEFAULT '',
    latitude     REAL,
    longitude    REAL,
    confidence   TEXT NOT NULL DEFAULT 'low',
    can_pinpoint INTEGER NOT NULL DEFAULT 0,
    error        TEXT NOT NULL DEFAULT '',
    created_at   REAL NOT NULL,
    updated_at   REAL NOT NULL,
    FOREIGN KEY (source_job_id) REFERENCES jobs (job_id)
);

-- One row per deep step, replaced on re-run (same name = same step).
CREATE TABLE IF NOT EXISTS deep_steps (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    deep_job_id TEXT NOT NULL,
    name        TEXT NOT NULL,
    status      TEXT NOT NULL DEFAULT 'pending',
    detail      TEXT NOT NULL DEFAULT '',
    output_json TEXT,
    started_at  REAL,
    finished_at REAL,
    duration_ms INTEGER,
    UNIQUE (deep_job_id, name),
    FOREIGN KEY (deep_job_id) REFERENCES deep_jobs (deep_job_id)
);
CREATE INDEX IF NOT EXISTS idx_steps_job ON deep_steps (deep_job_id);

-- Free-form evidence lines attached to a deep job.
CREATE TABLE IF NOT EXISTS evidence (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    deep_job_id TEXT NOT NULL,
    kind        TEXT NOT NULL DEFAULT 'note',  -- note | rejection | atlas | osm
    text        TEXT NOT NULL,
    created_at  REAL NOT NULL,
    FOREIGN KEY (deep_job_id) REFERENCES deep_jobs (deep_job_id)
);

-- Region hypotheses (unconfirmed leads, never a pin on their own).
CREATE TABLE IF NOT EXISTS hypotheses (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    deep_job_id  TEXT NOT NULL,
    place        TEXT NOT NULL,
    country      TEXT,
    confidence   TEXT NOT NULL DEFAULT 'low',
    reasons_json TEXT NOT NULL DEFAULT '[]',
    resolved_lat REAL,
    resolved_lon REAL,
    FOREIGN KEY (deep_job_id) REFERENCES deep_jobs (deep_job_id)
);

-- OSM / atlas candidates, in ranked order.
CREATE TABLE IF NOT EXISTS candidates (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    deep_job_id  TEXT NOT NULL,
    rank         INTEGER NOT NULL DEFAULT 0,
    name         TEXT NOT NULL,
    area         TEXT,
    latitude     REAL,
    longitude    REAL,
    source       TEXT,                        -- osm | atlas | retrieval
    segment      TEXT,                        -- road segment, when known
    score        REAL,                        -- geometric score, never a model 0-10
    matches_json TEXT NOT NULL DEFAULT '[]',
    mismatches_json TEXT NOT NULL DEFAULT '[]',
    satellite_path TEXT,
    FOREIGN KEY (deep_job_id) REFERENCES deep_jobs (deep_job_id)
);
CREATE INDEX IF NOT EXISTS idx_candidates_job ON candidates (deep_job_id, rank);

-- One row per model call, for cost + latency accounting (plan section 6).
-- prompt_tokens / completion_tokens are NULL when the provider does not
-- report usage; cost_usd is NULL when the price is unknown.
CREATE TABLE IF NOT EXISTS model_calls (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id           TEXT,                    -- fast job id, when applicable
    deep_job_id      TEXT,
    step             TEXT NOT NULL DEFAULT '',
    model            TEXT NOT NULL DEFAULT '',
    provider         TEXT NOT NULL DEFAULT '',
    prompt_tokens    INTEGER,
    completion_tokens INTEGER,
    cost_usd         REAL,
    duration_ms      INTEGER,
    status           TEXT NOT NULL DEFAULT 'ok',  -- ok | empty | rate_limited | failed
    error            TEXT NOT NULL DEFAULT '',
    created_at       REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_calls_job ON model_calls (job_id, deep_job_id);

-- Deep-job queue (SQLite-backed; Redis + RQ is the deployment target).
-- One row per queued deep job; the worker claims exactly one at a time.
CREATE TABLE IF NOT EXISTS queue_items (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    deep_job_id  TEXT NOT NULL UNIQUE,
    status       TEXT NOT NULL DEFAULT 'queued',  -- queued | running | done | failed
    priority     INTEGER NOT NULL DEFAULT 0,
    attempts     INTEGER NOT NULL DEFAULT 0,
    max_attempts INTEGER NOT NULL DEFAULT 1,
    claimed_by   TEXT,
    claimed_at   REAL,
    enqueued_at  REAL NOT NULL,
    started_at   REAL,
    finished_at  REAL,
    last_error   TEXT NOT NULL DEFAULT '',
    FOREIGN KEY (deep_job_id) REFERENCES deep_jobs (deep_job_id)
);
CREATE INDEX IF NOT EXISTS idx_queue_status ON queue_items (status, priority, enqueued_at);

-- Server lifecycle events: start / stop / crash / restart.
-- Restart counting (plan section 7.5) reads this table; >3 restarts
-- in a day is a bug to fix, not a routine to accept.
CREATE TABLE IF NOT EXISTS server_events (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    event      TEXT NOT NULL,   -- started | stopped | crashed | restarted
    detail     TEXT NOT NULL DEFAULT '',
    created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_events_time ON server_events (created_at);

-- v6 additive extras: scene_type, pinpoint_gate, missing_evidence,
-- falsification table, evidence layers, verification chain, cost
-- summary, mapillary images, geoclip candidates. A generic
-- key/value table keeps the v5 tables untouched, so a v5 database
-- file upgrades in place (this table is created on open).
CREATE TABLE IF NOT EXISTS job_extra (
    job_id     TEXT NOT NULL,   -- fast job id or deep job id
    kind       TEXT NOT NULL,   -- 'fast' | 'deep'
    key        TEXT NOT NULL,
    value_json TEXT NOT NULL DEFAULT '{}',
    updated_at REAL NOT NULL,
    PRIMARY KEY (job_id, kind, key)
);
"""


def _now():
    return time.time()


def _json(value):
    return json.dumps(value or [])


def _from_json(text, default):
    try:
        value = json.loads(text or "")
    except Exception:
        return default
    return value if value is not None else default


class Store:
    """SQLite job store. Thread-safe for one process (API + worker)."""

    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(
            str(self.path), check_same_thread=False, timeout=30.0
        )
        self._conn.row_factory = sqlite3.Row
        with self._lock:
            self._conn.execute("PRAGMA journal_mode=WAL")
            self._conn.execute("PRAGMA foreign_keys=ON")
            self._conn.execute("PRAGMA synchronous=NORMAL")
            self._conn.executescript(_SCHEMA)
            self._conn.execute(
                "INSERT OR IGNORE INTO meta (key, value) VALUES ('schema_version', ?)",
                (str(SCHEMA_VERSION),),
            )
            self._conn.commit()

    # ------------------------------------------------------------------
    def close(self):
        with self._lock:
            self._conn.close()

    def schema_version(self):
        row = self._conn.execute(
            "SELECT value FROM meta WHERE key='schema_version'"
        ).fetchone()
        return int(row["value"]) if row else 0

    # ------------------------------------------------------------------
    # Fast jobs
    # ------------------------------------------------------------------
    def create_job(self, job_id, filename="", upload_path="", sha256=""):
        now = _now()
        with self._lock:
            self._conn.execute(
                """INSERT INTO jobs (job_id, filename, upload_path, sha256,
                                    status, created_at, updated_at)
                   VALUES (?, ?, ?, ?, 'processing', ?, ?)""",
                (job_id, filename, upload_path, sha256, now, now),
            )
            self._conn.commit()
        return self.get_job(job_id, public=False)

    def update_job(self, job_id, **fields):
        """Update whitelisted columns; unknown keys are ignored."""
        allowed = {
            "status", "source", "location_name", "country", "city", "area",
            "latitude", "longitude", "confidence", "can_identify",
            "clues_json", "clues", "reasoning", "error",
        }
        sets, values = [], []
        for key, value in fields.items():
            if key not in allowed:
                continue
            if key == "clues":  # caller-friendly alias for clues_json
                key = "clues_json"
            if key == "clues_json" and isinstance(value, (list, tuple)):
                value = _json(value)
            sets.append(f"{key} = ?")
            values.append(1 if key == "can_identify" and value is True
                          else 0 if key == "can_identify" and value is False
                          else value)
        if not sets:
            return self.get_job(job_id, public=False)
        sets.append("updated_at = ?")
        values.append(_now())
        values.append(job_id)
        with self._lock:
            self._conn.execute(
                f"UPDATE jobs SET {', '.join(sets)} WHERE job_id = ?", values
            )
            self._conn.commit()
        return self.get_job(job_id, public=False)

    def get_job(self, job_id, public=True):
        row = self._conn.execute(
            "SELECT * FROM jobs WHERE job_id = ?", (job_id,)
        ).fetchone()
        if row is None:
            return None
        job = dict(row)
        job["can_identify"] = bool(job["can_identify"])
        job["clues"] = _from_json(job.pop("clues_json", "[]"), [])
        if public:
            return to_public_job(job)
        return job

    def list_jobs(self, limit=50):
        rows = self._conn.execute(
            "SELECT * FROM jobs ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()
        return [to_public_job(self._row_to_job(r)) for r in rows]

    @staticmethod
    def _row_to_job(row):
        job = dict(row)
        job["can_identify"] = bool(job["can_identify"])
        job["clues"] = _from_json(job.pop("clues_json", "[]"), [])
        return job

    # ------------------------------------------------------------------
    # Deep jobs
    # ------------------------------------------------------------------
    def create_deep_job(self, deep_job_id, source_job_id=None):
        now = _now()
        with self._lock:
            self._conn.execute(
                """INSERT INTO deep_jobs (deep_job_id, source_job_id,
                                         status, created_at, updated_at)
                   VALUES (?, ?, 'queued', ?, ?)""",
                (deep_job_id, source_job_id, now, now),
            )
            self._conn.commit()
        return self.get_deep_job(deep_job_id, public=False)

    def update_deep_job(self, deep_job_id, **fields):
        allowed = {
            "status", "conclusion", "latitude", "longitude", "confidence",
            "can_pinpoint", "error",
        }
        sets, values = [], []
        for key, value in fields.items():
            if key not in allowed:
                continue
            sets.append(f"{key} = ?")
            values.append(1 if key == "can_pinpoint" and value is True
                          else 0 if key == "can_pinpoint" and value is False
                          else value)
        if not sets:
            return self.get_deep_job(deep_job_id, public=False)
        sets.append("updated_at = ?")
        values.append(_now())
        values.append(deep_job_id)
        with self._lock:
            self._conn.execute(
                f"UPDATE deep_jobs SET {', '.join(sets)} WHERE deep_job_id = ?",
                values,
            )
            self._conn.commit()
        return self.get_deep_job(deep_job_id, public=False)

    def get_deep_job(self, deep_job_id, public=True):
        row = self._conn.execute(
            "SELECT * FROM deep_jobs WHERE deep_job_id = ?", (deep_job_id,)
        ).fetchone()
        if row is None:
            return None
        deep = dict(row)
        deep["can_pinpoint"] = bool(deep["can_pinpoint"])
        deep["steps"] = self._steps(deep_job_id)
        deep["evidence"] = self._evidence(deep_job_id)
        deep["hypotheses"] = self._hypotheses(deep_job_id)
        deep["candidates"] = self._candidates(deep_job_id)
        if public:
            return to_public_deep_job(deep)
        return deep

    def _steps(self, deep_job_id):
        rows = self._conn.execute(
            """SELECT name, status, detail, output_json, started_at,
                      finished_at, duration_ms
               FROM deep_steps WHERE deep_job_id = ? ORDER BY id""",
            (deep_job_id,),
        ).fetchall()
        steps = []
        for r in rows:
            step = dict(r)
            output = _from_json(step.pop("output_json", None), None)
            if output is not None:
                step["output"] = output
            steps.append(step)
        return steps

    def _evidence(self, deep_job_id):
        rows = self._conn.execute(
            "SELECT kind, text FROM evidence WHERE deep_job_id = ? ORDER BY id",
            (deep_job_id,),
        ).fetchall()
        return [r["text"] for r in rows]

    def _hypotheses(self, deep_job_id):
        rows = self._conn.execute(
            """SELECT place, country, confidence, reasons_json,
                      resolved_lat, resolved_lon
               FROM hypotheses WHERE deep_job_id = ? ORDER BY id""",
            (deep_job_id,),
        ).fetchall()
        out = []
        for r in rows:
            h = dict(r)
            h["reasons"] = _from_json(h.pop("reasons_json", "[]"), [])
            h["resolved"] = {"latitude": h.pop("resolved_lat"),
                             "longitude": h.pop("resolved_lon")}
            out.append(h)
        return out

    def _candidates(self, deep_job_id):
        rows = self._conn.execute(
            """SELECT rank, name, area, latitude, longitude, source,
                      segment, score, matches_json, mismatches_json,
                      satellite_path
               FROM candidates WHERE deep_job_id = ? ORDER BY rank, id""",
            (deep_job_id,),
        ).fetchall()
        out = []
        for r in rows:
            c = dict(r)
            c["matches"] = _from_json(c.pop("matches_json", "[]"), [])
            c["mismatches"] = _from_json(c.pop("mismatches_json", "[]"), [])
            out.append(c)
        return out

    # -- steps / evidence / hypotheses / candidates (write side) --------
    def log_step(self, deep_job_id, name, status, detail="", output=None,
                 started_at=None, finished_at=None, duration_ms=None):
        """Insert or replace one step row. Returns the stored step dict."""
        with self._lock:
            self._conn.execute(
                """INSERT INTO deep_steps
                       (deep_job_id, name, status, detail, output_json,
                        started_at, finished_at, duration_ms)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                   ON CONFLICT (deep_job_id, name) DO UPDATE SET
                       status = excluded.status,
                       detail = excluded.detail,
                       output_json = excluded.output_json,
                       started_at = COALESCE(excluded.started_at, deep_steps.started_at),
                       finished_at = excluded.finished_at,
                       duration_ms = excluded.duration_ms""",
                (deep_job_id, name, status, detail,
                 json.dumps(output) if output is not None else None,
                 started_at, finished_at, duration_ms),
            )
            self._conn.execute(
                "UPDATE deep_jobs SET updated_at = ? WHERE deep_job_id = ?",
                (_now(), deep_job_id),
            )
            self._conn.commit()
        steps = [s for s in self._steps(deep_job_id) if s["name"] == name]
        return steps[0] if steps else None

    def add_evidence(self, deep_job_id, text, kind="note"):
        with self._lock:
            self._conn.execute(
                "INSERT INTO evidence (deep_job_id, kind, text, created_at)"
                " VALUES (?, ?, ?, ?)",
                (deep_job_id, kind, text, _now()),
            )
            self._conn.commit()

    def set_hypotheses(self, deep_job_id, hypotheses):
        with self._lock:
            self._conn.execute(
                "DELETE FROM hypotheses WHERE deep_job_id = ?", (deep_job_id,))
            for h in hypotheses or []:
                resolved = h.get("resolved") or {}
                self._conn.execute(
                    """INSERT INTO hypotheses
                           (deep_job_id, place, country, confidence,
                            reasons_json, resolved_lat, resolved_lon)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (deep_job_id, h.get("place"), h.get("country"),
                     h.get("confidence") or "low",
                     _json(h.get("reasons") or ([h.get("reason")] if h.get("reason") else [])),
                     resolved.get("latitude"), resolved.get("longitude")),
                )
            self._conn.commit()

    def set_candidates(self, deep_job_id, candidates):
        with self._lock:
            self._conn.execute(
                "DELETE FROM candidates WHERE deep_job_id = ?", (deep_job_id,))
            for rank, c in enumerate(candidates or []):
                self._conn.execute(
                    """INSERT INTO candidates
                           (deep_job_id, rank, name, area, latitude,
                            longitude, source, segment, score,
                            matches_json, mismatches_json, satellite_path)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (deep_job_id, rank, c.get("name"), c.get("area"),
                     c.get("latitude"), c.get("longitude"),
                     c.get("source"), c.get("segment"), c.get("score"),
                     _json(c.get("matches") or []),
                     _json(c.get("mismatches") or []),
                     c.get("satellite_path")),
                )
            self._conn.commit()

    # ------------------------------------------------------------------
    # Model calls + cost
    # ------------------------------------------------------------------
    def record_model_call(self, step="", model="", provider="", status="ok",
                          prompt_tokens=None, completion_tokens=None,
                          cost_usd=None, duration_ms=None, error="",
                          job_id=None, deep_job_id=None):
        """One row per model call. cost_usd None = price unknown, never 0
        by invention: a free-tier call is recorded as 0.0 only when the
        caller knows it was free."""
        with self._lock:
            cur = self._conn.execute(
                """INSERT INTO model_calls
                       (job_id, deep_job_id, step, model, provider,
                        prompt_tokens, completion_tokens, cost_usd,
                        duration_ms, status, error, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (job_id, deep_job_id, step, model, provider,
                 prompt_tokens, completion_tokens, cost_usd,
                 duration_ms, status, error, _now()),
            )
            self._conn.commit()
            return cur.lastrowid

    def model_call_counts(self, job_id=None, deep_job_id=None):
        row = self._conn.execute(
            """SELECT COUNT(*) AS calls,
                      SUM(CASE WHEN status = 'ok' THEN 1 ELSE 0 END) AS ok_calls,
                      SUM(CASE WHEN status = 'empty' THEN 1 ELSE 0 END) AS empty_calls,
                      SUM(CASE WHEN status = 'rate_limited' THEN 1 ELSE 0 END) AS rate_limited_calls,
                      SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) AS failed_calls,
                      SUM(prompt_tokens) AS prompt_tokens,
                      SUM(completion_tokens) AS completion_tokens,
                      SUM(cost_usd) AS cost_usd,
                      SUM(duration_ms) AS duration_ms
               FROM model_calls
               WHERE (? IS NULL OR job_id = ?)
                 AND (? IS NULL OR deep_job_id = ?)""",
            (job_id, job_id, deep_job_id, deep_job_id),
        ).fetchone()
        return {k: (row[k] if row[k] is not None else 0)
                for k in row.keys()} if row else {}

    def total_cost_for_job(self, job_id=None, deep_job_id=None):
        counts = self.model_call_counts(job_id=job_id, deep_job_id=deep_job_id)
        return counts.get("cost_usd") or 0.0

    # ------------------------------------------------------------------
    # Queue
    # ------------------------------------------------------------------
    def enqueue_deep(self, deep_job_id, priority=0, max_attempts=1):
        """Queue a deep job. Idempotent: re-enqueueing a queued job is a no-op."""
        with self._lock:
            self._conn.execute(
                """INSERT INTO queue_items
                       (deep_job_id, status, priority, max_attempts, enqueued_at)
                   VALUES (?, 'queued', ?, ?, ?)
                   ON CONFLICT (deep_job_id) DO NOTHING""",
                (deep_job_id, priority, max_attempts, _now()),
            )
            self._conn.execute(
                "UPDATE deep_jobs SET status = 'queued', updated_at = ?"
                " WHERE deep_job_id = ? AND status NOT IN ('done', 'failed')",
                (_now(), deep_job_id),
            )
            self._conn.commit()

    def queue_depth(self):
        row = self._conn.execute(
            "SELECT COUNT(*) AS n FROM queue_items WHERE status = 'queued'"
        ).fetchone()
        return row["n"]

    def queue_status(self):
        rows = self._conn.execute(
            "SELECT status, COUNT(*) AS n FROM queue_items GROUP BY status"
        ).fetchall()
        return {r["status"]: r["n"] for r in rows}

    def claim_next(self, worker_id):
        """Atomically claim the oldest queued item. Returns its deep_job_id
        or None. Only one worker can hold a given item, and the worker
        loop runs one deep job at a time, so this is the single slot."""
        with self._lock:
            row = self._conn.execute(
                """SELECT deep_job_id FROM queue_items
                   WHERE status = 'queued'
                   ORDER BY priority DESC, enqueued_at ASC LIMIT 1"""
            ).fetchone()
            if row is None:
                return None
            deep_job_id = row["deep_job_id"]
            cur = self._conn.execute(
                """UPDATE queue_items
                   SET status = 'running', claimed_by = ?, claimed_at = ?,
                       started_at = ?, attempts = attempts + 1
                   WHERE deep_job_id = ? AND status = 'queued'""",
                (worker_id, _now(), _now(), deep_job_id),
            )
            if cur.rowcount != 1:
                return None  # another worker claimed it first
            self._conn.execute(
                "UPDATE deep_jobs SET status = 'processing', updated_at = ?"
                " WHERE deep_job_id = ?",
                (_now(), deep_job_id),
            )
            self._conn.commit()
            return deep_job_id

    def complete_queue_item(self, deep_job_id, status="done", error=""):
        with self._lock:
            self._conn.execute(
                """UPDATE queue_items
                   SET status = ?, finished_at = ?, last_error = ?
                   WHERE deep_job_id = ?""",
                ("done" if status == "done" else "failed", _now(), error,
                 deep_job_id),
            )
            if status == "done":
                self._conn.execute(
                    "INSERT OR REPLACE INTO meta (key, value) VALUES"
                    " ('last_successful_deep_run', ?)",
                    (str(_now()),),
                )
            self._conn.commit()

    def requeue_interrupted(self):
        """Crash recovery, run once at startup: anything left 'running'
        or 'processing' when the process died goes back to 'queued'.
        Returns the list of deep_job_ids requeued. A job that already
        exhausted max_attempts is marked failed instead of looping."""
        with self._lock:
            rows = self._conn.execute(
                """SELECT deep_job_id, attempts, max_attempts FROM queue_items
                   WHERE status = 'running'"""
            ).fetchall()
            requeued, failed = [], []
            for r in rows:
                if r["attempts"] >= r["max_attempts"]:
                    failed.append(r["deep_job_id"])
                    self._conn.execute(
                        """UPDATE queue_items SET status = 'failed',
                               finished_at = ?,
                               last_error = 'interrupted by server restart; max attempts reached'
                           WHERE deep_job_id = ?""",
                        (_now(), r["deep_job_id"]),
                    )
                    self._conn.execute(
                        "UPDATE deep_jobs SET status = 'failed',"
                        " error = 'Interrupted by server restart.',"
                        " updated_at = ? WHERE deep_job_id = ?",
                        (_now(), r["deep_job_id"]),
                    )
                else:
                    requeued.append(r["deep_job_id"])
                    self._conn.execute(
                        """UPDATE queue_items SET status = 'queued',
                               claimed_by = NULL, claimed_at = NULL,
                               last_error = 'interrupted by server restart; requeued'
                           WHERE deep_job_id = ?""",
                        (r["deep_job_id"],),
                    )
                    self._conn.execute(
                        "UPDATE deep_jobs SET status = 'queued', updated_at = ?"
                        " WHERE deep_job_id = ?",
                        (_now(), r["deep_job_id"]),
                    )
            # Fast jobs left 'processing' at crash time never finish on
            # their own; mark them failed so the UI stops spinning.
            self._conn.execute(
                "UPDATE jobs SET status = 'failed',"
                " error = 'Interrupted by server restart.', updated_at = ?"
                " WHERE status = 'processing'",
                (_now(),),
            )
            self._conn.commit()
            return {"requeued": requeued, "failed": failed}

    # ------------------------------------------------------------------
    # Server events + health inputs
    # ------------------------------------------------------------------
    def record_server_event(self, event, detail=""):
        with self._lock:
            cur = self._conn.execute(
                "INSERT INTO server_events (event, detail, created_at)"
                " VALUES (?, ?, ?)",
                (event, detail, _now()),
            )
            self._conn.commit()
            return cur.lastrowid

    def restart_count_today(self, now=None):
        now = now or _now()
        day_start = now - (now % 86400)
        row = self._conn.execute(
            """SELECT COUNT(*) AS n FROM server_events
               WHERE event IN ('started', 'restarted')
                 AND created_at >= ?""",
            (day_start,),
        ).fetchone()
        return row["n"]

    def last_successful_deep_run(self):
        row = self._conn.execute(
            "SELECT value FROM meta WHERE key = 'last_successful_deep_run'"
        ).fetchone()
        return float(row["value"]) if row else None

    # ------------------------------------------------------------------
    # v6 extras (additive key/value store for fields the v5 tables
    # do not have: scene_type, gate, verification, cost, mapillary,
    # geoclip candidates). Values are JSON; never a token.
    # ------------------------------------------------------------------
    def set_extra(self, job_id, kind, key, value):
        with self._lock:
            self._conn.execute(
                """INSERT INTO job_extra
                       (job_id, kind, key, value_json, updated_at)
                   VALUES (?, ?, ?, ?, ?)
                   ON CONFLICT (job_id, kind, key) DO UPDATE SET
                       value_json = excluded.value_json,
                       updated_at = excluded.updated_at""",
                (job_id, kind, key, json.dumps(value), _now()),
            )
            self._conn.commit()

    def get_extras(self, job_id, kind):
        rows = self._conn.execute(
            "SELECT key, value_json FROM job_extra WHERE job_id = ? AND kind = ?",
            (job_id, kind),
        ).fetchall()
        out = {}
        for r in rows:
            out[r["key"]] = _from_json(r["value_json"], None)
        return out

    def health_snapshot(self, model_configured=False):
        """Inputs for GET /api/health (see health_spec.md). No secrets."""
        return {
            "ok": True,
            "db": "sqlite",
            "db_path": str(self.path),
            "schema_version": self.schema_version(),
            "queue_depth": self.queue_depth(),
            "queue": self.queue_status(),
            "last_successful_deep_run": self.last_successful_deep_run(),
            "restarts_today": self.restart_count_today(),
            "model_configured": bool(model_configured),
        }


# ----------------------------------------------------------------------
# Public views — the only shapes the HTTP layer may send to a browser.
# ----------------------------------------------------------------------
def to_public_job(job):
    return {
        "job_id": job["job_id"],
        "status": job["status"],
        "filename": job.get("filename", ""),
        "source": job.get("source"),
        "location_name": job.get("location_name"),
        "country": job.get("country"),
        "city": job.get("city"),
        "area": job.get("area"),
        "latitude": job.get("latitude"),
        "longitude": job.get("longitude"),
        "confidence": job.get("confidence", "low"),
        "can_identify": bool(job.get("can_identify")),
        "clues": job.get("clues") or [],
        "reasoning": job.get("reasoning", ""),
        "error": job.get("error", ""),
        "exif": job.get("exif"),
    }


def to_public_deep_job(deep):
    public = {
        "deep_job_id": deep["deep_job_id"],
        "job_id": deep["deep_job_id"],
        "source_job_id": deep.get("source_job_id"),
        "status": deep["status"],
        "source": "deep",
        "steps": deep.get("steps") or [],
        "hypotheses": deep.get("hypotheses") or [],
        "candidates": deep.get("candidates") or [],
        "evidence": deep.get("evidence") or [],
        "conclusion": deep.get("conclusion", ""),
        "latitude": deep.get("latitude"),
        "longitude": deep.get("longitude"),
        "confidence": deep.get("confidence", "low"),
        "can_pinpoint": bool(deep.get("can_pinpoint")),
        "error": deep.get("error", ""),
    }
    # Cost summary: informational, no token data, no prices invented.
    return public
