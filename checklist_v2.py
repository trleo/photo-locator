#!/usr/bin/env python3
"""Scene-type checklists and scene-type-generic missing evidence.

Perception stream, Phase A (Head Programmer Plan sections 4 steps 2-3,
8 Phase A). Pure functions only: no network, no model calls, no config,
no credentials. Stdlib only.

Fixes the two v5 flaws exposed by the cliff test photo (2026-10-30):
1. v5 build_forensic_checklist was market-focused and captured only
   1 point ("Clear blue sky...") for a coastal cliff photo. This module
   classifies the scene type first (market / coast / street / building /
   desert / forest / unknown) and then builds that type's checklist.
2. v5 evaluate_pinpoint_gate / build_missing_evidence worded missing
   evidence for a market ("market sign", "commodity crate") even for
   non-market photos. build_missing_evidence_v2 rewrites that wording
   per scene type; market wording is kept only for market scenes.

Shadow rule (plan section 4 step 3): shadow/sun math is REFUSED
unless a trusted capture date/time AND a clean side-on vertical
reference both exist. A screenshot UI clock or screenshot EXIF date
is never a trusted time. See shadow_assessment().
"""

from __future__ import annotations

import math
import re

# ---------------------------------------------------------------- scene types
SCENE_TYPES = ("market", "coast", "street", "building", "desert",
               "forest", "unknown")

# Priority order used only to break exact score ties, most specific
# first. A photo with both market and street words is a market scene
# on a street; a photo with both coast and street words is a coast
# scene reached by a road.
_TIE_PRIORITY = ("market", "coast", "street", "building", "desert",
                 "forest", "unknown")

_SCENE_KEYWORDS = {
    "market": [
        ("market", 3), ("bazar", 3), ("bazaar", 3), ("fruit", 2),
        ("auction", 3), ("porter", 2), ("stall", 2), ("vendor", 2),
        ("grapes", 2), ("vegetable", 2), ("fish market", 3),
        ("wholesale", 2), ("shack", 1), ("tarp", 1),
    ],
    "coast": [
        ("cliff", 3), ("ocean", 3), ("sea", 2), ("beach", 3),
        ("shore", 2), ("shoreline", 3), ("waves", 2), ("sandstone", 3),
        ("rock", 1), ("coast", 3), ("coastal", 3), ("headland", 3),
        ("bay", 2), ("tide", 2), ("surf", 2),
    ],
    "street": [
        ("street", 3), ("road", 2), ("intersection", 3), ("traffic", 2),
        ("sidewalk", 2), ("pavement", 2), ("crosswalk", 3),
        ("road marking", 3), ("junction", 2), ("avenue", 2),
    ],
    "building": [
        ("building", 2), ("tower", 2), ("facade", 3), ("apartment", 2),
        ("skyscraper", 3), ("cathedral", 3), ("mosque", 3), ("temple", 3),
        ("palace", 3), ("museum", 2), ("architecture", 2),
    ],
    "desert": [
        ("desert", 3), ("dune", 3), ("sand dune", 3), ("arid", 2),
        ("oasis", 3), ("cactus", 2),
    ],
    "forest": [
        ("forest", 3), ("jungle", 3), ("woodland", 3), ("canopy", 3),
        ("rainforest", 3), ("pine forest", 3), ("trees", 1),
    ],
}


def _has_bengali_script(text: str) -> bool:
    return any("\u0980" <= c <= "\u09ff" for c in (text or ""))


