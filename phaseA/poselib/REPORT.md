# PoseLib evaluation — Photo Locator, Phase A

Date: 2026-11-29. Repo: https://github.com/PoseLib/PoseLib
(BSD 3-Clause, 1,236 stars, created 2020-01-29, current version 2.0.5,
Aug 2025). PyPI package `poselib` 2.0.5, requires Python >= 3.8.

## One-line verdict

PoseLib is a good replacement for the OpenCV RANSAC/pose layer, and a
bad replacement for OpenCV as a whole, because it cannot detect or
match features at all.

## (a) Is it a good alternative to OpenCV?

Partly. Verified from the repo README itself (read 2026-11-29):

- PoseLib provides "a collection of minimal solvers for camera pose
  estimation" from correspondences, plus "robust estimators (based on
  LO-RANSAC) that just works out-of-the-box". Its only external
  dependency is Eigen. Python bindings are installed with
  `pip install .` and expose all minimal solvers and robust estimators.
- Robust estimators verified present in the installed package:
  `estimate_absolute_pose`, `estimate_relative_pose`,
  `estimate_shared_focal_relative_pose`, `estimate_fundamental`,
  `estimate_homography`, `estimate_generalized_absolute_pose`,
  `estimate_generalized_relative_pose`, `estimate_monodepth_relative_pose`,
  plus decompositions `motion_from_homography` and
  `focals_from_fundamental`. Every one takes point (or line)
  correspondences as input. Example from the README:
  `poselib.estimate_absolute_pose(p2d, p3d, camera, ...)` and
  `F, info = poselib.estimate_fundamental(p2d_1, p2d_2, ...)`.
- Nothing in the README, the solver tables, or the installed module
  is a feature detector or a descriptor matcher. There is no SIFT,
  ORB, AKAZE, or any `detect` / `match` / `compute` function. The
  library assumes correspondences already exist. I searched the
  README outline and the installed `dir(poselib)` for it: no
  detector, no matcher, no image I/O at all.

So the split is clean:

| OpenCV job | PoseLib covers it? |
|---|---|
| `findHomography` / `findEssentialMat` / RANSAC pose | Yes, and better: LO-RANSAC + non-linear refinement, benchmarked against pycolmap LO-RANSAC |
| `SIFT_create` / `ORB_create`, `BFMatcher`, `FlannBasedMatcher` | No, not at all |
| Image loading, warping, drawing | No |

On its own, PoseLib does NOT close the geometric verification gap.
It closes the second half of it (the verification math). The first
half (getting correspondences between the test photo and a reference
frame) is still missing, and without it PoseLib has nothing to verify.

## (b) What is still needed for correspondences

A detector/matcher. Realistic options, in the order I recommend:

1. **LightGlue + SuperPoint (recommended).** Learned matcher,
   state of the art for wide-baseline pairs, PyTorch, pip-installable
   (`pip install lightglue`), runs on CPU, no OpenCV needed for the
   matching itself. SuperPoint detects keypoints, LightGlue matches
   them. This is the modern replacement for SIFT+BFMatcher, and it
   pairs naturally with PoseLib: LightGlue gives the correspondences,
   PoseLib verifies the pose. Cost: a second model to download and
   run (SuperPoint weights are small, ~5 MB; LightGlue ~50 MB).
2. **LoFTR (dense, detector-free).** Better when the two views share
   little texture or the scene is a flat facade/cliff, because it
   matches densely instead of relying on corners. Heavier and slower
   on CPU than LightGlue. Second choice, keep as an alternative for
   cliff/coast photos where keypoints are scarce.
3. **SIFT via `opencv-python-headless` (fallback only).** The
   classic route, and the one OpenCV was originally wanted for. It
   failed to install in this VM (PEP 668, Debian numpy 1.26.4
   conflict, recorded in the navigation stream). Only worth it if a
   venv or the deployment host can hold it, and only as a fallback
   when LightGlue finds too few matches.
4. **Do NOT use a hand-rolled Pillow matcher.** The navigation
   stream's Pillow/numpy prototype (skyline profile, colour bands,
   footprint IoU) is a coarse filter, not a correspondence source.
   It cannot feed PoseLib.

Recommendation: LightGlue + SuperPoint as the matcher, PoseLib as
the verifier. That pair replaces OpenCV end to end, with no OpenCV
dependency at all.

## (c) How PoseLib fits with GeoCLIP and Mapillary

The verification chain, in order. Each step feeds the next, and no
step is allowed to skip the one before it:

1. **GeoCLIP proposes a place (candidate generation).** The
   image-to-GPS model returns top-5 GPS predictions with
   probabilities. This is a lead, not a claim. It answers "where
   should I look", never "this is the place".
