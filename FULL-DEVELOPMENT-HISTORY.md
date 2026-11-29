# Photo Locator — Full Development History, From Scratch to Current Stage

**Project:** Photo Locator MVP
**Location in workspace:** `~/workspace/photo-locator-mvp/`
**Written:** 2026-10-30 (Asia/Dhaka)
**Status at time of writing:** Built, tested locally, NOT deployed. No production
deployment, no public link, no SaaS, no payment system — by explicit user
instruction (see Section 3).
**What this document is:** The complete development story of the application
itself — where the idea came from, every stage it went through, what was
built, what broke, what was fixed, what it can and cannot do today, and what
comes next. Test analysis is included (Section 11), but it is not the whole
story: the tests were the way each stage was checked, not the product itself.
**What this document deliberately does NOT contain:** No API keys, no tokens,
no passwords, no private GPS coordinates from any test photo. Model tokens
live only in the server-side file `data/admin_config.json` (mode 0600, never
returned to the browser). GPS coordinates from the original resort test photo
are intentionally omitted; its location is named only as a benchmark place name.

---

## 1. The starting point — what the user asked for

The user started by asking for a GitHub project that can identify where a
photo was taken, from various metrics (location clues inside the image,
not just a file name).

The work therefore began with research, not code:

- Searched GitHub for photo-geolocation projects.
- The verified match was **Oldcircle/geo-sleuth** — https://github.com/Oldcircle/geo-sleuth
  - Checked on GitHub on 2026-10-29: MIT licence, 4,473 stars, 583 forks,
    created 2026-09-18.
  - Important discovery: it is **an agent skill, not an instant API**. It is
    a set of investigation methods for an AI agent to follow, not a service
    that returns coordinates in seconds.
  - Its methods: EXIF metadata, OCR and reverse image search, OpenStreetMap
    geometry, terrain and elevation, satellite imagery, street view,
    shadows and sun position, and spatial geometry.
  - Its own blind investigations reportedly took roughly 32–72 minutes
    each. That fact shaped the whole product shape that followed: a fast
    tier plus a slower, queued deep tier, instead of promising instant
    pinpointing.

No other project was chosen. Geo-sleuth became the method library that the
MVP's deep investigation was built from.

---

## 2. The hosting question — answered before any code

Before building, the user asked about HostGator, because that was a hosting
option they had in mind. The assessment given on 2026-10-29 was:

- **Shared HostGator will NOT work** for this kind of app. Reasons: no root
  access, no long-running worker processes, no system packages such as
  Playwright/Chromium.
- What would be needed instead: a self-managed HostGator VPS with root SSH.
- Minimum prototype: **Snappy 2000** — 2 vCPU / 4 GB RAM / 100 GB NVMe.
- Recommended if it becomes a real SaaS later: **Snappy 4000** — 4 vCPU /
  8 GB RAM / 200 GB NVMe.
- Other needs for a real deployment: a domain, HTTPS, Nginx, a supervised
  queue/worker, SQLite at first (PostgreSQL for SaaS), server-side LLM API
  credentials, and outbound access to OSM, terrain and LLM APIs.
- Web-source prices checked on 2026-10-29: Snappy 2000 $4.18/month
  promotional, renewing $9.35/month; Snappy 4000 $8.36/month promotional,
  renewing $18.70/month. Conversion used at the time: 124 taka = $1
  (renewals ≈1,160 and ≈2,320 taka/month). A `.com` domain ≈1,500–2,200
  taka/year; Let's Encrypt SSL free; geo-sleuth and OpenStreetMap free
  within rate limits.
- SSLCommerz official pricing checked on 2026-10-29: Basic setup 25,500
  taka one-time, non-refundable, plus 2.5% per successful transaction
  (3.5% for AMEX).
- AI cost figures at that stage were **planning estimates, not measured
  invoices**: fast check ≈$0.02–$0.10/photo; deep check ≈$1–$5+/photo.
  The user's original idea of 10 taka per identification was assessed as
  sustainable only for a very cheap fast check, not for deep investigations.
- No pricing decision was made. Nothing was purchased.

Unresolved at that point: whether the user already had HostGator, and
Snappy 2000 vs 4000. That question was deliberately left open, because
the next decision changed the whole scope (Section 3).

---

## 3. The scope decision that defined the MVP — 2026-10-29

The user then gave the decisive scope instruction, in their own words in
substance: **"First prepare the MVP, no SaaS or payment system will be
there. Keep an option to upload image for the user. No account needed,
one photo at a time, and the admin will be able to set AI model with any
base URL and token."**

That single instruction fixed the product:

- **No accounts.** Anyone can upload, no sign-up, no login for users.
- **One photo at a time.** A second upload while one is processing is
  rejected with HTTP 429. This is a deliberate limit, not a bug.
- **Upload is the whole user interface.** No gallery, no history, no
  social features.
- **Admin-configurable model.** The admin (not the user) sets any
  OpenAI-compatible model by base URL, model name, and token. The token
  is stored only server-side, never returned to the browser.
- **No SaaS, no payments, no pricing plans, no SSLCommerz integration**
  in the MVP. Those were deferred, not forgotten — they are listed in
  Section 13 as deferred work.
- **No production deployment yet.** The operative instruction from
  2026-10-29, repeated since, is: **"No need production deployment now.
  First finish it, test it, tell me result then anything else."**
  So: build, test, report — and only then decide about any public link,
  hosting purchase, or exposure. That instruction has been followed
  throughout: the app runs locally in this workspace only.

Other standing user instructions that shaped development:

- The user prefers **multi-agent orchestration** for coding, design and
  development work, and repeatedly asked for parallel agents with
  separate output folders so agents do not overwrite shared files.
- The user set a high quality bar: placeholder art, cartoon shortcuts
  and unverified claims were to be rejected; failures must be shown
  with evidence, never dressed up as a confident pin.
- The user later added, on 2026-10-30: **"no manual research, only app"**
  — meaning after that point, work was to be in the app code itself,
  not manual browser walks or manual investigations (Section 10).

---

## 4. Architecture — what was actually built

### 4.1 Stack (deliberately minimal)

- **Python standard library + Pillow only.** No web framework, no
  external database, no Node, no frontend build step.
- Why: the app must be runnable with a single command, easy to inspect,
  and free of dependency risk. That choice also set hard limits later:
  no OpenCV (so no SIFT/ORB geometric verification), no tesseract (so
  no local OCR), no Playwright/Chromium in the app itself.
- The local test server is usually run as:
  `python3 app.py --port 8001` from the MVP folder.
- Jobs are **in memory**. A server restart loses job IDs and needs a
  fresh upload. Configuration on disk survives restarts. Background
  servers in this VM are repeatedly killed by runtime restarts; the
  operational workaround is simply to restart and re-check health.

### 4.2 Files

- `app.py` — HTTP server, fast jobs, admin config, deep-job API,
  printable evidence report HTML, satellite/photo serving.
- `deep.py` — deep investigation engine (all of Sections 6–10 live here).
- `static/index.html` — upload UI and fast result display.
- `static/admin.html` — admin model configuration page.
- `static/deep-ui.js` — deep result UI: confidence meter, "Not
  pinpointed" warning, evidence timeline, hypothesis cards with map
  links, candidate cards with satellite images and score bars.
- `tests/test_mvp.py` — original 4 tests (see Section 12).
- `tests/test_phase1.py` — 9 new deterministic v5 tests (Section 10).
- `data/admin_config.json` — server-side only, gitignored, mode 0600,
  never returned to the browser. Holds base URL, model name, and token.
- `data/uploads/` — uploaded photos persist here. Automatic deletion
  is a pre-launch task (not yet implemented).
- `data/satellite/` — satellite patches saved for deep reports.
- `geo-sleuth/skills/geo-sleuth/scripts/` — a read-only clone of the
  geo-sleuth skill scripts. The app invokes them by subprocess and
  never modifies them.
- `README.md` — user-facing documentation, updated at every stage.
- `run.sh` — local run helper.
- `deep-work/` — parallel-agent research material (forensic, brainstorm,
  professional-methods, Phase 0). Research output, not app code, but it
  directly fed the v5 upgrade (Section 10).
