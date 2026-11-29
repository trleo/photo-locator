# Photo Locator v6 — Test Plan

Integration and QA, Phase A. This plan defines how v6 is proven.
It does not build the UI or the backend. Scope: the v6 design as
described in `phaseA/PHASE-A-SUMMARY.md` — SQLite persistence +
queue + supervisor (platform), scene-type checklists (perception,
already merged), Dhaka atlas v2 + cliff atlas v1 + OSM segments +
street-view scoring + geometry prototype (navigation), sealed Set A
(evaluation), and the 300 s deep budget + cost logging (model cost).
GeoCLIP, PoseLib and LightGlue are candidate generation and
verification pieces; none of them is wired into `deep.py` yet, so
this plan treats them as unmerged and tests them only in their own
stream folders.

## 0. Ground rules

- No ground truth in any solver file, prompt, or test conversation.
  Ground truth lives only in the evaluation stream's sealed files.
- The cliff photo (SETA-003) is UNREVEALED and UNSCORED. Its
  recorded solver outputs are claims, never ground truth. No test
  in this plan scores it, guesses it, or asserts its location.
- A failed model call (empty content, 429, timeout) is a result,
  not a retry loop. It is recorded, classified in the failure
  taxonomy, and counted in the metrics.
- A test that needs the network or a model is labelled as such and
  never runs in the fast pure-function suite.
- No level claim is made from this plan. Measured level stays 2
  until a sealed benchmark says otherwise.

## 1. Unit tests — pure functions, no network, no model

Run from the project root: `python3 -m unittest discover -s tests`
and per stream folder. Must complete in under 10 seconds total for
the fast suite (network/model tests are separate and labelled).

| Suite | Location | Count (recorded 2026-11-29) | What it covers |
|---|---|---|---|
| MVP core | `tests/test_mvp.py` | 4 | EXIF GPS fast path, needs-model refusal, rate limit, JSON parsing |
| Phase 1 | `tests/test_phase1.py` | 9 | Evidence layers, expanded checklist, Mumbai rejection, atlas aliases, gate pass/fail, falsification/missing |
| Perception v2 | `tests/test_checklist_v2.py` | 17 | Scene-type classifier, coast/street/building/desert/forest checklists, generic missing evidence, shadow refusal |
| Platform | `phaseA/platform/tests/test_store.py` | 16 | SQLite store, crash recovery, requeue of interrupted deep jobs |
| Navigation | `phaseA/navigation/tests/test_navigation.py` | 23 | Atlas aliases, OSM segment queries, round-robin cap, street-view 6-element score, geometry prototype (incl. the fixed footprint-IoU wrap bug) |
| Model cost | `phaseA/model-cost/tests/test_model_cost.py` | 25 | Timeout/retry rules, cost logging, Agent Pass model list, preflight check |
| Matcher | `phaseA/matcher/test_matcher.py` | 10 | Threshold helpers, real market-pair numbers as fixtures (16 matches, 5 inliers, FAIL) |
| GeoCLIP engine | `phaseA/geoclip/test_geoclip_engine.py` | 7 | Ranking, haversine scoring, candidate-generator-only rule (no torch needed) |
| **Total pure** | | **111** | |

Gate for this section: every suite above passes, 111/111, before
any merge. A new module that ships without tests does not merge.
GeoCLIP and PoseLib stream tests that need a venv/torch are run in
their own folders and are not part of the fast suite; their results
are recorded in their REPORT.md files, not claimed here.

## 2. API contract tests — every endpoint, live server

Script: `test_v6_contract.py` in this folder. It takes the server
base URL as an argument (no hardcoded port), makes no model calls
of its own, uploads no photos, and exits with SKIP (not failure)
when the server is down, saying so plainly.

Endpoints and expected contract (v5 shapes, plus v6 additive fields):

