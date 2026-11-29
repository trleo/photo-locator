"""Verification pipeline for Photo Locator v6.

Chain (plan section 4, steps 4-7, as re-decided 2026-11-29):
    GeoCLIP proposes candidates
      -> Mapillary gives reference frames near each candidate
      -> LightGlue (+ SuperPoint) matches the photo against a frame
      -> PoseLib verifies the homography / pose with inlier counts
      -> the gate decides; a pinpoint needs >= 2 independent
         evidence types.

This module is the decision logic only. It makes no network calls,
loads no model, and reads no credentials. The heavy stages are
injected as callables by the worker, so this module stays pure and
testable without torch, GeoCLIP, LightGlue, or PoseLib.

HARD RULES
----------
* GeoCLIP is a candidate generator only. A probability is not proof
  and never passes the gate on its own.
* A matcher pass is ONE evidence type, never a pinpoint on its own.
* A model 0-10 score is never an evidence type (satellite scoring
  was removed as an evidence step in the model-cost stream).
* The pipeline is NOT wired into the deep runner until at least one
  real photo/reference pair passes. That is the current state: the
  only real pair ever tried FAILS (see KNOWN_MARKET_PAIR_FAILURE),
  so the pipeline runs in AUDIT mode — it records the failure and
  the job falls back to a ranked lead, never a pinpoint.

Evidence types (independent kinds, not scores):
    marker_text         a legible atlas market / place marker in OCR
    geoclip_candidate   a GeoCLIP candidate (lead only, never proof)
    mapillary_composition a Mapillary frame whose composition matches
    geometric_match     LightGlue + PoseLib homography pass
    satellite_footprint satellite footprint alignment (building +
                        lawn + shoreline together)
    atlas_trade         atlas trade pattern matches the scene
    osm_geometry        OSM geometry (segment + feature combination)

Pass thresholds for the geometric stage (navigation stream):
    inliers >= 12, inlier ratio >= 0.25, valid (non-degenerate)
    model, mean reprojection error <= 3.0 px.
"""

# The only real photo/reference pair ever matched, 2026-11-29.
# Market photo vs the 2017 Mapillary Badamtoli frame (23.7087, 90.4044):
# LightGlue + SuperPoint found 16 matches, PoseLib homography gave
# 5 inliers, degenerate model, FAIL. LoFTR fallback: 86 matches,
# 14 inliers, ratio 0.163, also FAIL. The gap is coverage/viewpoint
# (frames barely overlap, 9 years apart), not the matcher.
KNOWN_MARKET_PAIR_FAILURE = {
    "photo": "market photo (Badamtoli, Dhaka)",
    "reference": "Mapillary Badamtoli frame 1108418296320245 (2017-06)",
    "matcher": "LightGlue + SuperPoint",
    "matches": 16,
    "inliers": 5,
    "total": 16,
    "inlier_ratio": 0.312,
    "reproj_px": 0.051,
    "valid_model": False,
    "pass": False,
    "note": ("5 inliers is below the 12-inlier rule and the model is "
             "degenerate; the 0.051 px reprojection error is meaningless "
             "on a degenerate model and is not quoted as accuracy."),
}

MIN_INLIERS = 12
MIN_INLIER_RATIO = 0.25
MAX_REPROJ_PX = 3.0
MIN_EVIDENCE_TYPES = 2

# Mapillary radius search limits (navigation stream, API docs).
MAPILLARY_MAX_RADIUS_M = 50
MAPILLARY_MAX_LIMIT = 100
MAPILLARY_BBOX_MAX_DEG = 0.01


def geometric_pass(inliers, total, reproj_px, valid_model):
    """Pure pass rule for the LightGlue + PoseLib stage."""
    ratio = inliers / max(total, 1)
    return bool(valid_model and inliers >= MIN_INLIERS
                and ratio >= MIN_INLIER_RATIO
                and reproj_px <= MAX_REPROJ_PX)


def radius_params(lat, lng, radius=50, limit=10):
    """Mapillary radius-search params, clamped to the API limits."""
    return {
        "lat": lat, "lng": lng,
        "radius": min(radius, MAPILLARY_MAX_RADIUS_M),
        "limit": min(limit, MAPILLARY_MAX_LIMIT),
    }