- Saved evidence reports: `deep-report-v3.html`,
  `deep-report-newphoto.html`, `deep-report-forensic.html`,
  `deep-report-new-cliff.html`; satellite examples
  `satellite-hotel-bellevue.jpg`, `satellite-kwok-yan-hotel.jpg`.

### 4.3 Endpoints

- `POST /api/locate` — multipart field `photo`; starts a fast job.
- `GET /api/job/<id>` — fast job status/result.
- `GET /api/config` — whether a model is configured (never returns a token).
- `POST /api/admin/config` — set base URL, model, token. A blank token
  preserves the saved one. An optional `ADMIN_KEY` exists, but `/admin`
  still needs proper protection before any public deployment.
- `POST /api/deep` — body `{job_id}`; starts a deep job from a fast job's photo.
- `GET /api/deep/<deep_job_id>` — deep job status/result.
- `GET /api/deep/<deep_job_id>/report` — printable standalone evidence report.
- `GET /api/photo/<fast_job_id>` — the uploaded photo (in-memory jobs only).
- `GET /api/satellite/<filename>` — a saved satellite patch.
- `GET /api/status`, `GET /api/health` — server health.

### 4.4 Base rules (unchanged since the MVP was built)

- Images: JPG/PNG/WebP, max 10 MB.
- One job at a time; a second upload during processing returns HTTP 429.
- **EXIF GPS is the fast path, no AI call.** A Pillow bug was found and
  fixed early: GPS must be read via `exif.get_ifd(34853)`, not the top-level EXIF.
- No GPS + no model configured → status `needs_model`. The app never
  invents a location to fill the gap.
- Model cannot identify → `can_identify=false`, low confidence, clues
  and reasoning, no fake coordinates.
- Model HTTP 429 is surfaced as `rate_limited`, distinct from a generic
  failure, so the UI can tell the user to wait instead of showing a
  generic error.
- Fast JSON parsing accepts the first complete JSON object; token limits
  were raised after truncation failures with free models.
- Model failures that recur with free models: intermittent 429, empty
  content, malformed or truncated JSON, prose reasoning where strict JSON
  was requested, and unstable region hypotheses from identical inputs.
  These are recorded as model/provider limits, not hidden.

---

## 5. Model providers — what was tried, in order

### 5.1 VyceAI (first provider, did not work for vision geolocation)

- Endpoint: `https://vyceai.com/v1` (user-supplied key, not recorded anywhere).
- Models observed included `gpt-6-luna`, `claude-sonnet-4-6`,
  `deepseek-v4-flash`, `glm-5.3-flash`, `nemotron-3.5-super-vl`.
- Text calls and `/v1/models` worked.
- Python urllib got Cloudflare HTTP 403 error 1010 from its default
  User-Agent; the MVP now sends a browser User-Agent on all model calls.
- Vision geolocation did not work reliably: one model errored, one said
  it could not process images, `gpt-6-luna` refused strict JSON
  geolocation for the test photo. Image requests were oddly tokenised
  at over 100,000 prompt tokens. Account-wide chat-completion 429s also occurred.
- Conclusion: VyceAI was abandoned for this app's vision work.

### 5.2 OpenRouter, free models only (current provider)

- Endpoint: `https://openrouter.ai/api/v1` (user-supplied key, not recorded).
- User instruction: **"Use from free models."**
- Primary model configured: **`nvidia/nemotron-3.5-super-vl:free`**.
- Ensemble second model: **`google/gemma-4-26b-a4b-it:free`** (succeeds
  intermittently, often upstream 429). `google/gemma-4-31b-it:free` was
  also tried and rate-limited.
- Recurring free-model failures (same as Section 4.4): intermittent 429,
  empty content, malformed/truncated JSON, prose instead of JSON,
  unstable hypotheses. These failures are the single biggest limit on
  the app's reliability today, and they are a provider-tier limit, not
  a code bug the app can fix by itself. A stronger paid or
  JSON-reliable vision model is listed in Section 13 as deferred work.

---

## 6. Stage 1 — Deep v1: the geo-sleuth pipeline, in the app

Deep v1 was the first deep investigation, finished and merged into the
MVP on 2026-10-29. It turned the geo-sleuth skill into app code:

- Geo-sleuth cloned to `photo-locator-mvp/geo-sleuth/` (scripts read-only).
- Backend module copied to `deep.py` at the MVP root.
- Deep UI copied to `static/deep-ui.js`.
- `app.py` gained `POST /api/deep {job_id}` and
  `GET /api/deep/<deep_job_id>`, using the same one-job-at-a-time lock
  as fast jobs.
- `static/index.html` gained a hidden deep section, shown only when a
  fast result has `can_identify=false`.
- Pipeline order: EXIF check, clues, hypotheses, OSM if resolvable,
  final non-pinpointing report.
- **Design rule from day one, kept through v4:** deep v1 NEVER
  auto-pinpoints. `can_pinpoint` is always False and latitude/longitude
  are always None in deep results. Hypotheses and OSM candidates are
  leads to check visually, not a location. A future step that adds a
  satellite or street-view match was to be the one that earns the right
  to set a pinpoint, with evidence attached. That rule is why the v5
  gate (Section 10) was such a deliberate change: it had to earn the
  right, not just flip a flag.

---

## 7. Stage 2 — Deep v2: the accuracy pack (2026-10-29, user-approved)

After v1, the user approved an accuracy pack. Ordered steps added:

1. EXIF check.
2. Model OCR (visible text in the photo).
3. Detailed clue extraction.
4. Ensemble second model (cross-check, non-blocking if it fails).
5. Hypotheses.
6. Nominatim POI resolution (place name → coordinates), with place-name
   cleaning, and very large bboxes shrunk to centre ±0.05°.
7. OSM candidates via `osm.py find`.
8. Satellite verification (Esri patch vs photo description).
9. Final report.

Engineering fixes found during v2, all in `deep.py`:

- **Overpass works on this VM only via egress proxy.** `deep.py` sets
  `GEO_PROXY` from `https_proxy` when absent.
- **OSM output parsing:** the original code expected text output and
  could report zero candidates even on success. `osm.py find` without
  `--out` prints text ("N results" + "name lat,lon" lines), not JSON.
  The fix uses `--out <json-file>` and falls back to parsing text lines.
- **Pipeline proven in isolation:** "Amalfi Coast, Italy" → Nominatim →
  OSM 61 hotel/resort candidates in ~39 seconds + Esri satellite patch
  fetched. That proof matters: it showed the OSM and satellite mechanics
  worked. The bottleneck in full runs was never OSM or satellite code —
  it was unstable free-model hypotheses (Section 11).

---

## 8. Stage 3 — Deep v3: outstanding output (2026-10-30)

The user instruction was: "Take it to the next level outstanding quality
in terms of output." v3 was therefore **presentation and output only**;
investigation logic was unchanged. Changes:

- Live steps via an `on_step` callback, so the API can stream progress
  instead of only showing steps at the very end.
- Satellite patches saved to `data/satellite/<deep_job_id>-<index>.jpg`
  and served at `/api/satellite/`, so scores are shown with the actual
  image instead of only a number.
- `ranked_candidates` (satellite-scored first, unscored after) and
  `leading_candidate` added to the deep API.
- Hypothesis cards with resolved centres and OSM/Google Maps links.
- Candidate cards with coordinates, map links, satellite image, score
  bar, matches/mismatches.
- Confidence meter, "Not pinpointed" warning, evidence timeline,
  "what would confirm a candidate" section.
- Printable standalone evidence report at
  `GET /api/deep/<id>/report`, with the uploaded photo served at
  `/api/photo/<fast_job_id>` for that report (in-memory jobs only).
- `static/deep-ui.js` rewritten as v3, with matching CSS in
  `static/index.html`.

First full v3 test (resort photo, stripped of GPS — Section 11.1):
fast job `can_identify=false`, low; deep job not pinpointed, low;
hypotheses Amalfi / Costa del Sol / French Riviera; OSM 20 candidates,
all Amalfi after capping; satellite scores 2/10 for the top three, with
correct mismatch notes (dense cliffs vs manicured lawn/sandy beach,
dense town vs single pale-yellow resort). Report returned HTTP 200,
18,291 bytes; satellite JPEG 768×768 verified. Run took tens of minutes.
Still did NOT pinpoint the resort. Output quality improved; investigation
accuracy did not — an honest distinction that was reported as such.

