# Level 10 by architecture, not by more guessing
## System architecture and what NOT to do — brainstorming only, no product code

Scope of this note: the pipeline that could take the Photo Locator
from its current level 2 to a genuine level 10. "Level" here is
defined by the user, in plain language, as: can the system actually
detect a specific place — not just a city, corridor, or country —
from a photo, with evidence a human can check, and without
inventing a pinpoint when the evidence is not there?

Current honest state, as the starting point for this design:

- Fast path works when EXIF GPS exists. That is level 10 for
  GPS photos, and it is not the hard problem.
- The hard problem is the stripped / screenshot photo: no GPS,
  no camera, no scene date, UI overlaid on the scene.
- The fruit-market screenshot is the canonical failure case.
  The system correctly reached "Dhaka wholesale fruit-market
  truck corridor" and correctly rejected Hong Kong, Singapore,
  Shanghai, Lagos, Nairobi. It did **not** pinpoint Badamtoli.
  A blind re-test put Badamtoli #1 on trade pattern (market agent)
  and #2, 1 point behind Karwan Bazar, on elimination (18 vs 17),
  with no clear winner. An earlier, non-blind run ranked a false
  Komlapur claim 20/20 — because the agents inherited the false
  claim in context. That single fact is the most important
  architectural lesson in this whole project: **a pipeline that
  lets a claim leak into its own evidence is not a measurement
  instrument, it is an echo chamber.**
- The current deep pipeline (v1–v4) is: EXIF check → model OCR →
  model clue extraction → ensemble second model (often 429) →
  forensic checklist → model hypotheses → Nominatim POI →
  OSM candidates (marketplace or hotel/resort) → free-model
  satellite scoring → report. Every step after EXIF is, in
  effect, the same kind of model guessing the same photo again.
  That is why it caps out.

---

## 1. Why the current free-model pipeline caps at level 2–4

This is not a complaint about one model. It is a structural cap.
Each failure below is a property of the architecture, not a bug
to be patched one at a time.

### 1.1 The model is the sensor, the retriever, the matcher, and the judge

One vision-language model is asked to: read text, describe the
scene, invent hypotheses, and then score satellite patches against
its own description. If the first description is wrong, every later
step inherits the error, and there is no independent check that
can catch it. Model voting (two models, nine agents) does not fix
this, because the votes are correlated: they all look at the same
pixels, through the same kind of training, and — in the current
setup — the same conversation context. Nine correlated guesses
are still one guess, said nine times.

### 1.2 Flaky JSON, 429, and unstable hypotheses are not edge cases

Observed repeatedly on the free tier:

- Empty assistant content on otherwise successful calls.
- Truncated / malformed JSON, including a fast job that looked
  like Bangladesh / Chittagong / medium / `can_identify=true`
  but was never a valid result.
- HTTP 429 from the upstream provider, especially the ensemble
  model, on a large fraction of runs.
- The same photo producing Hong Kong / Singapore / Shanghai in
  one run, Mumbai / Dhaka in the next, and Cambodia / Nigeria /
  Kenya in the forensic runs. Temperature and provider routing
  make the output non-reproducible.
- Hallucinated proper names from generic text: "Fruit Market"
  (ফলের বাজার) became "Falgun Bazar", a place that was then
  searched for as if it existed. A pipeline that can turn a
  generic label into a toponym cannot be trusted to generate
  candidates.

A system built on this layer cannot be calibrated. You cannot
say "when it says 90% confident it is right 90% of the time"
if the same input gives a different answer on retry.

### 1.3 Satellite scoring by a language model is not verification

Asking a vision model "score this satellite patch 0–10 against
this description" is not geometric verification. It is a language
model describing a top-down image in words and then picking a
number. Observed results: 2/10, 0/10 with placeholder matches
(`"..."`), and three JSON failures in a single run. A satellite
patch cannot, by itself, confirm a facade, a balcony, a walkway
tile pattern, or a container line — and a model score cannot
tell you *which* pixels matched, *how many* matched, or what
would falsify the match. There is no inlier count, no homography,
no footprint alignment, no reproducible score. That is why
satellite "verification" currently adds work and latency without
adding proof.

### 1.4 The checklist is a prompt, not evidence

