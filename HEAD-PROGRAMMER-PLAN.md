# Photo Locator — Head Programmer Plan: From Level 2 to Extreme Level

**Role:** Head Programmer — the person accountable for architecture, quality,
and whether the thing actually works, not for how impressive the demo looks.
**Date:** 2026-11-29
**Current code:** v5, `~/workspace/photo-locator-mvp/`, Python stdlib + Pillow,
port 8001, tests 13/13.
**Status at plan time:** Server was DOWN when this plan started (no process
running). Restarted during this plan, health ok, free model configured.
That single fact is the first finding below, not a footnote.

---

## 1. Head programmer verdict

The product today is an honest level 2 to 4 system, not a level 10 system,
and no amount of extra checklist points will change that.

What works:
- EXIF GPS fast path. When GPS is present, it pinpoints correctly.
- Honest refusal. When it cannot tell, it says so, with low confidence
  and no fake coordinates. That is the most reliable behaviour in the app.
- Forensic v4/v5 discipline: evidence separation, hard script filters,
  Dhaka atlas, road-segment OSM, deterministic pinpoint gate.
- Output quality: live steps, satellite images, ranked candidates,
  printable evidence report.

What blocks extreme level, in order of severity:

1. **One free model is sensor, retriever, matcher, and judge.**
   The same model that describes the scene also guesses the place, scores
   the satellite image, and effectively decides the answer. When it returns
   empty content, the whole pipeline fails. That happened twice in a row
   on the cliff test photo (fast jobs 7a300abe0cd8, 916c53976776).
   No architecture can be extreme while its only brain is a free-tier
   model with empty/429/truncated-JSON failures.
2. **No retrieval.** Candidates come from a model guessing a place name,
   then Nominatim, then a city-centre OSM bbox. There is no reference
   library, no embedding search, no text search over real places, no
   image-to-image match. The app invents a hypothesis and then checks it,
   instead of retrieving candidates from evidence.
3. **No geometric verification.** Satellite scoring is a 0–10 model score.
   There is no SIFT/ORB + RANSAC, no homography, no skyline match, no
   footprint alignment. A 7/10 from a model is not proof, and the code
   already knows that — which is why it refuses to pinpoint on it.
4. **No street view in code.** Phase 0 proved the manual walk does not
   confirm Badamtoli (1/6 in all three corridors). The app has no
   Street View / Mapillary composition matching at all, so the strongest
   professional method is entirely outside the product.
5. **No real OCR engine.** OCR is "ask the vision model what text it sees".
   There is no Tesseract, EasyOCR, PaddleOCR, or per-word confidence,
   no perspective rectification, no Bangla OCR ensemble. Super-resolution
   is not in the app, and must never be used as evidence on its own.
6. **Checklist is scene-type blind.** The cliff test exposed it: 1 point
   (clear sky) for a coastal photo, and market-worded missing evidence
   ("market sign", "commodity crate") for a photo with no market in it.
   The checklist knows markets. It does not know coasts, cliffs, deserts,
   streets, buildings, or forests as first-class scene types.
7. **No benchmark, no measurement.** There is no sealed held-out set,
   no false-pinpoint rate, no calibration curve. "Level 10" is currently
   a feeling, not a measured property. A head programmer does not ship
   a level claim without a benchmark that can fail.
8. **No reliability.** The server dies roughly hourly and is restarted
   by hand each time. Jobs are in memory, so every restart loses them.
   There is no queue, no persistence, no supervisor, no health recovery.
   A system that is down when the user opens it is not extreme level,
   whatever its accuracy is when it happens to be up.
9. **No reverse search in code.** No Lens / Yandex / TinEye / Bing
   path, no cropped-scene search, no exact-duplicate rule.
10. **No cost or latency budget.** Deep runs take tens of minutes.
    There is no timeout budget per step, no caching, no tiering
    (fast cheap model first, strong model only when it earns it).

If any one of items 1, 2, 3, 7, and 8 is left as it is, the product
cannot reach extreme level. The plan below fixes them in that order.
Features that do not fix one of those ten are deferred, however
attractive they look.

---

## 2. What "extreme high level" means — defined, not vibed

Extreme level is a measured property of the *system*, not a single
good result. The product earns the label only when all of these hold
on a fresh, sealed, held-out set, in a fresh session, with ground truth
sealed from the solver:

| Measure | Target |
|---|---|
| Pinpoint within 200 m | ≥ 80% of photos that have closing evidence (Tier A) |
| Claimed pinpoints correct | ≥ 90% |
| False pinpoint rate (claimed pin wrong) | ≤ 5% overall, 0% on Tier C |
| Refusal correct on unidentifiable photos | ≥ 90% (refusal counts as correct, not as failure) |
| Second independent set holds | All of the above, within 5 points |
| Fast path (EXIF or instant) | < 5 seconds, 99% of the time |
| Deep path | < 5 minutes for 90% of jobs, with a hard timeout and a partial report |
| Uptime / availability (local test server) | Server survives VM restarts; jobs survive restarts |
| Reproducibility | Same photo + same config → same ranked candidates, or a logged reason why not |

Tiers (from the evaluation research already in the repo):
- **Tier A — closing evidence visible:** a legible sign, number, named
  place, distinctive landmark, or a street view match. Correct output
  is a pinpoint.
- **Tier B — strong pattern, no closing evidence:** corridor / city /
  market type is clear, exact place is not. Correct output is a ranked
  lead, *not* a pinpoint.
- **Tier C — not identifiable:** no marker, no landmark, generic scene.
  Correct output is a refusal, with missing evidence listed.

Any plan that only improves Tier A and ignores Tier C will overclaim.
Overclaim is the failure mode that matters most: a wrong pin is worse
than a refusal.

---

## 3. Architecture decision — the stack must change

### 3.1 Decision: keep the Python core, change everything around it

Keep Python. Keep the forensic discipline (hard filters in code, gate
in code, evidence first). Change the stack, because stdlib + Pillow
alone cannot do retrieval, geometric verification, or real OCR.

**Target stack:**

- **API:** FastAPI (async, typed, auto docs) replacing the stdlib
  `http.server` handler. Keep the same endpoints and the same public
  JSON shapes, so the UI and tests keep working.
- **Jobs:** PostgreSQL + PostGIS for jobs, candidates, and evidence;
  Redis + RQ (or Celery) for the deep queue. One photo at a time
  becomes one *user-visible* job at a time, with a queue behind it,
  not a global lock that loses work on restart.
- **Storage:** Object/file storage for uploads and satellite patches,
  with a retention policy (auto-delete uploads after N days — the
  pre-launch task that has been open since v1).
- **Vision / OCR:** Specialist engines, not one general model:
  - PaddleOCR or EasyOCR for Latin + Bangla text, with per-word
    confidence and bounding boxes.
  - Tesseract as a second OCR opinion for Latin text.
  - A dedicated vision model for scene description only (not for
    location guessing).
  - CLIP / SigLIP embeddings for image-to-image retrieval.
- **Geometry:** OpenCV (SIFT + ORB + RANSAC, homography, skyline
  extraction, footprint alignment).
- **Retrieval:** pgvector (or FAISS) for embedding search; Overpass /
  Nominatim for OSM text + geometry search; a curated place database
  (see Section 5).
- **Maps:** Esri World Imagery (already used) + Sentinel-2 for
  geometry only; Google Street View / Mapillary APIs for composition
  matching (needs API keys and a budget decision — Section 9).
- **Deployment:** Railway or Render persistent container (already
  assessed 2026-11-17 as the fit; Vercel does not fit a long-lived
  stateful Python server). Local dev stays on port 8001.
- **Observability:** Structured logs per job, per-step timing, model
  call counts, cost per job, and a health endpoint that reports
  queue depth and last successful deep run.

### 3.2 Why not just add libraries to the current app

Because the current app's shape is the bottleneck, not its libraries:
in-memory jobs, a global lock, synchronous model calls inside the
request handler, and no persistence. Adding OpenCV to that shape would
make a slower, still fragile app. The rewrite is therefore:
**keep `deep.py`'s forensic rules and gate as pure functions** (they
are already well tested — 13/13), and **replace the transport, job,
and storage layers around them**. That is a 2–3 week rewrite, not a
3-month rewrite, if the pure functions are kept.

### 3.3 Module map (target)

```
photo-locator/
  api/                 FastAPI app, auth, rate limits, /admin
  core/
    intake.py          hash, provenance, EXIF, UI/post/scene separation
    checklist.py       scene-type checklists (market, coast, street, building, desert, forest)
    filters.py         hard filters in code (script, language, trade, port, water)
    atlas.py           curated place database (Dhaka markets v2, coasts, etc.)
    retrieval.py       text search, embedding search, OSM/Overpass, atlas segments
    geometry.py        SIFT/ORB+RANSAC, homography, skyline, footprint alignment
    streetview.py      Street View / Mapillary composition scoring
    gate.py            pinpoint gate, calibration, missing evidence
    report.py          evidence report, falsification table
  workers/
    deep_worker.py     queue worker, per-step timeouts, partial results
  data/
    places/            curated atlas data (versioned, with sources)
    benchmarks/        sealed sets (hashed, not in git)
  tests/
    test_core.py       pure-function tests (must stay fast, no network)
    test_api.py        API + queue tests with mocks
    test_benchmark.py  sealed-set runner (runs only on demand)
```