---

## 9. Stage 4 — Deep v4: forensic hypotheses (2026-10-30)

### 9.1 The instruction

The user instruction was: **"The hypotheses must cover each and every
point like a forensic investigator."** That became the v4 rule: a
hypothesis is not allowed to explain only the most salient clue and
silently drop the rest.

### 9.2 What was implemented in `deep.py`

- `_has_bengali_script(text)` checks Unicode Bengali U+0980–U+09FF.
- `build_forensic_checklist(description, ocr_text, ensemble_text)`
  builds structured evidence points. For the fruit-market photo
  (Section 11.2) the checklist was 10 points:
  1. Bengali script/language = hard constraint (country must be
     Bangladesh or India, Bengali-speaking region).
  2. Fruit-market trade / auction / porters / fruit.
  3. Large shipping containers / truck trailers.
  4. Tall white multi-storey residential building.
  5. Makeshift shacks / tarp stalls.
  6. Tiled / checkered walkway.
  7. People walking, porter carrying a box on his head.
  8. No significant vegetation.
  9. Clear blue sky, bright direct sunlight, long shadows.
  10. **EXCLUDED** — phone screenshot UI is not scene evidence.
- Public deep dict includes `forensic_checklist` and
  `forensic_rejections`; live step `forensic-checklist` is logged.
- Hypothesis prompt requires forensic-investigator coverage: each
  hypothesis must include `matches`, `contradictions`, `unexplained`,
  `verdict`; every checklist point must appear in one of those; a
  hypothesis contradicting a hard point must be `contradicted`, not
  `plausible`; screenshot UI must not be used.
- Code validation independent of the model: a model-marked
  `contradicted` hypothesis is rejected; if Bengali script is detected
  and the country is neither Bangladesh nor India, the hypothesis is
  forensically rejected even if the model called it plausible;
  rejections are preserved in evidence.
- **Script-derived hypothesis:** if Bengali script is detected and no
  retained hypothesis has country Bangladesh, code appends Dhaka,
  Bangladesh (low confidence, `derived_from_script=true`, matches =
  Bengali script + fruit-market trade, unexplained = exact market/area
  within Dhaka) — a lead from hard evidence, not a claim.
- OSM category: if evidence indicates a market, `osm.py find` uses
  `["amenity"="marketplace"]`; otherwise
  `["tourism"~"hotel|resort"]`; the candidate `source` records the
  actual filter used.
- UI/report: `static/deep-ui.js` renders the checklist and rejections;
  `app.py` `deep_report_html` includes checklist, rejections, steps,
  hypotheses, ranked candidates with satellite info, evidence notes,
  and "what would confirm a candidate".
- Tests remained 4/4 after these changes.

### 9.3 Bugs found and fixed during v4

- **Wording bug:** the conclusion generically said "OSM hotel/resort
  candidate(s)" and the OSM evidence line said "20 hotel/resort(s)"
  even for marketplace queries. Both changed to neutral "OSM
  candidate(s)".
- **Placeholder hypothesis bug:** a deep run produced only placeholder
  `{"place": "...", "country": "..."}` hypotheses. The JSON hypothesis
  parser got the same `"..."` filter as the line fallback; prompts were
  broadened from "coastal regions" to general places/regions, with
  script/language prioritised.
- **First-20 cap flaw (confirmed, then fixed the same day):** in forensic
  run 2, OSM completed with 20 final candidates, all Mumbai — Dhaka
  candidates were accumulated after Mumbai and dropped by the first-20
  cap. The cap is now round-robin per area (group by area, interleave
  until 20). A direct Dhaka marketplace check after the fix returned
  197 candidates including Karwan Bazar Fish Market and New Market,
  proving Dhaka markets are retrievable with the marketplace filter.

### 9.4 V4 test runs (summary; full analysis in Section 11.2)

- Run 1: hypotheses kept after filtering: Mumbai, India only. Rejected:
  Sihanoukville, Cambodia and Lagos, Nigeria (Bengali script). OSM: 20
  Mumbai marketplace candidates. Satellite: one 0/10 with placeholder
  matches; two verifications failed (model returned reasoning instead
  of JSON). Not pinpointed, low. Lesson recorded at the time: Mumbai
  passing illustrates a limit — the rule was country-level, and Mumbai
  is not primarily Bengali-speaking. That lesson became the v5
  market-level filter (Section 10).
- Run 2: hypotheses Mumbai, India + script-derived Dhaka, Bangladesh.
  Rejections: Lagos, Nigeria and Nairobi, Kenya. Satellite: no scores
  (3 JSON failures). Leading candidate: none. Not pinpointed, low.
  Report verified and saved as `deep-report-forensic.html`
  (HTTP 200, 18,652 bytes).


---

## 10. Stage 5 — The level-10 push, brainstorm, professional methods, and Phase 0

This stage was research, not app code — but it directly decided what
the next app upgrade would and would not be. It is included here
because it is part of the application's development history, not just
a test.

### 10.1 The level-10 demand (2026-10-30, 14:57)

The user said, in substance: the tool was still at level 2 out of 10;
there were many more things to analyse — clothing, skin tone, vehicle
styles by location, and so on — and the work should use its complete
power, with as many subagents as possible. The user repeatedly demanded
parallel agents with separate output folders so agents would not
overwrite shared files.

### 10.2 Level-10 forensic push — 9 parallel agents

Nine agents, each reading only the photo, each writing only to its own
folder under `deep-work/forensic-v4/`, each told: evidence first, no
fake pinpoint, no naming any person, no reading any API key or config.
Total output: **3,053 lines** (clothing, appearance, architecture,
image-forensics, language, market, light-climate, vehicles, elimination
reports), synthesised into `deep-work/forensic-v4/LEVEL-10-DOSSIER.md`.

Key agent verdicts (population-level, no person identified):

- Clothing: lungi wrap + head-load porter, no PPE/uniform → South
  Asian informal wholesale labour, MEDIUM; cannot separate Dhaka from Kolkata.
- Appearance: medium-brown skin, short dark hair, lean-medium builds →
  consistent with South Asian range, LOW alone, LOW–MODERATE as
  corroboration; cannot distinguish Bangladesh from India or neighbours.
- Vehicles: hand-painted Bengali lettering on 3+ trucks/containers,
  road-level queue, no stacked ISO boxes/cranes/quay/water → Bangladeshi
  covered vans on a market street, not a port terminal. STRONG for
  Bangladesh + market street, MODERATE Dhaka, WEAK/ABSENT any single market.
- Architecture: white 10–12+ floor block, unfinished concrete shell,
  tarp shacks, checkered walkway, concrete barrier, lamp post, sagging
  wires, litter → South Asian megacity corridor, MODERATE Dhaka-or-Mumbai,
  STRONG against Hong Kong/Singapore as a combined scene, NONE for a
  neighbourhood.
- Language: STRONG as a regional hard constraint, NIL as a street pinpoint.
  The page name is **ফলের বাজার (pholer bazar) = "Fruit Market"**, a
  generic trade label — the earlier "Falgun Bazar" reading was a model
  misreading. The caption (truncated) means, in substance, "Today, how
  much did white grapes sell for at auction…". The left yellow band is
  plausibly "তোমার বাজার" (tomar bazar, "your market"), a slogan
  fragment, not a place name. No legible sign in the image reads any
  place name.
- Market: Dhaka wholesale fruit trade, daytime roadside/service corridor,
  moderate–high; a specific named market as a hall, low/unproven — no
  named "Kamalapur fruit market" hall was documented; Kamalapur is a rail ICD.
- Light/climate: clear sky, hard sun, short-medium shadows, sun behind
  photographer, dry flat lowland → STRONG for scene type only; NONE for
  city/country/date/time. The UI clock 2:09 must not be used for sun math.
- Image forensics: JPEG 1170×2532, only 6 EXIF tags, DateTime is
  screenshot/file date, GPS IFD empty; UI inventory separated from scene;
  no street/market name, landmark, or plate legible.