Forensic v4 was a real improvement: every point must be listed,
screenshot UI is excluded, script contradictions are rejected in
code, and a script-derived Dhaka hypothesis is added when the
model omits Bangladesh. But a checklist still only organises
guesses. It does not measure a shadow angle, match a building
corner, retrieve a street-view frame, or check a market against
a database. Adding points 11, 12, 13… does not move the system
from level 4 to level 10, because the points are still being
"covered" by the same model, in words, with no measurement
behind them.

### 1.5 Candidate generation is backwards

Today the model invents a city, Nominatim resolves it, and OSM
returns whatever is inside a ±0.05° box around that city centre.
That is: guess first, search second. The box is arbitrary, the
category is coarse (all marketplaces in Dhaka, all hotels in
Amalfi), and the first area fills the 20-candidate cap — fixed
in code to round-robin per area, but the underlying problem
remains: candidates are generated from a guessed centre, not
retrieved from the photo's own features. Badamtoli was never
going to win that way, because nothing in the pipeline ever
asked "which named market, in a database, has a truck line,
a walkway, and a high-rise in this arrangement?"

### 1.6 The test protocol was part of the product

Ground truth in the same conversation as the agents, agents
inheriting prior reports, and scoring against a claim the
system already saw, all inflate the apparent level. The
Komlapur lie proved it: a system that scores 20/20 against a
false claim is not detecting anything. Any level-10 design must
treat the benchmark as a separate, sealed system, not as a
conversation.

---

## 2. The level-10 pipeline: stages, evidence, and who checks whom

Principle: **no stage may be judged only by the stage that
produced it.** Every claim must be checkable by a different
kind of evidence than the one that made it. A language model
may propose; only measurement, retrieval, or a database may
confirm.

```
Upload
  │
  ├─ 0. Intake & provenance            (deterministic, no model)
  ├─ 1. Fast path                      (EXIF GPS, if present)
  ├─ 2. Perception                     (deterministic + specialist models)
  ├─ 3. Retrieval & candidate gen.     (databases + embeddings, not LLM cities)
  ├─ 4. Hard filters                   (code, not prompts)
  ├─ 5. Geometric verification         (measurement, not model voting)
  ├─ 6. Decision & confidence          (calibrated threshold, not a vibe)
  └─ 7. Human-checkable report         (evidence ledger + falsifiers)
```

Each stage writes to an evidence ledger: input, tool, version,
query, timestamp, raw output, and uncertainty. The report at the
end is a rendering of that ledger, not a new model summary.

### Stage 0 — Intake & provenance (deterministic)

- Hash the file, store the original untouched, record size,
  format, EXIF (GPS, camera, dates) separately.
- Detect: is this a camera photo, a screenshot, or a repost?
  Screenshot detection is a classifier / UI detector, not a
  model guess: status bar, engagement rail, caption bar, aspect
  ratio 1170×2532, no camera EXIF.
- If screenshot: crop the scene region, keep the UI region as
  a separate layer. **UI text is never scene evidence.** The
  caption and account name are post metadata: a lead, labelled
  as such, with a lower weight than in-scene text, because a
  repost cannot be ruled out.
- Output: `scene_image`, `ui_image`, `provenance` (GPS present?
  camera? scene date known? — in the fruit-market case: none of
  the three). This stage alone prevents the most common
  hallucinations: using "2:09" as a capture time, or a screenshot
  date as a scene date.

### Stage 1 — Fast path (unchanged, and kept honest)

- If EXIF GPS exists: reverse-geocode, return with high
  confidence and a small radius. No AI call needed.
- If GPS is absent: status is `needs_deep`, not a guess.
  Never fall through to a model guess disguised as a fast result.

### Stage 2 — Perception (specialist tools, not one general model)

Replace "one model describes everything" with small, testable
perception jobs, each with its own accuracy metric:

- **Dedicated OCR** (not VLM OCR): a text-recognition engine
  tuned for Bengali / Devanagari / Latin, with per-word
  confidence and bounding boxes. Output is not "the text is…"
  but a list of (text, script, confidence, box). Low-confidence
  words are marked illegible, not completed by the model.
  This alone kills the Falgun Bazar error: ফলের vs ফাল্গুন
  would be two different confidence profiles, and the generic
  label would not become a place name.
