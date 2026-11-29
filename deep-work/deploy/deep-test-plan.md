# Deep-job test plan — Photo Locator MVP

**Status: PLAN ONLY. The deep feature is not merged, not deployed, and
not tested by this document.** This plan is for the team that merges the
deep job into `app.py`. The only deep tests that exist today are the
standalone mock tests in `test_deep_mock.py` in this same folder, which
test a mock state machine defined in that file — they do **not** test
merged deep code, and passing them must never be reported as "deep works".

## 1. What "deep" means here, and what it must not do

Deep is a second, queued investigation that runs **only after** the fast
path has finished without identifying the photo:

1. Fast path first: EXIF GPS, else one vision-model call (the current MVP).
2. If fast says `can_identify: false` (or `needs_model` is resolved and
   the model still cannot identify), the user may start **one** deep job
   for that same uploaded photo.
3. Deep runs geo-sleuth-style evidence steps — clue extraction, region
   hypotheses, OpenStreetMap (OSM) candidates, sun/shadow, terrain/skyline
   where applicable — and returns a report with a step log.
4. Deep must **never** return coordinates on weak evidence. That is the
   single most important invariant in this plan (see §5).

Non-goals for the first deep merge:

- No payment, no accounts, no multi-photo batching. The MVP's
  no-account, one-photo-at-a-time rule stays.
- No claim of a precise pin unless evidence meets the bar in §5.
- No live-provider test in the automated suite. All automated deep tests
  use mocks; live-provider checks are manual, one photo at a time, and
  are labelled as such.

## 2. Contract the merged deep API should follow (proposal)

The merged implementation may rename endpoints, but the test plan
assumes an API shaped like the existing fast API, so tests stay readable:

- `POST /api/deep` with JSON `{"job_id": "<fast job id>"}`.
  Returns `{"deep_id": "...", "status": "processing"}` on success.
  Returns HTTP 429 with a plain-language "another job is running" error
  if a fast job **or** another deep job is already running — mirroring
  `POST /api/locate` in `app.py`, which checks `_current_job_id` under
  `_job_lock` and returns 429.
- `GET /api/deep/<deep_id>` returns the deep job, with no upload path
  and no token, mirroring how `GET /api/job/<id>` strips `upload_path`:
  - `status`: `processing | done | failed | rate_limited | timed_out`
  - `steps`: ordered list of `{name, status, detail}` — one entry per
    evidence step, including failed and skipped steps, never only the
    successful ones.
  - `hypotheses`: list of `{place, reason, confidence}` (may be empty).
  - `osm_candidates`: list of `{name, latitude, longitude, source}`.
    These are **candidates to check**, not a conclusion.
  - `result`: the final gated result (see §5), or `null` while running.
  - `error`: human-readable error for `failed` / `rate_limited` /
    `timed_out`, with no token, no key, and no raw provider secret.
- `GET /api/status` should report busy while a deep job runs, so the
  upload page cannot start a fast job that would compete for the same
  model quota and the same single-worker slot.

Deep steps, in order (a step that does not apply must be `skipped`,
not silently omitted):

1. `exif_recheck` — re-run the geo-sleuth `exif.py` idea on the stored
   upload: confirm there really is no GPS. If GPS is found, deep stops
   and returns the EXIF result instead of investigating.
2. `clue_extraction` — detailed scene description (building, roof,
   vegetation, shoreline, sun/shadow direction, signs/text if any).
3. `hypothesis` — ranked region hypotheses with reasons, not a single
   guess presented as fact.
4. `osm_candidates` — OSM lookups for the top hypothesis only, with a
   per-query timeout (see §4). Candidates are listed, not chosen.
5. `sun_shadow` — only if a capture time is known; otherwise `skipped`
   with the reason "no capture time".
6. `terrain_skyline` — only if the photo shows a usable ridge/mountain
   line; otherwise `skipped` with a reason.
7. `evidence_review` — the gating step in §5. This step must run even
   when earlier steps failed, and it must be able to end the job as
   "not identified" with the evidence log intact.

## 3. Test fixtures (never use a real user's photo in automated tests)

- **Plain synthetic JPEG** (100×100, no EXIF): reuse the pattern in
  `tests/test_mvp.py` (`Image.new("RGB", ...)` saved as JPEG).
- **Synthetic GPS JPEG**: reuse the TIFF/GPS helper in
  `tests/test_mvp.py` — it builds a GPS IFD by hand and inserts it as an
  APP1 segment. Deep must short-circuit on this fixture (see §6, T1).
- **Stripped real-scene photo**: only for manual testing, never
  committed. Take a copy, re-save it with Pillow without EXIF, verify
  with the MVP's `read_exif` that GPS is `None`, then upload it through
  the real server. Delete the copy afterwards.
- **No fixtures may contain a real API key, a real token, or a real
  user's location.** Mock model answers use invented places
  ("Test Square, Test City" in the existing mock, "Mock Bay" in
  `test_deep_mock.py`).

## 4. Mock model server (follow the existing pattern)