def classify_scene_type(description: str, ocr_text: str = "",
                        ensemble_text: str = "") -> dict:
    """Classify the scene type from text evidence. Deterministic.

    Returns {"scene_type", "scores", "matched", "reason"}.
    Scores are keyword weights; the winner is the highest score,
    ties broken by _TIE_PRIORITY. Score 0 everywhere -> "unknown".
    """
    combined = f"{description or ''}\n{ocr_text or ''}\n{ensemble_text or ''}"
    low = combined.lower()
    scores = {}
    matched = {}
    for scene_type, keywords in _SCENE_KEYWORDS.items():
        total = 0
        hits = []
        for word, weight in keywords:
            if word in low:
                total += weight
                hits.append(word)
        scores[scene_type] = total
        matched[scene_type] = hits
    best_score = max(scores.values())
    if best_score == 0:
        return {"scene_type": "unknown", "scores": scores,
                "matched": matched,
                "reason": "No scene-type keyword matched; scene type unknown."}
    winners = [t for t in _TIE_PRIORITY if scores.get(t, 0) == best_score]
    scene_type = winners[0]
    return {"scene_type": scene_type, "scores": scores,
            "matched": matched,
            "reason": (f"{scene_type} scored {best_score} "
                       f"({', '.join(matched[scene_type])}).")}


# ------------------------------------------------------------- checklist rules
# Each rule: point label, keywords that fire it, evidence text,
# category. A rule fires when any keyword appears in the combined
# lowercased text. Negative/absent-evidence rules fire on explicit
# "no ..." phrases, which the scene description must state.
def _rule(point, keywords, evidence, category="scene"):
    return {"point": point, "keywords": keywords, "evidence": evidence,
            "category": category}


_GENERIC_RULES = [
    _rule("Visible script/language is Bengali (Bangla)",
          ["bengali", "bangla", "\u09ab", "\u09ae"],
          "Bengali characters in OCR, or Bengali/Bangla named in the "
          "description. Hard constraint: country must be Bangladesh or "
          "India (Bengali-speaking region).",
          "language"),
    _rule("Clear blue sky, bright direct sunlight, shadows",
          ["clear blue sky", "bright", "sunlight", "sunny"],
          "Sky/light/shadows mentioned in the description.",
          "light"),
    _rule("EXCLUDED - phone screenshot UI (time, battery, likes, Follow, "
          "comment bar) is NOT scene evidence",
          ["follow", "add a comment", "screenshot", "like 109"],
          "Screenshot UI text in OCR. A hypothesis may not use UI "
          "elements to place the photo.",
          "excluded"),
]

_MARKET_RULES = [
    _rule("Fruit-market trade: market, auction, porters, fruit",
          ["market", "bazar", "bazaar", "fruit", "auction", "grapes"],
          "Market/fruit/auction mentioned in OCR or description.",
          "trade"),
    _rule("Large shipping containers / truck trailers in the foreground",
          ["container"], "Containers mentioned in the description.",
          "vehicles"),
    _rule("Tall white multi-storey residential building in the background",
          ["high-rise", "apartment", "multi-story", "multi-storey"],
          "High-rise/apartment mentioned in the description.", "building"),
    _rule("Makeshift shacks / tarp stalls along the path",
          ["shack", "tarp", "makeshift", "stall"],
          "Shack/tarp/makeshift mentioned in the description.", "building"),
    _rule("Tiled / checkered walkway between containers and stalls",
          ["walkway", "tiled", "checkered"],
          "Walkway/tiles mentioned in the description.", "road"),
    _rule("People: men walking, one porter carrying a box on his head",
          ["walking", "porter", "carrying", "men walking"],
          "People/activity mentioned in the description.", "people"),
    _rule("Clothing: lungi-style wrap / jersey / sandals, informal market "
          "labour, no uniform or PPE",
          ["lungi", "jersey", "sandals", "wrapped garment"],
          "Clothing mentioned in the description. South Asian informal "
          "labour cue, not city-specific.", "people"),
    _rule("Vehicles: road-level covered vans / truck trailers with "
          "hand-painted lettering, not stacked port boxes",
          ["truck", "trailer", "covered van", "hand-painted", "painted"],
          "Vehicle form mentioned in the description. Road market street, "
          "not a port terminal, unless cranes/stacks are also present.",
          "vehicles"),
    _rule("Road furniture: guardrail, lamp pole, sagging wires",
          ["guardrail", "lamp", "pole", "wires", "barrier"],
          "Street furniture mentioned in the description. Compare as a "
          "composition, not as single items.", "road"),
    _rule("Buildings: unfinished bare concrete shell beside finished towers",
          ["unfinished", "bare concrete", "concrete shell"],
          "Uneven, plot-by-plot completion mentioned in the description.",
          "building"),
    _rule("No water or shoreline visible - not a coastal scene unless explained",
          ["no water", "no visible body of water", "no shoreline"],
          "Description explicitly says no water/shoreline.", "absence"),
    _rule("No significant vegetation visible",
          ["no significant vegetation", "no vegetation"],
          "Description explicitly says no vegetation.", "absence"),
]

