# Photo Locator — MVP

Upload **one photo at a time**. No account, no payment, no SaaS billing.

- Photo with GPS metadata (EXIF) → location instantly, no AI call.
- Photo without GPS → the admin-configured vision model tries to identify it.
  It must answer in JSON with a confidence level, and say honestly when it
  cannot reliably identify the photo. No invented street addresses.
- While one photo is being processed, a second upload is rejected (HTTP 429)
  until the first job finishes.

## What it is / is not

- This MVP has a **fast path** (EXIF + one vision-model call) and a
  **deep path** (see below). Deep is slow (minutes, not seconds) and
  may still end without a pinpoint — it never invents one.
- Use only your own photos, or photos you have permission to analyse.

## Deep investigation (v1, finished and tested 2026-10-29)

After a fast result says `can_identify=false`, the page shows a
"Run deep investigation" button. It calls:

```
POST /api/deep  { "job_id": "<fast job id>" }  -> { deep_job_id, status: "processing" }
GET  /api/deep/<deep_job_id>                   (poll every 3 seconds)
  -> status: processing | done | failed | rate_limited | needs_model
  -> steps: exif-check, detailed-clue-extraction, region-hypotheses,
     osm-candidates, final-report
  -> hypotheses (unconfirmed, no coordinates), candidates, evidence,
     conclusion, can_pinpoint (always false in v1), confidence
```

Deep v1 is in `deep.py` (imported by `app.py`), UI in
`static/deep-ui.js`, geo-sleuth scripts cloned under
`geo-sleuth/skills/geo-sleuth/scripts/` (read-only, MIT).
One deep job at a time, using the same one-job lock as fast jobs.

Tested 2026-10-29 on the GPS-stripped resort photo, with OpenRouter
free model nvidia/nemotron-3.5-super-vl:free: deep finished in ~60 s,
exif-check ok, clue extraction ok (detailed, accurate), 3 region
hypotheses (Croatia / Italy / Tunisia, labelled unconfirmed),
OSM step skipped (no hypothesis bbox), final result
**not pinpointed, confidence low**. That is the honest v1 result:
the hypotheses in that run did not include the true region, so
treating them as an answer would have been wrong.

## Deep v2 — accuracy pack (2026-10-29, tested, not deployed)

Added, in order: exif-check, OCR text (vision model as OCR proxy,
geo-sleuth `ocr.py` needs RapidOCR which is not installed here),
detailed clue extraction, ensemble second model (OpenRouter free
`google/gemma-4-26b-a4b-it:free`, non-blocking — a 429 there does
not fail the job), region hypotheses, POI resolution (Nominatim,
place-name cleaning for phrases like "X (e.g., Y)" and "A or B"),
OSM candidates (`osm.py find --out` JSON, GEO_PROXY wired in so
Overpass works on this VM), satellite verification (Esri tiles,
vision score vs the photo description, ranking only — satellite
cannot see facade colour, so v2 still never pinpoints on it alone),
final report.

Tested on the GPS-stripped resort photo, several runs:
- Fast job: now succeeds (max_tokens raised 800 -> 1500 and JSON
  parsing now uses first-object parsing, so trailing model notes
  no longer break it), still cannot identify, low confidence.
- Deep v2 runs: exif ok, OCR ok ("none" — correct), clue ok,
  ensemble often 429 on the free tier (logged, non-blocking),
  hypotheses unstable across runs on the free model (JSON, then
  line-format fallback, then a bogus "..." hypothesis — the
  fallback now rejects "..." and header junk), POI ok when
  hypotheses are clean place names, OSM/verification skipped
  when hypotheses fail or cannot be geocoded.
- Pipeline proven in isolation with a valid place: Nominatim
  "Amalfi Coast, Italy" -> OSM `osm.py find` returned 61
  hotel/resort candidates in ~39 s total, satellite patch fetched
  successfully. So the OSM/satellite code works; the bottleneck
  is free-model hypothesis generation, not the pipeline.
