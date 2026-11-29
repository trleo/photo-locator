"""Geometric verification prototype for Photo Locator, navigation stream.

Design (plan section 4 steps 6-7, roadmap steal #8):
verification is geometric, with >= 2 independent evidence types, or
it is not verification. A model 0-10 score is NEVER an evidence
type, and this module contains no such score.

OpenCV status (recorded honestly, 2026-11-29):
  * pip install opencv-python-headless failed: the VM Python is
    externally managed (PEP 668), and the retry with
    --break-system-packages failed because pip cannot uninstall the
    Debian numpy 1.26.4 (RECORD file not found).
  * cv2 is therefore NOT available in this VM. SIFT / ORB / RANSAC
    cannot run here until OpenCV is installed in a venv or on the
    deployment host (Railway / Render), where pip is not blocked.
  * This prototype is Pillow + numpy only, and it is deliberately
    weaker than SIFT/ORB: skyline / cliff-profile matching and
    satellite footprint alignment (IoU). It is a filter and a
    corroborator, not a pinpoint on its own. The SIFT/ORB design,
    with the exact interface the real implementation must satisfy,
    is in verify_design() below.

Evidence types (independent channels; a verified pinpoint needs
>= 2 agreeing and none contradicting):
  marker_text, geometric_match, streetview_composition,
  satellite_footprint, atlas_trade, reverse_search_exact.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
from PIL import Image

OPENCV_STATUS = {
    "available": False,
    "attempts": [
        "pip install opencv-python-headless -> blocked by PEP 668 (externally managed environment)",
        "pip install --break-system-packages opencv-python-headless -> "
        "failed: cannot uninstall Debian numpy 1.26.4, RECORD file not found",
    ],
    "next_step": "Install OpenCV in a venv or on the deployment host; "
                 "do not force-install over the system numpy.",
}

EVIDENCE_TYPES = (
    "marker_text",
    "geometric_match",
    "streetview_composition",
    "satellite_footprint",
    "atlas_trade",
    "reverse_search_exact",
)

MIN_EVIDENCE_TYPES_FOR_VERIFIED = 2


def verify_design() -> dict:
    """The SIFT/ORB design the real implementation must satisfy.

    Returned as data so the evaluation stream can check an
    implementation against it without importing cv2.
    """
    return {
        "method": "SIFT (fallback ORB) + RANSAC homography",
        "inputs": ["photo or perspective-rectified crop",
                   "reference frame (Street View / Mapillary / atlas photo)"],
        "outputs": ["inlier_count", "total_matches", "inlier_ratio",
                    "homography_valid (bool)", "reprojection_error_px"],
        "pass_rule": ("inlier_count >= 12 AND inlier_ratio >= 0.25 AND "
                      "homography_valid AND reprojection_error_px <= 3.0"),
        "never": ["a model 0-10 score", "a single inlier count alone",
                  "a match with no homography check"],
        "opencv_required": True,
        "opencv_status": OPENCV_STATUS,
    }


# ------------------------------------------------------------ image loading

def load_rgb(path: str, max_width: int = 320) -> np.ndarray:
    """Load an image as a float RGB array, downscaled to max_width."""
    img = Image.open(path).convert("RGB")
    if img.width > max_width:
        img = img.resize((max_width, int(img.height * max_width / img.width)),
                         Image.LANCZOS)
    return np.asarray(img, dtype=np.float64)


def to_grayscale(rgb: np.ndarray) -> np.ndarray:
    return 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]


# ------------------------------------------------------- skyline / profile

def skyline_profile(rgb: np.ndarray) -> List[float]:
    """Skyline as a list of fractions (row / height) per column.

    A pixel counts as sky when it is blue-dominant and bright:
    B > R + 10 and brightness > 100. The profile is the first
    non-sky row in each column, normalised by image height, then
    lightly smoothed. Columns that are all sky return 1.0.
    Returns an empty list for an empty image.
    """
    if rgb.size == 0:
        return []
    brightness = rgb.max(axis=2)
    sky = (rgb[:, :, 2] > rgb[:, :, 0] + 10) & (brightness > 100)
    height, width = sky.shape
    profile = []
    for col in range(width):
        col_sky = sky[:, col]
        non_sky = np.where(~col_sky)[0]
        profile.append(float(non_sky[0] / height) if len(non_sky) else 1.0)
    # 5-point moving average, edges kept.
    smoothed = []
    for i, v in enumerate(profile):
        window = profile[max(0, i - 2): i + 3]
        smoothed.append(sum(window) / len(window))
    return smoothed


def resample_profile(profile: Sequence[float], n: int = 64) -> List[float]:
    """Linearly resample a profile to exactly n points."""
    if not profile:
        return [0.0] * n
    if len(profile) == 1:
        return [float(profile[0])] * n
    xs = np.linspace(0, len(profile) - 1, n)
    return [float(np.interp(x, range(len(profile)), profile)) for x in xs]


def profile_similarity(p1: Sequence[float], p2: Sequence[float],
                       max_shift: float = 0.15) -> dict:
    """Similarity between two skyline profiles, 0..1.

    Resamples both to 64 points, then tries vertical shifts in
    [-max_shift, +max_shift] and keeps the best. Score is
    1 - mean absolute difference at the best shift. A score above
    0.85 on real frames is a strong layout match; below 0.7 is not
    a match. The threshold is a filter, not a verdict.
    """
    a = np.array(resample_profile(p1), dtype=float)
    b = np.array(resample_profile(p2), dtype=float)
    best = {"score": 0.0, "shift": 0.0}
    for shift in np.linspace(-max_shift, max_shift, 13):
        diff = np.mean(np.abs(a - (b + shift)))
        score = max(0.0, 1.0 - diff)
        if score > best["score"]:
            best = {"score": float(score), "shift": float(shift)}
    return best


# ------------------------------------------------------------ colour bands

def colour_band_fractions(rgb: np.ndarray) -> Dict[str, float]:
    """Coarse colour-band fractions of a photo.

    Bands are simple RGB rules, not a model: sky blue, white/cream
    rock, orange/yellow stained rock, deep blue sea, green vegetation.
    Used to compare a photo against an atlas row's expected bands
    (e.g. white/cream + orange stain for Royal National Park,
    ochre + turquoise for the Algarve). Fractions sum to <= 1; the
    remainder is unclassified.
    """
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    total = rgb.shape[0] * rgb.shape[1]
    bright = rgb.max(axis=2)
    dark = rgb.min(axis=2)
    bands = {
        "sky_blue": ((b > r + 20) & (b > 120) & (bright > 120)),
        "white_cream": ((bright > 180) & ((bright - dark) < 40)),
        "orange_yellow": ((r > 150) & (g > 90) & (g < 180) & (b < 120)
                          & (r > b + 60)),
        "deep_blue_sea": ((b > 90) & (b > r + 30) & (g < 150)
                          & (bright < 180)),
        "green_vegetation": ((g > r + 10) & (g > 60) & (g > b)),
    }
    return {name: float(mask.sum() / total) for name, mask in bands.items()}


def band_match(photo_bands: Dict[str, float],
               expected: Dict[str, Tuple[float, float]]) -> dict:
    """Check photo band fractions against an atlas row's ranges.

    expected maps band -> (min_fraction, max_fraction). Returns the
    per-band pass/fail and an overall match fraction. A band outside
    its range is a mismatch, not a small penalty: it is listed.
    """
    results = {}
    passed = 0
    for band, (lo, hi) in expected.items():
        value = photo_bands.get(band, 0.0)
        ok = lo <= value <= hi
        results[band] = {"value": round(value, 3), "range": [lo, hi],
                         "match": bool(ok)}
        passed += 1 if ok else 0
    total = len(expected) or 1
    return {"bands": results, "matched": passed, "total": total,
            "match_fraction": passed / total}


# ------------------------------------------------- satellite footprint IoU

def footprint_iou(mask_a: np.ndarray, mask_b: np.ndarray) -> float:
    """IoU of two binary masks after aligning their centroids.

    Masks are boolean arrays (e.g. building + lawn + shoreline
    footprints from a satellite patch). Centroid alignment is a
    translation only, so this compares SHAPE, not absolute position:
    two identical shapes score 1.0 wherever they sit. Absolute
    position is checked separately by the segment bbox. Rotation is
    not corrected, so a rotated footprint scores low, as it should.
    Returns 0..1.
    """
    a = np.asarray(mask_a, dtype=bool)
    b = np.asarray(mask_b, dtype=bool)
    if a.shape != b.shape:
        raise ValueError("footprint masks must have the same shape")
    if not a.any() or not b.any():
        return 0.0

    def centroid(mask: np.ndarray) -> Tuple[float, float]:
        ys, xs = np.where(mask)
        return float(ys.mean()), float(xs.mean())

    ay, ax = centroid(a)
    by, bx = centroid(b)
    dy, dx = int(round(by - ay)), int(round(bx - ax))
    # NOTE: do NOT use np.roll here. Roll wraps pixels around the
    # image edge, so a disjoint footprint could score IoU 1.0 after
    # wrapping onto the other mask. Shift into a zero array instead.
    shifted = np.zeros_like(a)
    src_y0, src_y1 = max(0, -dy), min(a.shape[0], a.shape[0] - dy)
    dst_y0, dst_y1 = max(0, dy), min(a.shape[0], a.shape[0] + dy)
    src_x0, src_x1 = max(0, -dx), min(a.shape[1], a.shape[1] - dx)
    dst_x0, dst_x1 = max(0, dx), min(a.shape[1], a.shape[1] + dx)
    if src_y1 > src_y0 and src_x1 > src_x0:
        shifted[dst_y0:dst_y1, dst_x0:dst_x1] = a[src_y0:src_y1, src_x0:src_x1]
    inter = np.logical_and(shifted, b).sum()
    union = np.logical_or(shifted, b).sum()
    return float(inter / union) if union else 0.0


# ------------------------------------------------------------- the verdict

def verify(evidence: Dict[str, Optional[bool]]) -> dict:
    """Calibrated verification verdict from independent evidence.

    evidence maps evidence type -> True (agrees), False
    (contradicts), None (not available / not tested). Verified only
    when >= 2 independent types agree AND none contradict. A single
    agreeing type is a lead, never a verification. A contradiction
    in any type blocks verification outright.
    """
    agreeing = [t for t in EVIDENCE_TYPES if evidence.get(t) is True]
    contradicting = [t for t in EVIDENCE_TYPES if evidence.get(t) is False]
    tested = [t for t in EVIDENCE_TYPES if evidence.get(t) is not None]
    unknown_types = [t for t in EVIDENCE_TYPES if t not in evidence]
    if contradicting:
        verdict = "rejected"
        reason = ("Contradicted by: " + ", ".join(contradicting)
                  + ". A contradiction blocks verification.")
    elif len(agreeing) >= MIN_EVIDENCE_TYPES_FOR_VERIFIED:
        verdict = "verified"
        reason = (f"{len(agreeing)} independent evidence types agree: "
                  + ", ".join(agreeing) + ".")
    elif len(agreeing) == 1:
        verdict = "lead_only"
        reason = ("Only one evidence type agrees (" + agreeing[0]
                  + "). A single type is a lead, never a verification.")
    else:
        verdict = "unverified"
        reason = "No evidence type agrees yet."
    return {
        "verdict": verdict,
        "verified": verdict == "verified",
        "agreeing": agreeing,
        "contradicting": contradicting,
        "tested": tested,
        "untested": unknown_types,
        "reason": reason,
        "min_evidence_types": MIN_EVIDENCE_TYPES_FOR_VERIFIED,
    }