_COAST_RULES = [
    _rule("Cliff geology: rock layering / stratification",
          ["layered", "stratified", "strata", "banded", "layers"],
          "Visible horizontal rock layers / strata in the cliff. "
          "Compare layer thickness, spacing, and continuity against "
          "reference cliffs; do not rely on colour alone.", "geology"),
    _rule("Rock colour and staining",
          ["pale-yellow", "pale yellow", "orange", "cream", "white rock",
           "brownish-grey", "brownish", "sandstone", "stained", "yellow"],
          "Rock colour and weathering stain recorded. Colour alone never "
          "pinpoints; it must agree with geology and shoreline shape.",
          "geology"),
    _rule("Cliff height and form",
          ["cliff", "taller cliff", "steep", "headland", "promontory"],
          "Cliff height and profile (vertical face, stepped, sloping) "
          "mentioned. Measure against known viewpoints where possible.",
          "geology"),
    _rule("Shoreline shape and waves at the cliff base",
          ["waves", "shore", "shoreline", "waterline", "surf", "tide"],
          "Waves breaking at the cliff base and shoreline shape. "
          "A platform, cove, or straight cliff base is a discriminator.",
          "shoreline"),
    _rule("Ocean and horizon: open water, no other landmass",
          ["ocean", "sea", "deep blue", "horizon", "no other landmass"],
          "Open ocean to the horizon. Direction of the open water "
          "constrains facing, once a candidate coast is known.", "water"),
    _rule("Vegetation: low coastal shrubs / heath",
          ["shrubs", "heath", "low green", "coastal vegetation", "bush"],
          "Low coastal vegetation type and cover. Sandstone heath, "
          "dune grass, and scrub are different coastal signatures.",
          "vegetation"),
    _rule("No buildings, vehicles, signs, or text visible",
          ["no buildings", "no vehicles", "no signs", "no text"],
          "Description explicitly says no buildings/vehicles/signs. "
          "Absence of a marker is itself evidence: the photo cannot "
          "pinpoint on a sign that is not there.", "absence"),
    _rule("Sky and light: clear sky, cloud form, shadow direction",
          ["wispy clouds", "cloud", "short shadows"],
          "Sky and light recorded, but shadow/sun math is refused "
          "unless a trusted date/time and a clean vertical reference "
          "exist (see shadow_assessment).", "light"),
]

_STREET_RULES = [
    _rule("Road layout: street, intersection, or junction form",
          ["street", "road", "intersection", "junction", "avenue"],
          "Road form mentioned. Layout (grid, curve, junction type) "
          "is a discriminator.", "road"),
    _rule("Road markings, signs, and driving side",
          ["road marking", "crosswalk", "traffic light", "sign",
           "left-hand", "right-hand", "driving"],
          "Markings and signs mentioned. Driving side and marking "
          "style constrain country/region.", "road"),
    _rule("Road furniture: lamp posts, guardrails, wires, barriers",
          ["lamp", "guardrail", "pole", "wires", "barrier", "bollard"],
          "Street furniture mentioned. Compare as a composition.",
          "road"),
    _rule("Vehicles: type, style, and plates",
          ["car", "bus", "truck", "motorbike", "vehicle", "plate"],
          "Vehicle types mentioned. Vehicle style and plate form "
          "constrain country and era.", "vehicles"),
    _rule("Buildings fronting the street",
          ["building", "shop", "storefront", "facade", "apartment"],
          "Street frontage mentioned.", "building"),
    _rule("People and clothing on the street",
          ["walking", "people", "pedestrian", "lungi", "jersey"],
          "People/activity mentioned.", "people"),
]

