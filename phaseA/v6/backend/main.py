"""Photo Locator v6 — FastAPI backend.

Same endpoints and public JSON shapes as the v5 stdlib server, so
the existing UI keeps working, plus additive fields:
  fast job:  ``cost`` (per-job cost summary, nulls when unknown),
             ``sha256`` provenance hash (public; it identifies the
             file, not the user)
  deep job:  ``scene_type``, ``mapillary_images``,
             ``geoclip_candidates``, ``verification``, ``cost``,
             plus the v5 ``pinpoint_gate`` / ``missing_evidence`` /
             ``falsification_table`` / ``evidence_layers``.

Persistence: SQLite (platform stream store.py, copied here as the
basis). Jobs survive a restart; crash recovery requeues
interrupted deep jobs. Postgres + PostGIS is the deployment
target — see phaseA/platform/MIGRATION.md; nothing in this app's
public API is SQLite-specific.

Queue: POST /api/deep enqueues and returns immediately (202,
status "queued"). It never 429s because another job is running.
One deep job runs at a time in the worker thread; the 300 s
overall deadline and the per-step budgets come from the
model-cost stream, and a timeout leaves a partial report.

This module never reads the live v5 admin config. Config lives
under this backend's data directory (config.py).
"""
import hashlib
import io
import json
import os
import threading
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse

from PIL import Image

BASE = Path(__file__).resolve().parent
# backend/ -> v6/ -> phaseA/ -> photo-locator-mvp/ : parents[0] is
# the immediate parent, so the MVP root is parents[2].
MVP_ROOT = BASE.parents[2]
STATIC = MVP_ROOT / "static"
DATA_DIR = Path(os.environ.get("V6_DATA_DIR") or (BASE / "data"))
UPLOADS = DATA_DIR / "uploads"
SATELLITE_DIR = DATA_DIR / "satellite"

MAX_BYTES = 10 * 1024 * 1024
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}

_worker_stop = threading.Event()
_worker_thread = None


def _get_store(request: Request):
    return request.app.state.store


def _public_fast_job(store, job):
    """Public fast job + v6 additive fields (cost, sha256)."""
    public = dict(job)
    public.pop("upload_path", None)
    extras = store.get_extras(job["job_id"], "fast")
    public["cost"] = extras.get("cost")
    public["sha256"] = extras.get("sha256")
    exif = extras.get("exif")
    if exif is not None:
        public["exif"] = exif
        if exif.get("gps"):
            public["exif"] = dict(exif)
            public["exif"]["gps"] = list(exif["gps"])
    return public


def _public_deep_job(store, deep):
    """Public deep job + v6 additive fields from the extras table."""
    public = dict(deep)
    public["osm_candidates"] = public.get("candidates") or []
    public["ranked_candidates"] = (
        public.get("ranked_candidates") or public.get("candidates") or [])
    extras = store.get_extras(deep["deep_job_id"], "deep")
    for key in ("scene_type", "scene_classification", "pinpoint_gate",
                "missing_evidence", "falsification_table",
                "evidence_layers", "forensic_checklist",
                "forensic_rejections", "leading_candidate",
                "verifications", "verification", "cost",
                "geoclip_candidates", "mapillary_images"):
        if key in extras:
            public[key] = extras[key]
    if "ranked_candidates" in extras:
        public["ranked_candidates"] = extras["ranked_candidates"]
    return public


