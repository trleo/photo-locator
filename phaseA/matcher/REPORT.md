# LightGlue + SuperPoint matcher — Photo Locator, Phase A

Date: 2026-11-29. Repo: https://github.com/cvg/LightGlue
(ICCV 2023, Apache-2.0, 4,905 stars). Task: build the missing
matcher piece in the chain GeoCLIP proposes -> Mapillary gives a
reference frame -> matcher gives correspondences -> PoseLib
verifies -> gate decides (>= 2 independent evidence types).

## One-line verdict

LightGlue + SuperPoint works on this VM and closes the matcher
gap — the matcher itself is proven (914/911 inliers on a crop
control, 2046/2048 on a self control) — but it does NOT verify
the real market pair against the 2017 Mapillary frame: 16 matches,
5 inliers, FAIL. The gap that remains is a coverage/viewpoint gap,
not a matcher gap.

## 1. Install evidence (all in phaseA/matcher/)

Environment: this VM, Python 3.12.3, 4 CPUs, no GPU, ~1.5 GB RAM
free at start, 127 GB disk free.

- venv: `python3 -m venv venv`, 8 s.
- torch CPU: `pip install "torch==2.14.0+cpu"
  "torchvision==0.29.2+cpu"` from the PyTorch CPU index, 88 s.
  Same pinned pair that worked for GeoCLIP.
- `pip install lightglue`: FAILED, honestly recorded —
  `ERROR: Could not find a version that satisfies the requirement
  lightglue (from versions: none)`, and PyPI returns 404 for
  `pypi.org/pypi/lightglue/json`. LightGlue is NOT on PyPI.
  The official install is a git clone.
- Clone: `git clone --depth 1 https://github.com/cvg/LightGlue.git
  lightglue-src` (14 MB), then `pip install --no-deps -e
  lightglue-src`, 8 s. `from lightglue import LightGlue,
  SuperPoint` prints OK.
- Dependencies the clone needs, installed in the venv:
  `opencv-python-headless` 5.1.0 + `kornia` 0.9.2 + `packaging`,
  18 s. `poselib` 2.0.5, 3.5 s (for the verification step).
- Weights (downloaded on first use, in ~/.cache/torch/hub/):
  SuperPoint 5.2 MB, LightGlue 47.5 MB, LoFTR outdoor 46.3 MB.
  Total checkpoints 95 MB. Venv on disk: 1.2 GB (torch dominates).
- `NO_PROXY=localhost,127.0.0.1` was set for the runs, same fix
  as the GeoCLIP stream (the VM's default no_proxy IPv6 entries
  break httpx downloads).

### The OpenCV caveat — read this before claiming "no OpenCV"

LightGlue's `utils.py` imports cv2 at module level (image
loading/resizing with `cv2.imread`/`cv2.resize`), and its
`__init__.py` imports the SIFT extractor, which also imports cv2.
So the LightGlue package cannot even be imported without cv2.
`opencv-python-headless` is therefore installed in this venv as
a transitive import dependency ONLY. It is not used for feature
detection or matching — SuperPoint and LightGlue do that — and no
SIFT call is made anywhere in this stream. But the library IS
present in the environment, so the "OpenCV is dropped" goal is
met for the matching math, not for the dependency tree. If a
future build must have zero cv2, the loader in
`lightglue/utils.py` needs a Pillow replacement (a small patch,
not a rewrite). Note also the earlier system-pip failure was a
PEP 668 problem, not a package problem: in a venv,
opencv-python-headless installs in seconds.

Licence note from the LightGlue README: LightGlue code and
weights are Apache-2.0, but SuperPoint follows "a different,
restrictive license". That is a product decision to check before
any commercial use; it does not affect this evaluation.

## 2. Real test — market photo vs Mapillary Badamtoli frame

Market photo: the fruit-market screenshot, 1170x2532, taken
2026. Reference: Mapillary image 1108418296320245, 1024x768,
captured 2017-06 at 23.7087, 90.4044 (Badamtoli). These are
different photos of roughly the same area, 9 years apart, from
different viewpoints, one a phone screenshot with UI bars.
A low match count here is an honest result, not a hidden failure.

| | LightGlue + SuperPoint |
|---|---|
| Keypoints (each image, capped) | 2048 / 2048 |
| Matches | 16 |
| Mean / median match score | 0.158 / 0.122 |
| Extract / match time (CPU) | 15.6 s / 14.0 s |
| PoseLib homography inliers | 5 / 16 (ratio 0.312) |
| Reprojection error | 0.051 px (degenerate model — see note) |
| Valid model | False (homography determinant ~0) |
| **Pass (>= 12 inliers, ratio >= 0.25, reproj <= 3.0 px, valid)** | **FAIL** |

The pair fails on two counts: 5 inliers is below the 12 minimum,
and the homography is degenerate (determinant near zero). The
0.051 px reprojection error is meaningless on a degenerate model
with 5 inliers; do not quote it as accuracy. Why so few matches:
the two frames barely overlap in viewpoint (screenshot looking
down a container walkway vs a street-level road frame), 9 years
of change, and the screenshot's UI bars (clock, likes, comment
bar) generate keypoints that can never match a street photo.
SuperPoint keypoints were verified to be in original image
coordinates (max xy 1146/2466 for the 1170x2532 photo).

## 3. Control pairs — the matcher is shown working

Control 1, self-match (market photo vs itself):
2046/2048 matches, mean score 0.928, median 0.983, PoseLib
2046/2046 inliers, ratio 1.0, reproj 0.0 px, PASS. Extract
11.9 s, match 7.7 s.

