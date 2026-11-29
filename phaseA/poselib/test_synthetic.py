"""Synthetic verification of PoseLib robust estimators.

No real photos, no network, no model. Made-up point correspondences
only, to prove the installed poselib wheel actually runs and returns
inlier masks. Run with the venv python in this folder:
    ./venv/bin/python test_synthetic.py
"""
import numpy as np
import poselib

rng = np.random.default_rng(42)
CAM = {"model": "SIMPLE_PINHOLE", "width": 1200, "height": 800,
       "params": [960.0, 600.0, 400.0]}


def make_homography_case(n=100, outlier_frac=0.2, noise=0.5):
    """Random points, a known homography, noise, and outliers."""
    x1 = rng.uniform([100, 100], [1100, 700], size=(n, 2))
    theta = np.deg2rad(8.0)
    c, s = np.cos(theta), np.sin(theta)
    H_true = np.array([[1.05 * c, -1.05 * s, 30.0],
                       [1.05 * s, 1.05 * c, -20.0],
                       [0.0001, -0.00005, 1.0]])
    x1h = np.hstack([x1, np.ones((n, 1))])
    x2h = (H_true @ x1h.T).T
    x2 = x2h[:, :2] / x2h[:, 2:3]
    x2 = x2 + rng.normal(0, noise, size=x2.shape)
    n_out = int(n * outlier_frac)
    x2[:n_out] = rng.uniform([0, 0], [1200, 800], size=(n_out, 2))
    return x1, x2, H_true


def test_homography():
    x1, x2, H_true = make_homography_case()
    H, info = poselib.estimate_homography(
        x1, x2, {"max_error": 2.0}, {})
    inl = np.asarray(info["inliers"], dtype=bool)
    print("homography: inliers %d/%d (%.1f%%)" % (inl.sum(), len(inl),
                                                  100 * inl.mean()))
    print("homography: info keys", sorted(info.keys()))
    # Judge H by what it does, not by raw entries: mean reprojection
    # error of the recovered H on the true inlier points.
    H = H / H[2, 2]
    x1h = np.hstack([x1, np.ones((len(x1), 1))])
    pred = (H @ x1h.T).T
    pred = pred[:, :2] / pred[:, 2:3]
    reproj = np.linalg.norm(pred - x2, axis=1)
    print("homography: mean reproj error on inliers: %.3f px"
          % reproj[inl].mean())
    assert inl.sum() >= 60, "too few inliers on a clean synthetic case"
    assert reproj[inl].mean() < 1.0, "recovered H does not map inliers"
    return inl.sum()


def test_relative_pose():
    # 3D points in front of camera 1; camera 2 rotated/translated.
    X = rng.uniform([-2, -2, 4], [2, 2, 10], size=(120, 3))
    f, cx, cy = 960.0, 600.0, 400.0
    K = np.array([[f, 0, cx], [0, f, cy], [0, 0, 1.0]])
    theta = np.deg2rad(12.0)
    c, s = np.cos(theta), np.sin(theta)
    R2 = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    t2 = np.array([0.8, 0.1, 0.3])
    def project(Xw, R, t):
        Xc = (R @ Xw.T).T + t
        uv = (K @ Xc.T).T
        return uv[:, :2] / uv[:, 2:3]
    x1 = project(X, np.eye(3), np.zeros(3))
    x2 = project(X, R2, t2)
    x1 = x1 + rng.normal(0, 0.5, size=x1.shape)
    x2 = x2 + rng.normal(0, 0.5, size=x2.shape)
    x2[:20] = rng.uniform([0, 0], [1200, 800], size=(20, 2))
    pose, info = poselib.estimate_relative_pose(
        x1, x2, CAM, CAM, {"max_error": 1.0}, {})
    inl = np.asarray(info["inliers"], dtype=bool)
    print("relative_pose: inliers %d/%d (%.1f%%)" % (inl.sum(), len(inl),
                                                     100 * inl.mean()))
    print("relative_pose: info keys", sorted(info.keys()))
    R_est = np.asarray(pose.R)
    rot_err = np.degrees(np.arccos(np.clip(
        (np.trace(R_est @ R2.T) - 1) / 2, -1, 1)))
    print("relative_pose: rotation error vs true: %.2f deg" % rot_err)
    assert inl.sum() >= 70, "too few inliers on a clean synthetic case"
    assert rot_err < 3.0, "recovered rotation is far from the true rotation"
    return inl.sum()


if __name__ == "__main__":
    print("poselib", poselib.__version__)
    n_h = test_homography()
    n_r = test_relative_pose()
    print("SYNTHETIC TESTS PASSED: homography inliers=%d, "
          "relative-pose inliers=%d" % (n_h, n_r))