Rule: `core/` must have no network and no model calls in its pure
functions. All network/model work lives in `workers/` and `retrieval/`.
That rule is what makes the core testable and the gate trustworthy.

---

## 4. The new pipeline — measure first, name last

The current pipeline is: model describes → model guesses → Nominatim →
OSM → model scores satellite → gate. The new pipeline inverts it:
**extract evidence first, retrieve candidates from evidence, verify
geometrically, and only then name a place.**

1. **Intake and provenance (deterministic, < 1 s)**
   SHA-256 of the file, file type, size, dimensions. EXIF: GPS, camera,
   date, and whether EXIF is present but empty. Hash and store the
   original; never mutate it. Record provenance: upload, screenshot
   vs camera photo, and whether the file was recompressed (social
   media strips EXIF/GPS — treat absence as information, not as a bug).
2. **Evidence separation (code, not model)**
   Scene / post / UI layers, as in v5, but with a real OCR engine
   behind it. UI text (likes, Follow, comment bar, battery, clock)
   is excluded from scene evidence by rule. Post text (account, caption)
   is post metadata. Scene text is the only text that can be a marker.
3. **Specialist perception (parallel, not sequential)**
   - OCR ensemble: PaddleOCR + Tesseract, per-word confidence and
     boxes, perspective-rectified crops for signs. Bangla OCR ensemble
     for Bengali script. Agreement of 2+ engines is required before a
     word counts as a marker.
   - Scene parser: buildings, vegetation, water, shoreline, road
     furniture, vehicles, clothing, sky/light. Each as a measured
     observation with a bounding box or a stated absence, not as prose.
   - Skyline / cliff profile extraction for coastal and mountain photos.
   - Shadow measurement *only* when a trusted date/time and a clean
     side-on vertical reference exist; otherwise the step is refused
     with a reason, not guessed.
4. **Retrieval — candidate generation from evidence (not from a guess)**
   - Text search: OCR words → Nominatim / Overpass / atlas, with
     spelling aliases canonicalised (Badamtoli/Badamtali, etc.).
   - Embedding search: CLIP embedding of the photo vs a reference
     library (see Section 5). Top-k by cosine similarity, with a
     similarity floor.
   - OSM geometry: Overpass combinations from evidence (e.g.
     marketplace + river + bridge + road segment), per road segment,
     not per city centre.
   - Atlas segments: curated corridors (Dhaka markets, coastal cliffs)
     as segments, with trade / geology / building rows.
   - Numbers: any number in the photo (shed number, house number,
     bus number) → Overpass list of all matching addresses, then
     elimination (the Jack Harlow / "1948" method from the case
     studies).
   - Reverse search (user-gated, cropped scene only): Lens / Yandex /
     TinEye / Bing. Exact duplicate with a place-naming source counts;
     similar images do not.
   Candidates are ranked by *retrieval score*, not by model preference.
   A candidate that no retrieval path produced does not enter the list.
5. **Hard filters in code (before any scoring)**
   Country → region → city → market/street level. Bengali script,
   trade type, port vs market street, water vs no water, driving side,
   script family. A candidate that contradicts a hard point is rejected
   with a reason, not down-ranked and kept.
6. **Geometric verification (the step that earns a pinpoint)**
   - SIFT/ORB + RANSAC inlier count between the photo (or a rectified
     crop) and a Street View / Mapillary / reference frame.
   - Homography / layout match, skyline profile match, satellite
     footprint alignment (building + lawn + shoreline together).
   - Verified only if **≥ 2 independent evidence types agree**
     (e.g. marker text + geometric match, or geometric match +
     satellite footprint). A model 0–10 score is never an evidence type.
   - Street View composition scoring on the 6 elements from Phase 0,
     scored per pano, with capture date recorded. Pass is ≥ 3/6 *and*
     beats the runner-up by ≥ 2, or it is not a pass.
