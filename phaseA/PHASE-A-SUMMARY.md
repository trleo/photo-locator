# Phase A — Head Programmer + Navigation Expert, 2026-11-29

Five streams worked in parallel, each in its own folder under `phaseA/`.
All stream tests were re-run by the parent and pass. The perception
merge was applied to the live app and retested on the cliff photo.

## Stream results (verified by parent)

| Stream | Tests | Result |
|---|---|---|
| Platform (SQLite persistence, queue, supervisor, health/logging specs) | 16/16 | Ready for review, NOT yet wired into live app.py |
| Perception (scene-type checklists, generic gate wording, shadow refusal) | 17/17 | MERGED into deep.py, live, 30/30 total |
| Navigation (Dhaka atlas v2, cliff atlas v1, OSM segments, street view scoring, geometry) | 23/23 | Ready, needs keys/budget for live fetching |
| Evaluation (sealed Set A spec, scorer, freeze, taxonomy, calibration, gates) | scorer tested on synthetic data | Set A 3/30 sealed, honest level 2 |
| Model cost (tiering, 300 s deep budget, cost logging, Agent Pass list) | 25/25 | Ready, needs wiring into call_model |

Total: 94 tests green (13 MVP + 17 + 23 + 16 + 25).

## Merge applied today

- `checklist_v2.py` copied to project root, imported by `deep.py`.
- Forensic checklist is now scene-type based; missing evidence is
  scene-type generic. Old v5 functions kept as fallback, not deleted.
- Public deep dict gains `scene_type` and `scene_classification`.

## Live retest, cliff photo, after merge

- Fast job `5be3872c7c3f`: done, medium, "Coastal sandstone cliffs,
  likely Royal National Park (Wedding Cake Rock / Bundeena area)",
  can_identify true. Same answer as the pre-merge GLM run, so the
  paid model result reproduces.
- Deep job `d3d22d8f9b95`: done, NOT pinpointed, low.
  scene_type coast, forensic checklist 9 points (v5 captured 1).
  Missing evidence is now coast-worded, no market wording.
  Top hypothesis: Sydney sandstone coast, Royal National Park.
  POI resolution failed this run, OSM skipped, gate failed.
- The two v5 flaws are fixed in code. The gate itself is still
  market-marker based; making it scene-type aware is a Retrieval
  stream job, not this patch.

## What is NOT done (honest)

- Platform wiring into app.py is deliberately not merged yet; it
  touches the live server and needs a parent merge decision.
- No OpenCV here (install failed, PEP 668 / numpy conflict), so
  real SIFT/ORB needs a venv or the deployment host.
- Street View / Mapillary fetching needs a key and a budget decision.
- Model timeout/cost wiring into `call_model()` is not done; the
  app still discards token usage, so cost per job is still unknown.
- Set A has 3 of 30 photos; Sets B and C have not started.
- Cliff photo true location is still unrevealed, so it stays unscored.
- Gate A is NOT closed. Measured level remains 2, not 10.

## Mapillary shift (2026-11-29, user decision)

Mapillary is now the PRIMARY street-level source; Google Street View
is demoted to fallback only. Connector `custom.mapillary` is connected,
helper `~/workspace/custom-connectors/custom.mapillary/bin/client.py`,
fetcher `phaseA/navigation/mapillary_fetcher.py`. Live verified:
Badamtoli images exist (captured 2017-06, creator mapdhaka, thumb
1024x768 saved as `mapillary-badamtoli-1108418296320245.jpg`);
Karwan Bazar images exist (2024-12); Royal National Park cliff point
has ZERO images in 50 m, so Mapillary cannot verify the cliff photo.

## GeoCLIP + PoseLib shift (2026-11-29, user decision)