- **Object / layout detection**: containers, trucks, buildings,
  shacks, walkway, people, vegetation, water, sky. Boxes and
  masks, not prose. This gives measurable features: container
  count, container orientation, walkway tile grid direction,
  building storey count (minimum, with top-cropped flag).
- **Skyline & geometry extraction**: building silhouettes,
  rooflines, window grids, vanishing points, road direction,
  guardrail line. These are the features geometric verification
  will actually match against.
- **Shadow measurement**: shadow direction and relative length
  measured from pixels, with a stated error bar — not "long
  shadows" in prose. Combined with a *known* date/time (only if
  one exists) it can constrain latitude and heading; without a
  date/time it can only constrain relative sun position. The
  system must say which case it is in.
- **Colour / material notes** (weak cues, labelled weak):
  container paint style, truck-art tradition, clothing types.
  These are corroboration, never hard proof, and never a
  substitute for a name, sign, or geometric match.

A vision-language model may still be used here — but only as
one perception source, with structured output, whose output is
then checked against the specialist tools. If OCR says "no
legible place name" and the VLM says "Kamalapur", OCR wins,
and the disagreement is logged.

### Stage 3 — Retrieval & candidate generation (search, not invention)

Candidates must come from databases and image retrieval, in
this order, before any model is allowed to name a city:

1. **Text retrieval**: OCR text + post caption (labelled as
   post metadata) searched against a place-name / market-name
   index. "Fruit market" alone returns many markets; it is a
   filter, not an answer.
2. **Place database retrieval**: a curated, sourced database
   of named markets, ports, stations, and landmarks — starting
   with Bangladesh (Badamtoli, Karwan Bazar, Shyambazar,
   Kamalapur ICD, Chattogram port, etc.), each with coordinates,
   category, known trade (fruit / vegetable / fish), truck
   pattern, and source. This is the single highest-leverage
   addition for the fruit-market case: without a Badamtoli
   entry that says "grape auction, trucks from Chattogram,
   Sadarghat–Babubazar Bridge road", no pipeline can rank
   Badamtoli #1 on evidence. Building this database is work,
   but it is *checkable* work, unlike another prompt.
3. **OSM retrieval, per candidate, not per guessed centre**:
   for each database candidate, query OSM within a tight,
   justified radius (e.g. 200–500 m around the market, not a
   whole city box), with the right category (marketplace,
   not hotel). Round-robin per candidate is now a property of
   the retrieval design, not a post-hoc cap fix.
4. **Image-embedding retrieval**: embed the scene image (and
   its skyline / layout features) and retrieve the nearest
   geo-tagged photos from a corpus the system is allowed to
   use (Mapillary, Wikimedia Commons, Flickr with geo tags,
   or a self-built corpus of street-view frames). Retrieval
   returns *other photos taken near the same place*, which is
   a fundamentally different kind of evidence from a model
   guessing a city name. If the top retrieved photos cluster
   within 500 m of each other, that is a signal; if they scatter
   across continents, that is a signal too — of no match.

Output of this stage: a candidate list with, for each candidate,
*why it was retrieved* (which query, which database row, which
retrieved photo). A candidate with no retrieval reason is not
a candidate.

### Stage 4 — Hard filters (code, not prompts)

Filters that are already correct in forensic v4, but should be
formalised as code with tests, not as prompt instructions:

- Script/language: if in-scene Bengali script is present with
  high OCR confidence, non-Bengali-working-language market
  streets are removed. Note the refinement learned from the
  blind test: the filter must be at **city/market level**, not
  country level. "India is allowed" does not save Mumbai, whose
  market language is Marathi/Hindi/English. The filter needs a
  per-city language field in the place database.
- Scene-type: port terminal requires stacks, cranes, quay, or
  water; a road-level truck queue is not a port. This removes
  "Chittagong port area" as a *port* hypothesis even though
  Bengali is spoken in Chattogram.
- Climate / geography: snow, desert, beach, mountain scenes
  require the corresponding visual evidence; absence in a
  narrow, building-blocked frame is weak evidence, and must be
  weighted as weak, not as a hard filter.
- A filter that removes a candidate must log the exact point
  it contradicts. A candidate that survives all filters is
  "possible", not "proved".