- Elimination (10 candidates × 10 points, hard contradiction =
  CONTRADICTED): Komlapur 20/20, Karwan Bazar 19/20, Badamtoli 11/20,
  Chittagong port area contradicted (7/20), Lagos 1, Nairobi 0, Mumbai 5
  contradicted, Hong Kong −5, Shanghai −6, Singapore −11.

**Disclosed limit, stated to the user at the time:** agents inherited
conversation context containing a then-claimed location, so the
elimination ranking was a structured evidence audit, **not** a blind
replication. Komlapur vs Karwan Bazar were indistinguishable on visible
evidence alone. That limit is why a blind re-test was run next.

### 10.3 Truly blind re-test (user approved "Yes", 2026-10-30, 15:06)

Setup: photo copied to neutral `~/workspace/blind-test-20261030/photo-blind.jpg`;
**no ground-truth file in the workspace** (the assistant held the answer
to score afterwards); 5 agents instructed in writing to ignore all prior
conversation/location claims, treat them as untrusted, not read
MEMORY/README/dossiers or anything under `deep-work/forensic-v4` or
`photo-locator-mvp`, read only the neutral photo, and end each report
with a compliance statement. Each wrote only to its own subfolder of
`blind-test-20261030/` (evidence, language, vehicles-architecture,
market, elimination; 1,033 lines). Score written to
`blind-test-20261030/SCORE.md`.

Results, scored afterwards against the sealed true answer (Badamtoli):

- Evidence agent: no location conclusion (as tasked) — method PASS.
- Language agent: Bengali-speaking South Asia, region only — PASS, no overclaim.
- Vehicles-architecture agent: South Asian megacity market corridor,
  no specific market — PASS.
- Market agent: **Badamtoli ranked #1** on trade pattern (only market
  found that is fruit-specific, grape-specific, auction-from-trucks
  specific), Karwan Bazar #2, Jatrabari #3 — but **no pinpoint claimed**,
  gap narrow because the scene itself shows no fruit, auction, or market name.
- Elimination agent: Karwan Bazar 18, **Badamtoli 17**, Komlapur 16,
  Shyambazar 15, Chittagong port 11, Mumbai/Lagos/Nairobi/Hong
  Kong/Singapore all CONTRADICTED. Top-1 verdict: **no clear winner**.
