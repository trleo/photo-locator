# GeoCLIP evaluation for Photo Locator — 2026-11-29

Repo: https://github.com/VicenteVivan/geo-clip (NeurIPS 2023, MIT).
Task: replace OpenCV in Photo Locator with GeoCLIP.

## Verdict in one paragraph

GeoCLIP WORKS on this VM, but it is NOT a replacement for OpenCV.
It is a candidate generator, and a useful one: on the market photo
its top 5 contains Dhaka, 5.7 km from Badamtoli, while its top 1 is
wrong by 245 km. On the cliff photo all five claims are Australian
coasts. What it cannot do is geometric verification: a probability
is not proof, it cannot match a photo to a Mapillary frame, and it
cannot confirm a pin. OpenCV SIFT/ORB (or LightGlue/SuperPoint)
is still needed for the verification step. GeoCLIP replaces the
model-guess step in candidate generation only. The pinpoint gate
still needs >= 2 independent evidence types, and GeoCLIP alone
never passes it.

## 1. Install evidence (all in phaseA/geoclip/venv)

- Python 3.12.3, no GPU, 4 CPUs, ~8 GB RAM (656 MB free at start).
- venv created 2026-11-29 07:38, `python3 -m venv venv`. Size 1.3 GB.
- torch CPU first: `pip install torch --index-url
  https://download.pytorch.org/whl/cpu` took ~84 s, installed
  torch 2.15.0+cpu.
- `pip install geoclip` took ~136 s, installed geoclip 1.3.0,
  transformers 5.24.1, torchvision 0.29.2, numpy 2.5.5, Pillow
  13.0.0, pandas 3.1.1, geopy 2.5.0, huggingface-hub 1.33.0
  (46 packages in the freeze).
- First failure (recorded honestly): `import geoclip` failed with
  `RuntimeError: operator torchvision::nms does not exist`, because
  torchvision 0.29.2 (built for torch 2.14) did not match torch
  2.15.0. Downgrading torch to 2.9.1 did NOT fix it either
  (torchvision 0.29.2 requires torch >= 2.14.0).
- Fix that worked: `pip install "torch==2.14.0+cpu"
  "torchvision==0.29.2+cpu"` from the PyTorch CPU index.
  `import geoclip` then printed `geoclip import ok`.
- Second failure: `GeoCLIP()` failed with `OSError: Can't load
  the configuration of 'openai/clip-vit-large-patch14'`, even
  though curl to huggingface.co returned 200. Root cause: the
  VM's default `no_proxy` contains IPv6 bracket entries
  (`[::1]` etc.), which httpx inside huggingface-hub misparses
  as `Invalid port: ':1]'`. Fix: run the worker with
  `NO_PROXY=localhost,127.0.0.1 no_proxy=localhost,127.0.0.1`.
  Downloads then worked.
- Weights: GeoCLIP's own weights ~42 MB (image encoder MLP
  3.9 MB, location encoder 37.8 MB, logit scale 759 B, in the
  package's `model/weights/`). CLIP ViT-L/14 from Hugging Face
  is the bulk of the 2.1 GB HF cache. First model load took
  349.2 s (weights download + load); inference about 130 s per
  photo on this CPU. Total run for 2 photos: 610.6 s.

## 2. Results

Reference for the market photo: Badamtoli corridor centre
23.709, 90.404. Distances are haversine km from that point.

### Market photo (SCORED, true location Badamtoli, Dhaka)

| Rank | Lat | Lon | Prob | Distance to Badamtoli |
|---|---|---|---|---|
| 1 | 22.5847 | 88.3414 | 0.129 | 245.2 km (Kolkata area) |
| 2 | 22.6057 | 88.3374 | 0.120 | 244.3 km (Kolkata area) |
| 3 | 22.5745 | 88.3530 | 0.036 | 244.7 km (Kolkata area) |
| 4 | 23.7583 | 90.4190 | 0.032 | 5.7 km (Dhaka) |
| 5 | 23.7476 | 90.3601 | 0.028 | 6.2 km (Dhaka) |

- Top-1: WRONG city, 245 km off. Top-1 probability 0.129 is the
  highest of the five, so confidence does not save it.
- Top-5: closest 5.7 km. The right city is in the top 5, but no
  prediction is within 200 m, so this is NOT a pinpoint.
  Correct output for this photo from GeoCLIP alone is a ranked
  lead at city level, not a pin.