### Stage 5 — Geometric verification (the level-10 step)

This is the stage the current system does not have at all, and
it is the difference between level 4 and level 10. Verification
must be measurement, with numbers a human can re-check:

- **Feature matching**: SIFT / ORB / learned local features
  between the scene photo and a retrieved street-view or
  geo-tagged photo of the candidate. Score = number of
  RANSAC inliers, inlier ratio, and reprojection error — not
  a 0–10 model score. A match with 5 inliers is not a match.
  A match with 50 inliers, clustered on the same building
  corners and walkway grid, is.
- **Homography / layout consistency**: do the building
  corners, road direction, guardrail line, and container line
  in the photo project onto the candidate's street layout in
  a consistent way? If the photo's road runs north–south and
  the candidate's road runs east–west, that is a mismatch,
  regardless of how similar the buildings look.
- **Skyline matching**: compare the extracted skyline
  (building heights, gaps, unfinished shell position) against
  the candidate's skyline from street view or a 3D building
  model. This is the geo-sleuth idea, made measurable: a
  skyline is a curve, and two curves either align or they do
  not.
- **Satellite footprint matching**: compare the photo's
  layout (walkway + container line + high-rise + shacks, in
  relative positions) against the candidate's satellite
  footprint (road, building polygons from OSM, open ground).
  Score = footprint overlap / layout agreement, with a
  diagram. A satellite patch that "looks similar" to a model
  is not a score; a footprint that aligns is.
- **Shadow / sun consistency** (only when date/time is known):
  predicted shadow direction for the candidate's latitude,
  date, and time vs measured shadow direction. If date/time
  is unknown — as in a screenshot — this check is marked
  "not applicable", not faked from UI time.
- **Independent-evidence rule**: a candidate is only
  "verified" if at least **two independent evidence types**
  agree on it (e.g. text retrieval + geometric match, or
  place-database trade pattern + street-view feature match).
  Two model scores do not count as two types. Two views of
  the same model output do not count.

Each verification produces an artefact: matched keypoints drawn
on both images, a skyline overlay, a footprint diagram. If the
artefact cannot be drawn, the verification did not happen.

### Stage 6 — Decision & confidence (calibrated, not vibes)

- Confidence is a number with a definition, computed from:
  margin between top candidate and runner-up (geometric score
  gap, not model confidence), number of independent evidence
  types, retrieval cluster tightness, and verification inlier
  counts.
- **Pinpoint threshold**: a pinpoint (named market / street,
  radius ≤ 200 m) is returned only if: top candidate beats
  runner-up by a stated margin, at least two independent
  evidence types agree, and no hard filter is violated.
  Otherwise the system returns the honest coarser level:
  "Dhaka wholesale fruit corridor, radius ~2 km, candidates
  Badamtoli / Karwan Bazar, not separated" — with the
  candidates listed and the missing discriminating evidence
  named. Returning a corridor is a success, not a failure,
  when the photo does not contain a separator.
- **Refusal is a first-class output**: "cannot pinpoint from
  this photo" must be easy, well-formatted, and not treated
  as an error. The current system already does this in prose;
  level 10 makes it a calibrated decision, with the threshold
  tuned on the benchmark (see §4).
- **Calibration loop**: confidence is not set by intuition.
  It is fitted on the sealed benchmark: if the system says
  90% on 20 photos, it should be right on about 18 of them.
  If it is right on 10, the confidence formula is wrong, and
  the threshold moves up. This loop is what turns "level" from
  a feeling into a measurement.

### Stage 7 — Human-checkable report

The report is not a summary. It is an audit trail a sceptical
human can follow in five minutes:

- The scene photo, with UI separated and the scene crop shown.
- The evidence ledger: every perception output, retrieval
  query, filter decision, and verification score, with
  coordinates and uncertainty radii.
- Side-by-side: scene photo vs best street-view / geo-tagged
  match, with matched keypoints drawn, and mismatches listed
  in the same place as matches.
- A map: candidates plotted, with the returned radius drawn
  as a circle, not a pin, when the radius is larger than a
  pinpoint. A pin implies precision the evidence does not have.
- "What would falsify this": the specific evidence that, if
  found, would overturn the conclusion (a legible sign, a
  different street-view match, a river in the frame).