- Overall: blind test did **NOT** pinpoint Badamtoli, but corrected the
  bias (Komlapur 20/20 → 16 and #3; Badamtoli 11 → 17 and top-2) and ruled
  out all foreign candidates.
- **Residual blindness limit, disclosed to the user:** agents were
  spawned in the same chat *after* the Badamtoli reveal, so inherited
  context contained the true answer despite ignore-instructions —
  "blind-er, not perfectly blind". Evidence they did not simply copy it:
  elimination picked Karwan, not Badamtoli, as #1. A fully blind test
  needs a fresh session with no history.

### 10.4 The ground-truth correction — a fact that must not be reverted

This is the most important correction in the whole project, and it is
recorded here, in MEMORY.md, in the README forensic sections, and in
`deep-work/forensic-v4/LEVEL-10-DOSSIER.md`, so it is never lost:

- 2026-10-30 14:23 the user first wrote "Dhaka kolmapur fruit market",
  then corrected spelling to "Dhaka komlapur". All scoring against
  "Komlapur/Kamalapur" after that point used that claim.
- **2026-10-30 15:04 the user revealed: "That was actually Badamtoli.
  I lied to check if you can actually detect it or not."**
- **TRUE ground truth for the fruit-market photo is Badamtoli, Dhaka.**
  The Komlapur claim was a deliberate test lie; all
  Komlapur-as-ground-truth scoring is invalid and must not be reused.
- The tool did **NOT** detect Badamtoli specifically. It got Dhaka
  wholesale fruit trade right at corridor level. The market agent rated
  Badamtoli's trade/auction fit best, but architecture fit worst
  ("Old Dhaka low-rise" stereotype vs the photo's modern high-rise —
  later atlas work found bridge-end Badamtoli does have modern towers,
  e.g. Haji Tower 13–14 storeys, so that rule was false).
- Independent facts for the true location (from web reporting found
  2026-10-30): Badamtoli/Badamtali is Dhaka's largest wholesale fruit
  market; trucks arrive ~1 a.m. from Chattogram port and land ports
  (Benapole, Hili, Bhomra, Burimari); auctions ~6:30 a.m.–noon along
  ~2 km of road between Sadarghat and Babubazar Bridge, mainly apples,
  oranges, grapes, pineapples; ~100–200 trucks/day cited across sources.
  For comparison, Nominatim (checked 2026-10-30): Kamalapur, Bangladesh
  is a railway-station point; Karwan Bazar is in central Dhaka. A
  Badamtoli Nominatim result during those checks geocoded outside
  central Dhaka and should not be used without verification.

### 10.5 Level-10 brainstorm — 5 agents, 3,227 lines

Agents, each writing only to
`deep-work/level10-brainstorm/<angle>/report.md`:

- **data-sources** (585 lines): Level 10 cannot come from pixel-only
  analysis — this photo has zero candidate-specific markers. Ranked:
  (1) Street View / Barikoi Street360 composition match, (2) curated
  Dhaka market atlas (corroboration only), (3) Mapillary/KartaView,
  (4) OSM geometry fingerprint (filter), (5) original post + same-account
  videos (user-gated), (6) visual-embedding reference library,
  (7) satellite layout (geometry only), (8) reverse image search
  (cropped scene only), (9) truck identity/routes (no, for this photo),
  (10) skin/clothing/sun re-prompting (no).
- **vision** (620 lines): "Measure first, name last." Ranked: crop OCR +
  Bangla ensemble (perspective-rectified, 2+ engines agreeing) >
  multi-frame video recovery (if obtainable) > skyline/building
  fingerprint vs street view > municipal fingerprint (tile/guardrail/
  lamp — retire it if it collapses to a generic Dhaka standard) >
  photogrammetry/scale > shadow/sun geometry (not runnable without real
  date/time/heading) > satellite layout > super-resolution alone
  (reading aid only, never evidence — generative upscalers can invent
  Bangla strokes) > reverse search + audio (lead only).
- **evaluation** (512 lines): Level 1–10 ladder in observable terms;
  Level 10 is a *system* property (≥80% pinpoint within 200 m on a fresh
  held-out set, ≥90% of claimed pinpoints correct, overclaim ≤10%,
  holds on a second independent set). Benchmark phased 30 → 100 → 100
  held-out + 50 independent; tiers A (closing evidence visible), B
  (strong pattern, correct output is a ranked lead), C (not identifiable,
  correct output is refusal). Ground truth sealed and SHA-256 hashed
  before runs; solver output frozen before scoring; failure taxonomy of
  9 classes (context leakage, hard point ignored, stereotype overfit,
  missing discriminator, evidence misread, model failure, cap/ordering
  artefact, overclaim, missed correct non-identification); 10 anti-goals/
  cheating items.
- **market-atlas** (739 lines): the Old Dhaka river corridor Sadarghat →
  Wiseghat → Badamtoli → Babubazar → Babubazar Bridge is one 0.5–2 km
  road, so the atlas must be **segment-level**, not market-name-level.
  Badamtoli = imported fruit, van auction ~06:30–noon, trucks ~01:00
  from Chattogram (~70%) + land ports; Karwan = vegetables core, night
  (350–400 trucks/night), tukri-basket porters (mintis) as its signature;
  Shyambazar = dry staples (onion/garlic/ginger) in 350–400 warehouses,
  riverbank heritage; Jatrabari = fish first, highway, not riverbank;
  Komlapur ICD = rail container yard (~32 acres, opened 1987), **not a
  market** — containers without rail/yard/stacks are evidence *against*
  it; Babubazar = rice sacks/adats on the **same road** as Badamtoli
  (hardest pair — only commodity separates them); Wiseghat/Sadarghat =
  local seasonal fruit (mango, litchi) + ghat/launches. Spelling aliases
  must be canonicalised: Badamtoli/Badamtali, Babubazar/Babu Bazar,
  Kawran/Karwan, Kamalapur/Komlapur, Shyambazar/Shambazar,
  Wiseghat/Waizghat.
- **system** (771 lines): current pipeline caps at level 2–4 because one
  free model is sensor + retriever + matcher + judge. Proposed pipeline:
  deterministic intake/provenance → EXIF fast path only → specialist
  perception (dedicated OCR with per-word confidence/boxes, layout,
  skyline, measured shadows) → retrieval-based candidate generation
  (OCR text search + curated place database + per-candidate OSM +
  image-embedding retrieval) → hard filters in code at city/market level
  → **geometric verification** (SIFT/ORB + RANSAC inlier counts,
  homography/layout, skyline, satellite *footprint* alignment — never
  a 0–10 model score; verified only if ≥2 independent evidence types
  agree) → calibrated decision (pinpoint ≤200 m only with a stated
  margin over the runner-up) → human-checkable report with "what would
  falsify this". Rough planning costs (re-check at build time): fast
  paid check ~$0.01–0.05/photo; deep ~$0.20–1.00/photo. Explicitly NOT
  to build: more checklist points alone, more agents guessing the same
  photo, model satellite scoring as "verification", ground truth in
  test conversations, deployment/SaaS/payments before the benchmark
  passes, pins more precise than the evidence.

### 10.6 Professional methods research — 8 agents, 4,338 lines

Agents, each writing only to `deep-work/pro-methods/<angle>/report.md`
(reddit 479, youtube 624, facebook-social 657, bellingcat 411, geoguessr
741, tools 513, case-studies 376, shadow-geometry 537):

- **Consensus professional workflow:** archive/hash + provenance first;
  EXIF first but distrust it; extract 20+ clues *before* touching a map,
  permanent/searchable clues first; elimination funnel hemisphere →
  continent → country → region → town/road → exact camera position;
  turn clues into searchable queries and OSM/Overpass feature
  combinations; satellite for layout, then Street View/Mapillary/Yandex
  Panorama/Apple Look Around for the exact viewpoint; shadow/sun
  (SunCalc, Bellingcat ShadowFinder) only with a trusted date/time;
  proof = annotated side-by-side + camera position/facing on a map +
  ≥2 independent clue types + nothing contradicting; uncertainty
  (radius, falsifier, missing evidence) as a first-class output;
  AI = candidate generator only (Bellingcat's 24-model test, cited by
  GIJN/Poynter, requires human verification).
- **Bellingcat cases:** Znamenka 19, Moscow (three-sided stairs on
  satellite, then brick pattern + gutter drain + grey door, closed by a
  VK roofer's photo from the same entrance); MH17 Buk 332, Donetsk (two
  foreground trees, gate, rock, curb notches in Street View/Yandex
  Panorama corrected the JIT's "probably Makeevka" to 78 Prospekt
  Ilycha); Rossosh 9S470 (decisive fingerprint = a crack through the
  middle dashed road line matching Street View); Route 242 south of
  Kibbutz Kissufim (signs in video overrode a wrong caption; SunCalc
  with 1.7 m men → ~7 a.m., cross-checked against a watch read at
  7:14); Baghdad car bomb (tree pattern, five-storey building, high
  palm, billboard).
- **Case studies:** MH17 Torez (near-miss = trusting the claimed Snizhne
  location); Caesar photo, Military Hospital 601 Damascus (view-line
  test to communication towers); ISIS Mosul camp (Tigris + bridges,
  uniqueness on the north bank); "He Will Not Divide Us" flag,
  Greenville Tennessee (star direction + flight-radar contrails + a
  volunteer honking on the livestream, ~36 h); Jack Harlow Louisville
  cover (city trash cans + shed number "1948" → Overpass list of all
  1948 addresses → Street View alley-side elimination, reported
  ~2 minutes); Geneva mural (Yandex → YouTube still → Google Lens →
  article address → Earth Pro Street View walk).
- **GeoGuessr pros:** elimination funnel in the first seconds (text →
  script → sun → road markings → driving side → vegetation →
  infrastructure); script families first, then diacritics; standardised
  infrastructure (bollards, utility poles, plate colour/shape) as the
  pro fingerprint; Bangladesh = Bengali script, left-driving, cycle
  rickshaws; rice paddies + flat horizon as a Bangladesh cue (region
  filter, not street proof). What does **not** transfer to a market
  screenshot: Google-car meta, coverage guessing, in-game movement/
  compass, speed guessing.
- **Shadow/geometry:** `tan(altitude) = H / L`, only the ratio matters
  (L = H → 45°; L/H = 1.61 → ≈31.8°; Bellingcat beach example
  273 px / 104 px → ≈69°). A shadow measurement trades against knowns:
  location + date → time; date + time → a ring of possible places
  (ShadowFinder; two rings from two times intersect to ~2 spots); it
  never solves location + date + time at once. For the fruit-market
  photo, shadow math must be **refused**: UI clock and screenshot EXIF
  date are not scene time, and there is no clean side-on vertical
  reference with a fully visible shadow.
- **Tools inventory:** ExifTool; Google Lens / Yandex Images / TinEye
  (exact/near-exact only; TinEye API bundles reported $200/5,000
  searches) / Bing Visual Search; InVID-WeVerify for video keyframes
  (highest-value step if the source was a video); SunCalc + ShadowFinder
  as hypothesis testers; Google Earth Pro + Street View (historical
  frames), Mapillary (2.4+ billion images) / KartaView for pedestrian
  coverage; OSM Overpass + Nominatim (public Nominatim max 1 req/s) +
  Bellingcat OSM Search; Sentinel-2 (10 m, free) / Esri World Imagery
  for geometry only; AI finders (Picarta, GeoSpy/Raven, GeoAxis,
  GeoSeer, Oceanir — prices conflict across sources) as candidate
  generators only. Prices/index sizes must be re-checked before buying.
- **Facebook/social:** Facebook strips EXIF/GPS on recompression; Graph
  Search paused June 2019, CrowdTangle ended 14 Aug 2024, Facebook search
  is incomplete (absence ≠ evidence of absence); Pages are the most
  useful public object; comments are leads to map-check, not proof.
  Out of scope / warned against: doxxing, stalking, publishing an
  unconfirmed location as fact, unsupervised crowdsourcing, bypassing
  logins, face-recognition search on private people, trusting a single
  caption/check-in/EXIF/AI pin.
- **Research honesty limits (recorded in the roadmap, not hidden):**
  Reddit material is mostly via a Bored Panda roundup reproducing
  r/wherewasthistaken threads plus OSINT guides (very few direct
  reddit.com thread URLs were retrieved); YouTube material is
  description pages + companion articles as text, video streams were
  **not** watched (Rainbolt via secondary reporting); Facebook was not
  tested with a logged-in session.

Combined roadmap written 2026-10-30 to
`deep-work/LEVEL10-ROADMAP.md` (10,631 bytes). Contents: professional
workflow (10 steps), why the current tool caps at level 2, the level
ladder (L2 now; L4 deterministic + sealed 20-photo benchmark; L6
retrieval + geometric v1; L8 street-view + footprint + calibrated
confidence on 30 blind fresh-session photos; L10 as a system property
on held-out sets), 10 ranked "steals" for the Badamtoli photo each with
a pass/fail test, anti-goals, and research limits.

**Phased build in the roadmap (approval gate from the brainstorming
skill — nothing to be built until the user approves):**

- **Phase 0 (1 day, free, by hand):** market atlas one-pager + manual
  Street View/Mapillary walk of the Sadarghat–Babubazar corridor + OSM
  fingerprint. Decision gate: if Street View + atlas agree on Badamtoli,
  the path is real; if no usable Badamtoli pano exists, say so now.
- **Phase 1:** corridors as road segments (not points) with OSM geometry
  + atlas row + dated reference links; new report format (marker
  evidence + hard failures); pinpoint gate = marker AND corroboration
  AND margin AND all others hard-ruled-out, else honest "corridor, top
  candidate, not pinpointed".
- **Phase 2:** scale only what passed — embedding reference library
  built from corridor coverage, user-gated post/reverse search,
  geometric satellite as filter.
- **Phase 3 (no level-10 claim before this):** 10–20 photo blind
  benchmark, ground truth sealed from scorers, fresh session, first
  scored run counts.

### 10.7 Phase 0 — approved, completed, gate result: NO match

The user approved Phase 0, with the note that after finishing, they
would give a new photo to test. Phase 0 was then run:

- **Atlas one-pager** done, from the market-atlas research: Badamtoli
  (imported fruit, van auction 6:30–noon, bridge-end modern towers —
  so "Old Dhaka = low-rise" is a false rule), Karwan (vegetables, night,
  tukri baskets), Komlapur ICD (rail + stacks + customs, *not* a fruit
  market — containers without rail/yard/station argue *against* it),
  Babubazar (rice sacks, same road as Badamtoli, hardest pair),
  Shyambazar, Wiseghat/Sadarghat. Saved to
  `deep-work/phase0/ATLAS-ONEPAGER.md`.
- **Street View / Mapillary walk** — a browser task walked
  Sadarghat–Babubazar (Badamtoli), Karwan Bazar, and Kamalapur/Komlapur
  ICD, scoring each corridor equally on 6 composition elements:
  white tower, unfinished shell, shack line, guardrail, checkered
  walkway, lamp pole/wires. It was told to say plainly if a corridor
  matched fewer than 3 elements, and not to force a match.
- **Results (3:24–3:27 PM Dhaka, 2026-10-30):**
  - Sadarghat–Babubazar (Badamtoli): **1/6 — wires only.** Best pano:
    9 Becharam Deuri Rd, near Babubazar approach, Apr 2013. Narrow
    low-rise lane, not a wide truck-lane walkway. No tower, shell,
    shack row (only shuttered shops), guardrail, or checkered walkway.
    D.C. Ray Rd and Badamtoli interior panos did not improve it.
  - Karwan Bazar: **1/6 — wires only, partial.** Best pano: main avenue,
    Nov 2025. Glass/commercial buildings + metro viaduct instead of
    the white tower, metal median instead of a guardrail, plain concrete
    sidewalk instead of checkered tiles, bus/motorcycle/small truck
    instead of a covered-van queue.
  - Kamalapur / Komlapur ICD: **1/6 — wires only.** Best pano:
    22 Kabi Jashim Uddin Rd, Nov 2025. Mid-rise only, metal fence
    instead of a guardrail, no shell, shack row, or checkered walkway.
    Second check, 115 Ahmed Bagh Rd, Jun 2021, also 1/6.
- **Gate report:** `deep-work/phase0/GATE-REPORT.md`.
- **Gate verdict: NO match — not a confirmation, and not a disproof.**
  It does NOT prove the photo is not Badamtoli: the walk sampled best
  panos per corridor, not every segment of the 2 km Sadarghat–Babubazar
  road, and the Badamtoli pano is from April 2013, so buildings, walkway
  and shacks may have changed since. A Mapillary pedestrian frame or a
  different segment could still match. It DOES prove the shortcut is
  not yet a buildable path: a quick Street View check does not confirm
  Badamtoli, and forcing any 1/6 pano into a match would be dishonest.
  Next step required before building Phase 1 code on Street View:
  a segment-by-segment Mapillary / Street View transect of the full
  corridor, or a new test photo with a separator the old one lacked.
- **Important clarification given to the user after Phase 0:** Phase 0
  was NOT done inside the Photo Locator app. It was a manual browser
  walk, because the app has no Street View code. That distinction was
  stated plainly, not hidden, and it led directly to the next user
  instruction (Section 10.8).

### 10.8 The "only app" instruction — and what it changed

The user then said, in substance: **"no manual research, only app.
finish upgrading the app then i will share photo."**

That instruction stopped all manual research work (no more browser
walks, no more manual investigations) and redirected all effort into
the app code itself. The next stage (Section 10.9) was therefore built
entirely in code, from research already in the workspace, with no new
manual research steps.


---

## 11. Stage 6 — Deep v5: Phase 1 app upgrade (2026-10-30, code only)

Built after the "only app" instruction, using only research already in
the workspace. No manual research, no new dependencies, still stdlib +
Pillow only (no tesseract, no OpenCV on this VM — checked at build time).

### 11.1 What was added

- **Evidence separation in code:** OCR text split into scene / post /
  UI layers by keywords. UI lines (Follow, likes, comment bar, battery)
  are excluded from scene evidence; post lines (account, caption) are
  post metadata, not scene. New step `evidence-separation`, stored in
  the public deep dict as `evidence_layers`.
- **Expanded forensic checklist:** clothing (lungi/jersey/sandals),
  vehicle form (covered vans with hand-painted lettering, not stacked
  port boxes), road furniture (guardrail, lamp pole, wires), unfinished
  concrete shell, in addition to the v4 points.
- **Market-level hard filters:** Bengali script painted in-scene (OCR
  characters, not just the word "Bengali" in a description) now rejects
  non-Bengali Indian market cities (Mumbai, Delhi, Chennai, Bengaluru,
  Hyderabad, Pune, Ahmedabad, Jaipur, Lucknow), not just non-India
  countries. Komlapur ICD is flagged as a trade mismatch for fruit
  auction — a rail container depot is not a documented fruit market.
- **Dhaka market atlas in code:** Badamtoli, Karwan Bazar, Babubazar,
  Shyambazar, Jatrabari, Kamalapur ICD, with trade, commodities, truck
  origin, building and river/rail notes, and APPROXIMATE corridor bboxes
  (for candidate generation only, never a pinpoint). Alias canonicalisation
  included (Badamtoli/Badamtali, Kawran/Karwan, Kamalapur/Komlapur, etc.).
- **Road-segment OSM:** for a Dhaka market photo, OSM is also queried
  per atlas segment (Badamtoli + Karwan for fruit auction), tagged by
  segment, round-robin capped with city candidates. This is the
  segment-level idea from the market-atlas research, now in code.
- **Deterministic pinpoint gate (v5):** a deep job may now pinpoint,
  but ONLY if all of: (1) a legible atlas market marker in text
  (generic "Fruit Market" never counts), (2) exactly one OSM candidate
  matching that marker (by name, area, or segment), (3) that market's
  trade pattern matching the scene, and (4) no contradicting satellite
  score (<3) for that candidate. Confidence is high only with satellite
  ≥7, otherwise medium, radius ~200 m. If the gate fails, the job
  reports corridor + ranked candidates + a missing-evidence list,
  never a guessed pin. New step `pinpoint-gate`, stored as
  `pinpoint_gate` in the public dict. This is the first time the app
  is allowed to pinpoint at all — v1–v4 never were — and the gate is
  what earns that right.
- **Falsification table + missing evidence** in the API, deep-ui.js,
  and printable report, alongside the gate verdict. The falsification
  table lists every hypothesis as retained or rejected, with atlas
  trade (if any) and OSM candidate count.
- **README updated** with a v5 section; MEMORY.md updated with the v5
  summary and the "only app" instruction.

### 11.2 What was deliberately NOT added in v5, and why

- **Street View / Mapillary composition matching:** needs external
  APIs and a reference library, not in this stack.
- **Reverse-image search:** needs an external search API and a
  user-gated upload decision; not built as an automatic app step.
- **Geometric SIFT/ORB verification:** needs OpenCV, not installed,
  and not added as a new dependency in this upgrade.
- These remain documented gaps (Section 13), not manual workarounds.
  The user instruction was "only app", and doing them manually would
  have violated it.

### 11.3 Tests for v5

- New file `tests/test_phase1.py`: 9 deterministic tests, no model,
  no network — evidence layers, expanded checklist, city-level Mumbai
  rejection, atlas aliases, generic-marker gate failure, gate pass
  (marker + OSM + trade), gate failure on many matches, gate failure
  on contradicting satellite score, falsification table + missing
  evidence, atlas bboxes as corridor ranges.
- Full suite after v5: **13/13 pass** (4 original + 9 new), in ~3.3 seconds.
- Server restarted on port 8001 after v5, health ok, free model configured.

---

## 12. Current stage — where the application stands right now

### 12.1 What the app IS today (2026-10-30, after v5)

- A local, no-account, one-photo-at-a-time web app that:
  - Reads EXIF GPS directly (fast path, no AI call) when present.
  - Otherwise asks a configurable OpenAI-compatible vision model
    (currently a free OpenRouter model) for a location estimate, and
    honestly reports `can_identify=false` / low when it cannot tell.
  - On request, runs a deep forensic investigation: OCR, detailed
    clues, ensemble second model, forensic checklist (every point),
    evidence separation (scene/post/UI), hypotheses with
    code-enforced hard filters (country + market-level language),
    script-derived Dhaka hypothesis when Bengali script is present,
    Nominatim POI resolution, OSM candidates (city + atlas road
    segments, marketplace category for markets, round-robin capped),
    satellite verification (ranking only), and a deterministic
    pinpoint gate that only pinpoints on marker + OSM + trade, with
    a falsification table and missing-evidence list when it fails.
  - Presents all of that in a live-step UI and a printable evidence
    report with satellite images, map links, and "what would confirm
    a candidate" — and a clear "Not pinpointed" warning when nothing
    is confirmed.

### 12.2 What the app is NOT yet

- It is **not deployed**. No public link, no hosting purchase, no
  domain, no HTTPS, no Nginx, no supervised worker, no PostgreSQL.
- It is **not a SaaS**. No accounts, no pricing, no payments, no
  SSLCommerz, no subscription tiers.
- It is **not a level-10 system**. By the evaluation ladder in
  Section 10.5, Level 10 is a system property (≥80% pinpoint within
  200 m on a fresh held-out set, ≥90% of claimed pinpoints correct,
  overclaim ≤10%, holds on a second independent set). The app has
  never claimed Level 10, and no benchmark of that kind has been run.
  The honest current level, on the evidence in Section 13, is level
  2–4: a fast check that works when GPS is present, a deep check that
  produces honest leads and rejections, but no proven pinpoint path
  for photos without GPS or a legible marker.
- It does **not** do Street View / Mapillary matching, reverse-image
  search, or geometric verification in code (Section 11.2).
- It does **not** auto-delete uploads, and `/admin` does not yet have
  production-grade protection. Both are pre-launch tasks, not MVP
  blockers for local testing, but blockers for any public deployment.
- Its reliability is limited by its free-model tier: empty content,
  429s, truncated/malformed JSON, and unstable hypotheses are regular
  occurrences (Section 5.2). A paid/JSON-reliable model would change
  this, but no such model has been bought or configured.

### 12.3 Server and test state at last check

- Local test server: port 8001, restarted after v5, `/api/health`
  returned ok, model configured (free OpenRouter model).
- Unit tests: 13/13 pass.
- Jobs are in-memory; a restart loses job IDs. Config on disk survives.
- The app has never been exposed publicly, and no user data has been
  sent to a third-party host for storage or transfer.

---

## 13. Test analysis — how each stage was checked (included, not the focus)

This section summarises the tests that checked the app at each stage.
Full job IDs, scores and evidence are in the README and in the saved
evidence reports. No test result here is a claim that the app "works"
in general — each test is one photo, one run, with its own limits.

### 13.1 Test photo 1: resort photo (the benchmark photo)

- Original file: `~/workspace/user/media_library/image/photo.jpg` —
  1170×878 JPEG, ~375 KB, contains GPS/camera/timestamp.
- Fast EXIF ground-truth job `752cee74aeef`: **SKD Resort, Saint
  Martin's Island, Teknaf, Cox's Bazar, Bangladesh** (place name only;
  coordinates intentionally omitted from all records).
- GPS-stripped copy at `/tmp/photo-stripped.jpg` (recreated and
  rechecked after `/tmp` cleanups; may not survive runtime restarts).
- **Deep v1** (stripped photo, job `3f1fcd2a6559`): hypotheses Dalmatian
  Coast/Croatia, Amalfi or Sicily/Italy, Tunisia — all wrong; OSM
  skipped (no bbox); not pinpointed, low.
- **Deep v2 / accuracy pack:** pipeline proven in isolation (Amalfi →
  61 OSM candidates in ~39 s + satellite patch). Full runs still did
  not pinpoint the resort photo; hypotheses varied (Mediterranean,
  California, South Africa). Bottleneck = unstable free-model
  hypotheses, not OSM/satellite mechanics.
- **Deep v3** (stripped photo, fast `fc355ac4c8bc` can_identify=false,
  low; deep `cd81deb52d24` not pinpointed, low): hypotheses Amalfi /
  Costa del Sol / French Riviera; OSM 20 candidates, all Amalfi after
  capping; satellite scores Hotel Bellevue 2/10, La Conchiglia 2/10,
  L'Antico Convitto 2/10, with correct mismatch notes (dense cliffs vs
  manicured lawn/sandy beach, dense town vs single pale-yellow resort).
  Report 200 / 18,291 bytes; satellite JPEG 768×768 verified. Copies:
  `deep-report-v3.html`, `satellite-hotel-bellevue.jpg`. Run took tens
  of minutes. Still did **not** pinpoint Saint Martin's.
