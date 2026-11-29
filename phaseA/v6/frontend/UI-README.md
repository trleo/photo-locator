# Photo Locator v6 — Frontend

Plain HTML/CSS/JS, no framework, no build step. Works from the existing
static server. Drop these four files into `static/` to replace the v5 UI
(`styles.css` is new; the server must serve it at `/styles.css` alongside
`/deep-ui.js` — see "Merge" below).

## Files

| File | What it is |
|---|---|
| `index.html` | Upload page: drag-and-drop zone, preview, fast result card, deep section |
| `styles.css` | Dark map-inspired theme (navy/teal/amber), mobile-first, print rules |
| `deep-ui.js` | Deep investigation renderer, v6 (keeps the v3 `window.DeepUI` API) |
| `admin.html` | Model settings + TokenHarbor Agent Pass preflight note |
| `UI-README.md` | This file |

## Preview (this folder only, no backend)

```bash
cd ~/workspace/photo-locator-mvp/phaseA/v6/frontend
python3 -m http.server 8899
# open http://127.0.0.1:8899/index.html and /admin.html
```

Checked 2026-11-29: all four files return HTTP 200, `node --check`
passes on `deep-ui.js`, both HTML files parse, and the render tests
below pass. The preview server has no API, so upload calls fail there
by design — the full flow needs the real app server on port 8001.

## Render tests (no browser needed)

`node /tmp/v6-ui-test.js` (kept in /tmp, not in the repo) runs
`DeepUI.render` in Node with a stub DOM against three payloads:

1. A v5-shaped payload (current backend) — renders checklist, missing
   evidence, falsification table, and the v6 panels in their
   "not yet available" state. Pass.
2. A v6-shaped payload (with `geoclip_candidates`, `mapillary_images`,
   `geometric_verification`, `cost`) — all four panels populate, with
   FAIL shown for the 16-match / 5-inlier case. Pass.
3. A payload containing `api_key`/`token` fields — the secret is
   stripped before rendering. Pass.

## Panels and where their data comes from

| Panel | Source field (deep job JSON) | When the backend does not send it |
|---|---|---|
| Result card + confidence meter | Fast job: `location_name`, `latitude`, `longitude`, `confidence`, `clues`, `reasoning`, `maps`, `exif`, `cost` | `cost` line is omitted; everything else is v1 behaviour |
| Scene-type badge | Deep job: `scene_type` | No badge when `unknown` |
| Evidence timeline | `steps` (name/status/detail) | Empty list, "running…" state |
| Forensic checklist | `forensic_checklist` (point/evidence) | Section omitted |
| Forensic rejections | `forensic_rejections` | Section omitted |
| Pinpoint gate | `pinpoint_gate` (pass/marker/evidence_types) | Section omitted |
| Mapillary reference images | `mapillary_images` (or `mapillary` / `mapillary_frames`): `thumb_1024_url`, `captured_at`, `lat`/`lng` or `geometry.coordinates`, `creator.username` | "No Mapillary reference images yet" + note that no coverage is not an error |
| GeoCLIP candidates | `geoclip_candidates` (or `geoclip`): `latitude`/`longitude`, `probability`, optional `place` | "No GeoCLIP candidates yet" + warning that top-1 can be 245 km off |
| Geometric verification | `geometric_verification` (or `verification`): `matches`, `inliers`, `inlier_ratio`, `reproj_px`, `pass`, `valid_model`, `method`, `note` | "No geometric verification yet" + the ≥12 inliers / ≥0.25 ratio rule |
| Missing evidence | `missing_evidence` (scene-type generic wording from v5) | Section omitted |
| Falsification table | `falsification_table` (place/status/atlas_trade/candidates) | Section omitted |
| Hypotheses | `hypotheses` (place/country/confidence/reason/resolved lat/lon) | "No hypotheses yet" |
| Ranked candidates | `ranked_candidates` + `verifications` (satellite score, image, matches/mismatches) | "No OpenStreetMap candidates yet" |
| Cost per job | Deep job `cost` (object or string) | Omitted |
| Printable report | `GET /api/deep/<id>/report`, button `#deep-report-btn` shown once a deep job id exists | Button hidden until then |

## Compatibility — nothing in the backend changes

- All element IDs the v5 page used are kept: `form`, `photo`, `preview`,
  `status`, `result`, `submit`, `modelStatus`, `deep-section`,
  `deep-start`, `deep-result`. The deep section is shown exactly as
  before, only when the fast job returns `can_identify === false`.
- All API calls are unchanged: `GET /api/config`, `POST /api/locate`,
  `GET /api/job/<id>`, `POST /api/deep`, `GET /api/deep/<id>` (3 s poll),
  `GET /api/deep/<id>/report`, `POST /api/admin/config`.
- `window.DeepUI` keeps its v3 API: `start`, `poll`, `stop`, `render`,
  `showDeepSectionIfNeeded`, `POLL_MS`.
- The v6 panels are additive: they read new fields if the backend
  sends them and degrade to an honest empty state if it does not.
  The gate, the checklist, and the "not pinpointed" warning are
  rendered from the same fields as v5, so no v5 behaviour is lost.

## Merge (for the parent, not done by this stream)

1. Copy `index.html`, `admin.html`, `deep-ui.js` into `static/`,
   and `styles.css` into `static/styles.css`.
2. In `app.py`, serve `/styles.css` the same way `/deep-ui.js` is
   served (around the existing `/deep-ui.js` route).
3. Restart the server, re-run `tests/test_mvp.py` + `tests/test_phase1.py`
   + `tests/test_checklist_v2.py` (must stay 30/30), then load the
   upload page and run one fast job and one deep job end to end.
4. Do not merge the v6 backend fields (`geoclip_candidates`,
   `mapillary_images`, `geometric_verification`, `cost`) by editing
   this UI — the backend stream owns those, and the UI already
   handles both their presence and their absence.

## Known limits

- Mapillary thumbnails are signed URLs from the API; they expire.
  The UI does not cache them.
- GeoCLIP probabilities are shown as given; the UI adds a distance
  from the fast answer only when both coordinates exist.
- The reprojection threshold (≤3.0 px) means different things for
  LightGlue (original pixels) and LoFTR (640 px downscaled space);
  the UI shows the number as sent and does not normalise it.
- Print CSS hides buttons and the dropzone; the printable evidence
  report is still the server-side `/api/deep/<id>/report` page.