_BUILDING_RULES = [
    _rule("Architecture: style, material, and facade",
          ["building", "facade", "architecture", "brick", "concrete",
           "glass", "stone"],
          "Building material and facade mentioned.", "building"),
    _rule("Building height and form",
          ["tower", "storey", "story", "floors", "high-rise",
           "multi-storey", "multi-story"],
          "Height/floor count mentioned.", "building"),
    _rule("Entrance, signage, and name on the building",
          ["entrance", "sign", "name", "plaque"],
          "Signage mentioned. A legible name is a place marker; "
          "a generic sign is not.", "marker"),
    _rule("Surroundings: street, square, or garden around the building",
          ["street", "square", "garden", "plaza", "courtyard"],
          "Setting mentioned.", "setting"),
]

_DESERT_RULES = [
    _rule("Sand and dune form",
          ["desert", "dune", "sand", "arid"],
          "Sand/dune form mentioned.", "geology"),
    _rule("Rock and outcrop form",
          ["rock", "outcrop", "mesa", "canyon"],
          "Rock form mentioned.", "geology"),
    _rule("Vegetation: sparse, cactus, or none",
          ["cactus", "sparse", "no vegetation", "dry grass"],
          "Vegetation state mentioned.", "vegetation"),
    _rule("Tracks, vehicles, or structures in the desert",
          ["track", "vehicle", "road", "building"],
          "Human traces mentioned; their absence is also evidence.",
          "absence"),
]

_FOREST_RULES = [
    _rule("Canopy and tree form",
          ["forest", "jungle", "canopy", "trees", "woodland"],
          "Canopy/tree form mentioned.", "vegetation"),
    _rule("Undergrowth and ground cover",
          ["undergrowth", "fern", "moss", "leaf litter", "ground"],
          "Ground layer mentioned.", "vegetation"),
    _rule("Path, clearing, or water in the forest",
          ["path", "trail", "clearing", "stream", "river"],
          "Path or water mentioned; a named trail is a marker.",
          "setting"),
    _rule("Light through the canopy",
          ["sunlight", "dappled", "shade", "bright"],
          "Light mentioned.", "light"),
]

_RULES_BY_TYPE = {
    "market": _MARKET_RULES,
    "coast": _COAST_RULES,
    "street": _STREET_RULES,
    "building": _BUILDING_RULES,
    "desert": _DESERT_RULES,
    "forest": _FOREST_RULES,
    "unknown": [],
}


