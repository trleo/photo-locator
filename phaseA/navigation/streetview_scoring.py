"""Street View / Mapillary composition scoring for Photo Locator.

Implements the Phase 0 6-element composition score in code (plan
section 4 step 6, roadmap steal #1, gate report 2026-10-30).

The six elements, scored 1 point each per panorama:
  1. tall_white_tower   - tall white 10+ floor block with open balconies
  2. unfinished_shell   - unfinished bare concrete shell, centre background
  3. tarp_shack_row     - tarp shack row
  4. concrete_guardrail - grey concrete guardrail
  5. checkered_walkway  - checkered mustard/red tiled walkway
  6. lamp_pole_wires    - tall rusted lamp pole with sagging wires

Pass rule (plan): a candidate corridor passes only when its best
pano scores >= 3/6 AND beats the runner-up corridor by >= 2.
Anything else is not a pass, however suggestive it looks.

Capture date is recorded on every score. A pano from Apr 2013
cannot be treated the same as one from Nov 2025: buildings, walkway
and shacks change. Scores older than 5 years carry a stale warning;
they are not discarded, because an old pano is still evidence, but
a pass that rests only on a stale pano must be labelled as such.

This module scores observations. It does NOT fetch panoramas: that
needs a Street View / Mapillary API key and budget (see REPORT.md).
The caller supplies observations (from a human walk, or later from
an API-backed fetcher) and this module turns them into a verdict.
"""

from __future__ import annotations

from datetime import date
from typing import Dict, List, Optional, Sequence

ELEMENTS = (
    ("tall_white_tower", "Tall white 10+ floor block with open balconies"),
    ("unfinished_shell", "Unfinished bare concrete shell, centre background"),
    ("tarp_shack_row", "Tarp shack row"),
    ("concrete_guardrail", "Grey concrete guardrail"),
    ("checkered_walkway", "Checkered mustard/red tiled walkway"),
    ("lamp_pole_wires", "Tall rusted lamp pole with sagging wires"),
)

ELEMENT_IDS = tuple(eid for eid, _ in ELEMENTS)
PASS_MIN_SCORE = 3
PASS_MIN_MARGIN = 2
STALE_YEARS = 5

# Phase 0 recorded scores (gate report 2026-10-30, browser walk
# 3:24-3:27 PM Dhaka). Kept as regression data: no corridor passed.
PHASE0_RECORDED = [
    {"corridor": "Sadarghat-Babubazar Bridge (Badamtoli)",
     "pano_id": "_4f3mO8sVYMw-vjDP6EoDA",
     "location": "9 Becharam Deuri Rd, near Babubazar approach",
     "lat": 23.7162827, "lon": 90.3997667,
     "capture_date": "2013-04",
     "observations": {"lamp_pole_wires": True},
     "notes": "Narrow low-rise lane, not a wide truck-lane walkway."},
    {"corridor": "Karwan Bazar",
     "pano_id": None,
     "location": "main avenue",
     "lat": 23.7525, "lon": 90.3925,
     "capture_date": "2025-11",
     "observations": {"lamp_pole_wires": True},
     "notes": "Glass/commercial + metro viaduct, metal median, plain concrete sidewalk."},
    {"corridor": "Kamalapur / Komlapur ICD",
     "pano_id": "EnuFYKxiv5X4WY-7bcz3fg",
     "location": "22 Kabi Jashim Uddin Rd",
     "lat": 23.7305052, "lon": 90.4240792,
     "capture_date": "2025-11",
     "observations": {"lamp_pole_wires": True},
     "notes": "Mid-rise only, metal fence/gate, no truck lane."},
]


def parse_capture_date(value: Optional[str]) -> Optional[date]:
    """Parse 'YYYY-MM' or 'YYYY-MM-DD'; return None if unknown/bad."""
    if not value:
        return None
    try:
        parts = [int(p) for p in str(value).strip().split("-")]
        if len(parts) == 2:
            return date(parts[0], parts[1], 1)
        if len(parts) == 3:
            return date(parts[0], parts[1], parts[2])
    except (ValueError, TypeError):
        return None
    return None


def is_stale(capture: Optional[date], today: Optional[date] = None) -> bool:
    """True when the pano is older than STALE_YEARS."""
    if capture is None:
        return False  # unknown date is not stale, it is unknown
    today = today or date.today()
    age_days = (today - capture).days
    return age_days > STALE_YEARS * 365


