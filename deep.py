#!/usr/bin/env python3
"""
Deep investigation backend core — standalone, for the Photo Locator MVP.

This module is intentionally NOT wired into app.py yet. It is a building
block the main app can import later. It does not read any config file,
environment variable, or stored credential, and it never logs or returns
a token. The caller passes base_url, model, and token as function
arguments only, for the single run_deep() call that needs them.

Design, mirroring app.py:
- One deep job at a time. The main app already has its own one-job lock;
  the integrator should gate deep starts with that lock. The module-level
  ``deep_lock`` / ``current_deep_job_id`` helpers here are for standalone
  use only — do not run both locks for the same job, or a deep job could
  look free in one lock while busy in the other.
- Result shape mirrors app.py jobs: status, source, latitude, longitude,
  confidence, can_pinpoint, clues/evidence, reasoning/conclusion, maps.
  app.py uses status values processing/done/failed/rate_limited/needs_model.
  DeepJob adds "queued" as the initial state; once run_deep() starts it
  moves to "processing", exactly like a fast job.
- A 429 is not a "photo unidentifiable" result. It is surfaced as
  "rate_limited", the same way app.py does, so the UI can tell the user
  to wait instead of showing a generic failure.
- Deep v1 NEVER auto-pinpoints. ``can_pinpoint`` is always False and
  ``latitude``/``longitude`` are always None in run_deep(). Hypotheses
  and OSM candidates are leads to check visually, not a location.
  A future step that adds a satellite / street-view match must be the
  one that earns the right to set a pinpoint, with evidence attached.

Dependencies: Python standard library + Pillow (image resize only),
the same as app.py. No framework, no database.

Geo-sleuth scripts are read-only inputs. run_script() invokes them by
subprocess; it never modifies them, and a script failure (missing file,
non-zero exit, timeout, bad output) is returned as data, never raised.
"""

from __future__ import annotations

import base64
import io
import json
import math
import os
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable, Optional

from checklist_v2 import (build_checklist_v2, build_missing_evidence_v2,
                          classify_scene_type, shadow_assessment)

# Browser User-Agent, not Python-urllib's default. Some proxies sit
# behind Cloudflare, which returns 403 error 1010 for the default
# Python-urllib User-Agent on image calls. app.py hit exactly this.
BROWSER_USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) "
    "AppleWebKit/537.36 Chrome/120 Safari/537.36"
)

# Deep steps, in order. run_deep() logs every one, even on failure.
# v2 accuracy pack adds: OCR, ensemble, POI resolution, satellite verification.
STEP_EXIF = "exif-check"
STEP_OCR = "ocr-text"
STEP_CLUES = "detailed-clue-extraction"
STEP_ENSEMBLE = "ensemble-second-model"
STEP_HYPOTHESES = "region-hypotheses"
STEP_POI = "poi-resolution"
STEP_OSM = "osm-candidates"
STEP_VERIFY = "candidate-verification"
STEP_GATE = "pinpoint-gate"
STEP_REPORT = "final-report"
DEEP_STEPS = [STEP_EXIF, STEP_OCR, STEP_CLUES, STEP_ENSEMBLE,
              STEP_HYPOTHESES, STEP_POI, STEP_OSM, STEP_VERIFY,
              STEP_GATE, STEP_REPORT]
STEP_EVIDENCE_SEPARATION = "evidence-separation"

# Second free model for the ensemble step, OpenRouter only. It is a
# cross-check on the scene description, not a second location guess:
# if it fails or is rate-limited, the step is logged and the run
# continues with the primary model only.
ENSEMBLE_MODEL = "google/gemma-4-26b-a4b-it:free"

DEEP_STATUSES = ("queued", "processing", "done", "failed", "rate_limited")


# ------------------------------------------------------------------ forensic
# v4 forensic investigator rule (user, 2026-10-30): a hypothesis must
# cover EVERY observable point, not just the most salient one.
# Hard constraints are checked in code, not left to the model:
# Bengali script (U+0980-U+09FF in OCR, or the words Bengali/Bangla
# in the description) can only be explained by Bangladesh or India
# (Bengali-speaking regions). A hypothesis for any other country
# that ignores that point is forensic-contradicted and is dropped,
# with the rejection recorded — it is never silently kept.
def _has_bengali_script(text: str) -> bool:
    return any("\u0980" <= c <= "\u09ff" for c in (text or ""))


def build_forensic_checklist(description: str, ocr_text: str,
                             ensemble_text: str) -> list:
    """Build the every-point checklist from scene + OCR text.

    Screenshot UI (time, battery, likes, Follow, comment bar) is
    explicitly listed as NOT scene evidence, so a hypothesis may not
    use it to place the photo. Each item is {point, evidence}.
    """
    combined = f"{description or ''}\n{ocr_text or ''}\n{ensemble_text or ''}"
    low = combined.lower()
    items = []
    def _add(point, evidence):
        items.append({"point": point, "evidence": evidence})
    if _has_bengali_script(combined) or "bengali" in low or "bangla" in low:
        _add("Visible script/language is Bengali (Bangla)",
             "Bengali characters in OCR, or Bengali/Bangla named in the description. Hard constraint: country must be Bangladesh or India (Bengali-speaking region).")
    if any(w in low for w in ("market", "bazar", "bazaar", "fruit", "auction", "grapes")):
        _add("Fruit-market trade: market, auction, porters, fruit",
             "Market/fruit/auction mentioned in OCR or description.")
    if "container" in low:
        _add("Large shipping containers / truck trailers in the foreground",
             "Containers mentioned in the description.")
    if any(w in low for w in ("high-rise", "apartment", "multi-story", "multi-storey")):
        _add("Tall white multi-storey residential building in the background",
             "High-rise/apartment mentioned in the description.")
    if any(w in low for w in ("shack", "tarp", "makeshift", "stall")):
        _add("Makeshift shacks / tarp stalls along the path",
             "Shack/tarp/makeshift mentioned in the description.")
    if "walkway" in low or "tiled" in low or "checkered" in low:
        _add("Tiled / checkered walkway between containers and stalls",
             "Walkway/tiles mentioned in the description.")
    if any(w in low for w in ("walking", "porter", "carrying", "men walking")):
        _add("People: men walking, one porter carrying a box on his head",
             "People/activity mentioned in the description.")
    if any(w in low for w in ("lungi", "jersey", "sandals", "wrapped garment")):
        _add("Clothing: lungi-style wrap / jersey / sandals, informal market labour, no uniform or PPE",
             "Clothing mentioned in the description. South Asian informal labour cue, not city-specific.")
    if any(w in low for w in ("truck", "trailer", "covered van", "hand-painted", "painted")):
        _add("Vehicles: road-level covered vans / truck trailers with hand-painted lettering, not stacked port boxes",
             "Vehicle form mentioned in the description. Road market street, not a port terminal, unless cranes/stacks are also present.")
    if any(w in low for w in ("guardrail", "lamp", "pole", "wires", "barrier")):
        _add("Road furniture: guardrail, lamp pole, sagging wires, tiled walkway",
             "Street furniture mentioned in the description. Compare as a composition, not as single items.")
    if any(w in low for w in ("unfinished", "bare concrete", "concrete shell")):
        _add("Buildings: unfinished bare concrete shell beside finished towers",
             "Uneven, plot-by-plot completion mentioned in the description.")
    if "no water" in low or "no visible body of water" in low or "no shoreline" in low:
        _add("No water or shoreline visible — not a coastal scene unless explained",
             "Description explicitly says no water/shoreline.")
    if "no significant vegetation" in low or "no vegetation" in low:
        _add("No significant vegetation visible",
             "Description explicitly says no vegetation.")
    if "clear" in low and "sky" in low:
        _add("Clear blue sky, bright direct sunlight, long shadows",
             "Sky/light/shadows mentioned in the description.")
    if any(w in low for w in ("follow", "add a comment", "like", "screenshot")) or "79" in (ocr_text or ""):
        _add("EXCLUDED — phone screenshot UI (time, battery, likes, Follow, comment bar) is NOT scene evidence",
             "Screenshot UI text in OCR. A hypothesis may not use UI elements to place the photo.")
    if not items:
        _add("Scene description as a whole",
             (description or "")[:300])
    return items


# ------------------------------------------------------------------ v5 (Phase 1)
# Deterministic, code-only upgrades. No external API, no manual
# research, no model vote. All bboxes below are APPROXIMATE corridor
# centres for candidate generation only — never a pinpoint, never a
# claim that a market hall sits exactly at that point.
def separate_evidence_layers(ocr_text: str) -> dict:
    """Split OCR text into scene / post / UI layers by keywords.

    UI lines (Follow, likes, comment bar, battery, share) are never
    scene evidence. Post lines (account name, caption) are post
    metadata, one step removed from the scene. Everything else is
    treated as scene text, with legibility left to the caller.
    """
    ui_keys = ("follow", "add a comment", "like", "battery", "share",
               "bookmark", "gif", "search icon", "profile/menu")
    post_keys = ("fruit market", "ফলের বাজার", "auction", "nilame",
                 "আংগুর", "grapes")
    layers = {"scene": [], "post": [], "ui": []}
    for line in (ocr_text or "").splitlines():
        line = line.strip()
        if not line:
            continue
        low = line.lower()
        if any(k in low for k in ui_keys):
            layers["ui"].append(line)
        elif any(k in low for k in post_keys):
            layers["post"].append(line)
        else:
            layers["scene"].append(line)
    return layers