- Lesson from photo 1, repeated at every stage: **a free vision model
  alone does NOT pinpoint a photo without GPS or a legible marker.**
  It produces plausible-sounding regions, not evidence-backed pins.

### 13.2 Test photo 2: fruit-market screenshot (the forensic photo)

- File: `~/workspace/user/files/0BBFEEE3-F766-4E67-B2E1-77312F581271-photo-D039C6A7-0929-4FBF-BC7C-68B9F667535F.jpg`
- JPEG, 1170×2532, ~564–578 KB, a **phone screenshot**, not a camera
  photo. EXIF: screenshot timestamp 2026:10:30 14:09:46, no GPS, no
  camera model. SHA-256 (from image-forensics) is recorded in the
  forensic dossier, not repeated here.
- Baked-in UI: clock 2:09, battery 79%, search/menu icons, Like 109,
  Comment 5, profile, Follow, "Today", Bangla caption about the auction
  price of white grapes, "Add a comment" bar.
- Scene: tiled/checkered walkway between large blue/yellow shipping
  containers/truck trailers, porters/workers (one in a red jersey with
  "40", one carrying a box on his head, lungi-style garment), makeshift
  tarp structures, dense urban buildings, tall white apartment building.
  Bengali/Bangla writing on trucks/containers and in UI. The model
  inconsistently transcribed the account/market name across runs; no
  single OCR reading is authoritative. Correct transcription (language
  agent): page name is ফলের বাজার = "Fruit Market", generic, not a
  place name.
