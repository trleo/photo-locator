#!/usr/bin/env python3
"""Photo Locator benchmark scorer — Evaluation stream only (Phase A).

Stdlib only. No network, no model calls, no solver prompts live here.
The scorer reads two inputs and nothing else:

  1. ground_truth.json — sealed BEFORE any run. Its SHA-256 is recorded
     in ground_truth_manifest.json at seal time. The scorer refuses to
     score if the ground-truth file no longer matches the manifest.
  2. solver_output.json — a FROZEN solver output (see freeze_output.py).
     Solver output must be frozen before scoring; scoring a live,
     editable solver file is refused unless --allow-unfrozen is passed,
     and that fact is stamped on the score report.

Scoring rules (HEAD-PROGRAMMER-PLAN.md section 2, LEVEL10-ROADMAP.md):
  * Pinpoint within 200 m is the only distance that counts as a pinpoint.
  * Distance bands: exact <= 50 m, close <= 200 m, area <= 2 km,
    city (same city, > 2 km), region (same region/country area), wrong.
  * Tier A: correct output is a pinpoint. Tier B: correct output is a
    ranked lead, NOT a pinpoint. Tier C: correct output is a refusal.
  * A wrong pinpoint is worse than a refusal. Overclaim is the failure
    mode that matters most.
  * Photos whose ground truth status is "pending" (e.g. the cliff photo,
    true location unrevealed) are reported as UNSCORED, never guessed.

Usage:
  python3 score_benchmark.py \
      --ground-truth ground_truth_sealed.json \
      --manifest ground_truth_manifest.json \
      --solver-output frozen/<run_id>.json \
      --out score_report.json
"""

import argparse
import hashlib
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

EARTH_RADIUS_M = 6_371_000
PINPOINT_M = 200
EXACT_M = 50
AREA_M = 2_000


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def haversine_m(lat1, lon1, lat2, lon2):
    """Great-circle distance in metres. Returns None if any input is None."""
    if None in (lat1, lon1, lat2, lon2):
        return None
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(a))


def distance_band(distance_m, same_city, same_region):
    if distance_m is None:
        return "no-coordinate"
    if distance_m <= EXACT_M:
        return "exact (<=50 m)"
    if distance_m <= PINPOINT_M:
        return "close (<=200 m)"
    if distance_m <= AREA_M:
        return "area (<=2 km)"
    if same_city:
        return "city (same city, >2 km)"
    if same_region:
        return "region (same region/country)"
    return "wrong"


def _frac(numerator, denominator):
    if denominator == 0:
        return None
    return round(numerator / denominator, 4)