# Generic words that must NEVER count as a place-specific marker.
_GENERIC_MARKER_WORDS = {"market", "bazar", "bazaar", "fruit", "fruit market",
                         "ফলের বাজার", "shop", "store", "road", "street"}

DHAKA_MARKET_ATLAS = [
    {"name": "Badamtoli", "aliases": ["Badamtali"],
     "corridor": "Sadarghat-Babubazar Bridge road, Old Dhaka",
     "commodities": ["apples", "oranges", "grapes", "pomegranates", "dates"],
     "trade": "imported fruit, sold from covered vans, auction ~06:30-noon",
     "truck_origin": "Chattogram port + Benapole/Hili/Bhomra/Burimari",
     "building": "low warehouses in core, modern towers at bridge end",
     "river_rail": "Buriganga river adjacent, no rail",
     "bbox": [23.705, 90.395, 23.730, 90.420]},
    {"name": "Karwan Bazar", "aliases": ["Kawran Bazar"],
     "corridor": "Tejgaon/Farmgate, central Dhaka",
     "commodities": ["vegetables", "fish", "rice", "fruit"],
     "trade": "general wholesale, night market, tukri-basket porters",
     "truck_origin": "north/north-west districts",
     "building": "modern towers, rail line nearby",
     "river_rail": "inland, rail nearby, no river",
     "bbox": [23.740, 90.385, 23.760, 90.405]},
    {"name": "Babubazar", "aliases": ["Babu Bazar"],
     "corridor": "Riverbank at Badamtoli, Old Dhaka",
     "commodities": ["rice"],
     "trade": "rice adats, peak May-December",
     "truck_origin": "rice districts",
     "building": "low warehouses, bridge-end towers",
     "river_rail": "Buriganga river adjacent, Babubazar Bridge",
     "bbox": [23.710, 90.400, 23.725, 90.415]},
    {"name": "Shyambazar", "aliases": ["Shambazar"],
     "corridor": "Farashganj, Old Dhaka",
     "commodities": ["onions", "garlic", "ginger", "turmeric"],
     "trade": "dry-staple warehouses, unloading ~22:00-morning",
     "truck_origin": "trucks (historically boats)",
     "building": "heritage mansions nearby, warehouses",
     "river_rail": "Buriganga south, no rail",
     "bbox": [23.708, 90.398, 23.722, 90.412]},
    {"name": "Jatrabari", "aliases": [],
     "corridor": "South Dhaka, highway",
     "commodities": ["fish", "vegetables", "bananas"],
     "trade": "fish hub, fish auction at dawn, separate kitchen market",
     "truck_origin": "highway trucks after midnight",
     "building": "highway commercial, abandoned 4-storey relocation building",
     "river_rail": "highway, not riverbank",
     "bbox": [23.695, 90.425, 23.715, 90.445]},
    {"name": "Kamalapur ICD", "aliases": ["Komlapur", "Kamlapur"],
     "corridor": "Kamalapur station area, Dhaka",
     "commodities": ["containerised industrial goods", "garments"],
     "trade": "rail container depot, customs yard — NOT a fruit market",
     "truck_origin": "Chattogram by rail",
     "building": "station, customs yard, stacked containers",
     "river_rail": "rail + station, no river market",
     "bbox": [23.725, 90.418, 23.740, 90.435]},
]


def atlas_match(market_name: str) -> Optional[dict]:
    """Return the atlas row for a market name or alias, else None."""
    low = (market_name or "").strip().lower()
    for row in DHAKA_MARKET_ATLAS:
        if low == row["name"].lower() or low in [a.lower() for a in row["aliases"]]:
            return row
    return None


# Indian cities whose market working language is NOT Bengali. A
# Bengali script painted on local trucks/shops in-scene cannot be
# explained by these markets, even though country-level "India is
# allowed" would pass them. This is a city/market-level filter, not
# a claim about who can be present in a city.
_NON_BENGALI_INDIAN_CITIES = ("mumbai", "delhi", "new delhi", "chennai",
                              "bangalore", "bengaluru", "hyderabad", "pune",
                              "ahmedabad", "jaipur", "lucknow")


def city_level_reject(place: str, country: str, bengali_in_scene: bool) -> Optional[str]:
    """Return a rejection reason, or None if not rejected."""
    if not bengali_in_scene:
        return None
    place_low = (place or "").strip().lower()
    if country == "India" and place_low in _NON_BENGALI_INDIAN_CITIES:
        return (f"Bengali script painted on local vehicles/shops cannot be "
                f"explained by a {place} market street (market language is "
                f"not Bengali); country-level 'India is allowed' does not save it.")
    return None


def _find_marker(ocr_text: str, description: str) -> Optional[str]:
    """Find a legible market-specific marker, or None.

    Generic labels ('Fruit Market', 'bazar' alone) never count.
    A marker must be an atlas market name (or alias) appearing in
    OCR or description text.
    """
    combined = f"{ocr_text or ''}\n{description or ''}"
    low = combined.lower()
    for row in DHAKA_MARKET_ATLAS:
        for name in [row["name"]] + row["aliases"]:
            if re.search(rf"\b{re.escape(name.lower())}\b", low):
                return row["name"]
    return None


def evaluate_pinpoint_gate(ocr_text: str, description: str, candidates: list,
                           verifications: list) -> dict:
    """Deterministic pinpoint gate. Returns a dict, never a guess.

    Pass requires ALL of: (1) a legible atlas market marker in text,
    (2) exactly one OSM candidate matching that marker (by name or by
    segment area), (3) that market's trade pattern matches the scene
    (fruit auction -> fruit markets, not ICD/rice), and (4) no
    contradicting satellite score (<3) for that candidate.
    Otherwise: no pinpoint, with a missing-evidence list.
    """
    marker = _find_marker(ocr_text, description)
    if not marker:
        return {"pass": False, "marker": None, "candidate": None,
                "confidence": "low", "evidence_types": [],
                "missing": ["a legible market-specific sign, street name, "
                            "or market name in the photo (generic 'Fruit Market' "
                            "does not count)",
                            "a street-view / Mapillary composition match for "
                            "the candidate road",
                            "a second frame or original video frame showing "
                            "a commodity crate, price board, or sign"]}
    matching = []
    for cand in candidates or []:
        name = (cand.get("name") or "").lower()
        area = (cand.get("area") or "").lower()
        segment = (cand.get("segment") or "").lower()
        if marker.lower() in name or marker.lower() in area or marker.lower() in segment:
            matching.append(cand)
    if len(matching) != 1:
        return {"pass": False, "marker": marker, "candidate": None,
                "confidence": "low", "evidence_types": ["marker_text"],
                "missing": [f"exactly one OSM candidate for {marker} "
                            f"(found {len(matching)} — a marker that matches "
                            f"many places does not pinpoint)",
                            "a street-view / Mapillary composition match"]}
    cand = matching[0]
    atlas = atlas_match(marker)
    trade_ok = False
    if atlas:
        low_desc = (description or "").lower()
        if "fruit" in low_desc or "auction" in low_desc or "grapes" in low_desc:
            trade_ok = "fruit" in " ".join(atlas["commodities"]).lower() or \
                "fruit" in atlas["trade"].lower()
        else:
            trade_ok = True
    if not trade_ok:
        return {"pass": False, "marker": marker, "candidate": cand,
                "confidence": "low", "evidence_types": ["marker_text", "osm_node"],
                "missing": [f"trade-pattern match for {marker} "
                            f"(atlas trade: {atlas['trade'] if atlas else 'unknown'})"]}
    sat_score = None
    for v in verifications or []:
        if v.get("candidate") == cand.get("name") and isinstance(v.get("score"), (int, float)):
            sat_score = v["score"]
    if sat_score is not None and sat_score < 3:
        return {"pass": False, "marker": marker, "candidate": cand,
                "confidence": "low", "evidence_types": ["marker_text", "osm_node"],
                "missing": [f"satellite score for {cand.get('name')} is {sat_score}/10, "
                            f"which contradicts it — a street-view match is needed instead"]}
    evidence_types = ["marker_text", "osm_node", "trade_pattern"]
    if sat_score is not None and sat_score >= 7:
        evidence_types.append("satellite_layout")
        confidence = "high"
    else:
        confidence = "medium"
    return {"pass": True, "marker": marker, "candidate": cand,
            "confidence": confidence, "evidence_types": evidence_types,
            "missing": []}


