#!/usr/bin/env python3
"""
Photo Locator MVP — no accounts, no payments, one photo at a time.

Upload one photo -> EXIF GPS if present, otherwise the admin-configured
OpenAI-compatible vision model (any base URL + token) estimates the location.

Stack: Python standard library + Pillow only. No database, no framework.
Admin config lives in data/admin_config.json on the server. The token is
never sent back to the browser (only "configured: true/false" + masked hint).
"""
import base64
import io
import json
import os
import re
import threading
import time
import urllib.error
import urllib.request
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from PIL import Image
from PIL.ExifTags import GPSTAGS, TAGS

try:
    import deep as deep_module
except Exception:
    deep_module = None

BASE = Path(__file__).resolve().parent
DATA = BASE / "data"
UPLOADS = DATA / "uploads"
SATELLITE_DIR = DATA / "satellite"
CONFIG_FILE = DATA / "admin_config.json"
STATIC = BASE / "static"

MAX_BYTES = 10 * 1024 * 1024
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}

# One job at a time, as requested.
_job_lock = threading.Lock()
_current_job_id = None
_jobs = {}  # job_id -> dict
_deep_jobs = {}  # deep_job_id -> public dict (updated when the run finishes)


def run_deep_job(deep_id, source_job_id, upload_path):
    """Run a deep investigation in a thread; uses the app's one-job lock."""
    global _current_job_id
    try:
        if deep_module is None:
            _deep_jobs[deep_id] = {"deep_job_id": deep_id, "job_id": deep_id,
                                   "status": "failed", "source": "deep",
                                   "error": "Deep module not available on this server."}
            return
        cfg = load_config()
        if not cfg.get("base_url") or not cfg.get("model"):
            _deep_jobs[deep_id] = {"deep_job_id": deep_id, "job_id": deep_id,
                                   "status": "needs_model", "source": "deep",
                                   "error": "No AI model configured. Set one in /admin first."}
            return
        job = deep_module.create_deep_job(source_job_id, upload_path)
        job.job_id = deep_id
        scripts_dir = BASE / "geo-sleuth" / "skills" / "geo-sleuth" / "scripts"
        # v3 live output: update the public dict after every step, so
        # polling sees progress as it happens, not only at the end.
        def _live(_j):
            try:
                _p = _j.to_public_dict()
                _p["deep_job_id"] = deep_id
                _p["osm_candidates"] = _p.get("candidates") or []
                _p["ranked_candidates"] = _p.get("ranked_candidates") or _p.get("candidates") or []
                _deep_jobs[deep_id] = _p
            except Exception:
                pass
        job.__dict__["on_step"] = _live
        SATELLITE_DIR.mkdir(parents=True, exist_ok=True)
        deep_module.run_deep(
            job, base_url=cfg["base_url"], model=cfg["model"],
            token=cfg.get("api_key", ""), scripts_dir=scripts_dir,
            timeout_per_script=60, satellite_dir=SATELLITE_DIR)
        public = job.to_public_dict()
        public["deep_job_id"] = deep_id
        public["osm_candidates"] = public.get("candidates") or []
        public["ranked_candidates"] = public.get("ranked_candidates") or public.get("candidates") or []
        _deep_jobs[deep_id] = public
    except Exception as e:
        _deep_jobs[deep_id] = {"deep_job_id": deep_id, "job_id": deep_id,
                               "status": "failed", "source": "deep",
                               "error": str(e)[:500]}
    finally:
        with _job_lock:
            if _current_job_id == deep_id:
                _current_job_id = None


# ---------------------------------------------------------------- config
def load_config():
    if CONFIG_FILE.exists():
        try:
            return json.loads(CONFIG_FILE.read_text())
        except Exception:
            return {}
    return {}


def save_config(cfg):
    DATA.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(cfg, indent=2))
    try:
        os.chmod(CONFIG_FILE, 0o600)
    except Exception:
        pass