- Final deep result on this hard photo remains: **not pinpointed,
  low confidence, no coordinates claimed**. Deep v2 takes
  longer than v1 (up to ~10 min when OSM mirrors are slow, vs
  ~60 s for v1) because Overpass queries are slow through the
  proxy (curl timeout 210 s per mirror in geo-sleuth).
- Still not in v2: reverse-image search, street-view match,
  sun/shadow without a capture time, live step-by-step polling
  (steps only appear when the deep job finishes).

## Deep v3 — outstanding output (2026-10-30, tested, not deployed)

What changed vs v2, in output terms only — the investigation logic
is the same, the presentation is now checkable:
- **Live progress:** deep steps are published after every step
  (on_step callback in deep.py + app.py), so polling shows
  exif/OCR/clue/hypotheses/POI/OSM as they finish, not only a
  blank "processing" until the end. Verified: mid-run poll showed
  4 steps while still processing.
- **Satellite images, not just scores:** satellite patches are
  saved to data/satellite/<deep_id>-<n>.jpg and served at
  /api/satellite/<file>, so the UI and report show the actual
  768x768 satellite view next to its score, matches and mismatches.
- **Ranked candidates:** ranked_candidates (scored first) and
  leading_candidate are in the API; the UI shows score bars,
  not just a list.
- **Hypothesis cards with maps:** each resolved hypothesis links
  to OpenStreetMap and Google Maps at its centre; unresolved
  hypotheses say plainly "No coordinates — this is a region,
  not a pin."
- **Printable evidence report:** GET /api/deep/<id>/report is a
  standalone HTML page with photo, steps, hypotheses, ranked
  candidates with satellite images, conclusion, and "what would
  confirm a candidate". The uploaded photo is served at
  /api/photo/<fast_job_id> for the report (in-memory jobs only;
  after a server restart, re-upload to see it).
- **Frontend v3:** deep-ui.js rewritten — confidence meter,
  "Not pinpointed" warning box, evidence timeline with icons,
  hypothesis/candidate cards, verification bars, report link.

First full end-to-end v3 run on the stripped resort photo
(fast fc355ac4c8bc, deep cd81deb52d24): exif ok, OCR none,
clue ok, ensemble 429, hypotheses Amalfi Coast/Italy, Costa del
Sol/Spain, French Riviera/France (all resolved), OSM 20 candidates
(capped, all Amalfi Coast in this run), satellite verification
3/3 with scores 2/10 each — Hotel Bellevue, La Conchiglia,
L'Antico Convitto — with detailed mismatches (dense hills/cliffs,
no manicured lawn meeting a sandy beach, dense town not a single
pale-yellow building). That is a quality jump in a different way:
the output now *rejects* the leading candidates with evidence,
instead of just saying "not pinpointed". Still not pinpointed,
low confidence, no coordinates claimed. Report verified:
200, 18,291 bytes; satellite image verified: 200, 768x768 JPEG;
unit tests 4/4. Trade-off: this run was slow (tens of minutes,
mostly OSM through the proxy and slow free-model satellite calls).

## New photo test — fruit-market screenshot (2026-10-30)

User-supplied screenshot (1170x2532, 564 KB, screenshot date
2026:10:30 14:09:46, no GPS, no camera — so no EXIF fast path).
Fast job db9cd570d061: done, can_identify=false, low, source model.
Model clues: Bengali script on containers, Facebook UI in Bengali,
username read as a fruit market, checkered tiled walkway, high-rise
+ shacks. Its guess "Kamalapur / Falgun Bazar area, Dhaka" is
unproven — no coordinates, no evidence for Kamalapur specifically.
A second fast upload failed with "Model returned empty content"
(free-model flakiness, not a photo problem).
Deep job e2dc303b8b26 (first run): hypotheses step returned a bogus
{"place": "..."} from the JSON path — fixed in deep.py the same day
(same "..." filter as the line fallback, plus the hypotheses prompt
no longer says "coastal regions", which biased an inland market
photo). Deep job a9e810d924d6 (second run, fixed code): exif ok,
OCR ok (clean list, including the market name and the white-grapes
auction caption, though OCR misreads some Bangla words across runs),
clue ok, ensemble 429, hypotheses Hong Kong/China, Singapore,
Shanghai/China — all resolved, OSM 20 hotel candidates (all Hong
Kong in the capped list), satellite verification 3/3 at 0, 1, 1/10
(leading: Kwok Yan Hotel, Hong Kong, 1/10). Final: not pinpointed,
low, no coordinates claimed. Honest assessment: the hypotheses are
wrong for this photo — they ignore the Bengali script that the fast
job itself used to point to Bangladesh/Dhaka, and they chase
containers + high-rises to East Asian port cities. Satellite scores
correctly reject them (no container, no shoreline match), but the
OSM hotel/resort search is also the wrong category for a market /
container yard. Report verified 200 / 17,736 bytes, satellite
768x768 JPEG verified, tests 4/4. Copies: deep-report-newphoto.html,
satellite-kwok-yan-hotel.jpg.