def plan_reference_frames(geoclip_candidates, per_candidate=5):
    """Plan Mapillary reference-frame searches for GeoCLIP candidates.

    Pure planning only: returns one radius search per candidate
    (max 50 m, the API limit). The worker performs the searches
    through the Mapillary connector client.
    """
    plans = []
    for cand in geoclip_candidates or []:
        lat, lon = cand.get("lat"), cand.get("lon")
        if lat is None or lon is None:
            continue
        plans.append({
            "candidate_rank": cand.get("rank"),
            "lat": lat, "lon": lon,
            "probability": cand.get("probability"),
            "mapillary": radius_params(lat, lon, limit=per_candidate),
            "note": "GeoCLIP candidate only; needs a second evidence type.",
        })
    return plans


def count_evidence_types(evidence):
    """evidence: dict of evidence-type name -> truthy when that type
    passed. Returns the sorted list of passing types."""
    return sorted(name for name, passed in (evidence or {}).items() if passed)


def gate_decision(evidence, marker=None):
    """The v6 pinpoint gate, in code, not in a model.

    Returns a dict with pass (bool), evidence_types, decision
    ('pinpoint' | 'ranked_lead' | 'refusal') and missing evidence.
    A pinpoint needs >= 2 independent evidence types AND a marker
    (a legible place marker, or a geometric match tied to a named
    candidate). Anything else is a ranked lead (Tier B) or a refusal
    (Tier C). A model score never counts.
    """
    types = count_evidence_types(evidence)
    has_marker = bool(marker)
    passed = len(types) >= MIN_EVIDENCE_TYPES and has_marker
    if passed:
        decision = "pinpoint"
        missing = []
    elif types:
        decision = "ranked_lead"
        missing = [
            "a second independent evidence type to confirm the lead",
        ]
        if not has_marker:
            missing.append(
                "a legible place marker, or a geometric match tied to a "
                "named candidate")
    else:
        decision = "refusal"
        missing = [
            "a legible place marker in the photo",
            "a reference-frame match (Mapillary) for a candidate",
            "a geometric match (LightGlue + PoseLib) for a candidate",
        ]
    return {
        "pass": passed,
        "evidence_types": types,
        "marker": marker,
        "decision": decision,
        "missing": missing,
        "min_evidence_types": MIN_EVIDENCE_TYPES,
    }


def audit_verification(geoclip_candidates=None, mapillary_images=None,
                       match_results=None):
    """Run the verification chain in AUDIT mode.

    This is the only mode the v6 backend ships with, because no real
    pair has passed yet. It assembles the evidence the stages did
    produce, applies the gate, and returns the additive
    ``verification`` dict for a deep job. It never returns a
    pinpoint on audit evidence alone, and it records the known
    market-pair failure so the next run does not re-learn it.

    Inputs are plain data (already fetched by the worker, or None):
      geoclip_candidates: ranked GeoCLIP candidates (or None)
      mapillary_images: summarised Mapillary images (or None)
      match_results: list of matcher verification dicts (or None)
    """
    evidence = {}
    stages = {
        "geoclip": {"status": "not_run", "candidates": 0},
        "mapillary": {"status": "not_run", "images": 0},
        "matcher": {"status": "not_run"},
        "poselib": {"status": "not_run"},
    }
    if geoclip_candidates:
        stages["geoclip"] = {
            "status": "ok", "candidates": len(geoclip_candidates),
            "note": "Candidate generator only; a probability is not proof.",
        }
        evidence["geoclip_candidate"] = True
    if mapillary_images:
        stages["mapillary"] = {
            "status": "ok", "images": len(mapillary_images),
            "note": "Reference frames found; composition not yet scored.",
        }
    else:
        stages["mapillary"] = {
            "status": "no_coverage",
            "note": "No Mapillary images in 50 m, or search not run.",
        }
    best_match = None
    if match_results:
        for result in match_results:
            verification = result.get("verification") or {}
            if verification.get("pass"):
                best_match = result
                break
        if best_match is None:
            best_match = match_results[0]
        stages["matcher"] = {
            "status": "failed" if not (best_match.get("verification") or {}).get("pass") else "ok",
            "matches": best_match.get("matches"),
            "verification": best_match.get("verification") or {},
        }
        stages["poselib"] = dict(stages["matcher"])
        if (best_match.get("verification") or {}).get("pass"):
            evidence["geometric_match"] = True
    gate = gate_decision(evidence)
    return {
        "wired": False,
        "mode": "audit",
        "reason": ("No real photo/reference pair has passed yet. The "
                   "market pair fails (16 matches, 5 inliers), so the "
                   "pipeline logs the failure and falls back to a "
                   "ranked lead, never a pinpoint."),
        "known_failure": KNOWN_MARKET_PAIR_FAILURE,
        "stages": stages,
        "evidence_types": gate["evidence_types"],
        "gate": gate,
    }