def build_checklist_v2(description: str, ocr_text: str = "",
                       ensemble_text: str = "") -> dict:
    """Build a scene-type checklist. Returns {"scene_type", "items",
    "classification"}. Items are {"point", "evidence", "scene_type",
    "category"}. Generic rules (Bengali script, sky/light, screenshot
    UI exclusion) are checked for every scene type; the scene type's
    own rules are checked on top. Unknown type falls back to one
    item: the scene description as a whole.
    """
    classification = classify_scene_type(description, ocr_text,
                                         ensemble_text)
    scene_type = classification["scene_type"]
    combined = f"{description or ''}\n{ocr_text or ''}\n{ensemble_text or ''}"
    low = combined.lower()
    items = []

    def _add(rule):
        items.append({"point": rule["point"], "evidence": rule["evidence"],
                      "scene_type": scene_type,
                      "category": rule["category"]})

    # Bengali script is checked on the raw text, not keywords, so a
    # Bengali OCR line fires even when the word "Bengali" is absent.
    if _has_bengali_script(combined):
        _add({"point": "Visible script/language is Bengali (Bangla)",
              "evidence": "Bengali characters in OCR, or Bengali/Bangla "
                          "named in the description. Hard constraint: "
                          "country must be Bangladesh or India "
                          "(Bengali-speaking region).",
              "category": "language"})
    for rule in _GENERIC_RULES:
        if rule["category"] == "language":
            continue  # handled above, with the script check
        if any(k in low for k in rule["keywords"]):
            _add(rule)
    for rule in _RULES_BY_TYPE.get(scene_type, []):
        if any(k in low for k in rule["keywords"]):
            _add(rule)
    if not items:
        items.append({"point": "Scene description as a whole",
                      "evidence": (description or "")[:300],
                      "scene_type": scene_type, "category": "scene"})
    return {"scene_type": scene_type, "items": items,
            "classification": classification}


# Backwards-compatible name for the merge into deep.py.
build_forensic_checklist_v2 = build_checklist_v2


# ------------------------------------------------------- missing evidence v2
# v5 gate wording (market) and its generic replacement, per scene type.
# The market column is kept verbatim for market scenes only.
_NO_MARKER_MARKET = ("a legible market-specific sign, street name, or "
                     "market name in the photo (generic 'Fruit Market' "
                     "does not count)")
_NO_MARKER_GENERIC = ("a legible place-specific sign, street name, or "
                      "named landmark in the photo (a generic label "
                      "such as 'Fruit Market' does not count)")
_NO_MARKER_COAST = ("a legible sign, place name, or named coastal "
                    "feature (headland, bay, beach, or rock formation) "
                    "in the photo")

_STREETVIEW_MARKET = ("a street-view / Mapillary composition match for "
                      "the candidate road")
_STREETVIEW_COAST = ("a street-view / Mapillary composition match for "
                     "the candidate coastline or viewpoint")
_STREETVIEW_GENERIC = ("a street-view / Mapillary composition match for "
                       "the candidate place")

_SECOND_FRAME_MARKET = ("a second frame or original video frame showing "
                        "a commodity crate, price board, or sign")
_SECOND_FRAME_COAST = ("a second frame or original video frame showing "
                       "the same cliff, shoreline, or landmark from "
                       "another angle")
_SECOND_FRAME_GENERIC = ("a second frame or original video frame showing "
                         "the same distinctive feature from another angle")

# Scene-specific extra items appended when the gate fails with no marker.
_EXTRA_BY_TYPE = {
    "coast": ["a named coastal feature (headland, bay, beach, or rock "
              "formation) that matches the cliff profile and shoreline"],
    "market": ["a commodity, price board, or auction detail that "
               "separates this market from the neighbouring markets "
               "on the same road"],
    "street": ["a street name, house number, or distinctive building "
               "that separates this street from nearby streets"],
    "building": ["a legible building name, plaque, or address that "
                 "separates this building from similar buildings"],
    "desert": ["a named dune field, outcrop, or track that matches "
               "the sand and rock form"],
    "forest": ["a named trail, clearing, or stream that matches the "
               "canopy and ground cover"],
    "unknown": [],
}


def _rewrite_missing_item(item: str, scene_type: str) -> str:
    """Rewrite one v5 gate missing item into scene-type language."""
    text = item or ""
    low = text.lower()
    if scene_type == "market":
        return text
    if "market-specific sign" in low or "market name in the photo" in low:
        return _NO_MARKER_COAST if scene_type == "coast" else _NO_MARKER_GENERIC
    if "street-view" in low and "candidate road" in low:
        return (_STREETVIEW_COAST if scene_type == "coast"
                else _STREETVIEW_GENERIC)
    if "commodity crate" in low or "price board" in low:
        return (_SECOND_FRAME_COAST if scene_type == "coast"
                else _SECOND_FRAME_GENERIC)
    if "trade-pattern match" in low:
        return ("evidence that the candidate's distinctive features "
                "match the scene (its trade, geology, or layout)")
    if "street-view match is needed instead" in low:
        return ("a street-view / Mapillary composition match is needed "
                "instead of the contradicting satellite score")
    return text