def create_app(data_dir=None, run_worker=True):
    """App factory. ``data_dir`` overrides the data directory
    (tests use a tmp dir). ``run_worker=False`` keeps the worker
    thread out of unit tests; the API still enqueues."""
    from config import config_status, load_config, save_admin_config
    from store import Store
    from deep_queue import worker_loop

    data_dir = Path(data_dir) if data_dir else DATA_DIR
    uploads = data_dir / "uploads"
    satellite_dir = data_dir / "satellite"
    uploads.mkdir(parents=True, exist_ok=True)
    satellite_dir.mkdir(parents=True, exist_ok=True)
    store = Store(data_dir / "photo-locator.db")
    recovery = store.requeue_interrupted()
    store.record_server_event("started", f"requeued={recovery}")

    @asynccontextmanager
    async def lifespan(app):
        stop = threading.Event()
        app.state.worker_stop = stop
        if run_worker and os.environ.get("V6_DISABLE_WORKER") != "1":
            def _runner(deep_job_id, _store):
                from worker import run_deep_v6
                return run_deep_v6(deep_job_id, _store, data_dir=data_dir)

            thread = threading.Thread(
                target=worker_loop,
                args=(store, _runner),
                kwargs={"stop_event": stop, "worker_id": "v6-worker-1"},
                daemon=True)
            thread.start()
            app.state.worker_thread = thread
        yield
        stop.set()

    app = FastAPI(title="Photo Locator v6", lifespan=lifespan)
    app.state.store = store
    app.state.data_dir = data_dir

    # ------------------------------------------------------------ static
    @app.get("/")
    async def index():
        return FileResponse(STATIC / "index.html", media_type="text/html")

    @app.get("/admin")
    async def admin():
        return FileResponse(STATIC / "admin.html", media_type="text/html")

    @app.get("/deep-ui.js")
    async def deep_ui():
        return FileResponse(STATIC / "deep-ui.js",
                            media_type="application/javascript")

    # ------------------------------------------------------------ config
    @app.get("/api/config")
    async def api_config():
        return config_status(data_dir)

    @app.post("/api/admin/config")
    async def api_admin_config(request: Request):
        try:
            payload = await request.json()
        except Exception:
            return JSONResponse({"error": "invalid JSON"}, status_code=400)
        ok, response = save_admin_config(data_dir, payload or {})
        return JSONResponse(response, status_code=200 if ok else 400)

    # ------------------------------------------------------------ health
    @app.get("/api/health")
    async def api_health(request: Request):
        store = _get_store(request)
        try:
            snap = store.health_snapshot(
                model_configured=config_status(data_dir)["configured"])
            snap["worker_running"] = (
                getattr(request.app.state, "worker_thread", None) is not None
                and request.app.state.worker_thread.is_alive())
            return snap
        except Exception as exc:
            return JSONResponse({"ok": False, "error": str(exc)[:200]},
                                status_code=503)

    @app.get("/api/status")
    async def api_status(request: Request):
        store = _get_store(request)
        return {"busy": store.queue_depth() > 0 or
                bool(store.queue_status().get("running")),
                "queue_depth": store.queue_depth()}

    # ------------------------------------------------------------ files
    @app.get("/api/photo/{job_id}")
    async def api_photo(request: Request, job_id: str):
        store = _get_store(request)
        job = store.get_job(job_id, public=False)
        if not job or not job.get("upload_path"):
            return JSONResponse({"error": "photo not found"}, status_code=404)
        path = Path(job["upload_path"])
        if not path.is_file():
            return JSONResponse({"error": "photo not found"}, status_code=404)
        ext = path.suffix.lower()
        media = {".jpg": "image/jpeg", ".jpeg": "image/jpeg",
                 ".png": "image/png", ".webp": "image/webp"}.get(
                     ext, "application/octet-stream")
        return FileResponse(path, media_type=media)

    @app.get("/api/satellite/{name}")
    async def api_satellite(name: str):
        if not name or name != Path(name).name:
            return JSONResponse({"error": "satellite image not found"},
                                status_code=404)
        path = satellite_dir / name
        if not path.is_file():
            return JSONResponse({"error": "satellite image not found"},
                                status_code=404)
        return FileResponse(path, media_type="image/jpeg")

    # ------------------------------------------------------------ jobs
    @app.get("/api/job/{job_id}")
    async def api_job(request: Request, job_id: str):
        store = _get_store(request)
        job = store.get_job(job_id, public=True)
        if job is None:
            return JSONResponse({"error": "job not found"}, status_code=404)
        return _public_fast_job(store, job)

    @app.post("/api/locate")
    async def api_locate(request: Request, photo: UploadFile = File(...)):
        from config import load_config
        from model_client import locate_with_model

        store = _get_store(request)
        content = await photo.read()
        if not content:
            return JSONResponse({"error": "no photo uploaded"}, status_code=400)
        if len(content) > MAX_BYTES:
            return JSONResponse({"error": "photo is larger than 10 MB"},
                                status_code=400)
        try:
            with Image.open(io.BytesIO(content)) as img:
                fmt = img.format
                img.verify()
        except Exception:
            return JSONResponse(
                {"error": "file is not a valid JPG, PNG or WebP image"},
                status_code=400)
        if fmt not in ALLOWED_FORMATS:
            return JSONResponse({"error": f"unsupported image format: {fmt}"},
                                status_code=400)
        job_id = uuid.uuid4().hex[:12]
        ext = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}[fmt]
        path = uploads / f"{job_id}{ext}"
        path.write_bytes(content)
        sha256 = hashlib.sha256(content).hexdigest()
        store.create_job(job_id, filename=photo.filename or "photo",
                         upload_path=str(path), sha256=sha256)
        store.set_extra(job_id, "fast", "sha256", sha256)
        # EXIF fast path (same rules as v5, via the legacy reader).
        sys_path_added = False
        try:
            import sys
            if str(MVP_ROOT) not in sys.path:
                sys.path.insert(0, str(MVP_ROOT))
                sys_path_added = True
            import app as legacy_app
            exif = legacy_app.read_exif(path)
        except Exception:
            exif = {"gps": None, "camera": "", "taken_at": ""}
        store.set_extra(job_id, "fast", "exif",
                        {"gps": list(exif["gps"]) if exif.get("gps") else None,
                         "camera": exif.get("camera", ""),
                         "taken_at": exif.get("taken_at", "")})
        if exif.get("gps"):
            lat, lon = exif["gps"]
            store.update_job(
                job_id, status="done", source="exif",
                location_name="Location from photo metadata (GPS)",
                latitude=lat, longitude=lon, confidence="high",
                can_identify=True,
                clues=["GPS coordinates embedded in the photo (EXIF)"],
                reasoning="This photo still contains GPS metadata, so no AI guess was needed.")
            store.set_extra(job_id, "fast", "cost", {
                "calls": 0, "list_cost_usd": 0.0,
                "allowance_charge_usd": 0.0,
                "note": "EXIF fast path: no model call, no cost."})
            return {"job_id": job_id, "status": "processing"}
        cfg = load_config(data_dir)
        if not cfg.get("base_url") or not cfg.get("model"):
            store.update_job(
                job_id, status="needs_model", source="none",
                can_identify=False, confidence="low",
                reasoning="No GPS metadata in this photo, and no AI model is "
                          "configured yet. Ask the admin to set a model in "
                          "/admin (base URL + token + model name), then try again.",
                clues=[])
            return {"job_id": job_id, "status": "processing"}
        # Model path runs in a thread so the API returns immediately,
        # as v5 did; the job row is updated when it finishes.
        from model_client import image_to_base64_jpeg

        def _run_model():
            try:
                result, cost = locate_with_model(
                    cfg, image_to_base64_jpeg(path), store=store, job_id=job_id)
                lat, lon = result.get("latitude"), result.get("longitude")
                if not result.get("can_identify") or lat is None or lon is None:
                    store.update_job(
                        job_id, status="done", source="model",
                        location_name=result.get("location_name"),
                        country=result.get("country"), city=result.get("city"),
                        area=result.get("area"), latitude=None, longitude=None,
                        confidence="low", can_identify=False,
                        clues=result.get("clues") or [],
                        reasoning=result.get("reasoning") or
                        "The model could not reliably identify this photo.")
                else:
                    store.update_job(
                        job_id, status="done", source="model",
                        location_name=result.get("location_name"),
                        country=result.get("country"), city=result.get("city"),
                        area=result.get("area"), latitude=lat, longitude=lon,
                        confidence=result.get("confidence") or "medium",
                        can_identify=True, clues=result.get("clues") or [],
                        reasoning=result.get("reasoning") or "")
                store.set_extra(job_id, "fast", "cost", {
                    "calls": 1,
                    "list_cost_usd": cost["list_cost_usd"] if cost else None,
                    "allowance_charge_usd": cost["allowance_charge_usd"] if cost else None,
                    "note": ("Cost is null when the provider reported no "
                             "usage; never invented.")})
            except Exception as exc:
                message = str(exc)
                if "429" in message:
                    store.update_job(
                        job_id, status="rate_limited",
                        error="The AI provider is rate-limiting requests right now "
                              "(HTTP 429). Wait a while and try again, or check the "
                              "provider balance/quota.")
                else:
                    store.update_job(job_id, status="failed", error=message[:500])

        threading.Thread(target=_run_model, daemon=True).start()
        return {"job_id": job_id, "status": "processing"}

    # ------------------------------------------------------------ deep
    @app.post("/api/deep")
    async def api_deep(request: Request):
        try:
            payload = await request.json()
        except Exception:
            return JSONResponse({"error": "invalid JSON"}, status_code=400)
        source_id = (payload or {}).get("job_id") or ""
        store = _get_store(request)
        source = store.get_job(source_id, public=False)
        if not source:
            return JSONResponse({"error": "fast job not found"}, status_code=404)
        upload_path = source.get("upload_path")
        if not upload_path or not Path(upload_path).is_file():
            return JSONResponse(
                {"error": "photo file for that job is no longer available"},
                status_code=404)
        deep_id = uuid.uuid4().hex[:12]
        store.create_deep_job(deep_id, source_job_id=source_id)
        store.enqueue_deep(deep_id)
        # 202: queued, never 429 because another job is running.
        return JSONResponse({"deep_job_id": deep_id, "status": "queued"},
                            status_code=202)

    @app.get("/api/deep/{deep_id}")
    async def api_deep_get(request: Request, deep_id: str):
        store = _get_store(request)
        deep = store.get_deep_job(deep_id, public=True)
        if deep is None:
            return JSONResponse({"error": "deep job not found"}, status_code=404)
        return _public_deep_job(store, deep)

    @app.get("/api/deep/{deep_id}/report")
    async def api_deep_report(request: Request, deep_id: str):
        from report import deep_report_html

        store = _get_store(request)
        deep = store.get_deep_job(deep_id, public=True)
        if deep is None:
            return JSONResponse({"error": "deep job not found"}, status_code=404)
        return HTMLResponse(deep_report_html(deep_id, _public_deep_job(store, deep)))

    return app


app = create_app()


def main():
    import uvicorn

    uvicorn.run("main:app", host=os.environ.get("HOST", "127.0.0.1"),
                port=int(os.environ.get("PORT", "8001")))


if __name__ == "__main__":
    main()
