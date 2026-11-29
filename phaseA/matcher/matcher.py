"""LightGlue + SuperPoint matcher for Photo Locator (Phase A).

The matcher is the missing link in the verification chain:
GeoCLIP proposes a place -> Mapillary gives a reference frame ->
this matcher gives point correspondences -> PoseLib verifies the
pose/homography -> the gate decides (needs >= 2 independent
evidence types).

Rules:
- The matcher NEVER decides a location. It returns correspondences
  and scores only. A match count is not a verdict.
- Verification is PoseLib's job (poselib_wrapper.verify_homography).
  Pass rule (navigation stream geometry.py): inliers >= 12 AND
  inlier ratio >= 0.25 AND valid model AND reprojection <= 3.0 px.
- A matcher pass is ONE evidence type, never a pinpoint on its own.
- Heavy imports (torch, lightglue, poselib) are lazy: importing
  this module is cheap and needs no GPU, no weights, no network.
  Use `Matcher` in a long-lived worker, not per request: model
  load is ~1-8 s and a pair takes ~20-30 s on this CPU.

Install (in this folder's venv):
  python3 -m venv venv
  venv/bin/pip install "torch==2.14.0+cpu" "torchvision==0.29.2+cpu" \\
      --index-url https://download.pytorch.org/whl/cpu
  venv/bin/pip install opencv-python-headless kornia packaging poselib
  git clone --depth 1 https://github.com/cvg/LightGlue.git lightglue-src
  venv/bin/pip install --no-deps -e lightglue-src

Honest dependency note: LightGlue is NOT on PyPI (404). The
official install is a git clone. Its utils import cv2 at module
level (image loading/resizing), so opencv-python-headless is
installed in this venv as a transitive import dependency ONLY.
OpenCV is not used for detection or matching here; SuperPoint and
LightGlue do that. The "no OpenCV" goal is therefore met for the
matching itself, but the library is present in the environment.
If a future build must have zero cv2, the loader in
lightglue/utils.py would need a Pillow replacement.

LoFTR (kornia.feature.LoFTR, pretrained 'outdoor') is the second
matcher in this module. On the market pair it found more matches
(86 vs 16) and more inliers (14 vs 5) than LightGlue, but still
failed the ratio threshold (0.163 < 0.25). Use LightGlue first;
fall back to LoFTR when LightGlue finds too few matches, e.g.
texture-poor cliff/coast photos.
"""

from __future__ import annotations

import time
from pathlib import Path

MIN_INLIERS = 12
MIN_INLIER_RATIO = 0.25
MAX_REPROJ_PX = 3.0


def passes_thresholds(inliers, total, reproj_px, valid_model):
    """Pure pass rule from the navigation stream. Testable without torch."""
    ratio = inliers / max(total, 1)
    return bool(valid_model and inliers >= MIN_INLIERS
                and ratio >= MIN_INLIER_RATIO and reproj_px <= MAX_REPROJ_PX)


def summarise(result):
    """One-line summary of a match result, for logs and reports."""
    v = result.get("verification") or {}
    return (f"{result.get('matches', 0)} matches, "
            f"{v.get('inliers', 0)}/{v.get('total', 0)} inliers "
            f"(ratio {v.get('inlier_ratio')}), "
            f"reproj {v.get('reproj_px')} px, "
            f"pass={v.get('pass')}")


def verify_points(points0, points1):
    """PoseLib homography verification of correspondences.

    points are Nx2 arrays in the same pixel space. Returns the
    wrapper dict, or a dict with pass=False and a note when
    poselib is unavailable or there are too few points.
    """
    import numpy as np

    p0 = np.asarray(points0, dtype=float)
    p1 = np.asarray(points1, dtype=float)
    if len(p0) < 4 or len(p0) != len(p1):
        return {"model": "homography", "inliers": 0, "total": int(len(p0)),
                "inlier_ratio": 0.0, "reproj_px": float("inf"),
                "valid_model": False, "pass": False,
                "note": "too few matches for a homography"}
    try:
        from poselib_wrapper import verify_homography
    except ImportError:
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent
                               / "poselib"))
        from poselib_wrapper import verify_homography
    return verify_homography(p0, p1)