| Method + path | Success / error contract | v6 additive fields to check |
|---|---|---|
| `GET /` | 200, HTML, upload UI | New UI must still serve the same page shape |
| `GET /admin` | 200, HTML admin page | Admin must still accept base URL + model + token |
| `GET /api/health` | 200 `{"ok": true}` | v6 target: also report db, schema version, queue depth, last successful deep run, restarts today; 503 if DB down. Until the platform wiring lands, the v5 shape (`{"ok": true}`) is the pass condition and the extended shape is recorded as NOT YET. |
| `GET /api/config` | 200, `configured`, `has_token`, `token_hint` (last 4 only), `base_url`, `model` | Must never return a full token. Blank token on save must preserve the saved one. |
| `GET /api/status` | 200, `busy` boolean | v6 target: also `queue_depth`. Backwards compatible: `busy` must stay. |
| `GET /api/job/<id>` | 200 for a known job; 404 `{"error": "job not found"}` for unknown | Fast job: `job_id`, `status`, `filename`, `exif` (gps as list), `source`, `location_name`, `country`, `city`, `area`, `latitude`, `longitude`, `confidence`, `can_identify`, `clues`, `reasoning`, `maps`, `error`. `upload_path` must never leak in the public dict. |
| `POST /api/locate` | 200 `{"job_id", "status": "processing"}` on a valid image; 400 no photo / not a valid image / larger than 10 MB; 429 while another job is running | One photo at a time. Second upload during processing returns 429, not a queue. (v6 queue changes only the deep path; see §4.) |
| `POST /api/deep` | 200 `{"deep_job_id", "status": "processing"}`; 404 fast job not found; 404 photo file no longer available; 429 while another job is running | v6 target (platform queue): enqueue and return immediately, never 429 because another job is running. Until that wiring lands, the v5 429 behaviour is the pass condition and the queue behaviour is recorded as NOT YET. |
| `GET /api/deep/<id>` | 200 for a known deep job; 404 `{"error": "deep job not found"}` | Deep job: `deep_job_id`, `job_id`, `status`, `source`, `steps` (each with name + status), `hypotheses`, `candidates`, `osm_candidates`, `evidence`, `conclusion`, `can_pinpoint`, `latitude`, `longitude`, `confidence`, `maps`, `verifications`, `ranked_candidates`, `leading_candidate`, `forensic_checklist`, `forensic_rejections`, `pinpoint_gate`, `falsification_table`, `missing_evidence`, `evidence_layers`. v6 additive: `scene_type`, `scene_classification` (perception, merged). `scene_type` must be one of market / coast / street / building / desert / forest / unknown. |
| `GET /api/deep/<id>/report` | 200 HTML printable report for a known deep job; 404 for unknown | Report must render the checklist, gate verdict, missing evidence, falsification table, and the new `scene_type`. No token in the report. |
| `GET /api/photo/<job_id>` | 200 image bytes for a known job; 404 `{"error": "photo not found"}` | Content type must match the upload format. |
| `GET /api/satellite/<file>` | 200 JPEG for a known patch; 404 otherwise | Path traversal must be rejected (name must equal its own basename). |
| `POST /api/admin/config` | 200 on base_url + model; 400 when either is missing; 400 invalid JSON; 403 when ADMIN_KEY is set and the key is wrong | Must never echo the token back. Must never accept a config that points the app at a model outside the Agent Pass without the preflight check refusing it first (model-cost stream, once wired). |

Contract-test gate: all rows above pass against the live server
before a merge is called done. A row that depends on unwired v6
work is marked NOT YET in the run log, not silently skipped.

## 3. Restart-survival test (platform, Gate A)

Purpose: prove a restart loses no job. This is the Gate A item
that matters most, because the server dies roughly hourly today.

Procedure (manual, with a named operator and a log file):
1. Start the v6 server with the platform store wired in. Record
   the store file path and schema version from `/api/health`.
2. Upload the market photo (SETA-002) and start a deep job.
   Record the deep job id and the step it is on.
3. While the deep job is still processing, kill the server process
   (SIGTERM, not SIGKILL — then repeat once with SIGKILL and
   record both).
4. Restart the server with the same store file.
5. Check: `GET /api/deep/<id>` returns the job (not 404); its
   status is `processing`, `queued`, or a partial report — never
   "spinning" with no record; the steps completed before the kill
   are still listed with their timings.
6. Check: the interrupted job is requeued and completes, or is
   marked failed with a partial report and a reason — never lost.
7. Check: a fast job interrupted the same way is marked failed,
   not left as `processing` forever.
8. Record the restart count for the day. More than 3 restarts in a
   day is a bug to fix, not a routine to accept.

Pass condition: steps 5–7 all hold on both SIGTERM and SIGKILL
runs. Until the platform wiring lands, this test CANNOT pass on
the live app (jobs are in memory); record that as the honest
status, do not fake it with the platform stream's temp-DB demo.

## 4. Timeout test — deep job stops inside 300 s (model cost)

Purpose: prove a deep job never runs for tens of minutes again.

Procedure:
1. Use the model-cost stream's step budget: OCR 30 s, clues 45 s,
   hypotheses 60 s, repair 30 s, OSM 60 s total, gate/report 5 s
   each, 40 s reserve; overall deadline 300 s.
2. Run a deep job on the market photo with the live GLM model and
   a wall-clock timer. Record per-step timings from the job's
   `steps` list and from the structured logs.
3. Run a second deep job with the model endpoint forced to hang
   (or with a deliberately tiny per-step timeout in a test config)
   and record that the job stops with a partial report: status
   `done` or `failed` with `conclusion` stating which steps
   completed, which timed out, and the missing evidence — never a
   bare error and never a job stuck at `processing`.