`tests/test_mvp.py` already shows the pattern to copy: a
`ThreadingHTTPServer` on an ephemeral port, a handler that sleeps
briefly so lock tests are meaningful, and a canned
`/v1/chat/completions` JSON reply. The deep mock server needs four
modes, switched by a class variable or by request path — never by a
real provider:

| Mode | Behaviour | Expected deep outcome |
| --- | --- | --- |
| `ok_identified` | Valid JSON, `can_identify: true`, high confidence, named evidence | Job may proceed to evidence review; coordinates survive only if §5 passes |
| `ok_unidentified` | Valid JSON, `can_identify: false`, low confidence, generic clues only | Job ends `done`, result has `latitude: null`, no pin |
| `rate_limited` | HTTP 429, rate-limit body | Job ends `rate_limited` (not `failed`), slot released, log preserved |
| `malformed` | HTTP 200 with non-JSON text, or JSON with no `choices[0].message.content` | Job ends `failed`, result is `null`, no coordinates |
| `slow` | Sleep longer than the test's deep timeout, then answer | Job ends `timed_out`, slot released |

The mock server must be local-only, must not require a key, and must
not log any request body that could contain a real photo in a manual
test — keep request bodies out of test logs entirely.

## 5. The "never invent coordinates" tests (highest priority)

These tests must exist before deep is called done, and they must run
against the **merged** code, not just the mock in `test_deep_mock.py`:

- **T-weak-1 — low confidence + coordinates in the model reply.**
  Mock returns `latitude/longitude` with `confidence: "low"` and only
  generic clues. Assert the final job has `latitude is None`,
  `longitude is None`, `can_pinpoint is False`, and the step log still
  shows the model's clues. The model saying coordinates does not make
  them a result.
- **T-weak-2 — empty evidence.**
  Mock returns high confidence but an empty evidence list.
  Assert coordinates are stripped.
- **T-weak-3 — evidence score below threshold.**
  If the merged code scores evidence (the mock uses 0.7 as the bar),
  a result at 0.6 with coordinates must be stripped, even at
  "medium" confidence. If the merged code has no numeric score, the
  equivalent test is: one generic clue only ("tropical resort") must
  not produce a pin.
- **T-weak-4 — out-of-range coordinates.**
  Mock returns latitude 200 or longitude 300. Assert stripped, not
  clamped into a plausible-looking pin.
- **T-weak-5 — malformed JSON.**
  Mock returns non-JSON. Assert the job is `failed`, `result is None`,
  and no latitude/longitude appears anywhere in the job JSON.
- **T-weak-6 — OSM candidate ≠ conclusion.**
  Mock OSM returns a named resort near a hypothesised place, with no
  visual match to the photo (no building colour, roof, or shoreline
  match recorded). Assert the resort appears in `osm_candidates` but
  the final result is still unidentified. A candidate list is not a pin.
- **T-weak-7 — strong evidence keeps the pin (positive control).**
  Mock returns high confidence, a non-empty evidence list, and a score
  at/above the threshold, with in-range coordinates. Assert coordinates
  are kept and `can_pinpoint is True`. Without this test, the gating
  rule could silently strip every answer.

All seven must pass. A deep merge that passes only the positive control
and fails any weak-evidence test is not shippable.

## 6. Mock geo-sleuth scripts

Do not call the real geo-sleuth scripts in automated tests. Instead,
put fake scripts with the same filenames in a temporary directory and
point the merged deep runner at that directory (a `GEO_SLEUTH_SCRIPTS`
setting, or an injected runner object — the merged code must make this
injectable; "it shells out to a hardcoded path" is not testable):

| Fake script | Canned behaviour to test |
| --- | --- |
| `exif.py` | Exit 0 with `{"gps": null}` for the plain fixture; exit 0 with GPS for the GPS fixture (T1: deep short-circuits) |
| `clues.py` | Exit 0 with a small lookup table result; also a variant that exits 1 (step failure, job continues) |
| `osm.py` | Exit 0 with a small candidate JSON; also a variant that sleeps past the per-script timeout (job must time out, §7) |
| `sun.py` | Exit 0 with a sun-position JSON; also "no capture time" → the deep code must skip, not call it with a guessed time |
| `terrain.py` | Exit 0 with a skyline score; also a variant that exits 1 (step failure, job continues) |
| `poi.py` | Exit 0 with same-name candidates; exit 2 / empty output → candidates list is empty, not an error that invents a place |

For each fake script, test three things: (a) its stdout is parsed and
recorded in the step log, (b) its non-zero exit marks only that step
failed and the job continues to `evidence_review`, and (c) its stderr
is never shown to the user verbatim if it could contain paths or
provider details — record a short, safe summary instead.

## 7. Rate-limited, timeout, and one-deep-at-a-time tests

- **T-rate-1 — model 429 during clue extraction.**
  Mock model in `rate_limited` mode. Assert status `rate_limited`
  (not `failed`), slot released (a second deep job can then start),
  and the step log shows the steps completed before the 429.
- **T-rate-2 — model 429 during hypothesis (mid-job).**
  Mock model answers the first call, then 429s the second. Same
  assertions as T-rate-1. The UI copy must say "wait and try again",
  not "photo could not be identified".