def score_pano(pano_id: Optional[str], corridor: str,
               observations: Dict[str, Optional[bool]],
               capture_date: Optional[str] = None,
               lat: Optional[float] = None, lon: Optional[float] = None,
               source: str = "manual walk") -> dict:
    """Score one panorama on the six elements.

    observations maps element id -> True (present), False (absent),
    None (not visible / could not tell). Unknown elements are not
    counted as matches and are listed separately, so a 1/6 built on
    five unknowns is not hidden.
    """
    matched, missing, unknown = [], [], []
    for eid, _label in ELEMENTS:
        value = observations.get(eid)
        if value is True:
            matched.append(eid)
        elif value is False:
            missing.append(eid)
        else:
            unknown.append(eid)
    capture = parse_capture_date(capture_date)
    return {
        "pano_id": pano_id,
        "corridor": corridor,
        "source": source,
        "capture_date": capture_date,
        "capture_parsed": capture.isoformat() if capture else None,
        "stale": is_stale(capture),
        "lat": lat, "lon": lon,
        "score": len(matched),
        "max_score": len(ELEMENTS),
        "elements_matched": matched,
        "elements_missing": missing,
        "elements_unknown": unknown,
    }


def best_pano_per_corridor(pano_scores: Sequence[dict]) -> Dict[str, dict]:
    """Highest-scoring pano per corridor (ties: newest capture wins)."""
    best: Dict[str, dict] = {}
    for ps in pano_scores:
        corr = ps["corridor"]
        cur = best.get(corr)
        if cur is None or ps["score"] > cur["score"]:
            best[corr] = ps
        elif ps["score"] == cur["score"]:
            new_date = ps.get("capture_parsed") or ""
            old_date = cur.get("capture_parsed") or ""
            if new_date > old_date:
                best[corr] = ps
    return best


def evaluate_corridors(pano_scores: Sequence[dict]) -> dict:
    """Verdict across corridors.

    Pass requires the best corridor to score >= 3/6 AND beat the
    runner-up by >= 2. Returns the ranked list, the margin, and the
    verdict. A stale-only pass is flagged, not hidden.
    """
    best = best_pano_per_corridor(pano_scores)
    ranked = sorted(best.values(), key=lambda p: (-p["score"],
                                                  p.get("capture_parsed") or ""))
    if not ranked:
        return {"verdict": "no_panos", "pass": False, "ranked": [],
                "margin": None, "reason": "No panoramas were scored."}
    top = ranked[0]
    runner_up = ranked[1] if len(ranked) > 1 else None
    margin = top["score"] - (runner_up["score"] if runner_up else 0)
    passed = top["score"] >= PASS_MIN_SCORE and margin >= PASS_MIN_MARGIN
    reason_parts = []
    if top["score"] < PASS_MIN_SCORE:
        reason_parts.append(f"best pano is {top['score']}/6, below the {PASS_MIN_SCORE}/6 pass mark")
    if margin < PASS_MIN_MARGIN:
        reason_parts.append(f"margin over runner-up is {margin}, below the required {PASS_MIN_MARGIN}")
    if passed:
        reason_parts.append("pass mark and margin both met")
    if passed and top.get("stale"):
        reason_parts.append("WARNING: the passing pano is stale (capture older than 5 years); treat as a lead, not proof, until a newer frame confirms it")
    return {
        "verdict": "pass" if passed else "no_match",
        "pass": passed,
        "winner": top["corridor"] if passed else None,
        "winner_score": top["score"],
        "runner_up": runner_up["corridor"] if runner_up else None,
        "runner_up_score": runner_up["score"] if runner_up else None,
        "margin": margin,
        "reason": "; ".join(reason_parts),
        "ranked": [{"corridor": p["corridor"], "score": p["score"],
                    "pano_id": p.get("pano_id"),
                    "capture_date": p.get("capture_date"),
                    "stale": p.get("stale")} for p in ranked],
    }


def evaluate_phase0() -> dict:
    """Re-run the verdict on the recorded Phase 0 walk.

    Regression anchor: Phase 0 was NO match (all corridors 1/6).
    If this ever returns a pass, the data or the rule changed.
    """
    scores = [score_pano(r["pano_id"], r["corridor"], r["observations"],
                         capture_date=r["capture_date"],
                         lat=r["lat"], lon=r["lon"],
                         source="Phase 0 manual walk 2026-10-30")
              for r in PHASE0_RECORDED]
    return evaluate_corridors(scores)
