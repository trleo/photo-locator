# Gate checklist — tick off per run

Evaluation stream, Phase A. Thresholds from HEAD-PROGRAMMER-PLAN.md
§2 and §8. A gate passes only when EVERY box in its section is
ticked with evidence (a score report, a log line, or a test run).
A gate that fails is not lowered — the retrieval, geometry, or
reliability is fixed instead.

How to use: copy this file to `gate-runs/<run_id>-gates.md`, tick
boxes as `[x]` with the evidence (file + hash or job id) beside
each one, and keep the copy with the frozen solver output.

## Gate A — Foundations (Phase A)

- [ ] Server survives a restart with jobs intact (jobs are persisted,
      not in memory only)
- [ ] Tests green: the existing 13/13 plus new persistence tests
- [ ] Deep job returns a partial report on model failure instead of
      a bare error (empty content / 429 / timeout are results, logged)
- [ ] Cost per job is logged
- [ ] The two v5 flaws are fixed in code: scene-type checklists
      (coast first) and scene-type-generic missing-evidence wording
- [ ] Photo 3 (SETA-003) scored on reveal and logged in the failure
      taxonomy — OR recorded as still pending, with the reveal still
      outstanding (gate cannot close on this item until reveal)
- [ ] Set A sealed at 30 photos (or explicitly recorded as incomplete,
      with the shortfall counted — see REPORT.md)

## Gate B — Retrieval (Phase B)

- [ ] Candidates come only from retrieval (text / embedding / OSM /
      atlas); model guesses are removed from the candidate list
      (they may stay in the report as labelled suggestions only)
- [ ] On Set A, retrieval recall: true place in top 5 candidates
      ≥ 80% for Tier A/B — measured: ___% (n = ___)
- [ ] False-pinpoint rate still 0% (gate unchanged — retrieval
      alone must not pinpoint) — measured: ___%
- [ ] OCR ensemble, CLIP embeddings + pgvector (or FAISS), Overpass
      geometry search, atlas v2, user-gated reverse search all live

## Gate C — Geometric verification (Phase C)

- [ ] OpenCV SIFT/ORB + RANSAC, homography, skyline, footprint
      alignment live; Street View / Mapillary composition scoring in
      code with the Phase 0 6-element score and capture dates
- [ ] Pinpoint only on ≥ 2 independent evidence types; a model 0–10
      score is never an evidence type
- [ ] On Set A: Tier A pinpoint within 200 m ≥ 70% — measured: ___%
- [ ] On Set A: claimed pinpoints correct ≥ 90% — measured: ___%
- [ ] On Set A: overclaim ≤ 10% — measured: ___%
- [ ] Calibration: high-confidence claims within ±10 points of
      measured accuracy (see CALIBRATION_SPEC.md)

## Gate D — Level 8 (Phase D)

- [ ] Reference library built from atlas corridors and coasts;
      embedding search at scale; calibration curve published
- [ ] Benchmark run on Set B (100 photos, held out, fresh session,
      first scored run counts)
- [ ] On Set B: Tier A pinpoint ≥ 80% — measured: ___%
- [ ] On Set B: claimed pinpoints correct ≥ 90% — measured: ___%
- [ ] On Set B: refusal correct ≥ 90% on Tier C — measured: ___%

## Gate E — Level 10 (Phase E, 1 week, no code)

- [ ] Benchmark run on Set C (50 photos, independent, fresh session)
- [ ] All Gate D numbers hold on Set C within 5 points
      — Tier A pinpoint: ___% (Set B: ___%)
      — claimed correct: ___% (Set B: ___%)
      — Tier C refusal correct: ___% (Set B: ___%)
- [ ] False-pinpoint rate ≤ 5% overall, 0% on Tier C — measured: ___%
- [ ] Only after every box above is ticked may the product be called
      extreme / level 10, in any document, UI, or message

## Gate F — Product hardening (only after Gate E, or on user request)

- [ ] Auto-delete uploads; production `/admin` protection; rate limits
- [ ] Railway/Render deployment, domain + HTTPS, monitoring
- [ ] A stranger can use the deployed product with no account, one
      photo at a time, and the app still refuses correctly on Tier C
