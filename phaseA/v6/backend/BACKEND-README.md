# Photo Locator v6 — Backend

FastAPI backend for Photo Locator, built from the Phase A streams.
It keeps the v5 endpoints and public JSON shapes, adds SQLite
persistence and a queue, and adds the v6 verification chain in
audit mode. The live v5 server (`app.py`, port 8001) is untouched;
this backend is a separate app in this folder until the parent
decides to merge it.

## What is in this folder

| File | What it is |
|---|---|
| `main.py` | FastAPI app, all endpoints, app factory `create_app()` |
| `store.py` | SQLite job store (platform stream, copied as the basis) + v6 `job_extra` table for additive fields |
| `deep_queue.py` | SQLite-backed deep queue + worker loop, 300 s deadline, partial report on timeout (platform stream, copied) |
| `model_cost.py` | Tiering, budgets, retry rules, cost, Agent Pass preflight (model-cost stream, copied; one docstring corrected: step budgets sum to 235 s, not 260 s) |
| `model_client.py` | OpenAI-compatible vision client: usage capture, max 1 retry (transient only), preflight, cost recording |
| `config.py` | Admin config under this backend's own `data/` dir — never the live v5 config |
| `verification.py` | Verification pipeline decision logic (GeoCLIP -> Mapillary -> LightGlue -> PoseLib), gate needs >= 2 evidence types, audit mode only |
| `worker.py` | Deep-job runner: legacy `deep.run_deep` + live step persistence + verification audit + cost summary |
| `report.py` | Printable HTML report from the stored job (works after a restart) |
| `tests/test_backend.py` | 29 tests, pure, no network, no torch, no model calls |
| `requirements.txt` | Pinned venv packages |
| `venv/` | Python 3.12 venv (fastapi 0.165.0, uvicorn 0.55.0, httpx 0.29.0, pillow 13.0.0, python-multipart, piexif 1.1.3 test-only) — 55 MB |

## Run it

```bash
cd ~/workspace/photo-locator-mvp/phaseA/v6/backend
# venv already exists in this folder; recreate it with:
python3 -m venv venv
venv/bin/pip install -r requirements.txt
venv/bin/uvicorn main:app --host 127.0.0.1 --port 8123
```

Open http://127.0.0.1:8123/ for the UI, /admin for admin,
/docs for the auto-generated API docs. The worker thread starts
with the app and processes queued deep jobs one at a time.

Do NOT run this on port 8001 while the v5 server is running —
that port belongs to the live server. This backend defaults to
port 8123 in the example above. Do NOT create a cron or systemd
unit for it: the user declined a local auto-restart check on
2026-11-16, and this backend was not installed as a service.

## Endpoints (same as v5, plus additive fields)

- `GET /`, `GET /admin`, `GET /deep-ui.js` — the existing UI
- `POST /api/locate` (multipart `photo`) — EXIF GPS fast path,
  else `needs_model` or the model; returns `{"job_id", "status"}`
- `GET /api/job/<id>` — fast job + `cost` and `sha256`
- `GET /api/config`, `POST /api/admin/config` — same shapes as v5,
  plus `preflight_ok` / `preflight_reason` on save
- `POST /api/deep` — **202 `{"deep_job_id", "status": "queued"}`**.
  Never 429s because another job is running; the queue waits.
- `GET /api/deep/<id>` — deep job + `scene_type`,
  `mapillary_images`, `geoclip_candidates`, `verification`, `cost`
- `GET /api/deep/<id>/report` — printable HTML from the store
- `GET /api/photo/<id>`, `GET /api/satellite/<name>`
- `GET /api/status` — `{"busy", "queue_depth"}`
- `GET /api/health` — db, schema version, queue depth, last
  successful deep run, restarts today, model configured, worker
  running (503 if the DB is down)

## How the pieces fit

1. Upload -> SHA-256 provenance hash -> EXIF GPS fast path, else
   the model (one call, 45 s timeout, usage captured, cost
   recorded; empty/429/402 are never retried).
2. Deep -> enqueue -> worker claims one job -> legacy
   `deep.run_deep` runs with an injected model caller that
   captures usage and enforces the 120 s per-step timeout ->
   every step is written to SQLite live -> verification audit
   -> cost summary -> final status. The 300 s overall deadline
   is enforced by the queue; a timeout leaves a partial report.
3. Verification chain (audit mode): GeoCLIP proposes candidates,
   Mapillary gives reference frames, LightGlue matches, PoseLib
   verifies the homography. The gate needs >= 2 independent
   evidence types. A model 0-10 score is never an evidence type.
4. A restart loses nothing: jobs, steps, evidence, and cost live
   in `data/photo-locator.db`; crash recovery requeues
   interrupted deep jobs on startup.

## Tests

```bash
venv/bin/python -m unittest discover -s tests -v
```

29 tests, all passing (2026-11-29): model JSON parsing, cost /
retry / preflight rules, verification gate and audit mode,
store persistence and crash recovery, queue timeout with
partial report, and API tests (health, status, admin config,
locate with and without GPS EXIF, deep enqueue + report).
No test touches the network, a model, torch, or the live config.

## What is still blocked (honest)

- **Verification is audit mode only.** No real photo/reference
  pair has passed yet. The market photo vs the 2017 Mapillary
  Badamtoli frame FAILS (16 matches, 5 inliers, degenerate
  homography), so the pipeline logs that failure and falls back
  to a ranked lead, never a pinpoint. Do not wire it into the
  gate until at least one real pair passes.
- **GeoCLIP is not wired in.** It takes ~130 s per photo on CPU
  and its venv is 1.3 GB with a 2.1 GB model cache; it must run
  in a long-lived worker with the model loaded once. Its top-1
  answer for the market photo was wrong by 245 km (Kolkata).
- **Matcher is not wired in.** LightGlue + SuperPoint takes
  ~20-30 s per pair on CPU; LoFTR is the fallback. Both failed
  the market pair (see above) — the gap is coverage/viewpoint,
  not the matcher.
- **Mapillary coverage gaps.** Badamtoli and Karwan Bazar have
  images; the Royal National Park cliff point has zero images
  in 50 m, so Mapillary cannot verify the cliff photo.
- **Deep token counts are unknown.** The legacy deep caller does
  not return response `usage`, so deep-job cost shows nulls
  (unknown, never invented). The fast path captures usage
  directly. Fixing deep usage needs `deep.py` to return usage.
- **No Postgres yet.** SQLite is the local Phase A equivalent.
  Migration to PostgreSQL + PostGIS is in
  `phaseA/platform/MIGRATION.md`. No Redis: the queue is
  SQLite-backed, one worker only.
- **No real OCR engine yet** (PaddleOCR / Tesseract). OCR is
  still "ask the vision model what text it sees".
- **Per-step timeouts inside legacy `run_deep`** are enforced
  only at the injected model-caller level (120 s) and the 300 s
  job deadline. The geo-sleuth script timeout (60 s) is passed
  through unchanged.
- **Not merged into the live app.** The v5 server on port 8001
  still serves the UI. Merging means pointing the UI at this
  backend and re-running the full v5 test suite plus a live
  retest of the three test photos.