- Initial tests:
  - Fast `db9cd570d061`: `can_identify=false`, low, mentioned "Falgun
    Bazar," Dhaka, "Kamalapur / Falgun Bazar area," lat/lon null —
    explicitly reported then as an unproven guess, not a pinpoint.
  - Second fast `71f15f0ebfef` failed: "Model returned empty content."
  - Deep `e2dc303b8b26`: hypotheses produced only placeholder
    `{"place": "...", "country": "..."}`; POI/OSM/verification skipped;
    no location claimed. Bugs fixed in `deep.py` (Section 9.3).
  - Deep `a9e810d924d6`: hypotheses Hong Kong, Singapore, Shanghai
    (all wrong, ignoring Bengali evidence); OSM (old hotel/resort
    category) returned 20 Hong Kong hotels; satellite Largos Hotel
    0/10, Kwok Yan Hotel 1/10, Ritz-Carlton Hong Kong 1/10; not
    pinpointed, low, no coordinates claimed. Report 200 / 17,736 bytes;
    satellite 768×768 verified. Copies: `deep-report-newphoto.html`,
    `satellite-kwok-yan-hotel.jpg`.
- Forensic v4 runs: see Section 9.4. Neither pinpointed. The tool got
  Dhaka wholesale fruit corridor right, not Badamtoli specifically.
- Blind re-test: see Section 10.3. Did NOT pinpoint Badamtoli, but
  corrected bias and put Badamtoli top-2, with all foreign candidates
  contradicted.
- Ground-truth correction: see Section 10.4. True answer Badamtoli;
  Komlapur claim was a deliberate test lie and is invalid.
- Phase 0: see Section 10.7. Street View walk 1/6 in all three
  corridors, no match, path not proven.

### 13.3 Test photo 3: coastal cliff photo (the v5 test photo, 2026-10-30)

- Sent by the user from iOS on 2026-10-30, after the v5 upgrade, with
  the instruction that it be run through the app only, blind.
