# Deep backend core — for the Photo Locator MVP

This folder holds ONE standalone module, `deep.py`. It is not yet wired
into the main app, and it was built in parallel with other deep-work
pieces, so it deliberately touches no shared file.

## What it is

`deep.py` is the deep-investigation core that the main app can import
later. It mirrors `app.py`'s conventions:

- Jobs have `status` in `queued / processing / done / failed / rate_limited`,
  plus `steps`, `hypotheses`, `candidates`, `evidence`, `conclusion`,
  `latitude`, `longitude`, `confidence`, and `can_pinpoint`.
- One deep job at a time. `app.py` already has its own one-job lock;
  the integrator should gate deep starts with **that** lock. The
  `deep_lock` / `try_acquire_deep_job()` / `release_deep_job()` helpers
  in `deep.py` are for standalone use only — do not run both locks for
  the same job.
- A 429 is surfaced as `rate_limited`, not as a generic failure and not
  as "photo unidentifiable", exactly like `app.py` does.
- The public result (`DeepJob.to_public_dict()`) contains no server
  path and no token, ever.

## What it is NOT

- It is not a solved deep investigation. Deep v1 **never pinpoints**:
  `can_pinpoint` is always `False` and `latitude`/`longitude` are
  always `None` in `run_deep()`. Hypotheses and OSM candidates are
  leads to check visually, not a location claim.
- It does not read any config file, environment variable, or stored
  credential. The caller passes `base_url`, `model`, and `token` as
  arguments to `run_deep()` / `call_model()` for that one call only.
  Never log, return, or embed the token in a job, step, or error.
- It does not modify geo-sleuth. Scripts in
  `geo-sleuth/skills/geo-sleuth/scripts/` are invoked read-only via
  subprocess, and every failure (missing script, non-zero exit,
  timeout, unparseable output) is returned as data, not raised.

## Functions in deep.py

- `create_deep_job(source_job_id, photo_path)` — a queued `DeepJob`.
- `DeepJob` / `DeepStep` — dataclasses with `log_step()` and
  `to_public_dict()`. Steps are de-duplicated by name on re-run.
- `run_script(script_name, args, scripts_dir=None, timeout=60)` —
  runs one geo-sleuth script with a timeout. Rejects path traversal
  (bare `*.py` filenames only). Returns
  `{ok, stdout, stderr, returncode, error, parsed}` and never raises.
  `parsed` is the JSON-decoded stdout when it is a JSON object.
- `normalise_base_url(raw)` — same rule as `app.py`: strip a trailing
  `/chat/completions`, ensure the URL ends in `/v1`.
- `call_model(base_url, model, token, messages, ...)` — generic
  OpenAI-compatible `/chat/completions` caller. Sends a browser
  User-Agent, not Python-urllib's default, because some proxies sit
  behind Cloudflare, which returns 403 error 1010 for that default
  on image calls. Raises `DeepModelError` with `status_code` set for
  HTTP errors (429 included).
- `parse_json_response(text)` — parses model JSON, tolerating
  ``` fences and surrounding text.
- `image_to_base64_jpeg(path, max_edge=1024, quality=85)` — the same
  1024px cap `app.py` uses, so image token cost stays bounded.
- `call_vision_model(base_url, model, token, image_b64, prompt)` —
  one descriptive vision call, returning raw text.
- `run_deep(job, *, base_url, model, token, scripts_dir, model_caller,
  script_runner, timeout_per_script)` — the skeleton, in order:
  1. `exif-check` — geo-sleuth `exif.py` on the photo.
  2. `detailed-clue-extraction` — vision model describes the scene
     (building, vegetation, water, sky, shadows, signs). A descriptive
     prompt, not a location-JSON prompt: some free vision models
     answer descriptions but refuse a strict location task.
  3. `region-hypotheses` — text-only model call, up to 3 regions with
     reasons, explicitly unconfirmed, no invented coordinates.
  4. `osm-candidates` — only if a hypothesis carries an explicit bbox
     `[south, west, north, east]`: geo-sleuth `osm.py find` for
     `tourism` hotel/resort inside it. Without a bbox this step is
     skipped, not guessed — `osm.py find` needs a bbox, and a place
     name must first be resolved to coordinates (geo-sleuth `poi.py`)
     by the integrator.
  5. `final-report` — conclusion from whatever survived, or a plain
     statement that the photo could not be pinpointed.

  Each step logs failure and the run continues to the next step.
  Final status is `rate_limited` if any model step was rate-limited,
  `failed` only if every step failed or was skipped for lack of input,
  otherwise `done` — and `done` means the investigation finished, not
  that the photo was found.

  `model_caller` and `script_runner` are dependency-injection hooks
  with the same signatures as `call_model` / `run_script`, so tests
  can run `run_deep()` end-to-end with fakes and no real API key.

## How the main app should import it later (no app.py edit here)

```python
from deep_work.backend.deep import (
    create_deep_job, run_deep, try_acquire_deep_job, release_deep_job,
)

# Gate the start with app.py's existing one-job lock first, then:
deep_job = create_deep_job(source_job_id=fast_job_id, photo_path=upload_path)
# Pass the admin-configured values the app already holds in memory
# for this request only — deep.py must not be given a config path.
run_deep(deep_job, base_url=cfg["base_url"], model=cfg["model"],
         token=cfg["api_key"])
result = deep_job.to_public_dict()  # safe to send to the browser
```

Do not add a second lock, a second config reader, or a token field to
`DeepJob`. If a future step (satellite / street-view match) earns a
pinpoint, that step must attach its evidence and set `can_pinpoint`
explicitly — v1 must not be changed to guess one.

## Testing (mock only, no real API key)

`deep.py` was tested with a temporary mock-model server and fake
script runner (not committed here, per the parallel-work scope):
a mock `/chat/completions` server returning a scene description for
image calls and a hypotheses JSON for text calls, plus a fake
`run_script` returning a successful `exif.py` result and an OSM
candidate map. See the parent agent's test report for the exact
commands and results. Do not test this module with a real provider
key in a shared log.
