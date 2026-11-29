# Evaluation stream report — Phase A

Evaluation stream lead, 2026-11-29. This stream is independent of
the solver streams: it builds the ruler, it does not build the
system being measured. No solver file, prompt, or config was read
or edited by this stream.

## Deliverables (all in this folder)

| File | What it is |
|---|---|
| `SET_A_SPEC.md` | Sealed Set A spec: 30 photos, Tier A/B/C, composition, sealing protocol, run protocol (fresh session, first run counts), metrics, anti-cheating list |
| `score_benchmark.py` | Scorer (stdlib only, no network, no model calls): verifies the ground-truth seal, refuses tampered ground truth and unfrozen solver output, reports pinpoint within 200 m, claimed-pinpoint correctness, false-pinpoint rate, Tier C refusal correctness, Tier B lead correctness, retrieval recall top 5, and distance bands |
| `freeze_output.py` | Freezes a solver output (copy + SHA-256 + timestamp, append-only) before scoring; frozen outputs are never overwritten |
| `ground_truth_sealed.json` + `ground_truth_manifest.json` | Sealed ground truth for the 3 seed photos. Manifest SHA-256: `dffc30287a290cb26b7c46a5e1aa3c28e4afc86bef940c8dfe720b6e4bbba5a1` |
| `SET_A_SEED.md` | Seed inventory: the 3 test photos only, with verified file hashes, tiers, and frozen solver outputs on record |
| `FAILURE_TAXONOMY.md` | Log format (9 plan classes + 2 labelled extensions) and 18 seeded entries, every one sourced from a repo record — no failure invented |
| `CALIBRATION_SPEC.md` | Claimed confidence vs actual accuracy, binned (high / medium / low), with targets, tolerance ±10 points, and a minimum-sample rule (n < 5: no rate reported) |
| `GATES.md` | Gate A/B/C/D/E/F checklist, tick-off per run, with the evidence each box needs |

## Verification done by this stream

The scorer was tested on synthetic data (fixtures in /tmp, removed
afterwards): all metric assertions passed (Tier A pinpoint 0.5,
claimed correct 0.5, false-pinpoint rate 0.25, Tier C refusal 1.0,
Tier B lead 1.0, recall top 5 0.6667, pending photo UNSCORED).
Tampered ground truth is refused (exit 2); unfrozen solver output
is refused (exit 3). The synthetic frozen test file was deleted
afterwards, so `frozen/` holds no runs yet.

## Current measured level — honestly

**Level 2** (roadmap ladder §1; plan verdict level 2–4). The system
is good at not lying and weak at locating. No level 10 claim, no
level 8 claim, and no claim of any kind can be made from the current
evidence, because:

* Set A has **3 of 30 photos** sealed. A 3-photo set cannot measure
  a level; it can only illustrate it. No calibration rate can be
  reported (minimum n = 5 per band).
* On the stripped test photos, the system has claimed **zero
  correct pinpoints within 200 m** and **zero false pinpoints**.
  Deep runs on the market photo and the cliff photo correctly
  refused to pinpoint — that honest refusal is the level 2 property
  working, and it is worth protecting.
* The EXIF fast path works (resort photo, GPS job `752cee74aeef`).
* The free model failed with empty content twice in a row on the
  cliff photo (fast jobs `7a300abe0cd8`, `916c53976776`). A paid
  model (GLM 5.3 Flash) later answered the fast check in ~20 s with
  a medium-confidence area claim, but the deep run (`e9020e41af71`)
  still did NOT pinpoint — top hypothesis only. That claim is
  unscored until the true location is revealed.
* The cliff photo (SETA-003) is **unscored / pending**. Its true
  location has not been revealed, so Gate A cannot close on that
  item, and no score for it exists in any file here.

## What is still needed to reach 30 in Set A

27 more photos, in this mix (SET_A_SPEC.md §3): 7 Bangladesh urban
street/market, 4 South Asia urban, 4 rest-of-world urban, 3
landmark/resort/coastal, 3 rural/natural, 6 flex. Each needs a tier
assigned by the setter before any run and sealed ground truth
(coordinates, or a corridor bbox, or an explicit no-coordinates
rule). Photos must come from the user or from public sources the
user approves. Sets B (100 photos) and C (50 photos, independent)
have not started. Gate A, B, C, D, and E are all **open** — none
can be ticked off on 3 seed photos.

## What this stream will not do

Score a photo whose ground truth is pending; score an unfrozen
solver output; accept a re-run that silently replaces a scored run;
let a level claim rest on a non-blind test. The first scored run
counts.