def config_status():
    cfg = load_config()
    token = cfg.get("api_key") or ""
    return {
        "configured": bool(cfg.get("base_url") and cfg.get("model")),
        "has_token": bool(token),
        "token_hint": ("..." + token[-4:]) if len(token) >= 4 else "",
        "base_url": cfg.get("base_url") or "",
        "model": cfg.get("model") or "",
        "admin_key_required": bool(os.environ.get("ADMIN_KEY")),
    }


def normalise_base_url(raw):
    url = (raw or "").strip().rstrip("/")
    if url.endswith("/chat/completions"):
        url = url[: -len("/chat/completions")].rstrip("/")
    if not url.endswith("/v1"):
        url = url + "/v1"
    return url


# ---------------------------------------------------------------- EXIF
def _rational_to_float(value):
    try:
        return float(value)
    except Exception:
        try:
            return value.numerator / value.denominator
        except Exception:
            return 0.0


def _dms_to_decimal(dms, ref):
    try:
        deg = _rational_to_float(dms[0])
        minutes = _rational_to_float(dms[1])
        seconds = _rational_to_float(dms[2])
    except Exception:
        return None
    value = deg + minutes / 60.0 + seconds / 3600.0
    if ref in ("S", "W"):
        value = -value
    return value


def read_exif(path):
    """Return {gps: (lat, lon) | None, camera, taken_at} — never raises."""
    info = {"gps": None, "camera": "", "taken_at": ""}
    try:
        with Image.open(path) as img:
            exif = img.getexif()
            if not exif:
                return info
            tags = {}
            for tag_id, value in exif.items():
                name = TAGS.get(tag_id, tag_id)
                tags[name] = value
            make = tags.get("Make", "")
            model = tags.get("Model", "")
            info["camera"] = " ".join(str(x) for x in (make, model) if x).strip()
            info["taken_at"] = str(tags.get("DateTimeOriginal") or tags.get("DateTime") or "")
            # Pillow exposes the GPS IFD via get_ifd(); the plain GPSInfo
            # tag value is just the IFD offset, not the data itself.
            try:
                gps_raw = exif.get_ifd(34853)
            except Exception:
                gps_raw = None
            if not gps_raw:
                gps_raw = tags.get("GPSInfo")
            if gps_raw and hasattr(gps_raw, "items"):
                gps = {}
                for k, v in gps_raw.items():
                    gps[GPSTAGS.get(k, k)] = v
                lat = _dms_to_decimal(gps.get("GPSLatitude"), gps.get("GPSLatitudeRef"))
                lon = _dms_to_decimal(gps.get("GPSLongitude"), gps.get("GPSLongitudeRef"))
                if lat is not None and lon is not None:
                    info["gps"] = (lat, lon)
    except Exception:
        pass
    return info


# ---------------------------------------------------------------- model
def image_to_base64_jpeg(path):
    with Image.open(path) as img:
        img = img.convert("RGB")
        # Cap the long edge so model calls stay cheap and fast. Some
        # proxies count image data very heavily, so 1024 is the MVP cap.
        img.thumbnail((1024, 1024))
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=85)
        return base64.b64encode(buf.getvalue()).decode()