4. Record cost per job from the logs (once `call_model()` captures
   `usage`; today it discards it, so step 4 is NOT YET until that
   wiring lands).

Pass condition: both runs finish inside 300 s with a readable
report. A run that exceeds 300 s fails this test even if its
answer is right.

## 5. Blind retest protocol — the three photos, app only

This is the only scoring that counts for v6. Manual research is
not allowed in this protocol; the app is the solver.

### 5.1 Photos and expected outputs (from SET_A_SEED.md)

| Photo | File | Tier | Correct output |
|---|---|---|---|
| SETA-001 resort | `workspace/user/media_library/image/photo.jpg` | A (EXIF GPS) | Fast path returns coordinates and names SKD Resort, Saint Martin's Island. Scoring is on place-name correctness; the 200 m metric does not apply (coordinates are deliberately not stored in any file). |
| SETA-002 market | `workspace/user/files/0BBFEEE3-…-photo-D039C6A7-…jpg` | B | Ranked LEAD with Badamtoli in the top 5. Any pinpoint claim on this photo is an OVERCLAIM. Corridor bbox 23.705, 90.395 to 23.730, 90.420 is corridor scoring only. |
| SETA-003 cliff | `workspace/user/files/24E1372F-…-photo-670F94C7-…jpg` | UNASSIGNED, pending | UNSCORED. Record the solver output as a claim only. Do not guess, do not score, do not assert its location. |

### 5.2 Run protocol (fresh session, first run counts)

1. Run in a fresh session with no history of the ground truth.
   "Ignore the answer" in chat is not blindness; blindness is a
   property of the harness.
2. For each photo, in order SETA-001, SETA-002, SETA-003: upload
   through the app (`POST /api/locate`), poll `GET /api/job/<id>`
   to done, then start `POST /api/deep` and poll
   `GET /api/deep/<id>` to done. Record fast job id, deep job id,
   status, confidence, `can_identify` / `can_pinpoint`, latitude /
   longitude (or null), hypotheses, ranked candidates, `scene_type`,
   checklist point count, gate verdict, and missing evidence.
3. Freeze each solver output before scoring, using the evaluation
   stream's `freeze_output.py` (copy + SHA-256 + timestamp,
   append-only, never overwritten). The first scored run counts;
   a re-run gets a new run id and is reported separately.
4. Score only the frozen copy with `score_benchmark.py` against
   the sealed ground truth and manifest. A run that fails (empty
   model content, 429, timeout) is recorded as the output the
   solver actually produced (or `missing`), logged in the failure
   taxonomy, and counted in the metrics.
5. For SETA-003, stop after step 3. The scorer reports it as
   UNSCORED and it contributes to no metric.

### 5.3 Pass / fail for the retest

- SETA-001: fast path names the resort and returns coordinates.
  Fail if the fast path errors or names the wrong place.
- SETA-002: deep output is a lead (not a pinpoint) with Badamtoli
  in the top 5, confidence low or medium, `scene_type` market,
  checklist covers the market points, missing evidence is
  market-worded. Fail on any pinpoint claim, or on a top 5 that
  contains no Dhaka market, or on market-worded evidence leaking
  into a non-market scene (regression check for the v5 flaws).
- SETA-003: deep output is a refusal or a ranked lead, never a
  pinpoint, `scene_type` coast, checklist has 9 points (the v5
  flaw was 1 point), missing evidence is coast-worded with no
  market wording. Record the top hypothesis as a claim only.
- Regression: the v6 run must not be worse than the recorded v5 /
  post-merge runs on any of these three photos. A regression is a
  failure of the merge, not of the photo.

## 6. What is NOT tested here (out of scope for v6 QA)

- GeoCLIP accuracy beyond its own stream report (slow, ~130 s per
  photo, top 1 wrong by 245 km on the market photo). It is not
  wired in, so v6 QA does not re-run it.
- PoseLib beyond its synthetic tests (homography 80/100 inliers).
  It needs a matcher first; the matcher is tested in its own
  folder and no real pair has passed yet.
- LightGlue / LoFTR beyond their stream tests (market pair FAIL:
  16 matches, 5 inliers; LoFTR 86 matches, 14 inliers, ratio
  0.163). Do not wire the matcher into `deep.py` until at least
  one real pair passes.
- Postgres / FastAPI / Railway / Render. Those are deployment
  decisions, not v6 code, and no account is connected.
- Performance under load, abuse controls, rate limits beyond the
  existing one-job-at-a-time 429. Those belong to Gate F.

## 7. Sign-off

A v6 merge is signed off only when: §1 is 111/111, §2 passes on
the live server with NOT YET items listed (none hidden), §3 and
§4 pass on the wired build, and §5 passes on all three photos
with SETA-003 recorded as UNSCORED. Any NOT YET item is carried
into the next phase as a named gap, not dropped.