- Useful signal: the model separates South Asian megacity street
  scenes from the rest of the world, and its Dhaka candidates are
  real candidates for the next step (atlas + Mapillary), not noise.

### Cliff photo (CLAIMS ONLY, true location UNREVEALED, never scored)

| Rank | Lat | Lon | Prob |
|---|---|---|---|
| 1 | -38.6209 | 142.9926 | 0.053 |
| 2 | -33.9940 | 151.2415 | 0.042 |
| 3 | -43.0343 | 147.9499 | 0.041 |
| 4 | -33.9914 | 151.2300 | 0.040 |
| 5 | -38.6643 | 143.1050 | 0.032 |

- All five are Australian coasts (Victoria, Sydney area,
  Tasmania). Probabilities are low (0.03-0.05). These are claims
  only. Do NOT treat them as a location, and do NOT score them
  against any app answer: the true location is still unrevealed.

### Resort photo (SKIPPED)

- /tmp/photo-stripped.jpg no longer exists (runtime /tmp
  cleanup). It was NOT recreated from the original, per the task.
  No GeoCLIP result for the resort photo.

## 3. What GeoCLIP can and cannot replace

CAN replace:
- The model-guess step in candidate generation. Instead of a
  vision model naming a place in prose, GeoCLIP returns ranked
  GPS points with probabilities, which code can feed to the
  atlas, OSM segment search, and Mapillary radius search.
- Part of the retrieval step: its top 5 is a retrieval list,
  with a measurable recall (on this one photo, the right city
  is in the top 5, the right market is not).

CANNOT replace:
- OpenCV SIFT/ORB geometric verification, or any matcher
  (LightGlue/SuperPoint). GeoCLIP has no keypoints, no
  homography, no inlier count, and no way to say "this photo
  was taken from this exact viewpoint".
- The pinpoint gate. A 0.13 probability is not evidence, and
  the top-1 answer here was wrong by 245 km.
- OCR, scene parsing, or the forensic checklist. It returns
  coordinates, not evidence.

## 4. Costs and limits for the product

- Cold load ~350 s, ~130 s per photo on this CPU, ~3.4 GB disk
  (1.3 GB venv + 2.1 GB HF cache). It must run in a long-lived
  worker with the model loaded once, never per request.
- No GPU here. On a deployment host with a GPU the same run
  would be seconds, not minutes; measure there, do not assume.
- Probabilities are softmax over a worldwide gallery, so they
  are small even for the top rank (0.03-0.13 here). Do not show
  them to the user as confidence.
- The `no_proxy` IPv6 fix is required in any worker that calls
  Hugging Face from this VM.

## 5. Merge notes for deep.py (candidate generation step only)

1. Copy `geoclip_engine.py` to the project root. It imports
   nothing heavy at module level; `GeoCLIPPredictor` lazy-loads
   the model on first use.
2. In the deep pipeline, after evidence separation and before
   Nominatim/POI resolution, call the predictor once and add its
   ranked candidates to the candidate list with
   `source: "geoclip"` and `role: "candidate_generator_only"`.
3. Feed GeoCLIP candidates into the existing hard filters in
   code (script, trade, water, atlas segments) and into the
   Mapillary radius search (50 m around each candidate) — a
   candidate that no second evidence type supports stays a
   lead, never a pin.
4. Do NOT remove the model-hypothesis step until the benchmark
   shows GeoCLIP top-5 recall beats it on Set A. Do NOT wire
   GeoCLIP into the gate.
5. Worker environment must set
   `NO_PROXY=localhost,127.0.0.1 no_proxy=localhost,127.0.0.1`
   and keep the model loaded across jobs.

## Files in phaseA/geoclip/

- `venv/` — Python 3.12 venv, torch 2.14.0+cpu,
  torchvision 0.29.2+cpu, geoclip 1.3.0, transformers 5.24.1.
- `run_predictions.py` — the run that produced the results.
- `results_geoclip.json` — raw top-5 predictions for both photos.
- `geoclip_engine.py` — lazy wrapper, ranking, scoring, hard rule.
- `test_geoclip_engine.py` — 7/7 pure tests pass, no torch needed.
- `REPORT.md` — this file.