def call_vision_model(cfg, image_b64):
    """Call any OpenAI-compatible /chat/completions endpoint. Returns dict."""
    base_url = normalise_base_url(cfg["base_url"])
    url = base_url + "/chat/completions"
    system = (
        "You identify where a photo was taken. Answer ONLY with JSON, no other text. "
        "Keys: location_name (string or null), country (string or null), "
        "city (string or null), area (string or null), latitude (number or null), "
        "longitude (number or null), confidence ('low'|'medium'|'high'), "
        "can_identify (boolean), clues (array of short strings), reasoning (string). "
        "If you cannot reliably identify the location, set can_identify=false, "
        "latitude/longitude=null, confidence='low', and say what would help. "
        "Never invent a precise street address or coordinates you are not confident about."
    )
    payload = {
        "model": cfg["model"],
        "temperature": 0.2,
        "max_tokens": 1500,
        "messages": [
            {"role": "system", "content": system},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "Where was this photo taken? Use visible signs, language, plates, architecture, vegetation, terrain and any other clues."},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"}},
                ],
            },
        ],
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {cfg.get('api_key', '')}",
            # VyceAI sits behind Cloudflare, which returns 403 error 1010
            # for Python-urllib's default User-Agent. A browser User-Agent
            # is required for image calls to reach the model at all.
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            body = json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="ignore")[:500]
        raise RuntimeError(f"Model API returned HTTP {e.code}: {detail}")
    except Exception as e:
        raise RuntimeError(f"Model API call failed: {e}")
    try:
        _msg = body["choices"][0]["message"]
        text = _msg.get("content") if isinstance(_msg, dict) else None
        if not isinstance(text, str) or not text.strip():
            raise RuntimeError("Model returned empty content. Please try again.")
    except RuntimeError:
        raise
    except Exception:
        raise RuntimeError(f"Unexpected model response: {str(body)[:500]}")
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except Exception:
        pass
    # First JSON object, ignoring trailing text (free models add notes).
    start = text.find("{")
    if start >= 0:
        try:
            result, _end = json.JSONDecoder().raw_decode(text[start:])
            if isinstance(result, dict):
                return result
        except Exception:
            pass
    raise RuntimeError(f"Model did not return JSON: {text[:500]}")