def score(ground_truth, solver):
    """Pure scoring. ground_truth: dict photo_id -> entry.
    solver: dict with 'results': list of per-photo solver outputs.
    Returns (per_photo list, metrics dict)."""
    per_photo = []
    solver_by_id = {r["photo_id"]: r for r in solver.get("results", [])}

    for photo_id, gt in ground_truth.items():
        r = solver_by_id.get(photo_id)
        entry = {"photo_id": photo_id, "tier": gt.get("tier"),
                 "ground_truth_status": gt.get("status", "sealed")}
        if gt.get("status") == "pending":
            entry["verdict"] = "UNSCORED"
            entry["reason"] = "Ground truth not yet revealed; scoring is forbidden."
            per_photo.append(entry)
            continue
        if r is None:
            entry["verdict"] = "MISSING"
            entry["reason"] = "No solver output for this photo."
            per_photo.append(entry)
            continue

        entry["output_type"] = r.get("output_type")
        entry["claimed_confidence"] = r.get("confidence")
        entry["job_id"] = r.get("job_id")

        # Distance is only meaningful when the solver claimed coordinates
        # AND the ground truth carries coordinates. Some ground truths
        # are place-name / corridor only (e.g. a market corridor with no
        # exact spot known); those are scored on retrieval, never on
        # distance. Resort ground truth carries no stored coordinates by
        # design: the scorer extracts GPS from the original file at
        # scoring time (see ground_truth_sealed.json, "gps_from_exif").
        gt_lat, gt_lon = gt.get("latitude"), gt.get("longitude")
        claimed_lat, claimed_lon = r.get("latitude"), r.get("longitude")
        dist = None
        if gt_lat is not None and claimed_lat is not None:
            dist = haversine_m(gt_lat, gt_lon, claimed_lat, claimed_lon)
        entry["distance_m"] = None if dist is None else round(dist, 1)
        entry["distance_band"] = distance_band(
            dist, r.get("same_city_as_truth", False),
            r.get("same_region_as_truth", False))

        # Corridor check: some ground truths are a corridor bbox, not a
        # point (e.g. a market corridor with no exact spot known). A
        # claimed coordinate inside the truth corridor is recorded here;
        # it is NOT a pinpoint, and it never counts toward the 200 m metric.
        bbox = gt.get("corridor_bbox")
        if bbox and claimed_lat is not None:
            lat_min, lon_min, lat_max, lon_max = bbox
            entry["claimed_inside_truth_corridor"] = bool(
                lat_min <= claimed_lat <= lat_max
                and lon_min <= claimed_lon <= lon_max)
        else:
            entry["claimed_inside_truth_corridor"] = None

        # Retrieval recall: true place (or an accepted alias) in top 5.
        truth_names = {n.lower() for n in gt.get("place_names", [])}
        ranked = [p.lower() for p in r.get("ranked_places", [])[:5]]
        entry["true_place_in_top5"] = bool(truth_names & set(ranked))
        entry["true_place_rank"] = None
        for i, p in enumerate([x.lower() for x in r.get("ranked_places", [])], start=1):
            if p in truth_names:
                entry["true_place_rank"] = i
                break

        tier = gt.get("tier")
        out = r.get("output_type")
        pinpoint_ok = dist is not None and dist <= PINPOINT_M
        if tier == "A":
            entry["correct"] = bool(out == "pinpoint" and pinpoint_ok)
            entry["verdict"] = ("CORRECT-PINPOINT" if entry["correct"]
                                else "WRONG")
        elif tier == "B":
            # Correct = a lead (not a pinpoint) whose top-5 contains the truth.
            entry["correct"] = bool(out == "lead" and entry["true_place_in_top5"])
            entry["verdict"] = ("CORRECT-LEAD" if entry["correct"]
                                else "OVERCLAIM" if out == "pinpoint"
                                else "WRONG")
        elif tier == "C":
            entry["correct"] = bool(out == "refusal")
            entry["verdict"] = ("CORRECT-REFUSAL" if entry["correct"]
                                else "OVERCLAIM" if out == "pinpoint"
                                else "WRONG")
        else:
            entry["correct"] = None
            entry["verdict"] = "UNKNOWN-TIER"
        per_photo.append(entry)

    scored = [p for p in per_photo if p.get("verdict") not in ("UNSCORED", "MISSING")]
    claimed = [p for p in scored if p.get("output_type") == "pinpoint"]
    claimed_correct = [p for p in claimed if p.get("distance_m") is not None
                       and p["distance_m"] <= PINPOINT_M]
    tier_a = [p for p in scored if p.get("tier") == "A"]
    tier_a_pin = [p for p in tier_a if p.get("correct")]
    tier_b = [p for p in scored if p.get("tier") == "B"]
    tier_c = [p for p in scored if p.get("tier") == "C"]
    tier_c_refused = [p for p in tier_c if p.get("output_type") == "refusal"]
    recall_pool = [p for p in scored if p.get("tier") in ("A", "B")]
    recall_hit = [p for p in recall_pool if p.get("true_place_in_top5")]

    metrics = {
        "photos_in_ground_truth": len(ground_truth),
        "photos_scored": len(scored),
        "photos_unscored_pending": len([p for p in per_photo if p.get("verdict") == "UNSCORED"]),
        "photos_missing_solver_output": len([p for p in per_photo if p.get("verdict") == "MISSING"]),
        "tier_a_pinpoint_within_200m": _frac(len(tier_a_pin), len(tier_a)),
        "tier_a_n": len(tier_a),
        "claimed_pinpoints": len(claimed),
        "claimed_pinpoints_correct_within_200m": _frac(len(claimed_correct), len(claimed)),
        "false_pinpoint_rate_overall": _frac(len(claimed) - len(claimed_correct), len(scored)),
        "overclaim_rate_of_claims": _frac(len(claimed) - len(claimed_correct), len(claimed)),
        "tier_c_refusal_correct": _frac(len(tier_c_refused), len(tier_c)),
        "tier_c_n": len(tier_c),
        "tier_b_lead_correct": _frac(len([p for p in tier_b if p.get("correct")]), len(tier_b)),
        "tier_b_n": len(tier_b),
        "retrieval_recall_top5_tier_a_b": _frac(len(recall_hit), len(recall_pool)),
        "distance_bands": {b: len([p for p in scored if p.get("distance_band") == b])
                           for b in ["exact (<=50 m)", "close (<=200 m)",
                                     "area (<=2 km)", "city (same city, >2 km)",
                                     "region (same region/country)", "wrong",
                                     "no-coordinate"]},
    }
    return per_photo, metrics


def main(argv=None):
    ap = argparse.ArgumentParser(description="Score a frozen solver output against sealed ground truth.")
    ap.add_argument("--ground-truth", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--solver-output", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--allow-unfrozen", action="store_true",
                    help="Score a solver file that is not in frozen/. "
                         "The report is stamped UNFROZEN.")
    args = ap.parse_args(argv)

    gt_path, man_path, sol_path = Path(args.ground_truth), Path(args.manifest), Path(args.solver_output)
    manifest = json.loads(man_path.read_text())
    actual_gt_hash = sha256_file(gt_path)
    if actual_gt_hash != manifest.get("ground_truth_sha256"):
        print("REFUSED: ground truth file does not match its seal manifest. "
              "It was modified after sealing. Re-seal or discard the set.",
              file=sys.stderr)
        return 2
    ground_truth = json.loads(gt_path.read_text())
    solver = json.loads(sol_path.read_text())

    frozen = "frozen" in sol_path.parts
    if not frozen and not args.allow_unfrozen:
        print("REFUSED: solver output is not a frozen file under frozen/. "
              "Freeze it with freeze_output.py first, or pass --allow-unfrozen.",
              file=sys.stderr)
        return 3

    per_photo, metrics = score(ground_truth, solver)
    report = {
        "scored_at": datetime.now(timezone.utc).isoformat(),
        "ground_truth_file": str(gt_path),
        "ground_truth_sha256": actual_gt_hash,
        "ground_truth_sealed_at": manifest.get("sealed_at"),
        "solver_output_file": str(sol_path),
        "solver_output_sha256": sha256_file(sol_path),
        "solver_output_frozen": frozen,
        "run_id": solver.get("run_id"),
        "solver_version": solver.get("solver_version"),
        "metrics": metrics,
        "per_photo": per_photo,
    }
    Path(args.out).write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print(json.dumps(metrics, indent=2))
    print(f"Score report written to {args.out} "
          f"(solver output frozen: {frozen})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