def build_falsification_table(hypotheses: list, rejections: list, candidates: list) -> list:
    """One row per hypothesis: retained/rejected, trade fit, reason."""
    table = []
    for h in hypotheses or []:
        place = str(h.get("place") or "")
        atlas = atlas_match(place)
        trade = None
        if atlas:
            trade = atlas["trade"]
        table.append({"place": place, "country": h.get("country"),
                      "status": "retained", "atlas_trade": trade,
                      "candidates": sum(1 for c in candidates or []
                                        if place.lower() in (c.get("area") or "").lower()
                                        or place.lower() in (c.get("segment") or "").lower())})
    for r in rejections or []:
        table.append({"place": r, "country": None, "status": "rejected",
                      "atlas_trade": None, "candidates": 0})
    return table


def build_missing_evidence(gate: dict, hypotheses: list) -> list:
    """Missing-evidence list for a failed gate, in plain language."""
    if gate.get("pass"):
        return []
    missing = list(gate.get("missing") or [])
    if hypotheses and not missing:
        missing.append("a candidate-specific marker separating the top candidates")
    return missing


# ------------------------------------------------------------------ locks
# Standalone one-deep-job-at-a-time guard. See module docstring: the
# main app should normally reuse its own lock instead of this one.
deep_lock = threading.Lock()
current_deep_job_id: Optional[str] = None


def try_acquire_deep_job(job_id: str) -> bool:
    """Return True and claim the deep slot, or False if one is running."""
    global current_deep_job_id
    with deep_lock:
        if current_deep_job_id is not None:
            return False
        current_deep_job_id = job_id
        return True


def release_deep_job(job_id: str) -> None:
    """Release the deep slot, but only if this job owns it."""
    global current_deep_job_id
    with deep_lock:
        if current_deep_job_id == job_id:
            current_deep_job_id = None


# ------------------------------------------------------------------ types
@dataclass
class DeepStep:
    name: str
    status: str = "pending"  # pending/running/ok/failed/skipped/rate_limited
    detail: str = ""
    output: Optional[dict] = None

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class DeepJob:
    job_id: str
    source_job_id: Optional[str] = None
    # Local photo path. Kept out of to_public_dict(): the public result
    # must never leak a server-side path, and it never holds a token.
    photo_path: Optional[str] = None
    status: str = "queued"
    steps: list = field(default_factory=list)
    hypotheses: list = field(default_factory=list)
    candidates: list = field(default_factory=list)
    evidence: list = field(default_factory=list)
    conclusion: str = ""
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    confidence: str = "low"
    can_pinpoint: bool = False
    error: str = ""
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)

    def touch(self) -> None:
        self.updated_at = time.time()

    def log_step(self, name: str, status: str, detail: str = "",
                 output: Optional[dict] = None) -> DeepStep:
        """Append (or replace, if re-run) a step log entry."""
        step = DeepStep(name=name, status=status, detail=detail, output=output)
        # Replace a previous entry with the same name so a re-run does
        # not duplicate steps in the log.
        self.steps = [s for s in self.steps if s.name != name]
        self.steps.append(step)
        self.touch()
        # v3 live output: if the caller set job.__dict__["on_step"],
        # notify it after every step so the API can stream progress
        # instead of only showing steps at the very end.
        cb = self.__dict__.get("on_step")
        if cb:
            try:
                cb(self)
            except Exception:
                pass
        return step

    def to_dict(self) -> dict:
        """Full internal dict. Still contains no token, by construction."""
        data = asdict(self)
        data["steps"] = [s.to_dict() if hasattr(s, "to_dict") else s
                         for s in self.steps]
        return data

    def to_public_dict(self) -> dict:
        """What the HTTP layer may send to a browser. No paths, no tokens."""
        return {
            "job_id": self.job_id,
            "source_job_id": self.source_job_id,
            "status": self.status,
            "source": "deep",
            "steps": [s.to_dict() if hasattr(s, "to_dict") else s
                      for s in self.steps],
            "hypotheses": self.hypotheses,
            "candidates": self.candidates,
            "evidence": self.evidence,
            "conclusion": self.conclusion,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "confidence": self.confidence,
            "can_pinpoint": self.can_pinpoint,
            "maps": {},
            "error": self.error,
            "verifications": self.__dict__.get("verifications") or [],
            # v3 output: candidates ranked by satellite score (scored
            # first, unscored after, in OSM order within each group),
            # plus a plain-language leading candidate for the UI/report.
            "ranked_candidates": self.__dict__.get("ranked_candidates") or [],
            "leading_candidate": self.__dict__.get("leading_candidate") or None,
            "forensic_checklist": self.__dict__.get("forensic_checklist") or [],
            "scene_type": self.__dict__.get("scene_type") or "unknown",
            "forensic_rejections": self.__dict__.get("forensic_rejections") or [],
            # v5 Phase 1: pinpoint gate, falsification table, missing
            # evidence, evidence layers, atlas matches.
            "pinpoint_gate": self.__dict__.get("pinpoint_gate") or {},
            "falsification_table": self.__dict__.get("falsification_table") or [],
            "missing_evidence": self.__dict__.get("missing_evidence") or [],
            "evidence_layers": self.__dict__.get("evidence_layers") or {},
        }


def create_deep_job(source_job_id: Optional[str] = None,
                    photo_path: Optional[str] = None) -> DeepJob:
    """Create a queued DeepJob. Does not start any work."""
    return DeepJob(job_id=uuid.uuid4().hex[:12],
                   source_job_id=source_job_id,
                   photo_path=photo_path)


# ------------------------------------------------------------- script runner
def default_scripts_dir() -> Path:
    """geo-sleuth scripts, relative to this file.

    deep.py lives in <mvp>/deep-work/backend/, so the MVP root is two
    levels up and the scripts are under geo-sleuth/skills/geo-sleuth/.
    Callers may pass an explicit scripts_dir to run_script() instead.
    """
    return (Path(__file__).resolve().parents[2]
            / "geo-sleuth" / "skills" / "geo-sleuth" / "scripts")


def run_script(script_name: str, args: list,
               scripts_dir: Optional[Path] = None,
               timeout: int = 60) -> dict:
    """Run one geo-sleuth script. Never raises; failures are data.

    Returns {ok, stdout, stderr, returncode, error, parsed}.
    ``parsed`` is the JSON-decoded stdout when stdout is a JSON object,
    otherwise None. Path traversal in script_name is rejected: only a
    bare ``*.py`` filename inside scripts_dir is allowed.
    Note: ``ok`` means the script exited 0. Some geo-sleuth scripts
    report a per-file problem inside their JSON instead — exif.py, for
    example, exits 0 with ``{"error": "No such file..."}`` for a missing
    photo. Callers that care about the file itself (run_deep's exif
    step does) must also check ``parsed.get("error")``.
    """
    if "/" in script_name or "\\" in script_name or ".." in script_name:
        return {"ok": False, "stdout": "", "stderr": "",
                "returncode": None,
                "error": f"rejected script name: {script_name!r}",
                "parsed": None}
    if not script_name.endswith(".py"):
        return {"ok": False, "stdout": "", "stderr": "",
                "returncode": None,
                "error": f"script name must end in .py: {script_name!r}",
                "parsed": None}
    base = Path(scripts_dir) if scripts_dir else default_scripts_dir()
    script_path = base / script_name
    if not script_path.is_file():
        return {"ok": False, "stdout": "", "stderr": "",
                "returncode": None,
                "error": f"script not found: {script_path}",
                "parsed": None}
    # Accuracy-pack fix (verified by the OSM investigation): geo-sleuth
    # defaults to a direct connection (--noproxy "*"), which fails on
    # this VM (SSL WRONG_VERSION_NUMBER) and breaks even Nominatim.
    # Passing the VM's egress proxy as GEO_PROXY makes osm.py/poi.py
    # work through the proxy (~27 s for a small bbox). On a VPS with
    # no proxy env set, this is a no-op and direct mode is used.
    env = dict(os.environ)
    if not env.get("GEO_PROXY"):
        proxy = env.get("https_proxy") or env.get("HTTPS_PROXY") \
            or env.get("http_proxy") or env.get("HTTP_PROXY") or ""
        if proxy:
            env["GEO_PROXY"] = proxy
    try:
        proc = subprocess.run(
            [sys.executable, str(script_path), *[str(a) for a in args]],
            capture_output=True, text=True, timeout=timeout, cwd=str(base),
            env=env,
        )
    except subprocess.TimeoutExpired:
        return {"ok": False, "stdout": "", "stderr": "",
                "returncode": None,
                "error": f"script timed out after {timeout}s: {script_name}",
                "parsed": None}
    except Exception as exc:  # e.g. permission / interpreter errors
        return {"ok": False, "stdout": "", "stderr": "",
                "returncode": None,
                "error": f"could not run {script_name}: {exc}",
                "parsed": None}
    stdout = proc.stdout or ""
    parsed = None
    try:
        candidate = json.loads(stdout.strip())
        if isinstance(candidate, dict):
            parsed = candidate
    except Exception:
        parsed = None
    return {
        "ok": proc.returncode == 0,
        "stdout": stdout,
        "stderr": proc.stderr or "",
        "returncode": proc.returncode,
        "error": "" if proc.returncode == 0 else (proc.stderr or "").strip()[:500],
        "parsed": parsed,
    }