Control 2, crop + rescale (centre crop 70% x 60% of the market
photo, downscaled to 800x1483): 914 matches, mean score 0.823,
median 0.931, PoseLib 911/914 inliers, ratio 0.997, reproj
2.727 px, PASS. Extract 11.9 s, match 6.5 s. The wrapper class
`Matcher.match` reproduces this exactly (914 matches, 911
inliers, pass True, total 36.6 s including load).

So the matcher is not the bottleneck: on a real viewpoint/scale
change it finds hundreds of good matches. On the Badamtoli pair
it finds 16, because the two frames do not show the same view.

## 4. LoFTR check (second choice, via kornia)

`kornia.feature.LoFTR(pretrained='outdoor')`, weights 46.3 MB
from Hugging Face, load 5.6 s, match 20.9 s on CPU at max
dimension 640. On the same market pair: 86 matches (mean
confidence 0.344), PoseLib 14 inliers / 86, ratio 0.163, reproj
2.966 px, valid model, PASS = False (ratio below 0.25, though
inliers 14 meet the count). LoFTR finds 5x more matches and
nearly 3x more inliers than LightGlue on this hard pair, because
it matches densely instead of relying on corners.

Recommendation: LightGlue first (sparse, faster per pair at
full resolution, and its keypoints feed PoseLib cleanly), LoFTR
as the fallback when LightGlue finds too few matches — exactly
the texture-poor cliff/coast case the PoseLib stream predicted.
Neither verifies this Badamtoli pair, so the fallback does not
change this verdict; it changes the odds on the next pair.

Caveat on the reprojection threshold: LoFTR points here are in
the 640 px downscaled space, LightGlue points in original pixel
space. A 3.0 px threshold means different things at different
scales (2.966 px at 640 px is ~11.7 px at the market photo's
full height). Before wiring either into the gate, the threshold
should be defined in a normalised coordinate space, or the
images should be matched at a fixed reference scale.

## 5. Speed and size on this CPU

- Model load: 1-15 s once weights are cached (first load 7.5 s
  including download; the 15 s figure in the wrapper smoke test
  includes process start and torch import).
- Per pair: extract ~12-16 s + match ~7-14 s, so ~20-30 s per
  pair on this CPU. A long-lived worker must keep the models
  loaded; per-request loading would double the cost.
- Disk: venv 1.2 GB, weights 95 MB, repo clone 14 MB.
- RAM: ran with ~1.5 GB free; no OOM in any run. Keep
  max_keypoints at 2048 or lower; 4096 was not tried here.

## 6. What this does and does not close

CLOSES: the matcher gap. There is now a working, tested
SuperPoint + LightGlue matcher with a PoseLib verification step,
plus a LoFTR fallback, all running on this VM with no GPU.

DOES NOT CLOSE:
- The Badamtoli verification itself: this pair fails under both
  matchers. The next step is a better reference frame, not a
  better matcher — fetch more Mapillary images along the
  Badamtoli segment (the radius search returns up to 100) and
  try each, instead of testing one thumb. A frame from the same
  walkway, or from the same side of the road, is what this pair
  lacks.
- The pinpoint gate: a matcher pass is one evidence type. The
  gate still needs >= 2 independent types, and this pair gives
  zero.
- The cv2 dependency (see section 1): the library is present
  as a transitive import dependency.

## 7. Merge notes for deep.py (verification step only)

1. Copy `matcher.py` to the project root. It imports nothing
   heavy at module level; `Matcher` lazy-loads on first use.
   `verify_points` falls back to `phaseA/poselib/poselib_wrapper.py`.
2. In the deep pipeline, after Mapillary fetches a reference
   frame for a candidate, call `Matcher().match(photo, frame)`.
   Add the result as evidence type `geometric_match` with the
   raw counts (matches, inliers, ratio, reproj, pass). Do NOT
   let it set a coordinate or a confidence on its own.
3. If LightGlue returns fewer than ~20 matches, call
   `match_loftr` once as a fallback before giving up on the
   candidate. Record which matcher produced the result.
4. Normalise the reprojection threshold before wiring it into
   the gate (see section 4 caveat), or match at a fixed
   reference scale and keep the 3.0 px rule in that space.
5. Keep the models loaded in the worker across jobs. Do NOT
   construct a Matcher per photo.
6. Do NOT wire this in until the multi-frame Mapillary test
   (section 6) shows at least one real pair passing. Wiring a
   verifier that has never passed a real pair would be dead
   code with a live dependency.
7. Keep `venv/` and `lightglue-src/` out of any zip/upload;
   they are reinstallable (install commands in matcher.py).

## Files in phaseA/matcher/

- `venv/` — Python 3.12 venv, torch 2.14.0+cpu, lightglue
  (git, commit 5a650c4), kornia 0.9.2, opencv-python-headless
  5.1.0, poselib 2.0.5, numpy 2.5.4.
- `lightglue-src/` — cloned repo (14 MB).
- `matcher.py` — lazy SuperPoint + LightGlue wrapper, LoFTR
  fallback, PoseLib verification, pure threshold helpers.
- `test_matcher.py` — 10/10 pure tests pass, system python3,
  no torch, no network. Includes the real market-pair numbers
  as threshold fixtures.
- `run_match.py` — the run that produced the market + control
  results. `run_crop.py`, `run_loftr_check.py`,
  `run_loftr_verify.py` — control and LoFTR runs.
- `results_match.json` — market pair + self control, raw points.
- `results_crop.json`, `results_loftr.json` — crop control and
  LoFTR market pair.
- `requirements-frozen.txt` — the venv freeze.
- `REPORT.md` — this file.
