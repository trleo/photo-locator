"""PoseLib verification layer for Photo Locator (Phase A).

Intended interface for the geometric verification step. PoseLib is
the RANSAC/pose layer ONLY: it takes point correspondences as input
and returns a robust model plus inliers. It does NOT detect features
and does NOT match images. The correspondences must come from a
separate matcher (see REPORT.md for the options).

Thresholds follow the navigation stream's geometric pass rule:
inliers >= 12, inlier ratio >= 0.25, mean reprojection error <= 3 px,
and a valid (non-degenerate) model. A pass here is ONE evidence
type; a pinpoint still needs >= 2 independent evidence types.

Tested on synthetic correspondences only (test_synthetic.py):
homography 80/100 inliers, 0.638 px mean reproj error; relative
pose 96/120 inliers, 0.04 deg rotation error. NOT tested on real
photos yet, because there is no matcher wired in.
"""
import numpy as np

MIN_INLIERS = 12
MIN_INLIER_RATIO = 0.25
MAX_REPROJ_PX = 3.0


def _reproj_error_homography(H, x1, x2, inliers):
    x1h = np.hstack([np.asarray(x1, dtype=float),
                     np.ones((len(x1), 1))])
    pred = (np.asarray(H, dtype=float) @ x1h.T).T
    pred = pred[:, :2] / pred[:, 2:3]
    err = np.linalg.norm(pred - np.asarray(x2, dtype=float), axis=1)
    return float(err[np.asarray(inliers, dtype=bool)].mean()) if inliers.any() else float("inf")


def verify_homography(x1, x2, max_error=2.0):
    """Robust homography from correspondences x1 -> x2 (Nx2 arrays).

    Returns dict with inlier count, ratio, mean reprojection error on
    inliers, the homography, and pass/fail against the thresholds.
    """
    import poselib
    H, info = poselib.estimate_homography(
        np.asarray(x1, dtype=float), np.asarray(x2, dtype=float),
        {"max_error": max_error}, {})
    inl = np.asarray(info["inliers"], dtype=bool)
    n_in = int(inl.sum())
    ratio = n_in / max(len(inl), 1)
    reproj = _reproj_error_homography(H, x1, x2, inl)
    valid = bool(np.isfinite(H).all() and abs(np.linalg.det(H)) > 1e-9)
    passed = (valid and n_in >= MIN_INLIERS and ratio >= MIN_INLIER_RATIO
              and reproj <= MAX_REPROJ_PX)
    return {"model": "homography", "inliers": n_in, "total": len(inl),
            "inlier_ratio": round(ratio, 3), "reproj_px": round(reproj, 3),
            "valid_model": valid, "pass": passed,
            "H": np.asarray(H).tolist()}


def verify_relative_pose(x1, x2, camera, max_error=1.0):
    """Robust relative pose from correspondences (calibrated cameras).

    camera is a dict like {'model': 'SIMPLE_PINHOLE', 'width': W,
    'height': H, 'params': [f, cx, cy]}. Returns inlier count, ratio,
    rotation matrix, translation, and pass/fail. A relative pose
    proves the two views are consistent; it does NOT by itself prove
    the place, and it gives no GPS.
    """
    import poselib
    pose, info = poselib.estimate_relative_pose(
        np.asarray(x1, dtype=float), np.asarray(x2, dtype=float),
        camera, camera, {"max_error": max_error}, {})
    inl = np.asarray(info["inliers"], dtype=bool)
    n_in = int(inl.sum())
    ratio = n_in / max(len(inl), 1)
    passed = n_in >= MIN_INLIERS and ratio >= MIN_INLIER_RATIO
    return {"model": "relative_pose", "inliers": n_in, "total": len(inl),
            "inlier_ratio": round(ratio, 3), "pass": passed,
            "R": np.asarray(pose.R).tolist(), "t": np.asarray(pose.t).tolist()}