- "What would confirm it": the next discriminating evidence,
  in order (legible truck text → second frame → street-view
  match of the exact composition → satellite footprint).
- Reproducibility block: model names and versions, database
  snapshot date, OSM query, retrieval corpus version, and
  timestamps. A report that cannot be re-run is not evidence.

---

## 3. What a model upgrade changes, and what it does not

### What to upgrade, in priority order

1. **A paid, reliable vision model with structured output and
   low temperature, for perception only** — not for judging.
   What changes: JSON that parses, stable outputs across
   retries, better Bengali OCR as a cross-check, fewer 429s.
   What does not change: it still cannot measure geometry,
   still cannot retrieve a named market from a database, and
   still must not be the verifier of its own hypotheses.
   Buying a better guesser does not buy a measurement.
2. **A dedicated OCR engine** (cloud vision OCR or a
   self-hosted OCR tuned for Bengali). What changes: per-word
   confidence, bounding boxes, and a text layer that can be
   searched and filtered in code. This is cheaper and more
   reliable than VLM OCR for the actual bottleneck: legible
   vs illegible text.
3. **An embedding / retrieval model** for image-to-image
   retrieval against geo-tagged photos and street-view frames.
   What changes: candidate generation becomes retrieval, not
   invention. This is the upgrade that most directly attacks
   the Badamtoli failure.
4. **A dedicated matcher** (feature matching + skyline +
   footprint code, largely open-source: OpenCV SIFT/ORB,
   OSM data, Esri / open satellite tiles). What changes:
   verification becomes a number with inliers, not a model
   score. Cost is engineering time, not API spend.

### Rough cost, in planning-estimate terms only

These are order-of-magnitude planning numbers, not invoices,
and must be re-checked against current vendor pricing at build
time. They assume a deep investigation, not a fast EXIF check.

- Fast check today (free tier): near $0, but unreliable.
  Fast check with a paid vision model: roughly $0.01–0.05
  per photo (one image + short structured output).
- Deep investigation today (free tier): near $0 in API spend,
  but tens of minutes of wall time, much of it retries and
  429 waits, and an unreliable result.
- Deep investigation at level 6–8 (paid vision + dedicated
  OCR + embedding retrieval + OSM): roughly $0.20–1.00 per
  photo, depending on how many verification calls are made
  and whether street-view frames are fetched. The dominant
  cost is not the model; it is the number of candidate
  verifications. Capping candidates early (retrieval first,
  verify only the top 3–5) is a cost control, not just a
  speed control.
- Street-view / map API costs, if a commercial provider is
  used, can dominate at scale (per-thousand-request pricing
  for street-view imagery is typically higher than vision
  API pricing). Budget for this separately, and prefer
  open corpora (Mapillary, Wikimedia, OSM) where licensing
  allows, before committing to a commercial street-view bill.
- At 100 deep investigations a day, the planning range above
  is roughly $20–100/day in model/API spend, plus hosting.
  At 10 a day, it is $2–10/day. The point is not the exact
  figure; it is that level 10 is affordable at small scale
  and must be priced per investigation, not per month, if it
  ever becomes a paid product. The earlier "10 taka per
  identification" idea is not compatible with a deep,
  geometrically verified investigation — it only fits a fast,
  cheap check. That pricing conversation must wait until the
  benchmark passes (see §5).

### What an upgrade does NOT fix, on its own

- A paid model will still hallucinate a place name from a
  generic label if it is asked to generate candidates.
- A paid model will still score a satellite patch with a
  number that cannot be re-checked.
- A paid model will still inherit context bias if ground
  truth is in the conversation.
- A paid model does not create a Badamtoli database entry,
  a street-view corpus, or a benchmark. Those are engineering
  and data work, and they are the actual level-10 work.

---

## 4. Speed vs accuracy: three tiers, honestly labelled

Level 10 does not mean instant. The original geo-sleuth
investigations reportedly took 32–72 minutes. A level-10 system
should offer tiers, and label what each tier can and cannot
prove:

| Tier | Target time | What it does | What it can claim |
|---|---|---|---|
| Fast | < 30 s | EXIF, OCR, place-name text search, corridor-level retrieval | City / corridor, or "needs deep". Never a pinpoint without GPS. |
| Standard deep | 2–5 min | Perception + retrieval + OSM + geometric verification of top 3–5 candidates | Pinpoint only if the threshold in §2.6 is met; otherwise corridor + ranked candidates. |
| Thorough | 10–30 min | Standard deep + street-view retrieval, skyline + footprint matching, human review queue | Pinpoint with a human-checked report, or a documented refusal with the missing evidence named. |

Speed optimisations that do not cost accuracy: cache OCR
and embeddings per photo hash; verify candidates in parallel;
retrieve first, verify only the top few; pre-index the place
database and the street-view corpus. Speed optimisations that
*do* cost accuracy and must not be silently applied: skipping
geometric verification, verifying only the top-1 candidate,
or lowering the pinpoint threshold to meet a time target.

A user-facing promise should be about the tier, not about
"level 10 in seconds". "Thorough, 10–30 minutes, with a
checkable report" is a stronger product claim than "instant
pinpoint" that is wrong half the time.

---

## 5. Phased roadmap: each level has a pass/fail test

Every phase ends with a benchmark run, not with a demo.
The benchmark is sealed: ground truth is stored outside the
system, agents and models never see it during a run, and
scoring happens after the run, by a script, not by the model
that produced the answer. A phase that does not pass its test
does not proceed to the next phase, however good the demo looks.

### Level 4 — Deterministic foundation + sealed benchmark

Build:

- Stage 0 intake: screenshot detection, scene/UI separation,
  provenance record.
- Dedicated OCR with per-word confidence; VLM output is
  cross-checked against OCR, OCR wins on disagreements.
- Structured output + retry + validation for every model
  call (JSON schema, not "parse the first object and hope").
  A malformed output is a failed call, retried once, then
  recorded as failed — never silently accepted from a partial
  string.
- Per-candidate OSM retrieval (no first-area-fills-the-cap),
  with the query logged.
- Sealed benchmark v1: 20 photos, mixed (GPS photos, stripped
  photos, screenshots, market / resort / street scenes),
  ground truth sealed outside the system, scoring script
  that reports: top-1 accuracy, top-3 accuracy, mean distance
  error, false-pinpoint rate (pinpoint claimed but > 500 m
  from truth), and refusal rate.

Pass/fail test for level 4:

- PASS if: benchmark runs end-to-end with no malformed-JSON
  results accepted, no UI text used as scene evidence, no
  ground-truth leakage into any agent/model context (checked
  by audit, not by assertion), top-3 city/corridor correct
  on ≥ 80% of photos, and false-pinpoint rate = 0% (the
  system refuses rather than invents).
- FAIL if: any pinpoint is claimed on a photo where the
  evidence does not meet a stated threshold, or any benchmark
  photo's ground truth appears in a model prompt, log, or
  agent context during the run.

Note: level 4 is *not* a pinpoint level. It is the level where
the system stops lying. That is a prerequisite for every later
level, and it is worth shipping on its own.

### Level 6 — Retrieval-based candidates + geometric verification v1

Build:

- Place database v1: Bangladesh markets, ports, stations,
  with coordinates, category, trade pattern, and source for
  each row. Badamtoli, Karwan Bazar, Shyambazar, Kamalapur
  ICD, Chattogram port are the first rows, not an afterthought.
- Image-embedding retrieval against a geo-tagged corpus
  (open corpora first).
- Geometric verification v1: feature matching (inlier count
  + ratio) between the scene photo and retrieved photos of
  the top candidates; skyline extraction (even if matching
  is initially manual / semi-automated).
- Decision rule v1: pinpoint only if retrieval cluster +
  geometric inliers agree; otherwise corridor + ranked list.

Pass/fail test for level 6:

- PASS if: on benchmark v1 (20 photos), top-1 within 1 km
  on ≥ 50% of non-GPS photos, top-3 within 1 km on ≥ 75%,
  false-pinpoint rate ≤ 5%, and every pinpoint in the report
  has a drawn feature-match artefact (not just a score).
- FAIL if: the system still generates candidates only from a
  model-invented city, or if a pinpoint is returned with no
  geometric artefact.

### Level 8 — Street-view + footprint + calibrated confidence

Build:

- Street-view retrieval and matching for the top candidates
  (licensed corpus or Mapillary, with licensing checked).
- Satellite footprint matching: OSM building polygons +
  road layout vs photo layout, with a diagram.
- Shadow / sun check, applied only when date/time is known,
  and marked "not applicable" otherwise.
- Human review queue: every pinpoint above a certain
  confidence goes to a human reviewer with the report
  artefacts; reviewer decisions feed back into calibration.
- Confidence calibration: fit the confidence formula on
  benchmark v1 + a new benchmark v2 (30 photos, including
  harder cases: night, rain, cropped, reposted screenshots).

Pass/fail test for level 8:

- PASS if: on benchmark v2 (30 photos, blind, fresh session,
  no history), top-1 within 200 m on ≥ 60% of photos where
  a pinpoint is claimed, false-pinpoint rate ≤ 2%, and
  calibration is within ±10 points (e.g. photos labelled
  80–90% confident are right 70–100% of the time — a wide
  band at this scale, but a band, not a guess). The
  fruit-market screenshot, re-run blind, must place
  Badamtoli in the top 2 and must not claim a pinpoint
  unless the geometric margin separates it from Karwan Bazar.
- FAIL if: confidence is still a model self-report, or if
  street-view / footprint matching is present in the UI
  but not in the decision (i.e. decoration, not evidence).

### Level 10 — Verified pinpoint, with a defined meaning

"Level 10" is now a definition, not a slogan:

> A level-10 result is a pinpoint (named place, radius ≤ 200 m)
> that (a) was retrieved, not invented, (b) passed at least
> two independent geometric verifications, (c) beat the
> runner-up by a stated margin, (d) has a human-checkable
> report with drawn matches and a falsifier, and (e) comes
> from a system whose benchmark false-pinpoint rate is ≤ 2%
> and whose confidence is calibrated.

Build to reach it:

- Benchmark v3: 50 photos, including the original benchmark
  photos re-run blind, plus new photos from different cities
  and scene types, plus adversarial cases (reposts, cropped
  screenshots, similar-looking markets in different cities).
- Fresh-session blind protocol as the default test harness:
  a new session, no conversation history, no ground truth in
  any prompt, log, or file the system can read. Scoring after
  the run, by script.
- Report audit: an independent reviewer (human, not a model)
  can follow 5 random level-10 reports and re-derive the
  conclusion from the artefacts alone, without trusting any
  model sentence.
- Operational hardening that is *not* level, but is required
  before any public use: upload auto-deletion, admin
  protection, rate limits, and a clear "this photo cannot be
  pinpointed" path that does not leak the photo or the
  result.

Pass/fail test for level 10:

- PASS if: on benchmark v3 (50 photos, blind, fresh session):
  top-1 within 200 m on ≥ 70% of photos where a pinpoint is
  claimed, false-pinpoint rate ≤ 2%, calibration within
  ±10 points, report audit passes on 5/5 sampled reports,
  and the system refuses (corridor or "cannot pinpoint")
  rather than inventing on every photo where the margin
  threshold is not met. The fruit-market case must be in
  the benchmark, and its result must be either a verified
  Badamtoli pinpoint (with geometric artefacts) or an
  honest corridor result naming Badamtoli and Karwan Bazar
  as unseparated — never a Komlapur pinpoint, and never a
  Badamtoli pinpoint without artefacts.
- FAIL if: any of the above thresholds miss, or if the
  benchmark is run in a session that already contains the
  ground truth. A level-10 claim from a contaminated test
  is not a level-10 claim.

A note on what level 10 does *not* mean: it does not mean
100% on all photos, and it does not mean every screenshot can
be pinpointed. Some photos genuinely do not contain a
separator between two similar markets, and a level-10 system
says so. The level is measured on the photos where it *does*
claim a pinpoint, and on its refusal behaviour where it does
not — not on its willingness to guess.

---

## 6. What NOT to build — explicitly

Each item below has a reason, not just a preference. Building
any of them will feel like progress and will move the level
backwards.

1. **More checklist points alone.** A longer checklist, scored
   by the same model, in words, is not more evidence. It is
   more prose. Stop at the point where a checklist item cannot
   be tied to a measurement, a database row, or a retrieved
   photo — and build that measurement instead.