## Deep v5 — Phase 1 app upgrade (2026-10-30, user: no manual research, only app)

Code only, no manual Street View walk, no web research, no new
dependencies (stdlib + Pillow only; no tesseract, no OpenCV on this VM):
- **Evidence separation in code:** OCR text split into scene / post /
  UI layers by keywords. UI lines (Follow, likes, comment bar,
  battery) are excluded from scene evidence; post lines (account,
  caption) are post metadata, not scene.
- **Expanded forensic checklist:** clothing (lungi/jersey/sandals),
  vehicle form (covered vans with hand-painted lettering, not stacked
  port boxes), road furniture (guardrail, lamp pole, wires), unfinished
  concrete shell, in addition to the v4 points.
- **Market-level hard filters:** Bengali script painted in-scene
  (OCR characters) now rejects non-Bengali Indian market cities
  (Mumbai, Delhi, Chennai, etc.), not just non-India countries.
  Komlapur ICD is flagged as a trade mismatch for fruit auction —
  a rail container depot is not a documented fruit market.
- **Dhaka market atlas in code:** Badamtoli, Karwan Bazar, Babubazar,
  Shyambazar, Jatrabari, Kamalapur ICD, with trade, commodities,
  truck origin, building and river/rail notes, and APPROXIMATE
  corridor bboxes (for candidate generation only, never a pinpoint).
- **Road-segment OSM:** for a Dhaka market photo, OSM is also queried
  per atlas segment (Badamtoli + Karwan for fruit auction), tagged by
  segment, round-robin capped with city candidates.
- **Deterministic pinpoint gate (v5):** a deep job may now pinpoint,
  but ONLY if all of: a legible atlas market marker in text (generic
  "Fruit Market" never counts), exactly one OSM candidate matching
  that marker, that market's trade pattern matching the scene, and no
  contradicting satellite score (<3). Confidence is high only with
  satellite >=7, else medium, radius ~200 m. If the gate fails, the
  job reports corridor + ranked candidates + a missing-evidence list,
  never a guessed pin.
- **Falsification table + missing evidence** in the API, deep-ui.js,
  and printable report, alongside the gate verdict.
- **Not in this upgrade, stated plainly:** Street View / Mapillary
  composition matching, reverse-image search, and geometric
  SIFT/ORB verification need external APIs or OpenCV/tesseract, which
  are not in this app's stack. Those remain gaps, not manual workarounds.

Tests: 13/13 pass (4 original + 9 new v5 deterministic tests in
tests/test_phase1.py, no model, no network).

## Deep v4 — forensic hypotheses (2026-10-30, user: hypotheses must cover every point like a forensic investigator)

Changes in deep.py, app.py, deep-ui.js:
- **Forensic checklist step** before hypotheses: built from
  description + OCR + ensemble by keyword/script detection.
  For the Komlapur photo it was 10 points: Bengali script/language
  (hard constraint), fruit-market trade/auction/porters, large
  containers, tall white multi-storey building, makeshift shacks/tarp
  stalls, tiled/checkered walkway, men walking + porter carrying a
  box, no significant vegetation, clear blue sky + long shadows,
  and EXCLUDED screenshot UI (time, battery, likes, Follow, comment
  bar) — explicitly not scene evidence.