class Matcher:
    """SuperPoint + LightGlue, lazily loaded, CPU only."""

    def __init__(self, max_keypoints=2048, device="cpu"):
        self.max_keypoints = max_keypoints
        self.device = device
        self._extractor = None
        self._matcher = None
        self.load_seconds = None

    def _load(self):
        if self._extractor is not None:
            return
        t0 = time.time()
        from lightglue import LightGlue, SuperPoint

        self._extractor = SuperPoint(max_num_keypoints=self.max_keypoints).eval()
        self._matcher = LightGlue(features="superpoint").eval()
        self.load_seconds = time.time() - t0

    def match(self, path0, path1):
        """Match two image paths. Returns a dict with matches, points,
        scores, timings, and PoseLib verification."""
        self._load()
        import numpy as np
        from lightglue.utils import load_image, rbd

        img0 = load_image(path0)
        img1 = load_image(path1)
        t0 = time.time()
        feats0 = self._extractor.extract(img0)
        feats1 = self._extractor.extract(img1)
        t_extract = time.time() - t0
        t0 = time.time()
        matches01 = self._matcher({"image0": feats0, "image1": feats1})
        t_match = time.time() - t0
        feats0, feats1, matches01 = [rbd(x) for x in (feats0, feats1, matches01)]
        matches = matches01["matches"]
        scores = matches01["scores"]
        pts0 = feats0["keypoints"][matches[..., 0]].cpu().numpy()
        pts1 = feats1["keypoints"][matches[..., 1]].cpu().numpy()
        result = {
            "image0": str(path0), "image1": str(path1),
            "keypoints0": int(len(feats0["keypoints"])),
            "keypoints1": int(len(feats1["keypoints"])),
            "matches": int(len(matches)),
            "match_score_mean": float(scores.detach().mean()) if len(scores) else 0.0,
            "extract_seconds": round(t_extract, 1),
            "match_seconds": round(t_match, 1),
            "points0": pts0.tolist(), "points1": pts1.tolist(),
        }
        result["verification"] = verify_points(pts0, pts1)
        return result

    def match_loftr(self, path0, path1, max_dim=640):
        """Dense LoFTR matching via kornia (fallback matcher).

        Images are downscaled to max_dim (default 640) to keep CPU
        time and memory bounded. Returned points are in that
        downscaled pixel space, so the 3.0 px reprojection
        threshold is tighter there than in full resolution.
        """
        import numpy as np
        import torch
        from kornia.color import rgb_to_grayscale
        from kornia.feature import LoFTR
        from PIL import Image

        def load(p):
            im = Image.open(p).convert("RGB")
            s = max_dim / max(im.size)
            if s < 1:
                im = im.resize((int(im.width * s), int(im.height * s)))
            t = torch.from_numpy(np.asarray(im).copy()).float()
            t = t.permute(2, 0, 1) / 255.0
            return rgb_to_grayscale(t)[None]

        t0 = time.time()
        model = LoFTR(pretrained="outdoor").eval()
        t_load = time.time() - t0
        t0 = time.time()
        with torch.no_grad():
            out = model({"image0": load(path0), "image1": load(path1)})
        k0 = out["keypoints0"].numpy()
        k1 = out["keypoints1"].numpy()
        result = {
            "image0": str(path0), "image1": str(path1),
            "matches": int(len(k0)),
            "match_score_mean": float(out["confidence"].mean()) if len(k0) else 0.0,
            "load_seconds": round(t_load, 1),
            "match_seconds": round(time.time() - t0, 1),
            "points0": k0.tolist(), "points1": k1.tolist(),
        }
        result["verification"] = verify_points(k0, k1)
        return result
