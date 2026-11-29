# Gate A checklist — v6 as designed

Evaluation stream Gate A items (from `phaseA/evaluation/GATES.md`),
assessed against v6 as designed on 2026-11-29. Each item is marked
MET, PARTIAL, or NOT YET, with the evidence or the gap. A gate
passes only when every item is MET with evidence. Gate A is NOT
closed by v6 as designed.

## Items

### 1. Server survives a restart with jobs intact
- **Status: NOT YET.**
- The platform stream built it: `phaseA/platform/store.py`
  (SQLite, WAL, crash recovery, requeue of interrupted deep jobs)
  and `deep_queue.py`, tests 16/16. But the wiring into the live
  `app.py` was deliberately not done — jobs are still in memory
  and a restart still loses them. Live proof while writing this
  checklist: deep job `d3d22d8f9b95` (the post-merge cliff retest)
  returns 404 after a server restart, because the in-memory job
  dict was wiped. The restart-survival test in TEST-PLAN.md §3
  cannot pass until that wiring lands.

### 2. Tests green: existing 13/13 plus new persistence tests
- **Status: PARTIAL.**
- Existing 13/13 pass, plus perception 17/17 (merged, total 30/30
  in `tests/`), platform 16/16, navigation 23/23, model cost 25/25,
  matcher 10/10, GeoCLIP engine 7/7 — 111 pure-function tests in
  total, all green when last run. The "new persistence tests" exist
  and pass in their own folder, but they test the store module, not
  the wired-in app, so the Gate A wording is only partly met.

### 3. Deep job returns a partial report on model failure
- **Status: PARTIAL.**
- The behaviour is specified (model-cost stream: 300 s budget,
  per-step caps, partial report on timeout) and the deep job
  already returns a readable report when steps fail — the cliff
  deep runs returned "region hypotheses only" with missing evidence
  instead of a bare error. But the timeout enforcement and the
  partial-report-on-timeout path are not wired into `call_model()`
  yet, and the timeout test in TEST-PLAN.md §4 has not been run
  against the live app.

### 4. Cost per job is logged
- **Status: NOT YET.**
- The model-cost stream found the blocker: `call_model()` discards
  `body["usage"]`, so the app today cannot report tokens or cost at
  all. The logging design exists (`parse_usage()`, per-call and
  per-job records, Agent Pass allowance note) but is not wired in.
  No cost-per-job log exists for any live job.

### 5. The two v5 flaws are fixed in code
- **Status: MET.**
- Perception stream merged into the live app: scene-type
  checklists (`checklist_v2.py`, imported by `deep.py`) and
  scene-type-generic missing-evidence wording. Evidence: full suite
  30/30 in `tests/`, and the live cliff retest deep `d3d22d8f9b95`
  — `scene_type` coast, checklist 9 points (v5 captured 1),
  missing evidence coast-worded with no market wording. The gate
  itself is still market-marker based; making it scene-type aware
  is a later Retrieval-stream job and is not claimed here.

### 6. Photo 3 (SETA-003) scored on reveal
- **Status: NOT YET — pending, correctly.**
- The cliff photo's true location is still unrevealed. It is
  recorded as UNSCORED in `SET_A_SEED.md` and contributes to no
  metric. The gate cannot close on this item until the user
  reveals it. No test in this plan guesses or scores it.

### 7. Set A sealed at 30 photos
- **Status: NOT YET.**
- Set A has 3 of 30 photos sealed. 27 more are needed (7 Bangladesh
  urban market, 4 South Asia urban, 4 rest-of-world urban, 3
  landmark/coastal, 3 rural/natural, 6 flex). The sealing protocol,
  scorer, freeze script, and gate checklist all exist; the photos
  do not. No level claim can be made from 3 photos.

## Other Gate A-relevant gaps (honest, from the streams)

- **No real pair passing verification yet.** LightGlue + SuperPoint
  works, but the market photo vs the 2017 Mapillary Badamtoli frame
  fails (16 matches, 5 inliers, degenerate homography). LoFTR also
  fails (86 matches, 14 inliers, ratio 0.163). The gap is
  coverage/viewpoint, not the matcher. Do not wire the matcher into
  `deep.py` until at least one real pair passes.
- **GeoCLIP is slow.** About 130 s per photo on CPU, first load
  349 s, venv 1.3 GB + HF cache 2.1 GB. It must run in a long-lived
  worker with the model loaded once, never per request. Its market
  result (top 1 wrong by 245 km, ranks 4–5 Dhaka at 5.7/6.2 km) is
  a city-level lead, not a pinpoint.
- **No Postgres.** The platform stream uses SQLite as the local
  equivalent; Postgres 16 exists on the VM but is down, Redis is
  not installed, FastAPI installs only in a venv. The migration
  contract to Postgres + PostGIS is written, not executed.
- **Mapillary is connected, Street View is fallback.** The
  connector works live (Badamtoli images 2017-06, Karwan 2024-12),
  but the Royal National Park cliff point has zero images in 50 m,
  so Mapillary cannot verify the cliff photo.

## Verdict on Gate A

**Gate A is NOT closed.** 1 of 7 items is MET (the v5 flaws),
2 are PARTIAL (tests, partial report), 4 are NOT YET
(persistence wiring, cost logging, cliff reveal, Set A at 30).
Measured level remains 2, not 10.