2. **More agents guessing the same photo.** Nine agents, or
   ninety, looking at the same pixels through the same kind
   of model, in the same context, are correlated. They add
   latency and the illusion of consensus. Add agents only
   when they bring a *different* evidence type (OCR, retrieval,
   geometry, database) — and keep their contexts separate
   from ground truth and from each other, or their agreement
   is meaningless.
3. **A better prompt as the fix for a bad architecture.**
   Prompting a model to "be forensic" does not create a
   database, a matcher, or a calibration curve. If a failure
   recurs across prompts, it is an architecture failure.
4. **Satellite scoring by a model as "verification".**
   Replace it with feature matching and footprint alignment,
   or remove the word "verification" from that step. A number
   without inliers is not a verification.
5. **Candidate generation from a model-invented city.**
   Retrieve first, from text, database, and embeddings. A
   model may rank candidates; it may not invent them.
6. **Any use of screenshot UI as scene evidence.** Time,
   battery, likes, Follow, comment bar, "Today" — all excluded
   by code, in Stage 0, not by a prompt reminder. The same
   applies to caption/account text: it is post metadata, with
   a lower weight, never a street sign.
7. **Ground truth in the test conversation.** No benchmark
   photo's answer in any prompt, log, file, or agent context
   during a run. Scoring happens after, by script. If this
   rule is broken, the benchmark result is discarded, even
   if it looks good — especially if it looks good.
8. **README shields, badges, or "level 10" marketing before
   the benchmark passes.** The user has already set the rule
   for GitHub: official achievements only, no shields. The
   same rule applies here: no level claim in a README, UI,
   or report until the phase test for that level passes on a
   sealed, blind benchmark. A badge that says level 10 while
   the system ranks a false claim 20/20 is worse than no badge.
9. **Public deployment, SaaS, or payments before the benchmark
   passes.** Hosting, accounts, and pricing do not improve
   accuracy, and they create privacy and cost obligations
   (upload retention, admin protection, abuse) before the
   core claim is true. The current instruction — finish, test,
   report, then decide on deployment — is the right order,
   and level 10 does not change it. Deployment is a level-10
   *exit* criterion, not a shortcut to it.
10. **Storing uploads indefinitely, or training on user photos
    without consent.** A level-10 system that leaks photos or
    retains them forever is a worse product than a level-4
    system that deletes them. Auto-deletion and access control
    are part of the level-10 hardening checklist, not an
    afterthought.
11. **Reverse-image search or scraping that violates a
    provider's terms, or street-view use without checking
    licensing.** Retrieval must use corpora and APIs the
    project is actually allowed to use, with the licence
    recorded in the report's reproducibility block. A match
    from a source the project cannot legally use is not a
    usable match.
12. **A "pinpoint" that is really a city centre.** Plotting a
    pin at a city centre, a market's Nominatim point, or a
    ±0.05° box centre, and calling it a pinpoint, is the
    original sin of this pipeline. If the radius is 2 km,
    draw a 2 km circle. If the radius is a corridor, draw the
    corridor. Precision in the UI must never exceed precision
    in the evidence.

---

## 7. The shortest honest path, in one paragraph

Stop asking one model to guess better. Build, in order:
(1) a sealed benchmark and a screenshot-aware intake that
separates UI from scene; (2) dedicated OCR and a place
database that actually contains Badamtoli, Karwan Bazar,
and their trade patterns; (3) retrieval-based candidates
from text, database, and image embeddings; (4) geometric
verification — feature inliers, skyline, footprint — as the
only thing allowed to call itself verification; (5) a
calibrated decision threshold that returns a corridor when
the margin is not there, and a human-checkable report with
drawn matches and a falsifier. Each step has a pass/fail
test, and no step is skipped because a demo looked good.
That is how a system that currently says "Dhaka corridor,
maybe Karwan, maybe Badamtoli, cannot separate them" becomes
a system that can say, with artefacts, "Badamtoli, 150 m
radius, here is the street-view match, here is the footprint,
here is what would prove it wrong" — or, just as valuably,
"cannot separate Badamtoli from Karwan Bazar from this
photo, here is the evidence that is missing". Either answer,
delivered that way, is level 10. A guess delivered as a pin
is not, no matter how confident it sounds.
