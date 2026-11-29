"""Admin config for the Photo Locator v6 backend.

Same shape as the v5 ``data/admin_config.json`` (base_url, model,
api_key) so the admin UI and the v5 config contract keep working,
but stored under this backend's own data directory — never the live
v5 ``data/admin_config.json``. This module never reads the live
config file and never prints a token.

Rules carried over from v5:
* the token is never sent back to the browser — only
  ``configured`` / ``has_token`` / a last-4 hint;
* a blank token on save preserves the saved one;
* ``ADMIN_KEY`` (env) gates saves when set.
"""
import json
import os
from pathlib import Path

CONFIG_FILENAME = "admin_config.json"


def config_path(data_dir):
    return Path(data_dir) / CONFIG_FILENAME


def load_config(data_dir):
    path = config_path(data_dir)
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text())
    except Exception:
        return {}


def save_config(data_dir, cfg):
    path = config_path(data_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cfg, indent=2))
    try:
        os.chmod(path, 0o600)
    except Exception:
        pass
    return cfg


def normalise_base_url(raw):
    """Same normalisation as v5 app.py / deep.py."""
    url = (raw or "").strip().rstrip("/")
    if url.endswith("/chat/completions"):
        url = url[: -len("/chat/completions")].rstrip("/")
    if not url.endswith("/v1"):
        url = url + "/v1"
    return url


def config_status(data_dir):
    """Public config status. Contains no token, ever."""
    cfg = load_config(data_dir)
    token = cfg.get("api_key") or ""
    return {
        "configured": bool(cfg.get("base_url") and cfg.get("model")),
        "has_token": bool(token),
        "token_hint": ("..." + token[-4:]) if len(token) >= 4 else "",
        "base_url": cfg.get("base_url") or "",
        "model": cfg.get("model") or "",
        "admin_key_required": bool(os.environ.get("ADMIN_KEY")),
    }


def save_admin_config(data_dir, payload):
    """Validate and save an admin config payload.

    Returns (ok, response_dict). On success the response is the v5
    shape plus additive preflight fields: ``preflight_ok`` and
    ``preflight_reason``. A model that fails the Agent Pass preflight
    is still saved (backwards compatible with v5), but it is flagged
    here and the model client refuses to call it — a 402 must never
    be how the user finds out (model-cost stream, preflight_model).
    """
    from model_client import preflight_for_call as preflight_model

    required_key = os.environ.get("ADMIN_KEY")
    if required_key and payload.get("admin_key") != required_key:
        return False, {"error": "admin key required"}
    base_url = (payload.get("base_url") or "").strip()
    model = (payload.get("model") or "").strip()
    if not base_url or not model:
        return False, {"error": "base_url and model are required"}
    old = load_config(data_dir)
    token = payload.get("api_key") or old.get("api_key") or ""
    save_config(data_dir, {"base_url": base_url, "model": model,
                           "api_key": token})
    ok, reason = preflight_model(model)
    status = config_status(data_dir)
    status["preflight_ok"] = ok
    status["preflight_reason"] = reason
    return True, {"ok": True, **status}