- File: 1152×2048 JPEG, 413 KB. EXIF: 5 tags, **no GPS, no camera, no
  capture date** — so no EXIF fast path.
- Fast jobs: `7a300abe0cd8` and `916c53976776` — both failed,
  "Model returned empty content" (free-model instability, not a verdict).
- Deep job: `8d36110e0f5e`, started from the second fast job's photo.
  Steps completed: exif-check ok, ocr-text ok (OCR: none — no signs,
  text, or markings visible), detailed-clue-extraction ok, ensemble
  second model ok, forensic-checklist ok, evidence-separation ok,
  region-hypotheses ok, poi-resolution ok, osm-candidates failed,
  candidate-verification skipped, pinpoint-gate failed, final-report ok.
- Scene the app extracted: layered pale-yellow / orange / white rock
  in the foreground, a taller brownish-grey cliff on the right, deep
  blue ocean, low green shrubs, bright clear sky, short shadows.
  No buildings, no vehicles, no signs.
- Unconfirmed hypotheses (all low, none claimed): Cliffs of Moher,
  Ireland; Big Sur, United States; Giant's Causeway, United Kingdom.
- Why it stopped: OSM returned no candidates (Big Sur OSM query timed
  out after 90 seconds); satellite verification skipped (no candidates);
  pinpoint gate FAIL (marker: none, evidence types: none).
- **App result: NOT pinpointed, low confidence, no coordinates.**
  Report saved as `deep-report-new-cliff.html` (HTTP 200, 8,962 bytes).
- **Two real flaws this test exposed in v5 (reported, not hidden):**
  1. The forensic checklist only captured 1 point (clear sky) for this
     coastal photo — it is still market-focused, and does not cover
     cliff geology, rock colour/layering, or shoreline shape.
  2. The gate's missing-evidence list is market-worded ("market sign",
     "commodity crate") even though this photo is not a market photo —
     that wording is wrong for this case, and needs to be made
     scene-type generic.
- **Scoring status at time of writing:** the user has not yet revealed
  the true location of photo 3, so the app result has not yet been
  scored as pinpoint / corridor / wrong / not pinpointed. The user was
  asked to reveal it after the app result was frozen, so the score can
  be honest. That scoring, and the checklist/gate-wording fixes above,
  are the immediate next steps (Section 14).

### 13.4 What the tests prove, in one paragraph

- GPS present → app pinpoints correctly (photo 1, EXIF path).
- GPS absent + no legible marker → app does NOT pinpoint, in any
  version from v1 to v5, on any of the three test photos. It produces
  region hypotheses, rejects contradictions, ranks OSM candidates
  when they exist, and refuses a pin when the gate fails. That refusal
  is the app's most reliable behaviour today.
- The app's failures are visible and specific (free-model empty/429,
  OSM timeout, checklist gaps, gate wording), not hidden behind a
  confident-looking pin. That honesty is deliberate, and it is the
  standard the next stages must keep.

---

## 14. What comes next — in order, with decisions needed

1. **Score photo 3** once the user reveals its true location, against
   the frozen app result in Section 13.3. No re-running, no manual
   adjustment after the reveal.
2. **Fix the two v5 flaws photo 3 exposed, in app code only:**
   - Expand the forensic checklist for non-market scenes (coastal /
     cliff geology, rock colour and layering, shoreline shape, cliff
     height and form).
   - Make the pinpoint gate's missing-evidence list scene-type generic
     (market wording only for market photos; coastal wording for
     coastal photos; generic wording otherwise).
   - Re-run unit tests (must stay green) before any new photo test.
3. **Decide on a model tier.** The free tier is the main reliability
   limit. Options, in order of cost: stay free and accept empty/429
   failures; move the fast check to a cheap paid model while keeping
   deep on free; move both to a paid JSON-reliable model. No decision
   has been made, and no model has been bought. This needs the user's
   choice, with cost stated plainly first.
4. **Decide on Phase 1 (roadmap) vs Phase 1 (already built).** Note the
   naming overlap: the roadmap's "Phase 1" (corridors as road segments
   with OSM geometry + atlas + pinpoint gate) is largely what v5 just
   built in code. The remaining roadmap Phase 1 work is the report
   format polish and the segment-level OSM geometry fingerprint (not
   just segment bboxes). The user should confirm whether v5 counts as
   roadmap Phase 1 done, or whether the geometry fingerprint is still
   required before Phase 2.
5. **Phase 2 (roadmap, only if Phase 1 passes):** scale only what
   passed — embedding reference library from corridor coverage,
   user-gated post/reverse search, geometric satellite as filter.
6. **Phase 3 (roadmap, no level-10 claim before this):** 10–20 photo
   blind benchmark, ground truth sealed from scorers, fresh session,
   first scored run counts.
7. **Pre-launch work, only when the user approves deployment:**
   auto-delete uploads, production-grade `/admin` protection, domain +
   HTTPS + Nginx + supervised worker, hosting decision (Snappy 2000 vs
   4000, Section 2), and only then any SaaS/payment discussion
   (SSLCommerz, pricing). None of this is started, and none should
   start until the user says "deploy" explicitly.

---

## 15. Deferred work — explicitly NOT done, and why

- Reverse-image search (automatic, in-app).
- Street-view / Mapillary composition matching (in-app).
- Sun/shadow analysis requiring a trustworthy capture time.
- Bangladesh-specific market database as a standalone evidence source
  (the v5 atlas is a first step, not a full database).
- Benchmark set of 10–20 known-location photos.
- Stronger paid / JSON-reliable vision model.
- Auto-delete uploads.
- Production-grade `/admin` protection.
- HostGator purchase / deployment.
- SaaS accounts, payments, pricing plans, SSLCommerz integration.

Each of these was deferred by a user instruction, a stack limit, or a
missing decision — not by oversight. They are listed here so they are
not mistaken for completed work.

---

## 16. Standing rules that must survive any future stage

- Finish, test, report — then anything else. No deployment before the
  user approves it.
- No manual research when the user says "only app". Manual work must
  never be used to inflate an app result.
- No API keys, tokens, passwords, or private GPS coordinates in any
  document, report, README, or chat summary. Tokens live only in
  `data/admin_config.json`.
- No pinpoint without evidence. A hypothesis is not a location, a
  satellite score is not a confirmation, and a model guess is not a pin.
- When a test location is revealed to be a lie or a correction, the
  correction replaces the old claim everywhere it was recorded, and
  the old scoring is marked invalid — never silently kept.
- When the app fails, say what failed, with job IDs and step names,
  and what would unblock it. Do not dress a failure up as a result.

---

## 17. File inventory — where to find everything mentioned above

- App code: `app.py`, `deep.py`, `static/index.html`,
  `static/admin.html`, `static/deep-ui.js`
- Tests: `tests/test_mvp.py`, `tests/test_phase1.py`
- Docs: `README.md`, this file (`FULL-DEVELOPMENT-HISTORY.md`)
- Research: `deep-work/forensic-v4/LEVEL-10-DOSSIER.md`,
  `deep-work/level10-brainstorm/*/report.md`,
  `deep-work/pro-methods/*/report.md`,
  `deep-work/LEVEL10-ROADMAP.md`,
  `deep-work/phase0/ATLAS-ONEPAGER.md`,
  `deep-work/phase0/GATE-REPORT.md`,
  `deep-work/osm/report.md`, `deep-work/osm/osm_client.py`,
  `deep-work/clues/clue-sheet.md`, `deep-work/clues/sun-notes.md`,
  `deep-work/investigation/report.md`
- Blind test: `~/workspace/blind-test-20261030/` (neutral photo, 5 agent
  reports, `SCORE.md`)
- Evidence reports: `deep-report-v3.html`,
  `deep-report-newphoto.html`, `deep-report-forensic.html`,
  `deep-report-new-cliff.html`
- Satellite examples: `satellite-hotel-bellevue.jpg`,
  `satellite-kwok-yan-hotel.jpg`
- Geo-sleuth source: `geo-sleuth/skills/geo-sleuth/scripts/` (read-only)

---

*End of history. Current stage at time of writing: v5 app built and
tested locally (13/13 tests), not deployed, awaiting scoring of test
photo 3 and the user's decisions in Section 14.*