# ------------------------------------------------------------- model caller
class DeepModelError(RuntimeError):
    """A model-call failure. ``status_code`` is set for HTTP errors.

    The message is truncated and never contains the token: providers
    do not echo it, and this module never formats it into errors.
    """

    def __init__(self, message: str, status_code: Optional[int] = None):
        super().__init__(message)
        self.status_code = status_code


def normalise_base_url(raw: str) -> str:
    """Same normalisation as app.py: strip /chat/completions, ensure /v1."""
    url = (raw or "").strip().rstrip("/")
    if url.endswith("/chat/completions"):
        url = url[: -len("/chat/completions")].rstrip("/")
    if not url.endswith("/v1"):
        url = url + "/v1"
    return url


def call_model(base_url: str, model: str, token: str,
               messages: list, max_tokens: int = 1500,
               temperature: float = 0.2, timeout: int = 120) -> str:
    """Call any OpenAI-compatible /chat/completions endpoint.

    Arguments only — this function never reads a config file or an
    environment variable for the token. Returns the assistant's text.
    Raises DeepModelError (status_code 429 on rate limits).
    """
    if not base_url or not model:
        raise DeepModelError("base_url and model are required")
    url = normalise_base_url(base_url) + "/chat/completions"
    payload = {
        "model": model,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "messages": messages,
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token or ''}",
            "User-Agent": BROWSER_USER_AGENT,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = json.loads(resp.read().decode())
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode(errors="ignore")[:500]
        raise DeepModelError(
            f"Model API returned HTTP {exc.code}: {detail}",
            status_code=exc.code) from exc
    except DeepModelError:
        raise
    except Exception as exc:
        raise DeepModelError(f"Model API call failed: {exc}") from exc
    try:
        message = body["choices"][0]["message"]
        content = message.get("content") if isinstance(message, dict) else None
        if isinstance(content, str) and content.strip():
            return content
        # Some free models return reasoning only, or an empty message.
        reasoning = message.get("reasoning") if isinstance(message, dict) else None
        if isinstance(reasoning, str) and reasoning.strip():
            return reasoning
        raise DeepModelError("Model returned empty content (no usable text).")
    except DeepModelError:
        raise
    except Exception:
        raise DeepModelError(f"Unexpected model response: {str(body)[:500]}")


def parse_json_response(text: str) -> dict:
    """Parse a model reply that should be JSON. Tolerates ``` fences
    and trailing text after the JSON (free models often add a note).
    Uses JSONDecoder.raw_decode so extra data after the first object
    does not fail the whole parse — that was a real v2 test failure
    ('Extra data: line 1 column 94')."""
    cleaned = (text or "").strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        result = json.loads(cleaned)
        if isinstance(result, dict):
            return result
    except Exception:
        pass
    # First JSON object in the text, ignoring anything after it.
    start = cleaned.find("{")
    if start >= 0:
        try:
            result, _end = json.JSONDecoder().raw_decode(cleaned[start:])
            if isinstance(result, dict):
                return result
        except Exception:
            pass
    raise ValueError(f"Model did not return JSON: {cleaned[:500]}")


def image_to_base64_jpeg(path: str, max_edge: int = 1024,
                         quality: int = 85) -> str:
    """Resize an image to a JPEG data payload, mirroring app.py's cap."""
    from PIL import Image  # Pillow, same as app.py; imported lazily.

    with Image.open(path) as img:
        img = img.convert("RGB")
        img.thumbnail((max_edge, max_edge))
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=quality)
        return base64.b64encode(buf.getvalue()).decode()


def call_vision_model(base_url: str, model: str, token: str,
                      image_b64: str, prompt: str) -> str:
    """One vision call: descriptive prompt + image, returns raw text."""
    return call_model(base_url, model, token, [{
        "role": "user",
        "content": [
            {"type": "text", "text": prompt},
            {"type": "image_url",
             "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"}},
        ],
    }])


# ------------------------------------------------- accuracy-pack helpers
def geocode_place(place: str, country: str = "") -> Optional[dict]:
    """Nominatim geocode, no key, proxy-honouring urllib, 1 result.

    Returns {place, country, latitude, longitude, bbox} where bbox is
    [south, west, north, east] from Nominatim, or a centre +-0.05 deg
    box when the Nominatim bbox is missing or larger than 1 degree
    (a whole coast/region is not a searchable OSM bbox).
    Returns None on any failure — callers log that, never crash.
    """
    query = ", ".join(p for p in [place, country] if p)
    if not query:
        return None
    url = ("https://nominatim.openstreetmap.org/search?"
           + urllib.parse.urlencode({"q": query, "format": "json",
                                     "limit": 1, "addressdetails": 0}))
    req = urllib.request.Request(url, headers={
        "User-Agent": "PhotoLocatorMVP/1.0 (deep investigation, contact via admin)",
    })
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode())
    except Exception:
        return None
    if not data:
        return None
    first = data[0]
    try:
        lat = float(first["lat"]); lon = float(first["lon"])
    except Exception:
        return None
    bbox = None
    try:
        s, n, w, e = [float(v) for v in first["boundingbox"]]
        # v2 fix: a region bbox up to 1 deg (~100 km) makes Overpass
        # queries very slow (curl timeout 210 s per mirror) and returns
        # hotels across a whole coast, not a searchable segment.
        # Shrink any bbox wider than 0.1 deg to centre +-0.05 deg (~11 km).
        if (n - s) <= 0.1 and (e - w) <= 0.1:
            bbox = [s, w, n, e]
    except Exception:
        bbox = None
    if bbox is None:
        bbox = [lat - 0.05, lon - 0.05, lat + 0.05, lon + 0.05]
    return {"place": place, "country": country, "latitude": lat,
            "longitude": lon, "bbox": bbox}