- **Hypotheses must account for every point:** prompt now requires
  per-hypothesis forensic {matches, contradictions, unexplained,
  verdict}. A verdict of contradicted is dropped, not kept.
- **Code validation, not just model promise:** if Bengali script
  (U+0980-U+09FF or the word Bengali/Bangla) is present, any
  hypothesis whose country is not Bangladesh or India is dropped
  and recorded as a forensic rejection.
- **Script-derived hypothesis:** if the model never proposes
  Bangladesh despite Bengali script, Dhaka, Bangladesh is added
  as a low-confidence, unconfirmed, script-derived hypothesis —
  a lead to check, not a claim.
- **Market OSM category:** if the checklist mentions a market,
  osm.py find uses ["amenity"="marketplace"] instead of
  tourism hotel/resort.
- **Checklist + rejections in output:** forensic_checklist and
  forensic_rejections are in the API, in deep-ui.js v3, and in the
  printable report.

Test on the Komlapur photo, forensic run 1 (deep 784844ed53b1):
model proposed Sihanoukville/Cambodia, Lagos/Nigeria, Mumbai/India.
Forensic code rejected Cambodia and Nigeria (Bengali script),
kept Mumbai, OSM returned 20 Mumbai markets (marketplace category
worked: bhaji & machhi market, Sabji Market, Bandra Market, etc.),
satellite verification mostly failed (2 JSON failures, 1 placeholder
0/10 for Mahila Fish Market, Mahim). Not pinpointed, low.
Forensic run 2 (deep 69e1d488f5c6, with script derivation): model
proposed Lagos/Nigeria, Nairobi/Kenya, Mumbai/India. Rejections:
Lagos, Nairobi. Kept: Mumbai, plus script-derived Dhaka, Bangladesh.
POI resolved both (Mumbai 19.055, 72.869; Dhaka 23.764, 90.389).
OSM returned 20 candidates — all Mumbai, Dhaka dropped by the
old first-20 cap. That cap flaw was found in this test and fixed
in code the same day: cap is now round-robin per area, so a later
area is no longer dropped entirely. Direct OSM check after the fix:
Dhaka bbox (forensic run bbox) marketplace filter returned 197
candidates, including Karwan Bazar Fish Market and New Market —
so Dhaka markets do exist in OSM for a future run. Satellite
verification in run 2 produced no scores (3 JSON failures on the
free model). Final forensic result: still NOT pinpointed, low,
no coordinates claimed, and NOT Komlapur specifically — city-level
Dhaka is now in the hypotheses, area-level Komlapur is not.
Fast job in run 2 also failed with malformed JSON, even though its
partial output said Bangladesh, Chittagong port, medium, can_identify
true — another free-model instability, and Chittagong is wrong vs
Komlapur ground truth. Tests 4/4 after all v4 changes. Copies:
deep-report-forensic.html.

## Level-10 forensic dossier (2026-10-30, user: still level 2/10, use full power, as many subagents as possible)

9 parallel agents, one angle each, reports in
deep-work/forensic-v4/ (3,053 lines total) + LEVEL-10-DOSSIER.md:
clothing, appearance, vehicles, architecture, language, market,
light-climate, image-forensics, elimination matrix. Key results:
Bengali script on 3+ trucks is a hard regional constraint (Bangladesh
or Bengali-speaking eastern India); page name corrected from
"Falgun Bazar" misreading to ফলের বাজার = generic "Fruit Market",
not a place; caption = white grapes at auction, truncated, no place;
vehicles are hand-painted Bangladeshi covered vans, road-level, not
a port terminal; architecture fits Dhaka-or-Mumbai, strongly against
Hong Kong/Singapore as a combined scene; light/shadow = flat lowland
daytime, no city/date from light alone; screenshot EXIF date is
screenshot date, GPS empty, UI excluded. Elimination ranked Komlapur
20/20 and Karwan Bazar 19/20, all foreign candidates contradicted —
BUT with a disclosed limit: agents inherited context containing the
user ground truth, so this is a structured evidence audit, not a
blind replication; market agent says Komlapur as a named hall is
unproven (no rail/station/ICD visible, no named hall documented)
and Komlapur vs Karwan Bazar are indistinguishable on visible
evidence alone. Honest conclusion: Dhaka-area wholesale fruit-market
truck corridor, not a Komlapur pinpoint from this screenshot alone.