def build_missing_evidence_v2(gate: dict, hypotheses: list,
                              scene_type: str = "unknown",
                              description: str = "",
                              ocr_text: str = "") -> list:
    """Missing-evidence list for a failed gate, in scene-type language.

    scene_type should come from classify_scene_type / build_checklist_v2.
    If it is not supplied, it is inferred from description + OCR text.
    Market wording survives only when scene_type is "market".
    """
    if (gate or {}).get("pass"):
        return []
    if not scene_type or scene_type == "unknown":
        inferred = classify_scene_type(description, ocr_text)
        if inferred["scene_type"] != "unknown":
            scene_type = inferred["scene_type"]
    missing = [_rewrite_missing_item(m, scene_type)
               for m in (gate or {}).get("missing") or []]
    # Deduplicate, preserving order.
    seen = set()
    deduped = []
    for m in missing:
        if m not in seen:
            seen.add(m)
            deduped.append(m)
    missing = deduped
    if hypotheses and not missing:
        missing.append("a candidate-specific marker separating the top "
                       "candidates")
    # Scene-specific extra, only on a no-marker failure (the gate's
    # hardest case), and only if not already covered.
    if (gate or {}).get("marker") is None:
        for extra in _EXTRA_BY_TYPE.get(scene_type, []):
            if extra not in missing:
                missing.append(extra)
    return missing


# ------------------------------------------------------------- shadow refusal
# Plan section 4 step 3 and the pro-methods shadow research:
# tan(altitude) = height / shadow_length. The ratio only means
# something when the date/time is trusted AND the vertical reference
# is a clean side-on object with a fully visible shadow. A screenshot
# UI clock and a screenshot EXIF date are NOT a trusted time.
def shadow_assessment(trusted_capture_datetime: bool,
                      vertical_reference: str,
                      shadow_fully_visible: bool,
                      is_screenshot: bool = False) -> dict:
    """Decide whether shadow/sun math may run. Returns
    {"allowed", "reason"}. vertical_reference is one of
    "clean_side_on", "partial", "none".
    """
    if is_screenshot:
        return {"allowed": False,
                "reason": "Refused: this is a phone screenshot. Its UI "
                          "clock and its file date are not the scene's "
                          "capture time, so shadow math cannot run."}
    if not trusted_capture_datetime:
        return {"allowed": False,
                "reason": "Refused: no trusted capture date/time. "
                          "Shadow math needs a real capture time; "
                          "without it, location and time cannot both "
                          "be solved from one shadow."}
    if vertical_reference != "clean_side_on":
        return {"allowed": False,
                "reason": ("Refused: no clean side-on vertical reference "
                           f"(got '{vertical_reference}'). Shadow math "
                           "needs a vertical object seen side-on with a "
                           "fully visible shadow.")}
    if not shadow_fully_visible:
        return {"allowed": False,
                "reason": "Refused: the shadow is not fully visible, so "
                          "its length cannot be measured."}
    return {"allowed": True,
            "reason": "Allowed: trusted capture time and a clean side-on "
                      "vertical reference with a fully visible shadow."}


def sun_altitude_degrees(height: float, shadow_length: float) -> float:
    """Sun altitude from a measured vertical and its shadow.

    Pure geometry: tan(altitude) = height / shadow_length.
    Call only after shadow_assessment() allows it.
    """
    if shadow_length <= 0 or height <= 0:
        raise ValueError("height and shadow_length must both be positive")
    return math.degrees(math.atan(height / shadow_length))