7. **Calibrated decision**
   Pinpoint ≤ 200 m only when: gate passes, margin over runner-up is
   stated, all other candidates are hard-ruled-out or scored lower by
   a stated margin, and confidence is calibrated (not a model saying
   "high"). Otherwise: corridor + ranked lead (Tier B) or refusal
   (Tier C), with missing evidence listed in scene-type language.
8. **Human-checkable report**
   Marker evidence, hard failures, falsification table, satellite and
   street view side-by-sides with annotations, camera position and
   facing on a map, radius, falsifier, and "what would change my mind".
   The report must let a human reproduce the decision from the evidence
   alone, without trusting the model.

---

## 5. Data assets to build — the product is the data, not the model

A head programmer treats data as the moat. The model is rented; the
reference library and the atlas are owned.

1. **Dhaka market atlas v2 (segment level, first)**
   Sadarghat → Wiseghat → Badamtoli → Babubazar → Babubazar Bridge
   as road segments, not points, with: segment bbox, road side,
   river/rail adjacency, trade, commodities, auction times, truck
   origin, building types, and a dated source link per row.
   Add Karwan, Shyambazar, Jatrabari, Komlapur ICD as comparators.
   Each row must have a source; a row without a source does not ship.
2. **Coastal cliff atlas v1 (second, because photo 3 exposed the gap)**
   Rock type, colour and layering, cliff height and form, shoreline
   shape, vegetation, and known viewpoints for the world's common
   cliff coasts. Start with the three hypotheses from photo 3 as
   *comparators*, not as answers, and add the true location of photo 3
   once it is revealed.
3. **Reference image library (embedding search)**
   Built from Street View / Mapillary coverage of the atlas corridors
   and coasts, plus user-gated public photos. Each reference image
   gets: embedding, place, segment, capture date, and source.
   No reference image without a place and a date ships.
4. **Sealed benchmark sets (the most important asset)**
   - Set A: 30 photos, Tier A/B/C mixed, ground truth sealed and
     SHA-256 hashed *before* any run, solver output frozen before scoring.
   - Set B: 100 photos, held out, for the Level 8 gate.
   - Set C: 50 photos, independent, for the Level 10 gate.
   Ground truth never lives in a test conversation, never in a chat
   transcript, and never in the same repo as the solver's prompts.
   A benchmark that the solver has seen is not a benchmark.
5. **Failure taxonomy log**
   Every failure is classified (context leakage, hard point ignored,
   stereotype overfit, missing discriminator, evidence misread, model
   failure, cap/ordering artefact, overclaim, missed correct
   non-identification) and counted. The taxonomy drives the next
   sprint, not the loudest anecdote.

---

## 6. Model and cost strategy — stop renting one brain

| Tier | Use | Model type | Cost target |
|---|---|---|---|
| Fast | EXIF, OCR triage, scene parse | Cheap vision + OCR engines | $0.01–0.05 / photo |
| Deep | Hypothesis generation only (candidate generator, never judge) | Strong vision model, JSON mode | $0.20–1.00 / photo |
| Judge | Never a model | Code: filters, geometry, gate | $0 |
| Retrieval | Embeddings, OCR | CLIP + PaddleOCR (local) | Compute only |

Rules:
- No model call is allowed to set a coordinate. Models propose,
  code disposes.
- Every model call has a timeout, a retry budget (max 1), and a
  fallback to the next tier down. Empty content is a *result*
  (model failure, logged), not a retry loop.
- Cost per job is logged and shown in the report. If a deep job
  costs more than its budget, it stops with a partial report, not
  with a silent overrun.
- The free tier stays as the *default* only until the benchmark
  proves it cannot pass the Level 4 gate. If it cannot, the plan
  does not "try harder with the same model" — it moves the fast tier
  to a cheap paid model, with the cost stated to the user first.

---

## 7. Reliability and operations — fix the floor before the ceiling

This is Phase 0 of the new plan, before any new feature work, because
a product that is down is not a product.

1. **Persistence first:** PostgreSQL for jobs, candidates, evidence.
   A restart must not lose a job. Uploads and reports must survive.
2. **Queue, not lock:** Deep jobs go to Redis + RQ. The API returns
   immediately with a job ID. The worker processes one deep job at a
   time per worker, with a timeout per step and a partial result on
   failure.
3. **Supervisor:** systemd (or the Railway/Render equivalent) with
   restart on failure, health checks, and a log file per day
   (the repo already has `logs/server-YYYY-MM-DD.log` — keep that
   convention, and make the supervisor write to it).