OpenCV is dropped. Its two jobs split in two:
- GeoCLIP (NeurIPS 2023, MIT, pip geoclip 1.3.0) is the candidate
  generator only. It works on this VM (torch 2.14.0 CPU, venv 1.3 GB,
  HF cache 2.1 GB) but is slow: first load 349 s, about 130 s per
  photo, so it must run in a long-lived worker with the model loaded
  once. Market photo scored: top 1 wrong by 245 km (Kolkata),
  ranks 4 and 5 Dhaka at 5.7 and 6.2 km, closest in top 5 is 5.7 km,
  nothing within 200 m, so city-level lead, not a pinpoint. Cliff
  predictions are claims only, all Australian coasts, unscored.
  A probability is not proof; GeoCLIP alone never passes the gate.
- PoseLib (BSD-3, v2.0.5) is the pose/RANSAC layer only. It installs
  in 11.6 s as a prebuilt wheel and synthetic tests pass (homography
  80/100 inliers, pose rotation error 0.04 degrees). It cannot detect
  or match features, so it still needs a matcher in front of it;
  recommended LightGlue + SuperPoint, LoFTR second for texture-poor
  coasts. Full chain: GeoCLIP proposes, Mapillary gives a reference
  frame, LightGlue matches, PoseLib verifies, gate needs 2 or more
  independent evidence types. Neither tool is wired into deep.py yet.

## LightGlue matcher (2026-11-29, user approved "proceed")

LightGlue + SuperPoint works on this VM and closes the matcher gap,
but it does NOT verify the real market pair. Market photo vs the
2017 Mapillary Badamtoli frame: 16 matches, 5 inliers, degenerate
homography, FAIL (needs 12 or more inliers). Controls prove the
matcher works: self-match 2046/2046 inliers, crop control 911/914
inliers, PASS. LoFTR fallback: 86 matches, 14 inliers, ratio 0.163,
also FAIL. The remaining gap is a coverage/viewpoint gap, not a
matcher gap: the two frames barely overlap, 9 years apart. Next
step is a better reference frame, not a better matcher: fetch more
Mapillary images along the Badamtoli segment and try each. Do not
wire into deep.py until at least one real pair passes. Caveat:
LightGlue imports cv2 at module level, so opencv-python-headless
sits in its venv as a transitive import dependency only, not for
detection or matching. Tests 10/10.

## v6 (2026-11-29, user: "create an awesome UI frontend and perfect backend")

Three parallel streams: frontend, backend, QA. All delivered under
phaseA/v6/.

- Frontend: dark map theme, drag and drop, live steps, scene badge,
  checklist, Mapillary images, GeoCLIP candidates, verification
  panel, cost line. MERGED into static/ (v5 UI kept in
  static/v5-backup/), styles.css served by app.py, tests 30/30,
  contract 16/16, live at port 8001. New panels degrade gracefully
  when the backend does not yet send geoclip/mapillary/verification
  fields.
- Backend: FastAPI app in phaseA/v6/backend/ (29/29 tests with its
  venv), SQLite persistence, queue, 300 s deep budget, usage capture,
  verification chain in audit mode only. NOT merged into the live
  app: QA verdict is v6 is not ready to merge as a whole; persistence
  wiring must land first, then cost wiring, then the verification
  chain once one real pair passes.
- QA: TEST-PLAN.md, test_v6_contract.py, GATE-A-CHECKLIST.md (1 MET,
  2 PARTIAL, 4 NOT YET). Found live proof of the persistence gap:
  deep job d3d22d8f9b95 now returns 404 after a server restart.
- v6 cliff retest DONE: fast d149c832570c medium, Royal National Park
  again (third consistent fast answer); deep 58a35be13458 done, NOT
  pinpointed, low, scene coast, checklist 9 points, hypotheses Royal
  National Park / Cape Peninsula / Algarve, missing evidence
  coast-worded. Still UNSCORED, true location unrevealed.

## Decisions still needed from the user

1. Approve wiring the platform persistence/queue into the live app.
2. Approve a venv or deployment host for OpenCV / FastAPI / Postgres.
3. Street View is now fallback only; no Street View key is needed.
4. Reveal the cliff photo true location so it can be scored.
5. Supply 27 more Set A photos with sealed ground truth (or approve
   building them from public sources).