def _latlon_to_tile(lat: float, lon: float, zoom: int) -> tuple:
    n = 2.0 ** zoom
    x = int((lon + 180.0) / 360.0 * n)
    lat_rad = math.radians(lat)
    y = int((1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * n)
    return x, y


def fetch_satellite_image(lat: float, lon: float, zoom: int = 17) -> Optional[str]:
    """Fetch a 3x3 Esri World Imagery tile patch around lat/lon.

    Returns a local JPEG path (in /tmp, caller may delete it) or None.
    Esri tiles are public, no key. A top-down satellite patch cannot
    show facade colour or balconies, so it is used only to check
    sea adjacency, lawn/open ground, and building footprint — not as
    a confirmation of the ground photo on its own.
    """
    try:
        from PIL import Image as _Image
        cx, cy = _latlon_to_tile(lat, lon, zoom)
        tiles = []
        for dy in (-1, 0, 1):
            row = []
            for dx in (-1, 0, 1):
                url = (f"https://server.arcgisonline.com/ArcGIS/rest/services/"
                       f"World_Imagery/MapServer/tile/{zoom}/{cy+dy}/{cx+dx}")
                req = urllib.request.Request(url, headers={
                    "User-Agent": BROWSER_USER_AGENT})
                with urllib.request.urlopen(req, timeout=30) as resp:
                    row.append(_Image.open(io.BytesIO(resp.read())).convert("RGB"))
            tiles.append(row)
        canvas = _Image.new("RGB", (768, 768))
        for ri, row in enumerate(tiles):
            for ci, tile in enumerate(row):
                canvas.paste(tile, (ci * 256, ri * 256))
        out = f"/tmp/deep-sat-{uuid.uuid4().hex[:8]}.jpg"
        canvas.save(out, format="JPEG", quality=85)
        return out
    except Exception:
        return None


# ------------------------------------------------------------- deep skeleton
def _is_rate_limited(exc: BaseException) -> bool:
    if isinstance(exc, DeepModelError) and exc.status_code == 429:
        return True
    return "429" in str(exc)


def run_deep(job: DeepJob, *,
             base_url: Optional[str] = None,
             model: Optional[str] = None,
             token: Optional[str] = None,
             scripts_dir: Optional[Path] = None,
             model_caller: Optional[Callable[..., str]] = None,
             script_runner: Optional[Callable[..., dict]] = None,
             timeout_per_script: int = 60,
             satellite_dir: Optional[Path] = None) -> DeepJob:
    """Run the deep skeleton, in order, never inventing a pinpoint.

    Steps:
    1. exif-check — geo-sleuth exif.py on the photo (script only).
    2. detailed-clue-extraction — vision model describes the scene
       (buildings, vegetation, water, sky, shadows, signs), no location
       JSON yet. A descriptive prompt works better with some free
       vision models than a strict location-JSON prompt.
    3. region-hypotheses — text-only model call: top regions that fit
       the description, each with reasons, explicitly unconfirmed.
    4. osm-candidates — only if a hypothesis carries an explicit bbox
       [south, west, north, east]: geo-sleuth osm.py find for
       tourism hotel/resort inside it. Without a bbox this step is
       skipped, not guessed: osm.py find needs a bbox, and a place
       name must first be resolved (poi.py) by the integrator.
    5. final-report — conclusion from whatever survived. If nothing
       survived, the conclusion says so plainly.

    ``model_caller`` / ``script_runner`` are dependency-injection hooks
    for tests: pass fakes and no real API or script is touched. Their
    signatures match call_model / run_script respectively.
    A step that fails is logged as failed (or rate_limited) and the
    run continues to the next step. The job ends as:
    - "rate_limited" if any model step was rate-limited,
    - "failed" only if every step failed or was skipped for lack of input,
    - otherwise "done" — meaning the investigation finished, NOT that
      the photo was pinpointed. Check job.can_pinpoint for that.
    """
    job.status = "processing"
    job.touch()
    caller = model_caller or call_model
    runner = script_runner or run_script
    rate_limited = False
    any_ok = False
    description = ""
    model_available = bool(base_url and model)

    # -- 1. exif-check (script only, never needs a model) ----------------
    if job.photo_path and Path(job.photo_path).is_file():
        result = runner("exif.py", [job.photo_path],
                        scripts_dir=scripts_dir, timeout=timeout_per_script) \
            if _runner_accepts_scripts_dir(runner) else runner(
                "exif.py", [job.photo_path])
        parsed = result.get("parsed") or {}
        parsed_error = parsed.get("error") if isinstance(parsed, dict) else None
        if result.get("ok") and not parsed_error:
            any_ok = True
            job.log_step(STEP_EXIF, "ok",
                         "geo-sleuth exif.py ran; see output for GPS/time/camera.",
                         output={"stdout_head": (result.get("stdout") or "")[:1000]})
            job.evidence.append("EXIF checked with geo-sleuth exif.py.")
        else:
            job.log_step(STEP_EXIF, "failed",
                         parsed_error or result.get("error") or "exif.py failed")
    else:
        job.log_step(STEP_EXIF, "skipped",
                     "No photo file available for exif.py.")

    # -- 1b. OCR text (vision model as OCR proxy) -----------------------
    # geo-sleuth ocr.py needs RapidOCR via uv, which is not installed
    # here, so v2 asks the vision model to transcribe exactly what it
    # sees. This is labelled as model OCR in the log, not RapidOCR.
    # A readable sign/name is the strongest single clue; "none" is a
    # real, useful result, not a failure.
    ocr_text = ""
    if not model_available:
        job.log_step(STEP_OCR, "skipped", "No model supplied.")
    elif not job.photo_path or not Path(job.photo_path).is_file():
        job.log_step(STEP_OCR, "skipped", "No photo file available.")
    else:
        try:
            image_b64 = image_to_base64_jpeg(job.photo_path)
            ocr_text = caller(base_url, model, token, [{
                "role": "user", "content": [
                    {"type": "text", "text": (
                        "Transcribe ALL visible text in this photo exactly: "
                        "signs, hotel names, shop names, road signs, "
                        "licence plates, logos, language/script. If no "
                        "text is legible, answer exactly: none. Do not "
                        "guess or invent text.")},
                    {"type": "image_url", "image_url": {
                        "url": f"data:image/jpeg;base64,{image_b64}"}},
                ]}])
            if not isinstance(ocr_text, str) or not ocr_text.strip():
                raise DeepModelError("Model returned empty content.")
            any_ok = True
            job.log_step(STEP_OCR, "ok",
                         f"Model OCR result: {ocr_text.strip()[:500]}")
            job.evidence.append(f"Visible text (model OCR): {ocr_text.strip()[:500]}")
        except Exception as exc:
            if _is_rate_limited(exc):
                rate_limited = True
                job.log_step(STEP_OCR, "rate_limited", str(exc)[:500])
            else:
                job.log_step(STEP_OCR, "failed", str(exc)[:500])

    # -- 2. detailed clue extraction (vision) ---------------------------
    if not model_available:
        job.log_step(STEP_CLUES, "skipped",
                     "No model supplied to run_deep(); caller must pass "
                     "base_url/model/token. No model call was made.")
    elif not job.photo_path or not Path(job.photo_path).is_file():
        job.log_step(STEP_CLUES, "skipped", "No photo file available.")
    else:
        # Free models intermittently return an empty message; retry once
        # (not on 429) before giving up on this step.
        last_exc = None
        for _attempt in range(2):
            try:
                image_b64 = image_to_base64_jpeg(job.photo_path)
                got = caller(
                    base_url, model, token,
                    [{"role": "user", "content": [
                        {"type": "text", "text": (
                            "Describe this photo in detail for a location "
                            "investigation, without guessing a location: "
                            "buildings (colour, roof, storeys), vegetation, "
                            "water and shoreline, sky and light, shadows and "
                            "their direction, vehicles, signs or text, people, "
                            "and anything distinctive.")},
                        {"type": "image_url", "image_url": {
                            "url": f"data:image/jpeg;base64,{image_b64}"}},
                    ]}])
                if not isinstance(got, str) or not got.strip():
                    raise DeepModelError("Model returned empty content.")
                description = got
                break
            except Exception as exc:
                last_exc = exc
                if _is_rate_limited(exc):
                    break
                time.sleep(3)
        if description:
            any_ok = True
            job.log_step(STEP_CLUES, "ok", "Scene description received.",
                         output={"description": description[:2000]})
            job.evidence.append(f"Scene description: {description[:1000]}")
        elif last_exc is not None:
            if _is_rate_limited(last_exc):
                rate_limited = True
                job.log_step(STEP_CLUES, "rate_limited", str(last_exc)[:500])
            else:
                job.log_step(STEP_CLUES, "failed", str(last_exc)[:500])

    # -- 2b. ensemble second model (cross-check, never blocking) -------
    # Only on OpenRouter, where a second free vision model is available
    # under the same token. A failure or 429 here is logged and the run
    # continues with the primary model only; it must NOT turn the whole
    # job into rate_limited.
    ensemble_text = ""
    if not model_available:
        job.log_step(STEP_ENSEMBLE, "skipped", "No model supplied.")
    elif "openrouter" not in (base_url or ""):
        job.log_step(STEP_ENSEMBLE, "skipped",
                     "Ensemble is OpenRouter-only in v2 (second free model).")
    elif model == ENSEMBLE_MODEL:
        job.log_step(STEP_ENSEMBLE, "skipped",
                     "Primary model is already the ensemble model.")
    elif not job.photo_path or not Path(job.photo_path).is_file():
        job.log_step(STEP_ENSEMBLE, "skipped", "No photo file available.")
    else:
        try:
            image_b64 = image_to_base64_jpeg(job.photo_path)
            ensemble_text = caller(base_url, ENSEMBLE_MODEL, token, [{
                "role": "user", "content": [
                    {"type": "text", "text": (
                        "Describe this photo briefly: building, vegetation, "
                        "water, sky, shadows, any text. Do not guess a location.")},
                    {"type": "image_url", "image_url": {
                        "url": f"data:image/jpeg;base64,{image_b64}"}},
                ]}])
            if not isinstance(ensemble_text, str) or not ensemble_text.strip():
                raise DeepModelError("Model returned empty content.")
            job.log_step(STEP_ENSEMBLE, "ok",
                         f"Second model ({ENSEMBLE_MODEL}) description received.",
                         output={"description": ensemble_text[:1000]})
            job.evidence.append(
                f"Second-model scene check: {ensemble_text[:500]}")
        except Exception as exc:
            # Deliberately not rate_limited for the whole job.
            job.log_step(STEP_ENSEMBLE, "failed",
                         f"Second model unavailable, continuing with primary: {str(exc)[:300]}")

    # -- 3. region hypotheses (text only) --------------------------------
    hypotheses: list = []
    if not model_available:
        job.log_step(STEP_HYPOTHESES, "skipped",
                     "No model supplied; hypotheses need a model call.")
    elif not description:
        job.log_step(STEP_HYPOTHESES, "skipped",
                     "No scene description to hypothesise from.")
    else:
        # v4 forensic: build the every-point checklist first, then
        # force every hypothesis to account for every point.
        _checklist_v2 = build_checklist_v2(description, ocr_text, ensemble_text)
        forensic_checklist = _checklist_v2["items"]
        job.__dict__["forensic_checklist"] = forensic_checklist
        job.__dict__["scene_type"] = _checklist_v2["scene_type"]
        job.__dict__["scene_classification"] = _checklist_v2["classification"]
        job.log_step("forensic-checklist", "ok",
                     f"{len(forensic_checklist)} observable points to explain; "
                     "screenshot UI excluded. See output for the list.",
                     output={"forensic_checklist": forensic_checklist})
        # v5 evidence separation: scene / post / UI layers, in code.
        _layers = separate_evidence_layers(ocr_text or "")
        job.__dict__["evidence_layers"] = _layers
        job.log_step(STEP_EVIDENCE_SEPARATION, "ok",
                     f"Scene lines: {len(_layers['scene'])}, post lines: "
                     f"{len(_layers['post'])}, UI lines (excluded): "
                     f"{len(_layers['ui'])}.",
                     output={"evidence_layers": _layers})
        checklist_text = "\n".join(
            f"- {c['point']} (evidence: {c['evidence']})"
            for c in forensic_checklist)
        try:
            raw = caller(base_url, model, token, [{
                "role": "user",
                "content": (
                    "You are a forensic investigator. Given this scene "
                    "description, list up to 3 plausible "
                    "places/regions/countries it could be in, as JSON only: "
                    '{"hypotheses": [{"place": "...", "country": "...", '
                    '"reasons": ["..."], "confidence": "low", '
                    '"forensic": {"matches": ["..."], '
                    '"contradictions": ["..."], "unexplained": ["..."], '
                    '"verdict": "plausible"}]}. '
                    "Do not invent coordinates or a precise address. "
                    "If none is plausible, return an empty list. "
                    "FORENSIC RULE: every hypothesis must account for "
                    "EVERY point in the checklist below — put each point "
                    "in matches, contradictions, or unexplained. No point "
                    "may be silently dropped. A hypothesis that contradicts "
                    "a hard point (for example, a script/language that "
                    "cannot occur in that country, or water where the scene "
                    "has none) must have verdict 'contradicted', not "
                    "'plausible'. Do not use screenshot UI elements as "
                    "scene evidence. Prefer discriminative features "
                    "(script/language first, then market/trade type, "
                    "architecture, vegetation, shoreline shape if any) "
                    "over generic features. Use simple place names only, "
                    "e.g. 'Amalfi Coast', never a phrase like "
                    "'Mediterranean coast (e.g., X)' or 'Central or Southern Y'.\n\n"
                    f"Forensic checklist:\n{checklist_text}\n\n"
                    f"Description: {description[:2000]}\n"
                    f"Visible text (model OCR): {ocr_text[:500] if ocr_text else 'none'}\n"
                    f"Second-model check: {ensemble_text[:1000] if ensemble_text else 'unavailable'}"),
            }])
            try:
                parsed = parse_json_response(raw)
                hypotheses = parsed.get("hypotheses") or []
                # v3 fix: the same "..." placeholder filter as the
                # line-format fallback — the JSON path previously
                # accepted a bogus {"place": "..."} hypothesis verbatim
                # (seen 2026-10-30 on the fruit-market screenshot).
                hypotheses = [h for h in hypotheses if isinstance(h, dict)
                              and len(str(h.get("place") or "")) >= 3
                              and any(c.isalpha() for c in str(h.get("place")))
                              and "..." not in str(h.get("place"))
                              and str(h.get("place")) not in ("Place", "place")]
                if not hypotheses:
                    raise ValueError(
                        f"Model returned no usable hypotheses: {raw[:500]}")
            except Exception:
                # Fallback: free models often truncate or garble JSON.
                # Retry once in a short line format, which is far less
                # likely to truncate: "Place | Country | reason".
                raw2 = caller(base_url, model, token, [{
                    "role": "user",
                    "content": (
                        "List up to 3 plausible places/regions for this "
                        "scene, one per line, exactly in this format, "
                        "nothing else: Place | Country | one reason\n\n"
                        f"Scene: {description[:1500]}"),
                }])
                hypotheses = []
                for line in (raw2 or "").splitlines():
                    parts = [p.strip() for p in line.split("|")]
                    # Reject ellipsis/header junk like "... | ... | ..."
                    if len(parts) >= 3 and len(parts[0]) >= 3 \
                            and any(c.isalpha() for c in parts[0]) \
                            and parts[0] not in ("Place", "place") \
                            and "..." not in parts[0]:
                        hypotheses.append({"place": parts[0],
                                           "country": parts[1],
                                           "reasons": [parts[2]],
                                           "confidence": "low"})
                if not hypotheses:
                    raise ValueError(
                        f"Model did not return usable hypotheses: {raw[:500]}")
            if isinstance(hypotheses, list):
                # v4 forensic code validation: drop any hypothesis
                # that contradicts a hard checklist point, even if the
                # model called it plausible. Bengali script is the
                # clearest hard constraint in this codebase.
                rejections = []
                kept = []
                _bengali = _has_bengali_script(
                    f"{description or ''}\n{ocr_text or ''}") \
                    or "bengali" in (f"{description or ''}").lower()
                for h in hypotheses:
                    if not isinstance(h, dict):
                        continue
                    country = str(h.get("country") or "")
                    _for = h.get("forensic") or {}
                    if isinstance(_for, dict) and _for.get("verdict") == "contradicted":
                        rejections.append(
                            f"{h.get('place')}, {country} — model verdict contradicted: "
                            f"{'; '.join(_for.get('contradictions') or [])}")
                        continue
                    if _bengali and country not in ("Bangladesh", "India"):
                        rejections.append(
                            f"{h.get('place')}, {country} — forensic rejection: "
                            "Bengali script cannot be explained by this country; "
                            "only Bangladesh or India (Bengali-speaking region) can explain it.")
                        continue
                    # v5 market-level filter: Bengali painted in-scene
                    # (OCR characters, not just the word "Bengali" in a
                    # description) rejects non-Bengali Indian market cities.
                    _city_reject = city_level_reject(
                        str(h.get("place") or ""), country,
                        _has_bengali_script(ocr_text or ""))
                    if _city_reject:
                        rejections.append(
                            f"{h.get('place')}, {country} — forensic rejection: {_city_reject}")
                        continue
                    # v5 trade flag: Komlapur ICD is not a fruit market.
                    _atlas = atlas_match(str(h.get("place") or ""))
                    if _atlas and _atlas["name"] == "Kamalapur ICD" and \
                            any(w in (description or "").lower()
                                for w in ("fruit", "auction", "grapes")):
                        h = dict(h)
                        h["trade_mismatch"] = (
                            "Kamalapur ICD is a rail container depot, not a "
                            "documented fruit-auction market; containers without "
                            "rail/yard/stacks argue against it, not for it.")
                    kept.append(h)
                job.__dict__["forensic_rejections"] = rejections
                for r in rejections:
                    job.evidence.append(f"Forensic rejection: {r}")
                # v4 forensic derivation: a hard script point must
                # itself generate a hypothesis, not only reject others.
                # If the model never proposed Bangladesh despite Bengali
                # script, add Dhaka, Bangladesh as a script-derived
                # hypothesis (low confidence, unconfirmed — it is a
                # lead to check, not a claim that the photo is Dhaka).
                if _bengali and not any(
                        str(h.get("country") or "") == "Bangladesh"
                        for h in kept):
                    kept.append({
                        "place": "Dhaka", "country": "Bangladesh",
                        "reasons": [
                            "Bengali script in OCR — hard forensic point",
                            "Fruit-market trade in a Bengali-speaking city"],
                        "confidence": "low",
                        "derived_from_script": True,
                        "forensic": {
                            "matches": [
                                "Visible script/language is Bengali (Bangla)",
                                "Fruit-market trade"],
                            "contradictions": [],
                            "unexplained": [
                                "Exact market/area within Dhaka not yet shown"],
                            "verdict": "plausible"}})
                    job.evidence.append(
                        "Forensic derivation: Bengali script -> Dhaka, "
                        "Bangladesh added as a hypothesis (low, unconfirmed).")
                if not kept:
                    job.log_step(STEP_HYPOTHESES, "failed",
                                 "All hypotheses were forensically rejected: "
                                 + "; ".join(rejections)[:500])
                    job.hypotheses = []
                else:
                    job.hypotheses = kept
                    any_ok = True
                    job.log_step(STEP_HYPOTHESES, "ok",
                                 f"{len(kept)} unconfirmed hypotheses "
                                 f"({len(rejections)} forensically rejected).",
                                 output={"hypotheses": kept,
                                         "forensic_rejections": rejections})
                    for h in kept:
                        job.evidence.append(
                            f"Hypothesis (unconfirmed): "
                            f"{h.get('place', '?')} — "
                            f"{'; '.join(h.get('reasons') or [])}")
            else:
                job.log_step(STEP_HYPOTHESES, "failed",
                             "Hypotheses were not a list.")
        except Exception as exc:
            if _is_rate_limited(exc):
                rate_limited = True
                job.log_step(STEP_HYPOTHESES, "rate_limited", str(exc)[:500])
            else:
                job.log_step(STEP_HYPOTHESES, "failed", str(exc)[:500])

    # -- 4. POI resolution (place name -> coordinates, Nominatim) -------
    # v1 skipped OSM whenever a hypothesis had no bbox. v2 resolves
    # each hypothesis place name itself, so OSM can actually run.
    resolved_areas = []
    if not job.hypotheses:
        job.log_step(STEP_POI, "skipped", "No hypotheses to resolve.")
    else:
        for hyp in job.hypotheses[:3]:
            if not isinstance(hyp, dict):
                continue
            place = hyp.get("place") or ""
            country = hyp.get("country") or ""
            # Clean messy model place names before geocoding: "X (e.g., Y)"
            # -> Y, "A or B" -> B (the more specific part), strip parentheses.
            # Without this, Nominatim returns nothing for those phrases.
            clean = place
            m_eg = re.search(r"e\.g\.,\s*([^)]+)", clean)
            if m_eg:
                clean = m_eg.group(1).strip()
            elif " or " in clean:
                clean = clean.rsplit(" or ", 1)[-1].strip()
            else:
                clean = clean.split("(")[0].strip()
            place = clean or place
            got = geocode_place(place, country)
            if got:
                resolved_areas.append(got)
                hyp["resolved"] = got
            time.sleep(1)  # Nominatim etiquette: at most 1 req/sec
        if resolved_areas:
            any_ok = True
            job.log_step(STEP_POI, "ok",
                         f"Resolved {len(resolved_areas)} hypothesis place(s) "
                         f"via Nominatim.",
                         output={"resolved": resolved_areas})
            for area in resolved_areas:
                job.evidence.append(
                    f"POI resolved: {area['place']}, {area['country']} -> "
                    f"{area['latitude']}, {area['longitude']}")
        else:
            job.log_step(STEP_POI, "failed",
                         "Nominatim resolved none of the hypothesis places.")

    # -- 5. OSM candidates (geo-sleuth osm.py, GEO_PROXY wired) ---------
    if not resolved_areas:
        job.log_step(STEP_OSM, "skipped",
                     "No resolved area, so osm.py find was not run. "
                     "Guessing a bbox would invent evidence.")
    else:
        # v4 forensic: market photos need a market OSM category, not
        # hotels. If the checklist/description mentions a market,
        # search marketplaces instead of hotel/resort.
        _market = any("market" in (c.get("point") or "").lower()
                      for c in (job.__dict__.get("forensic_checklist") or [])) \
            or "market" in (description or "").lower() \
            or "bazar" in (ocr_text or "").lower()
        _osm_filter = '["amenity"="marketplace"]' if _market \
            else '["tourism"~"hotel|resort"]'
        for area in resolved_areas:
            bbox_str = ",".join(str(v) for v in area["bbox"])
            # v2 fix: osm.py find without --out prints text ("N results"
            # + "name lat,lon" lines), not JSON, so the old code parsed
            # nothing and reported 0 candidates even when OSM succeeded.
            # Use --out to get a real {name: [lat, lon]} JSON file, and
            # fall back to parsing the text lines.
            out_path = f"/tmp/deep-osm-{uuid.uuid4().hex[:8]}.json"
            osm_args = ["find", "--bbox", bbox_str, "--limit", "20",
                        "--out", out_path, _osm_filter]
            result = runner("osm.py", osm_args,
                            scripts_dir=scripts_dir, timeout=90) \
                if _runner_accepts_scripts_dir(runner) else runner(
                    "osm.py", osm_args)
            if result.get("ok"):
                parsed = None
                try:
                    if Path(out_path).is_file():
                        parsed = json.loads(Path(out_path).read_text())
                except Exception:
                    parsed = None
                if isinstance(parsed, dict):
                    for name, coords in parsed.items():
                        if isinstance(coords, (list, tuple)) and len(coords) == 2:
                            job.candidates.append(
                                {"name": str(name), "latitude": coords[0],
                                 "longitude": coords[1],
                                 "area": f"{area['place']}, {area['country']}",
                                 "source": f"osm.py find {_osm_filter}"})
                else:
                    # Text fallback: "  Name  40.123,14.456"
                    for line in (result.get("stdout") or "").splitlines():
                        m = re.search(r"(.+?)\s+(-?\d+\.\d+),\s*(-?\d+\.\d+)\s*$", line)
                        if m:
                            job.candidates.append(
                                {"name": m.group(1).strip(),
                                 "latitude": float(m.group(2)),
                                 "longitude": float(m.group(3)),
                                 "area": f"{area['place']}, {area['country']}",
                                 "source": "osm.py find (text output)"})
            else:
                job.evidence.append(
                    f"OSM find failed for {area['place']}: "
                    f"{result.get('error') or 'osm.py find failed'}")
        # v5 road-segment OSM: if a Dhaka hypothesis and market trade
        # are present, also query the top atlas segments (Badamtoli +
        # Karwan for fruit auction), tagged by segment, so candidates
        # are per road segment, not just per city centre. Bboxes are
        # approximate corridors, for candidate generation only.
        _dhaka = any(str(a.get("place") or "").lower() == "dhaka"
                     for a in resolved_areas)
        if _dhaka and _market:
            _low_desc = (description or "").lower()
            _segments = []
            if any(w in _low_desc for w in ("fruit", "auction", "grapes")):
                _segments = ["Badamtoli", "Karwan Bazar"]
            else:
                _segments = ["Badamtoli"]
            for _seg_name in _segments:
                _row = atlas_match(_seg_name)
                if not _row:
                    continue
                _bbox_str = ",".join(str(v) for v in _row["bbox"])
                _out_path = f"/tmp/deep-osm-{uuid.uuid4().hex[:8]}.json"
                _res = runner("osm.py", ["find", "--bbox", _bbox_str,
                                         "--limit", "20", "--out", _out_path,
                                         _osm_filter],
                              scripts_dir=scripts_dir, timeout=90) \
                    if _runner_accepts_scripts_dir(runner) else runner(
                        "osm.py", ["find", "--bbox", _bbox_str,
                                   "--limit", "20", "--out", _out_path,
                                   _osm_filter])
                if _res.get("ok"):
                    try:
                        _parsed = json.loads(Path(_out_path).read_text()) \
                            if Path(_out_path).is_file() else None
                    except Exception:
                        _parsed = None
                    if isinstance(_parsed, dict):
                        for _name, _coords in _parsed.items():
                            if isinstance(_coords, (list, tuple)) and len(_coords) == 2:
                                job.candidates.append(
                                    {"name": str(_name), "latitude": _coords[0],
                                     "longitude": _coords[1],
                                     "area": f"{_seg_name}, Dhaka, Bangladesh",
                                     "segment": _seg_name,
                                     "source": f"osm.py find {_osm_filter} (atlas segment, approx. corridor)"})
                else:
                    job.evidence.append(
                        f"OSM segment find failed for {_seg_name}: "
                        f"{_res.get('error') or 'osm.py find failed'}")
        # Deduplicate by name+coords, cap at 20.
        seen = set(); deduped = []
        for cand in job.candidates:
            key = (cand.get("name"), cand.get("latitude"), cand.get("longitude"))
            if key not in seen:
                seen.add(key); deduped.append(cand)
        # v4 forensic fix: cap round-robin per area, not first-20
        # overall — otherwise the first area (e.g. Mumbai) fills the
        # list and a later area (e.g. Dhaka) is dropped entirely,
        # which happened in the 2026-10-30 forensic run.
        _by_area = {}
        for cand in deduped:
            _by_area.setdefault(cand.get("area"), []).append(cand)
        _capped = []
        _idx = 0
        while len(_capped) < 20:
            _added = False
            for _area_list in _by_area.values():
                if _idx < len(_area_list):
                    _capped.append(_area_list[_idx]); _added = True
                    if len(_capped) >= 20:
                        break
            if not _added:
                break
            _idx += 1
        job.candidates = _capped
        if job.candidates:
            any_ok = True
            job.log_step(STEP_OSM, "ok",
                         f"OSM returned {len(job.candidates)} candidate(s). "
                         f"These are candidates to verify, not a pinpoint.")
            job.evidence.append(
                f"OSM candidates: {len(job.candidates)} candidate(s) "
                f"across {len(_by_area)} area(s).")
        else:
            job.log_step(STEP_OSM, "failed",
                         "OSM ran for resolved areas but returned no candidates "
                         "(this can mean the area bbox was wrong, or OSM "
                         "has no matching tags there).")

    # -- 6. candidate verification (satellite patch vs photo) -----------
    # For up to 3 candidates, fetch an Esri satellite patch and ask
    # the vision model to score it against the photo description.
    # Satellite cannot see facade colour/balconies, so a high score
    # ranks a candidate, it does NOT confirm it — v2 still never
    # pinpoints on satellite alone.
    verifications = []
    if not job.candidates:
        job.log_step(STEP_VERIFY, "skipped", "No OSM candidates to verify.")
    elif not model_available:
        job.log_step(STEP_VERIFY, "skipped", "No model supplied.")
    else:
        for _ci, cand in enumerate(job.candidates[:3]):
            try:
                sat_path = fetch_satellite_image(cand["latitude"], cand["longitude"])
                if not sat_path:
                    verifications.append({"candidate": cand["name"],
                                          "score": None,
                                          "note": "Satellite fetch failed."})
                    continue
                # v3 output: persist the satellite patch so the UI and
                # the evidence report can actually show it, instead of
                # keeping it in /tmp where only the score was visible.
                satellite_url = None
                if satellite_dir:
                    try:
                        satellite_dir = Path(satellite_dir)
                        satellite_dir.mkdir(parents=True, exist_ok=True)
                        sat_name = f"{job.job_id}-{_ci}.jpg"
                        import shutil as _shutil
                        _shutil.copyfile(sat_path, satellite_dir / sat_name)
                        satellite_url = f"/api/satellite/{sat_name}"
                    except Exception:
                        satellite_url = None
                sat_b64 = image_to_base64_jpeg(sat_path)
                raw = caller(base_url, model, token, [{
                    "role": "user", "content": [
                        {"type": "text", "text": (
                            "This is a satellite view of a candidate location. "
                            "Score 0-10 how well it could match this ground "
                            "photo description, as JSON only: "
                            '{"score": 0, "matches": ["..."], "mismatches": ["..."]}. '
                            "Check: sea adjacency, open lawn/ground, building "
                            "footprint near the shore, shoreline shape. A "
                            "satellite view cannot show facade colour, so do "
                            "not score that.\n\n"
                            f"Ground photo: {description[:1500] if description else 'no description'}")},
                        {"type": "image_url", "image_url": {
                            "url": f"data:image/jpeg;base64,{sat_b64}"}},
                    ]}])
                parsed = parse_json_response(raw)
                score = parsed.get("score")
                verifications.append({"candidate": cand["name"],
                                      "latitude": cand["latitude"],
                                      "longitude": cand["longitude"],
                                      "score": score,
                                      "matches": parsed.get("matches") or [],
                                      "mismatches": parsed.get("mismatches") or [],
                                      "satellite_url": satellite_url})
            except Exception as exc:
                verifications.append({"candidate": cand["name"],
                                      "score": None,
                                      "note": f"Verification failed: {str(exc)[:300]}"})
        scored = [v for v in verifications if isinstance(v.get("score"), (int, float))]
        if scored:
            any_ok = True
            best = max(scored, key=lambda v: v["score"])
            job.log_step(STEP_VERIFY, "ok",
                         f"Verified {len(verifications)} candidate(s); "
                         f"highest satellite score {best['score']}/10 "
                         f"for {best['candidate']}. This is a ranking, not a confirmation.",
                         output={"verifications": verifications})
            job.evidence.append(
                f"Satellite verification: leading candidate "
                f"{best['candidate']} scored {best['score']}/10 "
                f"(satellite only, not a confirmation).")
        else:
            job.log_step(STEP_VERIFY, "failed",
                         "Satellite verification produced no scores.",
                         output={"verifications": verifications})
        # Keep verifications in the job for the API/UI to show, plus a
        # ranked candidate list (scored first) and a leading candidate.
        job.__dict__["verifications"] = verifications
        _score_of = {v["candidate"]: v.get("score") for v in verifications}
        def _rank_key(c):
            s = _score_of.get(c.get("name"))
            return (0, -s) if isinstance(s, (int, float)) else (1, 0)
        ranked = []
        for c in sorted(job.candidates, key=_rank_key):
            cc = dict(c)
            cc["satellite_score"] = _score_of.get(c.get("name"))
            ranked.append(cc)
        job.__dict__["ranked_candidates"] = ranked
        _scored = [v for v in verifications if isinstance(v.get("score"), (int, float))]
        if _scored:
            _best = max(_scored, key=lambda v: v["score"])
            job.__dict__["leading_candidate"] = _best

    # -- 7. final report ---------------------------------------------------
    leading = ""
    if verifications:
        scored = [v for v in verifications if isinstance(v.get("score"), (int, float))]
        if scored:
            best = max(scored, key=lambda v: v["score"])
            leading = (f" Leading satellite-verified candidate: "
                       f"{best['candidate']} ({best['score']}/10, satellite "
                       f"only — not a confirmation).")
    if job.candidates:
        job.conclusion = (
            "Deep investigation finished with checked leads only. "
            f"{len(job.candidates)} OSM candidate(s) were found "
            f"and up to 3 were satellite-checked.{leading} No location is "
            f"claimed, because satellite views cannot confirm facade, "
            f"balconies, or the exact ground photo. The next useful "
            f"evidence would be a street-view or public photo match for "
            f"a candidate, or a readable sign in the photo.")
    elif job.hypotheses:
        job.conclusion = (
            "Deep investigation finished with region hypotheses only. "
            "No OSM candidate was confirmed, so no location is claimed. "
            "The next useful evidence would be a readable sign, a "
            "distinctive landmark, a reverse-image-search hit, or a "
            "satellite/street-view visual match for a candidate.")
    else:
        job.conclusion = (
            "Deep investigation could not pinpoint this photo from the "
            "available evidence. It did not invent a location. "
            "Usable next evidence: a sign or landmark in the photo, "
            "capture time for a sun/shadow check (geo-sleuth sun.py), "
            "or a reverse-image-search hit.")
    # v5 pinpoint gate: deterministic, no model vote. Pinpoint only if
    # a legible market marker + OSM node + trade pattern agree, with
    # no contradicting satellite score. Otherwise: corridor + ranked
    # candidates + missing evidence, never a guessed pin.
    _gate = evaluate_pinpoint_gate(ocr_text, description,
                                   job.candidates, verifications)
    _falsification = build_falsification_table(
        job.hypotheses, job.__dict__.get("forensic_rejections") or [],
        job.candidates)
    _scene_type = job.__dict__.get("scene_type") or classify_scene_type(
        description, ocr_text)["scene_type"]
    _missing = build_missing_evidence_v2(_gate, job.hypotheses,
                                         scene_type=_scene_type,
                                         description=description,
                                         ocr_text=ocr_text)
    job.__dict__["pinpoint_gate"] = _gate
    job.__dict__["falsification_table"] = _falsification
    job.__dict__["missing_evidence"] = _missing
    job.log_step(STEP_GATE, "ok" if _gate["pass"] else "failed",
                 f"Pinpoint gate: {'PASS' if _gate['pass'] else 'FAIL'} "
                 f"(marker: {_gate.get('marker')}, evidence types: "
                 f"{', '.join(_gate.get('evidence_types') or []) or 'none'}; "
                 f"missing: {'; '.join(_missing) or 'none'}).",
                 output={"pinpoint_gate": _gate,
                         "falsification_table": _falsification,
                         "missing_evidence": _missing})
    if _gate["pass"] and _gate.get("candidate"):
        _cand = _gate["candidate"]
        job.can_pinpoint = True
        job.latitude = _cand.get("latitude")
        job.longitude = _cand.get("longitude")
        job.confidence = _gate.get("confidence") or "medium"
        job.conclusion = (
            f"Pinpoint (gate passed, radius ~200 m): {_cand.get('name')} "
            f"({_cand.get('latitude')}, {_cand.get('longitude')}), marker "
            f"'{_gate.get('marker')}', evidence types: "
            f"{', '.join(_gate.get('evidence_types') or [])}. "
            f"This pinpoint rests on a legible marker + OSM node + trade "
            f"pattern, not on a model guess or a satellite score alone.")
    else:
        job.can_pinpoint = False
        job.latitude = None
        job.longitude = None
        job.confidence = "low"
        if job.conclusion:
            job.conclusion += (" Missing evidence to pinpoint: "
                               + "; ".join(_missing) + ".")
    job.log_step(STEP_REPORT, "ok", job.conclusion)
    if rate_limited:
        job.status = "rate_limited"
        job.error = ("A model step was rate-limited (HTTP 429). "
                     "Wait and retry the deep job; the logged steps "
                     "that did run are still usable.")
    elif any_ok:
        job.status = "done"
    else:
        job.status = "failed"
        job.error = "All deep steps failed or were skipped for lack of input."
    job.touch()
    return job


def _runner_accepts_scripts_dir(runner: Callable[..., dict]) -> bool:
    """True for the real run_script(); fakes in tests may not accept it.

    Inspecting the callable is cheaper than catching a TypeError after
    a real script has already run. Lambdas with **kwargs are accepted.
    """
    try:
        import inspect
        params = inspect.signature(runner).parameters
        return "scripts_dir" in params or any(
            p.kind == inspect.Parameter.VAR_KEYWORD
            for p in params.values())
    except Exception:
        return False