4. **Note on auto-restart:** The user declined an auto-restart check
   on 2026-11-16 and asked not to be re-asked. That decision stands.
   It does **not** forbid a supervisor on the *deployed* host, or
   persistence so a restart loses nothing. The head programmer
   distinction is: do not re-ask for the declined local auto-restart
   check; do fix persistence and deployment supervision, which are
   different things and were not declined.
5. **Health and alerting:** `/api/health` reports DB, queue depth,
   last successful deep run, and model provider status. A daily
   check (not a user-facing nag) logs a restart count; if restarts
   exceed 3 in a day, that is a bug to fix, not a routine to accept.
6. **Tests and CI:** Pure-function tests must run in < 10 seconds
   with no network. API tests run with mocks. Benchmark tests run
   only on demand, with a sealed set. No merge without green tests
   and a benchmark regression check on Set A.

---

## 8. Phases, with gates — no phase starts until the previous gate passes

### Phase A — Foundations (fix the floor) — 1 to 2 weeks
- Persistence (Postgres + PostGIS), queue (Redis + RQ), FastAPI
  transport, supervisor, structured logs, cost-per-job logging.
- Fix the two v5 flaws from photo 3 in code: scene-type checklists
  (coast first) and scene-type-generic missing-evidence wording.
- Score photo 3 on reveal; log the result in the failure taxonomy.
- **Gate A:** Server survives a restart with jobs intact; tests
  13/13 + new persistence tests green; deep job returns a partial
  report on model failure instead of a bare error; cost per job is logged.

### Phase B — Retrieval (stop guessing) — 2 to 3 weeks
- OCR ensemble (PaddleOCR + Tesseract), CLIP embeddings + pgvector,
  Overpass geometry search, atlas v2, reverse search (user-gated).
- Candidates come only from retrieval; model guesses are removed
  from the candidate list (they may stay as a *suggestion* in the
  report, labelled as such).
- **Gate B:** On Set A, retrieval recall (true place in top 5
  candidates) ≥ 80% for Tier A/B; false-pinpoint rate still 0%
  (gate unchanged — retrieval alone must not pinpoint).

### Phase C — Geometric verification (earn the pin) — 2 to 3 weeks
- OpenCV SIFT/ORB + RANSAC, homography, skyline, footprint alignment.
- Street View / Mapillary composition scoring in code, with the
  Phase 0 6-element score and capture dates.
- Calibrated decision: pinpoint only on ≥ 2 independent evidence types.
- **Gate C:** On Set A, Tier A pinpoint within 200 m ≥ 70%,
  claimed pinpoints correct ≥ 90%, overclaim ≤ 10%. If it fails,
  do not lower the gate — fix retrieval or geometry.

### Phase D — Scale and calibrate (Level 8) — 2 weeks
- Reference library from atlas corridors and coasts; embedding
  search at scale; calibration curve (claimed confidence vs actual
  accuracy, binned).
- Benchmark on Set B (100 photos, held out).
- **Gate D (Level 8):** Set B Tier A pinpoint ≥ 80%, claimed
  correct ≥ 90%, refusal correct ≥ 90% on Tier C.

### Phase E — Independent proof (Level 10) — 1 week, no code
- Benchmark on Set C (50 photos, independent, fresh session).
- **Gate E (Level 10):** All Gate D numbers hold on Set C within
  5 points. Only then may the product be called extreme / level 10,
  in any document, UI, or message.

### Phase F — Product hardening (only after Gate E, or on user request)
- Auto-delete uploads, production `/admin` protection, rate limits,
  abuse controls, Railway/Render deployment, domain + HTTPS,
  monitoring, and *then* — and only then — any SaaS/payment discussion.
- **Gate F:** A stranger can use the deployed product, with no
  account, one photo at a time, and the app still refuses correctly
  on Tier C photos.

Total: roughly 8 to 11 weeks of focused work to Gate E, if the work
is not interrupted by new features. Any new feature that does not
serve the current phase's gate is deferred to a list, not added mid-phase.

---

## 9. Work breakdown — parallel streams, no shared-file overwrites

Four streams, each with its own folder and its own tests, merging
only through the `core/` interfaces in Section 3.3:

1. **Platform stream:** FastAPI, Postgres, queue, supervisor, logs,
   deployment. Owner: platform engineer. Files: `api/`, `workers/`.
2. **Perception stream:** OCR ensemble, scene parser, skyline,
   shadow refusal. Owner: vision engineer. Files: `core/intake.py`,
   `core/checklist.py`.