Remaining gaps (not hidden):
- Free-model hypotheses are the bottleneck: they change run to
  run and sometimes cannot be parsed or geocoded at all. A
  stronger paid model, or a model that reliably returns JSON,
  is the next real accuracy jump — more prompt tweaks on the
  free tier will not fix this.
- No reverse-image search, no street-view match, no sun/shadow
  check without a capture time.
- Deep steps only appear when the job finishes; live progress
  polling is still to be added.

## Run it locally

Requirements: Python 3.10+ and Pillow (`pip install Pillow` if needed).
No other dependencies — the rest is Python standard library.

```bash
cd photo-locator-mvp
python3 app.py
# open http://127.0.0.1:8000/
# admin: http://127.0.0.1:8000/admin
```

Or:

```bash
./run.sh
```

## Admin: set the AI model

Open `/admin` and set:

- **Base URL** — any OpenAI-compatible base URL, e.g.
  `https://api.openai.com/v1`, or a local Ollama server
  `http://localhost:11434/v1`. The app appends `/chat/completions`.
- **Model name** — must be a vision-capable model on that provider.
- **API token / key** — saved on the server in `data/admin_config.json`
  (mode 0600). It is **never** sent back to the browser; `/api/config`
  only reports whether a token is saved, plus its last 4 characters.
  Leaving the token field blank when saving keeps the old token.

Optional admin protection for a public server:

```bash
ADMIN_KEY=your-secret-key python3 app.py
```

When `ADMIN_KEY` is set, saving model settings requires that key.
For a truly public deployment, also put `/admin` behind your own
authentication (for example, Nginx basic auth) — the MVP page alone
is not a login system, by design, since end users need no account.

## How it works

```
POST /api/locate  (multipart, field "photo", JPG/PNG/WebP, max 10 MB)
  -> { job_id, status: "processing" }   (429 if another job is running)
GET  /api/job/<job_id>                   (poll every 2 seconds)
  -> status: processing | done | needs_model | failed
  -> source: exif | model | none
  -> location_name, country, city, area, latitude, longitude,
     confidence (low/medium/high), can_identify, clues, reasoning,
     maps: { openstreetmap, google_maps }, exif: { camera, taken_at }
GET  /api/config   -> configured, model, base_url, has_token (no token)
POST /api/admin/config -> save base_url + model + token
GET  /api/status   -> { busy: true/false }
```

Uploaded photos are saved under `data/uploads/` on the server for this
MVP. Delete them manually if you do not want them kept. Add auto-delete
before any public launch.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

Tests spin up the real app plus a mock OpenAI-compatible server, and cover:
health/home page, EXIF GPS without any model, no-model-configured message,
mock-model result, and the one-photo-at-a-time rejection (429).

## Deploy to HostGator VPS (later, when you are ready)

Shared hosting will not work for this (no root, no long-running workers).
Use a self-managed VPS — Snappy 2000 minimum, Snappy 4000 recommended
(4 vCPU / 8 GB RAM / 200 GB NVMe) — with:

1. Ubuntu/AlmaLinux, Python 3.10+, Pillow, Nginx.
2. The app running under systemd, behind Nginx with HTTPS (Let's Encrypt).
3. `ADMIN_KEY` set, and `/admin` protected.
4. The app bound to `0.0.0.0` on the VPS, e.g.
   `HOST=0.0.0.0 PORT=8000 python3 app.py`, proxied by Nginx on port 443.
5. No GPU on HostGator VPS, so model ranking stays on CPU / via the
   provider's API — keep deep jobs queued, one at a time, as in this MVP.