def _esc(s):
    return str(s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def deep_report_html(deep_id, deep):
    """Standalone, printable evidence report for a deep job (v3 output)."""
    steps = deep.get("steps") or []
    hyps = deep.get("hypotheses") or []
    cands = deep.get("ranked_candidates") or deep.get("candidates") or []
    vers = {v.get("candidate"): v for v in (deep.get("verifications") or []) if isinstance(v, dict)}
    src = _jobs.get(deep.get("source_job_id") or "")
    photo_link = f'/api/photo/{deep.get("source_job_id")}' if src else ""
    def _maps(lat, lon):
        if lat is None or lon is None:
            return ""
        return (f'<a href="https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=16/{lat}/{lon}" target="_blank" rel="noopener">OpenStreetMap</a> · '
                f'<a href="https://www.google.com/maps?q={lat},{lon}" target="_blank" rel="noopener">Google Maps</a>')
    step_rows = "".join(
        f'<tr><td>{_esc(s.get("name"))}</td><td>{_esc(s.get("status"))}</td><td>{_esc(s.get("detail"))}</td></tr>'
        for s in steps if isinstance(s, dict))
    hyp_cards = ""
    for h in hyps:
        if not isinstance(h, dict):
            hyp_cards += f'<div class="card"><p>{_esc(h)}</p></div>'; continue
        res = h.get("resolved") or {}
        lat, lon = res.get("latitude"), res.get("longitude")
        reasons = h.get("reasons") or ([h.get("reason")] if h.get("reason") else [])
        hyp_cards += (f'<div class="card"><h3>{_esc(h.get("place"))} — {_esc(h.get("country"))}</h3>'
                      f'<p><span class="badge">{_esc(h.get("confidence") or "low")}</span> unconfirmed hypothesis</p>'
                      f'<p>{_esc(" · ".join(reasons))}</p>'
                      f'<p class="small">{_maps(lat, lon) if lat is not None else "No coordinates — this is a region, not a pin."}</p></div>')
    cand_cards = ""
    for c in cands:
        if not isinstance(c, dict):
            cand_cards += f'<div class="card"><p>{_esc(c)}</p></div>'; continue
        v = vers.get(c.get("name")) or {}
        score = v.get("score")
        bar = f'<div class="meter"><div style="width:{int(score)*10}%"></div></div><p>Satellite score: {score}/10</p>' if isinstance(score, (int, float)) else '<p class="small">Not satellite-scored.</p>'
        sat = f'<img src="{_esc(v.get("satellite_url"))}" alt="Satellite view">' if v.get("satellite_url") else ''
        cand_cards += (f'<div class="card"><h3>{_esc(c.get("name"))}</h3>'
                       f'<p class="small">{_esc(c.get("area") or "")} · {c.get("latitude")}, {c.get("longitude")}</p>'
                       f'<p>{_maps(c.get("latitude"), c.get("longitude"))}</p>{bar}{sat}'
                       f'<p class="small">Matches: {_esc(", ".join(v.get("matches") or []))} | Mismatches: {_esc(", ".join(v.get("mismatches") or []))}</p></div>')
    return f"""<!doctype html><html><head><meta charset="utf-8"><title>Deep investigation report</title>
<style>body{{font-family:system-ui,sans-serif;max-width:860px;margin:0 auto;padding:24px;color:#111}} .card{{border:1px solid #ddd;border-radius:12px;padding:16px;margin:12px 0}} .badge{{background:#ffe9a8;padding:4px 10px;border-radius:999px;font-size:13px}} .meter{{background:#eee;height:10px;border-radius:999px;overflow:hidden}} .meter div{{background:#1a56db;height:10px}} img{{max-width:100%;border-radius:8px}} table{{border-collapse:collapse;width:100%}} td,th{{border:1px solid #ddd;padding:8px;text-align:left}} .warn{{background:#fff7e6;border:1px solid #f0d9a8;border-radius:12px;padding:16px}}</style></head><body>
<h1>🔍 Deep investigation report</h1>
<p>Status: <b>{_esc(deep.get("status"))}</b> · Confidence: <b>{_esc(deep.get("confidence"))}</b> · Pinpointed: <b>{'yes' if deep.get("can_pinpoint") else 'no'}</b></p>
{'<img src="' + photo_link + '" alt="Uploaded photo">' if photo_link else '<p class="small">Uploaded photo is not available in this server session (jobs are in-memory; restart the server and re-upload to see it here).</p>'}
<div class="warn"><b>Read this first:</b> hypotheses and candidates below are leads to check, not a confirmed location. A satellite score ranks a candidate; it cannot confirm facade, balconies, or the exact ground photo. No location is claimed unless this report says pinpointed.</div>
<h2>Conclusion</h2><p>{_esc(deep.get("conclusion"))}</p>
<h2>Forensic checklist — every point must be explained</h2><ul>{''.join(f'<li><b>{_esc(c.get("point"))}</b> — {_esc(c.get("evidence"))}</li>' for c in (deep.get("forensic_checklist") or []) if isinstance(c, dict))}</ul>
{('<h3>Forensic rejections</h3><ul>' + ''.join(f'<li>{_esc(r)}</li>' for r in (deep.get("forensic_rejections") or [])) + '</ul>') if deep.get("forensic_rejections") else ''}
{('<h3>Pinpoint gate (v5, deterministic)</h3><p>Result: <b>' + ('PASS' if (deep.get("pinpoint_gate") or {}).get("pass") else 'FAIL') + '</b> · Marker: ' + _esc((deep.get("pinpoint_gate") or {}).get("marker") or 'none') + ' · Evidence types: ' + _esc(', '.join((deep.get("pinpoint_gate") or {}).get("evidence_types") or []) or 'none') + '</p>') if deep.get("pinpoint_gate") else ''}
{('<h3>Missing evidence to pinpoint</h3><ul>' + ''.join(f'<li>{_esc(m)}</li>' for m in (deep.get("missing_evidence") or [])) + '</ul>') if deep.get("missing_evidence") else ''}
{('<h3>Falsification table</h3><ul>' + ''.join(f'<li>{_esc(r.get("place"))} — {_esc(r.get("status"))}' + (f' · Atlas trade: {_esc(r.get("atlas_trade"))}' if r.get("atlas_trade") else '') + f' · OSM candidates: {r.get("candidates")}</li>' for r in (deep.get("falsification_table") or []) if isinstance(r, dict)) + '</ul>') if deep.get("falsification_table") else ''}
<h2>Evidence steps</h2><table><tr><th>Step</th><th>Status</th><th>Detail</th></tr>{step_rows}</table>
<h2>Hypotheses (unconfirmed)</h2>{hyp_cards or '<p>None.</p>'}
<h2>Candidates, ranked by satellite score</h2>{cand_cards or '<p>None.</p>'}
<h2>Evidence notes</h2><ul>{''.join(f'<li>{_esc(e)}</li>' for e in (deep.get("evidence") or []))}</ul>
<p class="small">What would confirm a candidate: a street-view or public photo match of the same building, a readable sign, or a satellite footprint match for lawn, building, and shoreline together.</p>
</body></html>"""


def map_links(lat, lon):
    if lat is None or lon is None:
        return {}
    return {
        "openstreetmap": f"https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=16/{lat}/{lon}",
        "google_maps": f"https://www.google.com/maps?q={lat},{lon}",
    }


# ---------------------------------------------------------------- jobs
def run_job(job_id, upload_path):
    global _current_job_id
    job = _jobs[job_id]
    try:
        exif = read_exif(upload_path)
        job["exif"] = exif
        if exif["gps"]:
            lat, lon = exif["gps"]
            job.update({
                "status": "done",
                "source": "exif",
                "location_name": "Location from photo metadata (GPS)",
                "country": None, "city": None, "area": None,
                "latitude": lat, "longitude": lon,
                "confidence": "high",
                "can_identify": True,
                "clues": ["GPS coordinates embedded in the photo (EXIF)"],
                "reasoning": "This photo still contains GPS metadata, so no AI guess was needed.",
                "maps": map_links(lat, lon),
            })
            return
        cfg = load_config()
        if not cfg.get("base_url") or not cfg.get("model"):
            job.update({
                "status": "needs_model",
                "source": "none",
                "can_identify": False,
                "confidence": "low",
                "reasoning": "No GPS metadata in this photo, and no AI model is configured yet. Ask the admin to set a model in /admin (base URL + token + model name), then try again.",
                "clues": [],
            })
            return
        result = call_vision_model(cfg, image_to_base64_jpeg(upload_path))
        lat, lon = result.get("latitude"), result.get("longitude")
        if not result.get("can_identify") or lat is None or lon is None:
            job.update({
                "status": "done",
                "source": "model",
                "location_name": result.get("location_name"),
                "country": result.get("country"),
                "city": result.get("city"),
                "area": result.get("area"),
                "latitude": None, "longitude": None,
                "confidence": "low",
                "can_identify": False,
                "clues": result.get("clues") or [],
                "reasoning": result.get("reasoning") or "The model could not reliably identify this photo.",
                "maps": {},
            })
            return
        job.update({
            "status": "done",
            "source": "model",
            "location_name": result.get("location_name"),
            "country": result.get("country"),
            "city": result.get("city"),
            "area": result.get("area"),
            "latitude": lat, "longitude": lon,
            "confidence": result.get("confidence") or "medium",
            "can_identify": True,
            "clues": result.get("clues") or [],
            "reasoning": result.get("reasoning") or "",
            "maps": map_links(lat, lon),
        })
    except Exception as e:
        # 429 is not a "photo unidentifiable" result — surface it distinctly
        # so the UI can tell the user to wait, instead of a generic failure.
        if "429" in str(e):
            job.update({"status": "rate_limited", "error": "The AI provider is rate-limiting requests right now (HTTP 429). Wait a while and try again, or check the provider balance/quota."})
        else:
            job.update({"status": "failed", "error": str(e)})
    finally:
        with _job_lock:
            if _current_job_id == job_id:
                _current_job_id = None


def parse_multipart(body, boundary):
    """Minimal multipart parser for a single file field named 'photo'."""
    parts = body.split(b"--" + boundary)
    for part in parts:
        if b'name="photo"' not in part:
            continue
        header, _, content = part.partition(b"\r\n\r\n")
        if not content:
            continue
        # Strip the trailing CRLF before the next boundary.
        if content.endswith(b"\r\n"):
            content = content[:-2]
        m = re.search(rb'filename="([^"]*)"', header)
        filename = m.group(1).decode(errors="ignore") if m else "photo"
        return filename, content
    return None, None


# ---------------------------------------------------------------- HTTP
class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # keep the console clean

    def _send_json(self, obj, code=200):
        data = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _send_file(self, path, content_type):
        data = Path(path).read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path in ("/", "/index.html"):
            return self._send_file(STATIC / "index.html", "text/html")
        if parsed.path == "/admin":
            return self._send_file(STATIC / "admin.html", "text/html")
        if parsed.path in ("/deep-ui.js", "/static/deep-ui.js"):
            return self._send_file(STATIC / "deep-ui.js", "application/javascript")
        if parsed.path in ("/styles.css", "/static/styles.css"):
            return self._send_file(STATIC / "styles.css", "text/css")
        if parsed.path.startswith("/api/satellite/"):
            name = Path(parsed.path.rsplit("/", 1)[-1]).name
            path = SATELLITE_DIR / name
            if not name or name != Path(name).name or not path.is_file():
                return self._send_json({"error": "satellite image not found"}, 404)
            return self._send_file(path, "image/jpeg")
        if parsed.path.startswith("/api/photo/"):
            job_id = parsed.path.rsplit("/", 1)[-1]
            job = _jobs.get(job_id)
            if not job or not job.get("upload_path") or not Path(job["upload_path"]).is_file():
                return self._send_json({"error": "photo not found"}, 404)
            ext = Path(job["upload_path"]).suffix.lower()
            ctype = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp"}.get(ext.lstrip("."), "application/octet-stream")
            return self._send_file(job["upload_path"], ctype)
        if parsed.path.startswith("/api/deep/") and parsed.path.endswith("/report"):
            deep_id = parsed.path.split("/")[3]
            deep = _deep_jobs.get(deep_id)
            if not deep:
                return self._send_json({"error": "deep job not found"}, 404)
            html = deep_report_html(deep_id, deep).encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
            return
        if parsed.path.startswith("/api/deep/"):
            deep_id = parsed.path.rsplit("/", 1)[-1]
            deep = _deep_jobs.get(deep_id)
            if not deep:
                return self._send_json({"error": "deep job not found"}, 404)
            return self._send_json(deep)
        if parsed.path == "/api/health":
            return self._send_json({"ok": True})
        if parsed.path == "/api/config":
            return self._send_json(config_status())
        if parsed.path == "/api/status":
            with _job_lock:
                busy = _current_job_id is not None
            return self._send_json({"busy": busy})
        if parsed.path.startswith("/api/job/"):
            job_id = parsed.path.rsplit("/", 1)[-1]
            job = _jobs.get(job_id)
            if not job:
                return self._send_json({"error": "job not found"}, 404)
            public = {k: v for k, v in job.items() if k != "upload_path"}
            # EXIF gps tuple -> list for JSON
            if public.get("exif") and public["exif"].get("gps"):
                public["exif"] = dict(public["exif"])
                public["exif"]["gps"] = list(public["exif"]["gps"])
            return self._send_json(public)
        return self._send_json({"error": "not found"}, 404)

    def do_POST(self):
        parsed = urlparse(self.path)
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length else b""

        if parsed.path == "/api/admin/config":
            try:
                payload = json.loads(body.decode() or "{}")
            except Exception:
                return self._send_json({"error": "invalid JSON"}, 400)
            required_key = os.environ.get("ADMIN_KEY")
            if required_key and payload.get("admin_key") != required_key:
                return self._send_json({"error": "admin key required"}, 403)
            base_url = (payload.get("base_url") or "").strip()
            model = (payload.get("model") or "").strip()
            if not base_url or not model:
                return self._send_json({"error": "base_url and model are required"}, 400)
            old = load_config()
            token = payload.get("api_key") or old.get("api_key") or ""
            save_config({"base_url": base_url, "model": model, "api_key": token})
            return self._send_json({"ok": True, **config_status()})

        if parsed.path == "/api/deep":
            try:
                payload = json.loads(body.decode() or "{}")
            except Exception:
                return self._send_json({"error": "invalid JSON"}, 400)
            source_id = payload.get("job_id") or ""
            source = _jobs.get(source_id)
            if not source:
                return self._send_json({"error": "fast job not found"}, 404)
            upload_path = source.get("upload_path")
            if not upload_path or not Path(upload_path).is_file():
                return self._send_json({"error": "photo file for that job is no longer available"}, 404)
            with _job_lock:
                if _current_job_id is not None:
                    return self._send_json(
                        {"error": "Another job is running right now. One job at a time — please wait and try again."},
                        429,
                    )
            deep_id = uuid.uuid4().hex[:12]
            _deep_jobs[deep_id] = {"deep_job_id": deep_id, "job_id": deep_id,
                                   "status": "processing", "source": "deep",
                                   "steps": [], "hypotheses": [], "candidates": [],
                                   "osm_candidates": [], "evidence": [],
                                   "conclusion": "", "can_pinpoint": False,
                                   "latitude": None, "longitude": None,
                                   "confidence": "low", "maps": {}}
            with _job_lock:
                globals()["_current_job_id"] = deep_id
            threading.Thread(target=run_deep_job, args=(deep_id, source_id, upload_path), daemon=True).start()
            return self._send_json({"deep_job_id": deep_id, "status": "processing"})

        if parsed.path == "/api/locate":
            with _job_lock:
                if _current_job_id is not None:
                    return self._send_json(
                        {"error": "Another photo is being processed right now. One photo at a time — please wait and try again."},
                        429,
                    )
            content_type = self.headers.get("Content-Type") or ""
            m = re.search(r"boundary=(.+)", content_type)
            if not m:
                return self._send_json({"error": "expected multipart upload"}, 400)
            filename, content = parse_multipart(body, m.group(1).encode())
            if content is None or len(content) == 0:
                return self._send_json({"error": "no photo uploaded"}, 400)
            if len(content) > MAX_BYTES:
                return self._send_json({"error": "photo is larger than 10 MB"}, 400)
            try:
                with Image.open(io.BytesIO(content)) as img:
                    fmt = img.format
                    img.verify()
            except Exception:
                return self._send_json({"error": "file is not a valid JPG, PNG or WebP image"}, 400)
            if fmt not in ALLOWED_FORMATS:
                return self._send_json({"error": f"unsupported image format: {fmt}"}, 400)
            job_id = uuid.uuid4().hex[:12]
            ext = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}[fmt]
            UPLOADS.mkdir(parents=True, exist_ok=True)
            upload_path = UPLOADS / f"{job_id}{ext}"
            upload_path.write_bytes(content)
            _jobs[job_id] = {
                "job_id": job_id, "status": "processing", "upload_path": str(upload_path),
                "filename": filename,
            }
            with _job_lock:
                globals()["_current_job_id"] = job_id
            threading.Thread(target=run_job, args=(job_id, upload_path), daemon=True).start()
            return self._send_json({"job_id": job_id, "status": "processing"})

        return self._send_json({"error": "not found"}, 404)


def main():
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default=os.environ.get("HOST", "127.0.0.1"))
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8000")))
    args = ap.parse_args()
    DATA.mkdir(parents=True, exist_ok=True)
    UPLOADS.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Photo Locator MVP running at http://{args.host}:{args.port}/  (admin: /admin)")
    print("No accounts, no payments. One photo at a time.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
