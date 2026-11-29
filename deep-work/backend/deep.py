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

# Browser User-Agent, not Python-urllib's default. Some proxies sit
# behind Cloudflare, which returns 403 error 1010 for the default
# Python-urllib User-Agent on image calls. app.py hit exactly this.
BROWSER_USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) "
    "AppleWebKit/537.36 Chrome/120 Safari/537.36"
)

# Deep steps, in order. run_deep() logs every one, even on failure.
STEP_EXIF = "exif-check"
STEP_CLUES = "detailed-clue-extraction"
STEP_HYPOTHESES = "region-hypotheses"
STEP_OSM = "osm-candidates"
STEP_REPORT = "final-report"
DEEP_STEPS = [STEP_EXIF, STEP_CLUES, STEP_HYPOTHESES, STEP_OSM, STEP_REPORT]

DEEP_STATUSES = ("queued", "processing", "done", "failed", "rate_limited")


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
    try:
        proc = subprocess.run(
            [sys.executable, str(script_path), *[str(a) for a in args]],
            capture_output=True, text=True, timeout=timeout, cwd=str(base),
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
               messages: list, max_tokens: int = 800,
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
        return body["choices"][0]["message"]["content"]
    except Exception:
        raise DeepModelError(f"Unexpected model response: {str(body)[:500]}")


def parse_json_response(text: str) -> dict:
    """Parse a model reply that should be JSON. Tolerates ``` fences."""
    cleaned = (text or "").strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        result = json.loads(cleaned)
        if isinstance(result, dict):
            return result
        raise ValueError("model JSON was not an object")
    except Exception:
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if match:
            result = json.loads(match.group(0))
            if isinstance(result, dict):
                return result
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
             timeout_per_script: int = 60) -> DeepJob:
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

    # -- 2. detailed clue extraction (vision) ---------------------------
    if not model_available:
        job.log_step(STEP_CLUES, "skipped",
                     "No model supplied to run_deep(); caller must pass "
                     "base_url/model/token. No model call was made.")
    elif not job.photo_path or not Path(job.photo_path).is_file():
        job.log_step(STEP_CLUES, "skipped", "No photo file available.")
    else:
        try:
            image_b64 = image_to_base64_jpeg(job.photo_path)
            description = caller(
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
            any_ok = True
            job.log_step(STEP_CLUES, "ok", "Scene description received.",
                         output={"description": description[:2000]})
            job.evidence.append(f"Scene description: {description[:1000]}")
        except Exception as exc:
            if _is_rate_limited(exc):
                rate_limited = True
                job.log_step(STEP_CLUES, "rate_limited", str(exc)[:500])
            else:
                job.log_step(STEP_CLUES, "failed", str(exc)[:500])

    # -- 3. region hypotheses (text only) --------------------------------
    hypotheses: list = []
    if not model_available:
        job.log_step(STEP_HYPOTHESES, "skipped",
                     "No model supplied; hypotheses need a model call.")
    elif not description:
        job.log_step(STEP_HYPOTHESES, "skipped",
                     "No scene description to hypothesise from.")
    else:
        try:
            raw = caller(base_url, model, token, [{
                "role": "user",
                "content": (
                    "Given this scene description, list up to 3 plausible "
                    "coastal regions/countries it could be in, as JSON only: "
                    '{"hypotheses": [{"place": "...", "country": "...", '
                    '"reasons": ["..."], "confidence": "low"}]}. '
                    "Do not invent coordinates or a precise address. "
                    "If none is plausible, return an empty list.\n\n"
                    f"Description: {description[:2000]}"),
            }])
            parsed = parse_json_response(raw)
            hypotheses = parsed.get("hypotheses") or []
            if isinstance(hypotheses, list):
                job.hypotheses = hypotheses
                any_ok = True
                job.log_step(STEP_HYPOTHESES, "ok",
                             f"{len(hypotheses)} unconfirmed hypotheses.",
                             output={"hypotheses": hypotheses})
                for h in hypotheses:
                    if isinstance(h, dict):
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

    # -- 4. OSM candidates (script only, bbox-gated) ----------------------
    bbox = None
    for hyp in job.hypotheses:
        if isinstance(hyp, dict) and isinstance(hyp.get("bbox"), list) \
                and len(hyp["bbox"]) == 4:
            bbox = hyp["bbox"]
            break
    if bbox is None:
        job.log_step(STEP_OSM, "skipped",
                     "No hypothesis carried a bbox, so osm.py find was "
                     "not run. A place name must first be resolved to "
                     "coordinates (geo-sleuth poi.py) by the integrator; "
                     "guessing a bbox would invent evidence.")
    else:
        bbox_str = ",".join(str(v) for v in bbox)
        result = runner("osm.py",
                        ["find", "--bbox", bbox_str,
                         '["tourism"~"hotel|resort"]'],
                        scripts_dir=scripts_dir, timeout=timeout_per_script) \
            if _runner_accepts_scripts_dir(runner) else runner(
                "osm.py", ["find", "--bbox", bbox_str,
                           '["tourism"~"hotel|resort"]'])
        if result.get("ok"):
            any_ok = True
            parsed = result.get("parsed")
            if isinstance(parsed, dict):
                for name, coords in parsed.items():
                    if isinstance(coords, (list, tuple)) and len(coords) == 2:
                        job.candidates.append(
                            {"name": str(name), "latitude": coords[0],
                             "longitude": coords[1],
                             "source": "osm.py find tourism hotel/resort"})
            job.log_step(STEP_OSM, "ok",
                         f"OSM returned {len(job.candidates)} candidates "
                         f"inside the hypothesis bbox. These are candidates "
                         f"to check, not a pinpoint.",
                         output={"stdout_head": (result.get("stdout") or "")[:1000]})
            job.evidence.append(
                f"OSM candidates inside hypothesis bbox: {len(job.candidates)}.")
        else:
            job.log_step(STEP_OSM, "failed",
                         result.get("error") or "osm.py find failed")

    # -- 5. final report ---------------------------------------------------
    if job.candidates:
        job.conclusion = (
            "Deep investigation finished with unconfirmed leads only. "
            f"{len(job.candidates)} OSM hotel/resort candidates were found "
            "inside a hypothesis bbox; none has been visually matched to "
            "the photo, so no location is claimed. Check each candidate "
            "against the photo's building, shoreline, and vegetation "
            "before claiming anything.")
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
    job.log_step(STEP_REPORT, "ok", job.conclusion)
    # v1 never pinpoints, by design (see module docstring).
    job.can_pinpoint = False
    job.latitude = None
    job.longitude = None
    job.confidence = "low"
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