- **T-time-1 — per-script timeout.**
  Fake `terrain.py` sleeps longer than the per-script timeout (use a
  short timeout in tests, e.g. 2 seconds, not the production value).
  Assert the step is `failed`, the job becomes `timed_out` only if
  the merged design says a script timeout aborts the job — otherwise
  assert the job continues and the timeout is recorded. The test must
  match the merged design's documented choice; it must not be written
  to pass either way.
- **T-time-2 — whole-job timeout.**
  Fake model in `slow` mode with a deep timeout of a few seconds in
  tests. Assert status `timed_out`, slot released, and no partial
  coordinates in the result.
- **T-time-3 — heartbeat / polling during a long job.**
  Start a deep job whose mock model sleeps ~3 seconds, poll
  `GET /api/deep/<id>` during it, and assert every poll returns
  `status: "processing"` with the current step list — the poll must
  never hang for the whole deep run.
- **T-lock-1 — second deep while one runs is 429.**
  Start a deep job (mock model sleeps ~2 seconds, as in the existing
  fast-path lock test), then start a second deep job. Assert the
  second is rejected with 429 and the first is unaffected.
- **T-lock-2 — fast upload while deep runs is 429.**
  Start a deep job, then `POST /api/locate`. Assert 429, mirroring the
  MVP's one-job rule. If the merged design instead allows fast uploads
  during deep, this test must be updated **and** the README updated
  with it — the two must not disagree.
- **T-lock-3 — slot released after every terminal state.**
  For each terminal state (`done`, `failed`, `rate_limited`,
  `timed_out`), start a deep job, drive it to that state, then start
  another deep job and assert it is accepted. A leaked slot is a
  stuck server.
- **T-lock-4 — deep for an unknown fast job id is 404.**
  `POST /api/deep` with a job id that does not exist must not create
  a deep job, must not start a worker, and must not hold the slot.

## 8. Deep-only entry conditions

- **T-entry-1 — deep after fast EXIF result.**
  Fast job with GPS returns `done`. A deep request for it must either
  be rejected ("already identified from GPS") or short-circuit to the
  EXIF result — and the test must assert whichever the merged design
  documents. It must not run a pointless investigation.
- **T-entry-2 — deep after fast unidentified result.**
  Fast job with `can_identify: false` and a stored upload. Deep must
  start and must reuse the stored upload, not ask for the photo again.
- **T-entry-3 — deep with no model configured.**
  Clear the admin config, finish a fast job as `needs_model`, then
  request deep. Assert a clear "no model configured" outcome, not a
  crash and not a fake result.
- **T-entry-4 — deep twice for the same fast job.**
  After a deep job finishes, a second deep request for the same fast
  job must either be rejected or start a fresh deep job with a new id
  — it must not overwrite the first deep job's log. Assert the first
  log is still retrievable.

## 9. Regression and redaction tests (run on every deep change)

- The existing fast-path suite (`python3 -m unittest discover -s tests -v`)
  still passes unchanged, including the EXIF GPS test, the no-model
  test, and the one-photo-at-a-time 429 test.
- No deep response, deep log, or error message contains an API token,
  an admin key, or the string of a real key used in a manual test.
  Test this by configuring the mock admin with a sentinel token value
  (e.g. `test-token-12345` in the existing test style) and asserting
  that sentinel never appears in any deep job JSON, step detail, or
  error string.
- No deep step detail contains the full filesystem path of the upload
  in a user-facing field (the existing fast API strips `upload_path`;
  deep must do the same).
- Uploaded photos are still stored only under `data/uploads/` in the
  MVP layout, and a deep job does not duplicate the upload into a
  second, forgotten location.

## 10. Manual test checklist (not automated, do once per deep change)

1. Start the real server, configure a mock/free model in `/admin`,
   upload a synthetic photo with no EXIF, run fast (expect
   unidentified), then run deep and watch the step log update live.
2. Repeat with the GPS synthetic fixture: deep must short-circuit
   (see T-entry-1).
3. Repeat with a stripped copy of a real scene photo (prepared as in
   §3, deleted afterwards): record honestly whether deep identified
   it, gave hypotheses only, or gave up — and whether any coordinate
   it returned was actually supported by the step log. "Deep gave
   hypotheses only" is a pass for v1; "deep invented a pin" is a fail.
4. Kill and restart the server mid-deep-job and record what happens
   to the job (see the deploy risk in `hostgator-deep-deploy.md`:
   in-memory jobs are lost on restart unless the merged design
   persists them).
5. Check disk use after a deep run: geo-sleuth cache, model cache, and
   uploads. Record the numbers; do not guess them in the release note.

## 11. What "deep is done" means

Deep v1 is done when **all** of §5, §7, §8, and §9 pass against merged
code, the manual checklist in §10 is completed with honest results,
and the README is updated to say: deep is queued and slow, deep may
return hypotheses only, and deep never returns a pin on weak evidence.
Until then, the correct status line is "deep test plan written; deep
not merged", which is what this document is.
