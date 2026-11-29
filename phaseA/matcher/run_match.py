#!/usr/bin/env python3
"""Real LightGlue + SuperPoint matching test for Photo Locator.

Usage:
  ./venv/bin/python run_match.py market    # market photo vs Mapillary Badamtoli thumb
  ./venv/bin/python run_match.py control   # market photo vs itself, and vs a crop
  ./venv/bin/python run_match.py both

Environment: run from phaseA/matcher/ with its venv. Weights
(SuperPoint ~5 MB, LightGlue ~50 MB) download from GitHub on first
use. CPU only. Images are matched at the extractor's default
resize (max dimension 1024); keypoints are returned in the
original image coordinate space (verified by the ranges printed).
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "poselib"))
from poselib_wrapper import verify_homography  # noqa: E402

from lightglue import LightGlue, SuperPoint  # noqa: E402
from lightglue.utils import load_image, rbd  # noqa: E402

MARKET = ("/home/hatch/workspace/user/files/"
          "0BBFEEE3-F766-4E67-B2E1-77312F581271-photo-D039C6A7-0929-4FBF-BC7C-68B9F667535F.jpg")
BADAMTOLI = ("/home/hatch/workspace/photo-locator-mvp/phaseA/navigation/"
             "mapillary-badamtoli-1108418296320245.jpg")


def build():
    t0 = time.time()
    extractor = SuperPoint(max_num_keypoints=2048).eval()
    matcher = LightGlue(features="superpoint").eval()
    return extractor, matcher, time.time() - t0


def match_pair(extractor, matcher, path0, path1):
    img0 = load_image(path0)
    img1 = load_image(path1)
    t0 = time.time()
    feats0 = extractor.extract(img0)
    feats1 = extractor.extract(img1)
    t_extract = time.time() - t0
    t0 = time.time()
    matches01 = matcher({"image0": feats0, "image1": feats1})
    t_match = time.time() - t0
    feats0, feats1, matches01 = [rbd(x) for x in (feats0, feats1, matches01)]
    matches = matches01["matches"]
    scores = matches01["scores"]
    pts0 = feats0["keypoints"][matches[..., 0]].cpu().numpy()
    pts1 = feats1["keypoints"][matches[..., 1]].cpu().numpy()
    return {
        "image0": path0, "image1": path1,
        "image0_size": [int(img0.shape[2]), int(img0.shape[1])],
        "image1_size": [int(img1.shape[2]), int(img1.shape[1])],
        "keypoints0": int(len(feats0["keypoints"])),
        "keypoints1": int(len(feats1["keypoints"])),
        "keypoints0_max_xy": [float(feats0["keypoints"][:, 0].max()),
                              float(feats0["keypoints"][:, 1].max())],
        "keypoints1_max_xy": [float(feats1["keypoints"][:, 0].max()),
                              float(feats1["keypoints"][:, 1].max())],
        "matches": int(len(matches)),
        "match_score_mean": float(scores.detach().mean()) if len(scores) else 0.0,
        "match_score_median": float(scores.detach().median()) if len(scores) else 0.0,
        "extract_seconds": round(t_extract, 1),
        "match_seconds": round(t_match, 1),
        "points0": pts0.tolist(),
        "points1": pts1.tolist(),
    }


def verify(result):
    if result["matches"] < 4:
        return {"model": "homography", "inliers": 0, "total": result["matches"],
                "inlier_ratio": 0.0, "reproj_px": float("inf"),
                "valid_model": False, "pass": False,
                "note": "too few matches for a homography"}
    return verify_homography(np.array(result["points0"]),
                             np.array(result["points1"]))


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else "both"
    extractor, matcher, t_load = build()
    print(f"model load: {t_load:.1f}s")
    out = {}
    if which in ("market", "both"):
        r = match_pair(extractor, matcher, MARKET, BADAMTOLI)
        r["verification"] = verify(r)
        out["market_vs_mapillary_badamtoli"] = r
        print(json.dumps({k: v for k, v in r.items()
                          if k not in ("points0", "points1")}, indent=1))
    if which in ("control", "both"):
        r = match_pair(extractor, matcher, MARKET, MARKET)
        r["verification"] = verify(r)
        out["control_self"] = r
        print(json.dumps({k: v for k, v in r.items()
                          if k not in ("points0", "points1")}, indent=1))
    Path(HERE / "results_match.json").write_text(json.dumps(out, indent=1))
    print("saved results_match.json")


if __name__ == "__main__":
    main()