2. **Mapillary gives a reference frame.** For each GeoCLIP
   candidate, the Mapillary radius search (max 50 m) fetches
   street-level images near that GPS point, with capture date and
   compass angle. No Mapillary images at the candidate point is a
   coverage gap, recorded as such, not a failure of the candidate.
   (Verified 2026-11-29: Badamtoli and Karwan Bazar have images;
   the Royal National Park cliff point has zero in 50 m.)
3. **The matcher gives correspondences.** LightGlue (+ SuperPoint)
   matches keypoints between the test photo and the Mapillary
   reference frame. If it finds too few matches (below ~20), the
   chain stops here with "not verifiable", not with a guess.
4. **PoseLib verifies the pose/homography.** `verify_homography`
   (planar scenes: facades, market streets, walls) or
   `verify_relative_pose` (general scenes) runs LO-RANSAC on the
   correspondences and returns inlier count, inlier ratio, and mean
   reprojection error. Pass rule (navigation stream): inliers >= 12,
   ratio >= 0.25, reprojection <= 3.0 px, valid model.
5. **The gate decides.** A pinpoint needs >= 2 independent
   evidence types agreeing (e.g. a legible marker text + a PoseLib
   pass, or a PoseLib pass + a satellite footprint match). A PoseLib
   pass alone is one evidence type, never a pinpoint by itself.
   A PoseLib fail is a hard rejection of that candidate, not a
   down-rank.

What each piece is and is not:

- GeoCLIP: a guesser with probabilities. Never a verifier.
- Mapillary: a reference library. Never a verdict.
- LightGlue: a matcher. It finds correspondences, it does not judge
  whether they prove the place.
- PoseLib: a verifier of geometry. It proves the two views are
  consistent with one camera motion. It does not know GPS, and a
  consistent pose between two photos of *different* but similar
  places is still possible, which is why the gate needs a second
  evidence type.

## (d) Install evidence and synthetic test results

Environment: this VM, Python 3.12.3, cmake 3.28.3, g++ 13.3.0,
no system Eigen (`/usr/include/eigen3` missing), no GPU.

Install (in a venv in this folder, `./venv/bin/python -m pip install poselib`):

- Prebuilt wheel `poselib-2.0.5-cp312-cp312-manylinux_2_27_x86_64.whl`
  (1.3 MB) plus numpy 2.5.5. Installed in 11.6 seconds. No C++ build
  was needed, no Eigen install was needed, no CMake step was needed.
  This is the opposite of the OpenCV experience in this VM.
  Venv on disk: 83 MB total.
- Import check: `poselib.__version__` is `2.0.5`, and the estimators
  listed in section (a) are all present.

Synthetic tests (`test_synthetic.py`, run with the venv python,
made-up correspondences only, no photos, no network):

- `estimate_homography`: 100 points, known homography, 0.5 px noise,
  20% outliers. Result: 80/100 inliers (exactly the 80 true
  inliers, all 20 outliers rejected), mean reprojection error on
  inliers 0.638 px. PASSED.
- `estimate_relative_pose`: 120 3D points, two cameras 12 degrees
  apart, 0.5 px noise, 20 outliers. Result: 96/120 inliers,
  rotation error vs the true rotation 0.04 degrees. PASSED.
- Wrapper check (`poselib_wrapper.py`, `verify_homography` on 60
  synthetic points, 10 outliers): 50/60 inliers, ratio 0.833,
  reproj 0.539 px, pass True. PASSED.

So PoseLib works in this VM, today, from a pip wheel, and its
robust estimators behave correctly on controlled data. That is more
than can be said for OpenCV here.

## (e) Merge note

- Do NOT wire PoseLib into `deep.py` yet. There is no matcher, so
  there are no correspondences, so PoseLib would have nothing to
  run on. Wiring it now would be dead code with a live dependency.
- Merge order: (1) LightGlue + SuperPoint matcher, tested on
  Mapillary reference frames vs the test photos; (2) then
  `poselib_wrapper.py` as the verification layer, called only with
  matcher output; (3) then the gate change that counts a PoseLib
  pass as one evidence type.
- Never claim a pinpoint from PoseLib alone, from a GeoCLIP
  probability alone, or from a Mapillary image alone. The gate rule
  (>= 2 independent evidence types) does not change.
- Keep the venv in this folder out of any zip/upload; it is 83 MB
  of reinstallable packages. The install command is one line.

## Files in this folder

- `REPORT.md` — this file.
- `poselib_wrapper.py` — `verify_homography` / `verify_relative_pose`,
  tested on synthetic data, not on real photos.
- `test_synthetic.py` — the synthetic tests, both passing.
- `venv/` — Python 3.12 venv with poselib 2.0.5 + numpy 2.5.5.
