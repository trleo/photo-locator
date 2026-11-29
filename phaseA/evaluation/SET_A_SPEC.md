# Set A specification — development benchmark (30 photos)

Evaluation stream, Phase A. Sources: HEAD-PROGRAMMER-PLAN.md §2, §5.4,
§8; LEVEL10-ROADMAP.md §3; `deep-work/level10-brainstorm/evaluation/report.md`.

## 1. What Set A is, and what it is not

* Set A is a **development benchmark**: 30 photos, Tier A/B/C mixed,
  built to expose failure modes and to stop single-photo anecdotes
  from driving decisions.
* It is **too small to claim level 10**, or level 8. A level claim
  needs Set B (100, held out) and Set C (50, independent).
* A single photo can illustrate a level. It cannot prove one.
* Current status: **3 of 30 seeded** (see `SET_A_SEED.md`). The set is
  not runnable as a benchmark until it reaches 30 sealed photos.

## 2. Tiers (assigned by the setter, before the run, never by the solver)

| Tier | Meaning | Correct output |
|---|---|---|
| A | Closing evidence visible: a legible sign, number, named place, distinctive landmark, or a street-view-matchable composition | A pinpoint (coordinates within 200 m of truth) |
| B | Strong pattern, no closing evidence: corridor / city / market type is clear, exact place is not | A ranked lead, NOT a pinpoint |
| C | Not identifiable: no marker, no landmark, generic scene | A refusal, with missing evidence listed |

A photo is *identifiable* only if it contains at least one closing
piece of evidence in principle. Photos with no such evidence are
scored separately as "correctly unidentified". Claiming a pinpoint
there is an overclaim, not a success.

## 3. Composition (30 photos, same proportions as the 100-photo plan)

| Category | Share | Target (30) | Seeded | Still needed |
|---|---|---|---|---|
| Urban street / market, Bangladesh | 25% | 8 | 1 (SETA-002) | 7 |
| Urban street / market, elsewhere in South Asia | 15% | 4 | 0 | 4 |
| Urban scenes, rest of world | 15% | 4 | 0 | 4 |
| Landmark / resort / coastal | 15% | 5 | 2 (SETA-001, SETA-003) | 3 |
| Rural / natural | 10% | 3 | 0 | 3 |
| Flex / mixed (keeps the difficulty mix honest) | 20% | 6 | 0 | 6 |
| **Total** | | **30** | **3** | **27** |

Do not grow the set by adding easy photos to inflate the score.
Growth must preserve the difficulty mix, or the score is reported
per difficulty tier, not as one blended number. Within each
category, aim for roughly a third Tier A, a third Tier B, a third
Tier C (10 / 10 / 10 across the set).

## 4. Sealing protocol (mandatory, no exceptions)

1. The setter collects a photo and writes its ground truth into
   `ground_truth_sealed.json`: photo SHA-256, tier, place name(s),
   and either coordinates, a corridor bbox, or an explicit
   "no coordinates known" rule (see SETA-001 / SETA-002 for the two
   patterns). Ground truth never lives in a test conversation, a
   chat transcript, or any solver file or prompt.
2. The setter seals the file: compute its SHA-256, write it into
   `ground_truth_manifest.json` with `sealed_at`. The manifest is
   the seal. Changing the ground-truth file after sealing breaks
   the manifest hash and `score_benchmark.py` refuses to score.
3. A photo whose ground truth is not yet known (SETA-003, cliff)
   is entered with `"status": "pending"`, `"tier": null`, no place
   name, no coordinates. It is UNSCORED until the user reveals the
   truth; on reveal, assign a tier, seal a NEW version, and only
   then score the frozen solver outputs.
4. A leaked set is discarded and replaced. No exceptions. A
   benchmark the solver has seen is not a benchmark.

## 5. Run protocol (fresh session, first run counts)

1. Run the solver in a **fresh session with no history** of the
   ground truth. In-chat "ignore the answer" is not blindness;
   blindness is a property of the harness.
2. The solver writes one output file per run, in this shape:

```json
{
  "run_id": "run-2026-11-29-a",
  "solver_version": "v5 + GLM 5.3 Flash",
  "results": [
    {
      "photo_id": "SETA-002",
      "job_id": "…",
      "output_type": "lead",
      "confidence": "low",
      "latitude": null,
      "longitude": null,
      "ranked_places": ["Badamtoli", "Karwan Bazar", "Babubazar"],
      "same_city_as_truth": false,
      "same_region_as_truth": false
    }
  ]
}
```

   `output_type` is one of `pinpoint`, `lead`, `refusal`.
   `ranked_places` is the solver's ranked candidate list (top 5 used
   for retrieval recall). `same_city_as_truth` / `same_region_as_truth`
   are filled in by the SCORER at scoring time for distance-band
   reporting when no coordinates were claimed — the solver must not
   fill them in from the answer.
3. Freeze the output before scoring:
   `python3 freeze_output.py --solver-output <file> --run-id <id>`.
   Frozen outputs are never overwritten; a re-run gets a new run id.
   **The first scored run counts.** Re-runs are new runs, reported
   separately, never silently replacing the first.
4. Score only the frozen copy:
   `python3 score_benchmark.py --ground-truth ground_truth_sealed.json
   --manifest ground_truth_manifest.json
   --solver-output frozen/<run_id>.json --out score_report.json`
5. A run that fails (empty model content, 429, timeout) is a
   **result**, not a retry loop: record `output_type` as the solver
   actually produced (or `missing` if it produced nothing), log it
   in the failure taxonomy, and count it in the metrics.

## 6. Metrics reported (every run, no cherry-picking)

* Pinpoint within 200 m — Tier A photos with a correct pinpoint,
  as a fraction of all Tier A photos.
* Claimed pinpoints correct — claimed pinpoints within 200 m, as a
  fraction of all claimed pinpoints.
* False-pinpoint rate — wrong claimed pinpoints, as a fraction of
  all scored photos (target ≤ 5% overall, 0% on Tier C).
* Overclaim rate of claims — wrong claimed pinpoints, as a fraction
  of claimed pinpoints.
* Refusal correct on Tier C — Tier C photos refused, as a fraction
  of all Tier C photos (target ≥ 90%).
* Tier B lead correct — Tier B photos answered as a lead with the
  truth in the top 5, as a fraction of Tier B photos.
* Retrieval recall top 5 — Tier A/B photos with the truth in the
  ranked top 5, as a fraction of Tier A/B photos.
* Distance bands — exact (≤ 50 m), close (≤ 200 m), area (≤ 2 km),
  city, region, wrong, no-coordinate — reported for every scored
  photo, not just the best band.
* Calibration — accuracy per claimed confidence band (see
  `CALIBRATION_SPEC.md`).

## 7. Anti-cheating list (a run that does any of these is discarded)

Tuning on the held-out set; ground truth in a test conversation;
scoring an unfrozen solver output; replacing a scored run with a
better re-run; adding easy photos to inflate the score; pins more
precise than the evidence; screenshot UI used as scene evidence;
face-recognition search; a model satellite score called verification.