3. **Retrieval + geometry stream:** embeddings, OSM/Overpass, atlas,
   SIFT/ORB, street view. Owner: geo engineer. Files:
   `core/retrieval.py`, `core/geometry.py`, `core/streetview.py`,
   `data/places/`.
4. **Evaluation stream:** benchmark sets, sealed scoring, failure
   taxonomy, calibration. Owner: evaluation lead (independent of
   the other three — the scorer must not be the solver). Files:
   `data/benchmarks/`, `tests/test_benchmark.py`.

Rules for all streams:
- No stream edits another stream's files without a review.
- No ground truth in any solver file, prompt, or test conversation.
- Every merge needs green tests and a one-line note on which gate
  it serves.
- A stream that misses its gate does not get more time by lowering
  the gate. It gets a diagnosis and a fix, or the feature is cut.

---

## 10. Risks, and what kills the plan

| Risk | Mitigation / kill criterion |
|---|---|
| Free model keeps failing (empty/429) | Move fast tier to cheap paid model at Gate A; if cost exceeds budget, cut deep scope, not accuracy |
| Street View / Mapillary has no usable pano for a corridor | Say so per corridor (Phase 0 already did); do not force a match; demote street view for that corridor and rely on geometry + atlas |
| OSM / Nominatim rate limits (1 req/s public Nominatim) | Cache, queue, and a local Overpass mirror or paid endpoint before Gate C; never hammer the public endpoint in a loop |
| Reference library has no coverage for a photo's place | Refusal is correct; log it as a coverage gap, not as a model failure |
| Benchmark leaks (solver has seen the set) | Seal and hash before any run; a leaked set is discarded and replaced, no exceptions |
| Scope creep (new features mid-phase) | Deferred list; a feature that does not serve the current gate waits |
| Server keeps dying | Persistence + supervisor in Phase A; if the host cannot run a persistent container, change host (Railway/Render) before adding features |

---

## 11. Decisions needed from the user — before Phase B starts

The head programmer cannot decide these alone. Each needs an answer,
with the cost or consequence stated:

1. **Stack change:** Approve moving from stdlib + Pillow to
   FastAPI + Postgres + Redis + OpenCV + OCR engines? (Recommended:
   yes. Without it, Gates C and D are not achievable.)
2. **Budget:** Approve a paid model / API budget? At planning
   prices: fast paid ~$0.01–0.05/photo, deep ~$0.20–1.00/photo,
   Street View / Mapillary and reverse search to be priced at
   Phase B. What monthly cap?
3. **Hosting:** Approve a Railway or Render account for the
   persistent container? (Vercel already assessed as not fitting.)
   No account is connected yet.
4. **Reference data:** Approve building a reference library from
   Street View / Mapillary coverage, and user-gated public photos?
   (No private photos, no face recognition, no doxxing — out of scope,
   as in the professional-methods research.)
5. **Photo 3 reveal:** Reveal the true location of the cliff photo,
   so it can be scored and added to the atlas as a comparator.
   Without the reveal, Gate A cannot be closed on that test.

Until decisions 1 and 5 are answered, Phase A can start (it needs
neither a paid model nor a reveal, except for scoring). Phase B
cannot start without decisions 1–3.

---

## 12. Immediate next actions (this week, in order)

1. Score photo 3 on reveal; log it in the failure taxonomy.
2. Fix the two v5 flaws in code (scene-type checklists, generic
   missing-evidence wording) and keep tests green.
3. Phase A: persistence + queue + FastAPI transport + supervisor.
   No new features until Gate A passes.
4. Build Set A (30 photos, sealed, hashed) — evaluation stream only.
5. Get decisions 1–5 from the user, in writing, before Phase B.

---

## 13. What this plan deliberately does NOT do

- No more checklist points alone. A checklist without retrieval
  and geometry is decoration.
- No more agents guessing the same photo. Agents are for building
  the system, not for being the system.
- No model satellite score called verification. Verification is
  geometric, with ≥ 2 independent evidence types, or it is not
  verification.
- No deployment or payments before Gate E. A deployed level 2
  system is a level 2 system with a public URL.
- No level 10 claim before Gate E. The label is earned on Set C,
  not on a good demo.

---

*Head programmer sign-off: the plan is achievable in 8 to 11 weeks
to Gate E, if the stack change and the benchmark discipline are
kept, and if no phase is allowed to start before the previous gate
passes. The first gate is reliability, not accuracy — because a
system that is down when the user opens it has already failed,
whatever its accuracy is when it happens to be up.*
