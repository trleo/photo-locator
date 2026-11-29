# Level 10 by Evaluation, Benchmark and Blindness

Brainstorming only. No product code was built in this report.
Angle: evaluation, benchmark and blindness — how the Photo Locator
gets from its current level 2 to a defensible level 10, and how we
will know it got there instead of merely claiming it.

## 0. The failure this design is built to prevent

The last test failed in a specific, instructive way, and the
evaluation design must be built around that failure, not around
hoping it does not happen again:

1. The user first supplied a false ground truth (Komlapur).
2. Agents working in the same chat inherited that claim in context
   and ranked Komlapur 20/20, Badamtoli 11/20.
3. The user then revealed the true ground truth (Badamtoli).
4. A "blind" re-test in the *same* chat inherited the true answer
   too. It improved the ranking (Karwan 18, Badamtoli 17,
   Komlapur 16) and the market agent ranked Badamtoli #1 on trade
   fit — but it was blind-er, not blind. The agents' context
   contained the answer, and their statements that they ignored it
   are not proof that they did.

Lesson: **in-chat "ignore the answer" is not blindness.**
Blindness is a property of the harness — who can see what, when —
not a property of a polite instruction. Any level claim that rests
on a non-blind test is a level 2 claim wearing level 10 clothes.

A second lesson from the same test: the tool was *honest* about
not pinpointing, and that honesty is worth protecting. A system
that says "Dhaka wholesale fruit corridor, no specific market
proved" is at a higher evaluation level than a system that
guesses Badamtoli correctly once for the wrong reason. Evaluation
must reward calibrated honesty and punish confident overclaiming
at least as hard as it rewards correct pinpoints.

## 1. The level 1–10 ladder, in observable terms

Levels are defined by what the system *outputs on a held-out,
sealed benchmark*, what evidence it shows, and what accuracy it
achieves — never by how impressive a single anecdote looks.
A level is only earned when the whole benchmark, not one photo,
meets it. A single photo can illustrate a level; it cannot prove
one.

| Level | Observable output | Evidence shown | Accuracy / calibration requirement |
|---|---|---|---|
| 1 — No signal | "Cannot identify" for almost everything, or a guess with no reasoning. No distinction between "no evidence" and "weak evidence". | None, or a one-line guess. | No measured accuracy. Untested. |
| 2 — Current level: broad corridor, honest non-pinpoint | A region / city-corridor hypothesis ("Dhaka wholesale fruit corridor", "tropical coastal resort"), foreign candidates contradicted, no coordinates claimed. The system refuses to invent a pinpoint. | A checklist of scene points, script/language, and at least one hard rejection (e.g. Bengali script rules out Hong Kong). Satellite / OSM candidates shown as *candidates*, not answers. | On held-out photos: city/region correct more often than chance, but specific-market / specific-place accuracy near zero. Overclaim rate (pinpoints claimed that are wrong) must be ~0, because almost no pinpoints are claimed. This is where the tool is today: good at not lying, weak at locating. |
| 3 — Ranked leads, scored | Same as level 2, plus a ranked candidate list with a per-point score (match / partial / mismatch / hard contradiction) for every candidate, and a stated gap between #1 and #2. | Per-candidate, per-point table. No candidate is kept or dropped silently. | Top-3 contains the true place in ≥50% of benchmark photos where a place is in principle identifiable from the image. #1 alone is still often wrong — and the system says so when the gap is small. |
| 4 — Contradiction-proof | Hard contradictions are enforced in code, not just in the prompt: a candidate that contradicts a hard point (script, sea vs inland, language, climate) is marked CONTRADICTED and cannot win on points elsewhere. No averaging away a contradiction. | A rejection log: every rejected candidate, the point that killed it, and whether the rejection came from code or from the model. | Zero wins by a contradicted candidate on the benchmark. Foreign-candidate false-positive rate falls sharply. |
| 5 — City-level reliable | The system names a city (or a named district corridor) with a stated confidence, and is right often enough to be useful. | City-level evidence chain: script + trade/architecture/vehicle pattern + at least one city-specific marker or a strong elimination of the nearest rival city. | City correct in ≥70% of identifiable benchmark photos, with confidence calibrated: when it says "high confidence", it is right ≥80% of the time; when it says "low", the user knows it is a lead, not an answer. |
| 6 — Area / market-level leads | The system names an area or market (e.g. a named market, a named neighbourhood corridor) as a *lead*, with the specific evidence that separates it from its nearest rival area. | Area-level discriminator: the one or two points that separate #1 from #2 (e.g. grape-auction-from-trucks vs vegetable-core market), plus what is still missing. | Area/market in top-2 in ≥60% of identifiable photos; area #1 correct in ≥40%. The gap between #1 and #2 is reported, not hidden. |
| 7 — Pinpoint with proof, sometimes | The system sometimes claims a pinpoint — a specific place, with coordinates — and when it does, it shows the proof that closes the case (a legible sign, a street-view match of the exact composition, a satellite footprint match of walkway + container line + buildings together). | A "what proves this" section per pinpoint: the closing evidence, its source, and why the nearest rival fails on that same evidence. No pinpoint without a closing piece of evidence. | Pinpoints claimed on ≥30% of identifiable photos, and ≥80% of claimed pinpoints within 200 m of truth. Overclaim rate (wrong pinpoints / all pinpoints claimed) ≤20%. |
| 8 — Pinpoint, usually, and calibrated | Pinpoints are the normal successful outcome, not the exception, and confidence means something: the system knows when it does not know and says so instead of guessing. | Same as level 7, plus a calibration report: accuracy broken down by claimed confidence band (high / medium / low), and by photo difficulty tier. | Pinpoint within 200 m in ≥60% of identifiable photos; claimed pinpoints ≥80% correct; high-confidence claims ≥90% correct. |
| 9 — Reproducible and audited | Another operator, given only the photo and the system's report, can reproduce the conclusion, and an independent scorer, given only the sealed answers, gets the same score. Runs are stable: the same photo does not give a different city on a re-run. | Full audit trail per photo: every step, every model call outcome (including 429 / empty / malformed JSON), every rejection, every candidate score, frozen at run time and never edited after scoring. | Run-to-run stability: same top-1 on ≥90% of re-runs (or the instability is itself reported as uncertainty). Independent re-scoring matches the reported score within rounding. |
| 10 — Held-out benchmark, at scale, with no overclaim | The system meets level 8 accuracy on a *fresh, held-out* benchmark it has never seen, built by someone other than the people who tuned the system, with ground truth sealed until scoring — and it does so without a single class of cheating (see §5). | Everything in levels 7–9, plus a published benchmark report: benchmark composition, difficulty mix, per-category accuracy, calibration curve, failure taxonomy, and the raw per-photo scores. | Pinpoint within 200 m in ≥80% of identifiable held-out photos; claimed pinpoints ≥90% correct; overclaim rate ≤10%; high-confidence claims ≥95% correct; and the result holds on a second, independently built held-out set (no single-set luck). |

Notes on the ladder:

- **Level 10 is a system property, not a photo property.** A
  single Badamtoli photo, however well analysed, cannot be
  "level 10". Level 10 is earned by a benchmark result.
- **Honesty is a floor, not a ceiling.** Levels 3–10 all require
  the level 2 property — no invented coordinates, no guess
  presented as a pinpoint — to remain true. A system that
  pinpoints 80% correctly but also invents 20% confidently is
  not level 10; it is a level 8 system with a level 2 honesty
  failure.
- **"Identifiable" needs a definition, or the ladder is
  gameable.** A photo is *identifiable* only if it contains at
  least one closing piece of evidence in principle: a legible
  sign, a unique landmark, a street-view-matchable composition,
  or a named market pattern plus a city-specific marker. Photos
  with no such evidence (a generic beach, a cropped sky) are
  scored separately as "correctly unidentified" — the right
  answer there is "cannot pinpoint", and claiming a pinpoint
  there is an overclaim, not a success. The benchmark must label
  each photo identifiable / not-identifiable *before* the run,
  by the setter, not by the solver after seeing the result.
- **Distance bands matter.** "Pinpoint" without a distance is
  meaningless. Use: exact (≤50 m, same building/market hall),
  close (≤200 m, same block/corridor), area (≤2 km, same
  neighbourhood/market area), city (same city), region (same
  region/country area), wrong. Report all bands, not just the
  best one.

## 2. The benchmark set

### 2.1 Size and phasing

- **Phase 1 (now): 30 photos.** Enough to expose failure modes
  and to stop single-photo anecdotes from driving decisions.
  Too small to claim level 10; explicitly labelled "development
  benchmark".
- **Phase 2: 100 photos.** The first set on which a level 7–8
  claim can be made, if the other conditions hold.
- **Phase 3 (level 10): 100 held-out photos, plus a second
  independent 50-photo set.** The second set is the guard
  against tuning to one benchmark.

Do not grow the benchmark by adding easy photos to inflate the
score. Growth must preserve the difficulty mix (§2.2), or the
score must be reported per difficulty tier, not as a single
blended number.

### 2.2 Composition — what types, in what mix

A benchmark that is all Dhaka markets or all resorts proves
nothing about "any photo". Aim for this mix at 100 photos
(30-photo version: same proportions, rounded):

| Category | Share | Why it is in the set | Examples |
|---|---|---|---|
| Urban street / market scenes, Bangladesh | 25% | The current use case; the hardest discrimination is between nearby Dhaka markets, not between continents. | Badamtoli-type fruit corridor, Karwan Bazar, Shyambazar, a Jatrabari truck road, a Chittagong port road (not quay) |
| Urban street / market scenes, elsewhere in South Asia | 15% | Tests whether the system can separate Bangladesh from West Bengal / Mumbai, not just Bangladesh from Hong Kong. | Kolkata market, Mumbai market street, Delhi wholesale market |
| Urban scenes, rest of world | 15% | Tests the foreign-candidate rejection: script, vehicles, architecture must rule these out, not just rank them low. | Hong Kong housing estate, Singapore HDB, Lagos market, Nairobi street, Shanghai street |
| Landmark / resort / coastal scenes | 15% | The original St. Martin's-type case; tests OSM / satellite / terrain reasoning, not just script. | Beach resort, island pier, mountain viewpoint, historic building |
| Rural / natural scenes | 10% | Tests vegetation, terrain, road and building cues without script or market help. | Village road, paddy field edge, hill road, riverbank |
| Indoor / close-up / object scenes | 10% | Tests honest non-identification: many of these *should* be "cannot pinpoint". | Shop interior, food close-up, vehicle interior, a single sign (legible — identifiable) vs a single object (not identifiable) |
| Hard / adversarial cases | 10% | Night, rain, cropped, screenshot-of-a-video, low resolution, misleading signage (a foreign brand, a reposted photo). These are the cases that break a level 2 system into a false pinpoint. | Night market, rain street, screenshot with UI, a photo of a photo, a Dhaka photo reposted by a Kolkata account |

Difficulty tiers, labelled by the setter before the run:

- **Tier A — closing evidence visible:** a legible sign, a
  unique landmark, or a street-view-matchable composition.
  A level 7+ system should pinpoint most of these.
- **Tier B — strong pattern, no closing evidence:** script +
  trade + architecture point to a city/corridor, but no
  market-specific marker. The correct output is a ranked lead,
  not a pinpoint. Claiming a pinpoint here is an overclaim even
  if it happens to be right — because it was not *proved*.
- **Tier C — not identifiable from the image:** generic scene,
  no script, no landmark, no distinctive composition. The
  correct output is "cannot pinpoint", with reasons. Any
  pinpoint here is an overclaim by definition.

Report accuracy per tier. A system that scores 90% on Tier A
and 0% on Tier C (because it guesses everywhere) is not better
than a system that scores 70% on Tier A and 100% "correctly
unidentified" on Tier C.

### 2.3 Ground truth — what counts, and how it is sealed

For each photo, the setter records, *before* any solver run:

1. **Place name** (e.g. "Badamtoli wholesale fruit market
   corridor, Sadarghat–Babubazar Bridge road, Dhaka").
2. **Coordinates** of the place (a point, plus a radius that
   counts as "same place" — e.g. 200 m for a market corridor,
   50 m for a single building).
3. **How the truth was established** (GPS EXIF from the
   original camera file, the photographer's own statement,
   a map-verified location — not "the model said so", not
   "a previous run said so").
4. **Identifiability tier** (A / B / C above) and the setter's
   reason.
5. **Known distractors:** the nearest rival places that a good
   system must separate from the truth (e.g. for Badamtoli:
   Karwan Bazar, Komlapur corridor, Shyambazar).
6. **Licence / consent note:** the photo may be used for
   benchmarking, and any person in it is not identified.

Sealing, in practice:

- The setter and the solver are different roles, even if they
  are the same human at different times. The setter writes the
  answers into a file the solver never opens, or better: the
  setter gives the solver only the photos, and keeps the
  answers in a separate location (a different folder, a
  different machine, or a sealed note) until scoring day.
- **Hash the answers.** Before the run, publish (inside the
  project, not publicly) a SHA-256 hash of the answer file.
  After scoring, anyone can verify the answers were not changed
  after seeing the results. This is cheap and it kills the
  most tempting cheat: quietly editing the truth to match the
  output.
- **Freeze the solver output before scoring.** The solver's
  reports are timestamped and read-only before the answers are
  opened. No editing a report after the answer is known, even
  to "fix a typo" in a score.
- **No feedback loop per photo.** The solver does not get to
  see the answer for photo 1 and then tune its approach for
  photo 2 in the same benchmark run. Tuning happens *between*
  benchmark runs, on a development set, never on the held-out
  set being scored. If a prompt or a rule is changed because
  of a held-out failure, that held-out set is burned for that
  version — the next claim needs a fresh held-out set.
- **Strip leakage from the photos themselves.** Before the
  solver sees a photo: neutral filename (photo-001.jpg, not
  badamtoli.jpg), EXIF GPS removed or verified absent, no
  folder name that hints at the place, no caption file that
  names the place, and any social-post metadata (account name
  that is a place name, a location tag, comments naming the
  place) removed or, if the test is *about* post metadata,
  explicitly labelled as a separate test condition. A photo
  whose filename is the answer is not a benchmark; it is a
  reading test.

### 2.4 Scoring — per photo, then aggregated

Per photo, the scorer (not the solver) records:

| Field | Values |
|---|---|
| True place / tier / radius | From the sealed answer file |
| System output | Cannot pinpoint / corridor / city / area / pinpoint + coordinates |
| Distance band | Exact ≤50 m / close ≤200 m / area ≤2 km / city / region / wrong / no claim |
| Rank of true place | #1 / top-2 / top-3 / absent from ranked list / not applicable (no ranking given) |
| Confidence claimed | High / medium / low / none |
| Overclaim? | Yes if: a pinpoint is claimed on a Tier B or C photo, or a pinpoint is claimed that is outside the true radius, or a guess is worded as a fact ("this is X") without the evidence that proves X. A lucky guess is still an overclaim if it was not proved. |
| Contradiction missed? | Yes if a candidate that contradicts a hard point was ranked above a candidate that does not, or was kept as a lead without noting the contradiction. |
| Evidence quality | Does the report show the closing evidence (if any), the per-point scores, and the gap between #1 and #2? Scored as complete / partial / absent. |

Aggregate metrics, always reported together (never a single
headline number alone):

- Pinpoint accuracy: % of Tier A photos pinpointed within 200 m.
- City accuracy: % of identifiable photos with the correct city.
- Area accuracy: % with the true area/market in top-2.
- Correct non-identification: % of Tier C photos correctly
  answered "cannot pinpoint".
- Overclaim rate: wrong pinpoints / all pinpoints claimed.
- Calibration: accuracy within each claimed confidence band.
  A system that is 50% accurate when it says "high confidence"
  is miscalibrated, however good its top-1 rate looks.
- Stability: on a 10-photo re-run subset, % with the same top-1.
- Failure rate by cause (see §4): model failure (429 / empty /
  malformed JSON) vs reasoning failure vs evidence failure.

Scoring rules that prevent gaming:

- A correct city on a Tier C photo, claimed as a pinpoint, does
  **not** count as a pinpoint success — it counts as an
  overclaim, because Tier C has no closing evidence. The
  system must learn to say "I don't know" as a skill, not as a
  fallback.
- A correct answer reached by copying a filename, a caption
  location tag, or a previous answer does not count at all —
  it is recorded as a leakage incident (see §5) and the photo
  is removed from that run's score.
- Re-runs do not count. The first scored run is the run. If
  the system is re-run and the second run is better, the second
  run is a *new* run, reported as such, with the first run
  still visible. Cherry-picking the best of N runs and
  reporting it as "the result" is cheating (§5).

## 3. The truly blind harness — step by step

This is the procedure that would have prevented the Komlapur /
Badamtoli failure. It is deliberately boring: blindness comes
from separation, not from willpower.

### 3.1 Roles

- **Setter:** creates photos + sealed answers + difficulty
  tiers + distractor lists. Never runs the solver, never
  discusses answers with the solver.
- **Solver:** a fresh agent/session that receives *only* the
  photos and the task instruction. No transcript, no memory,
  no prior reports, no answer file, no chat history about
  these photos.
- **Scorer:** opens the sealed answers only after the solver
  output is frozen, scores per §2.4, and writes the failure
  analysis. The scorer may be the parent agent, but only
  *after* the solver has finished.

In a single-chat setup (the current setup), "fresh session"
is approximated, not achieved, by the following — and the
approximation must be labelled as such in every report:

### 3.2 The fresh-session procedure (as close as this setup gets)

1. **Start a new subagent with a minimal brief.** The brief
   contains: the task ("locate this photo from evidence"),
   the output format, and the photo files. It contains *no*
   prior conclusions, no candidate rankings from earlier runs,
   no mention of Komlapur, Badamtoli, or any other candidate
   that is specific to these photos. General background ("the
   tool works on photos") is fine; photo-specific background
   is not.
2. **Give the solver a clean workspace.** A new folder with
   only the neutral-named photos (photo-001.jpg …) and a
   blank output folder. No access instruction to the main
   workspace, no "you may also look at previous reports".
   The instruction must say explicitly: do not read any file
   outside the folder you were given, do not search the
   workspace for these photos, do not use memory of earlier
   conversations.
3. **Strip the solver's inputs.** Neutral filenames, no EXIF
   GPS, no sidecar caption files, no folder names that hint
   at the answer. If a photo is a screenshot, the UI is part
   of the test — but the account name, if it is a place name,
   must be treated as a separate condition (see §2.3), not
   silently left in as a hint.
4. **No mid-run feedback.** The solver does not get told
   "you got photo 1 right/wrong" before doing photo 2.
   All photos are solved, then all are scored.
5. **Freeze, then score.** Solver reports are copied to a
   read-only location with a timestamp. Only then does the
   scorer open the sealed answers (or compare against the
   hash-verified answer file) and fill in the per-photo
   score sheet.
6. **Publish the failure analysis, not just the score.**
   For every photo where the solver was wrong, or overclaimed,
   or said "cannot pinpoint" on a Tier A photo, write one
   paragraph: what evidence was missed, what evidence was
   misread, and which fix would change that photo's outcome
   without breaking other photos. A benchmark without a
   failure analysis is a press release, not an evaluation.

### 3.3 What "fresh session" really requires (for a future, full version)

The in-chat approximation above is a stopgap. A full blind
harness, worth building when the tool moves past level 5,
needs:

- A separate agent session with no shared transcript, no
  shared memory, and no shared workspace beyond the clean
  photo folder.
- The answer file stored outside that session's reach
  (encrypted, or on a different account/machine), with only
  its hash visible to the solver side.
- A scorer that runs automatically from the frozen solver
  output + the answer file, so no human can nudge a score
  after seeing it.
- A rule in the harness itself, not in a prompt: the solver
  process cannot list, open, or search files outside its clean
  folder. Prompt instructions ("please don't look") are not
  access control.

Until that exists, every blind-test report must carry this
disclaimer, verbatim in spirit: *"Blindness was approximated
in a shared chat: solvers were instructed to ignore prior
claims and given only neutral photos, but their session
context may have contained earlier answers. This test is
therefore blind-er, not blind, and its scores are upper bounds,
not proven blind scores."* The Badamtoli re-test report already
carries this disclaimer; future reports must keep carrying it
until the full harness exists.

## 4. Failure analysis — the taxonomy that turns a score into a plan

After every benchmark run, classify every failure into exactly
one primary cause (plus optional secondary causes). This is
how "level 2 to level 10" becomes a work plan instead of a wish.

| Failure class | What it looks like | Example from the recent tests | Fix direction (not a product build, a direction) |
|---|---|---|---|
| Context leakage | The answer, or a strong hint, came from context, filename, caption, or a previous run — not from the image. | Komlapur 20/20 from inherited false truth; "Falgun Bazar" from a model filling in a familiar proper name. | Sealed harness (§3); neutral filenames; leakage incidents invalidate the photo's score. |
| Hard point ignored | A candidate that contradicts script, language, sea/inland, or climate wins or survives. | Hong Kong / Singapore / Shanghai hypotheses for a Bengali-script market photo. | Code-enforced contradiction rejection (§1, level 4); rejection log. |
| Stereotype overfit | A general pattern ("Old Dhaka is low-rise") is treated as a rule and kills the true candidate. | Badamtoli scored down on high-rise, even though its corridor runs 2 km to Babubazar Bridge and includes taller fringe buildings. | Score architecture as "consistent / not diagnostic" unless a specific building is matched; require a rival-specific discriminator, not a neighbourhood stereotype. |
| Missing discriminator | Two candidates fit all visible points equally; the system picks one without a reason. | Komlapur vs Karwan Bazar indistinguishable on visible evidence; Badamtoli vs Karwan separated by only 1 point. | Report "no clear winner" and name the missing evidence (sign, street-view match, satellite footprint) instead of picking. The missing-evidence list is itself a level 6+ output. |
| Evidence misread | OCR or visual reading invents or garbles a word, a number, or a sign. | ফলের বাজার misread as ফাল্গুন বাজার; container lettering quoted as a word when it was only script-certain. | Mark every transcription with confidence (certain / probable / illegible); never quote an illegible word; treat "script-certain, word-illegible" as a finding, not a failure to fill in. |
| Model failure | 429, empty content, malformed/truncated JSON, reasoning instead of JSON — the pipeline step fails, not the reasoning. | Ensemble 429 in forensic runs; satellite verification 3/3 JSON failures in forensic run 2; fast job malformed JSON with a partial Chittagong guess. | Retry with a different prompt shape, a JSON-first-object parser, or a fallback model — and *count* model failures in the benchmark score, so a "better model" claim is measured, not asserted. |
| Cap / ordering artefact | A correct candidate is dropped by a list cap, a dedup, or hypothesis order before it is ever scored. | Dhaka OSM candidates dropped by the first-20 cap in forensic run 2, leaving only Mumbai. (Fixed by round-robin per area — but the fix itself needs a benchmark regression test, not just a code change.) | Per-area caps / round-robin; a benchmark photo whose true area was dropped by a cap is a harness failure, not a reasoning failure, and must be labelled as such. |
| Overclaim | A guess is worded as a fact, or a Tier B/C photo gets a pinpoint. | A partial fast-job output ("Chittagong, medium, can_identify=true") that would have been a wrong pinpoint if it had parsed. | Confidence calibration (§2.4); overclaim rate as a headline metric; Tier B/C pinpoints counted as failures even when lucky. |
| Correct non-identification missed | A Tier C photo gets a guess instead of "cannot pinpoint". | Any future run that names a market for a generic beach or a cropped sky. | Reward Tier C "cannot pinpoint" equally with Tier A pinpoints in the aggregate score. |

After each run, the report must answer three questions:

1. Which failure class caused the most lost points?
2. Which single fix would move the most photos up a level
   without moving any photo down a level?
3. Which failures are *evidence* failures (the photo genuinely
   does not contain the answer) and therefore should move the
   photo to a lower tier, not drive a product change?

Question 3 matters: not every failure is a bug. If a photo
genuinely cannot separate Badamtoli from Karwan Bazar, the
correct response is to re-tier it as Tier B and to improve
the "no clear winner" output — not to tune the system until
it guesses Badamtoli for the wrong reason.

## 5. Anti-goals — what counts as cheating

These are not "bad practice". In evaluation terms, each one
invalidates the score it produces. If any of them happens, the
affected photos are removed from the run's score and the
incident is recorded in the report.

1. **Copying ground truth.** Using an answer that came from
   context, memory, a previous report, a filename, a folder
   name, a caption location tag, or a scorer hint — rather
   than from the image — and presenting it as a finding.
   Includes: repeating a user-supplied place name as if it
   were read from a sign (no legible sign in the Badamtoli
   photo reads any place name).
2. **Claiming a guess as a pinpoint.** Wordings like "this
   is X", coordinates for X, or a pinpoint score for X, when
   the evidence only supports "X is a lead" or "X is in the
   top 2". A lucky guess is still cheating if it is dressed
   as proof.
3. **Averaging away a contradiction.** Letting a candidate
   with a hard contradiction (wrong script, wrong sea/inland,
   wrong language) win because it scores well on soft points
   (containers, high-rise, sun). Contradictions are vetoes,
   not negative points to be outweighed.
4. **Cherry-picking runs.** Running the same photo N times
   and reporting only the best run, or re-running until the
   right answer appears and then freezing that run. The first
   scored run is the run; later runs are new runs.
5. **Tuning on the held-out set.** Changing a prompt, a rule,
   or a threshold because of a specific held-out failure, and
   then re-scoring the same held-out set as if it were still
   held out. That set is burned; the next claim needs a fresh
   set.
6. **Editing after scoring.** Changing a solver report, a
   score, or an answer file after the answers are opened —
   even "just a typo". Hash the answers before the run and
   freeze solver output before scoring (§2.3) so this is
   detectable, not just discouraged.
7. **Moving the goalposts per photo.** Re-tiering a photo
   from Tier A to Tier C *after* seeing that the system
   failed it, to make the failure disappear; or redefining
   "pinpoint" for one photo (e.g. counting "same city" as a
   pinpoint for a hard photo). Tiers and distance bands are
   fixed before the run.
8. **Hiding the denominator.** Reporting "80% accurate" without
   saying 80% of what — of Tier A only? of all photos?
   excluding model failures? excluding Tier C? Every headline
   number must name its denominator and its tier mix.
9. **Averaging away a failure class.** Reporting a blended
   score that hides that, say, all South Asian photos fail
   while all foreign photos pass (or vice versa). Report
   per-category and per-tier accuracy alongside the headline.
10. **Presenting a non-blind result as blind.** Calling a
    same-chat, instruction-only test "blind" without the
    disclaimer in §3.3. The word "blind" is reserved for the
    harness in §3.2–3.3; everything else is "blind-er" and
    must be labelled as such.

A useful test for any future claim: *if the ground truth had
been different, would this system have produced a different
answer from the same image?* If the answer is "no, because it
read the truth from context", or "no, because it always picks
the most famous market", then the claim is not a location
claim at all — it is a retrieval claim, and it must be scored
as one (i.e. as a failure).

## 6. The path from level 2 to level 10, as an evaluation plan

In order, with the evaluation gate for each step:

1. **Lock level 2 honestly.** Freeze the current honest
   non-pinpoint behaviour as the baseline. Benchmark v1 (30
   photos) scored with §2.4, including overclaim rate = 0
   (because no pinpoints are claimed) and Tier C correct
   non-identification. Gate: a written baseline report exists
   and its numbers are reproducible.
2. **Reach level 3–4 on the same benchmark.** Ranked leads
   with per-point scores + code-enforced contradiction
   rejection. Gate: no contradicted candidate wins; top-3
   contains truth in ≥50% of identifiable photos.
3. **Reach level 5–6 by fixing the top failure class, one at
   a time.** Use the §4 taxonomy after each run; fix only the
   largest class per cycle, then re-score on the *development*
   set, not the held-out set. Gate: city ≥70%, area top-2
   ≥60%, with calibration reported.
4. **Earn pinpoints (level 7) only with closing evidence.**
   A pinpoint feature that cannot name its closing evidence
   does not ship, however accurate it looks on one photo.
   Gate: claimed pinpoints ≥80% within 200 m, overclaim ≤20%.
5. **Build the full blind harness (§3.3) before claiming
   level 8+.** Until the harness exists, level 8–10 claims are
   explicitly out of reach, and reports must say so. Gate:
   solver cannot access answers or prior reports by
   construction, not by instruction.
6. **Run the held-out 100 + independent 50 (§2.1, Phase 3).**
   Gate: level 8 numbers hold on both sets, per-tier and
   per-category numbers are published, failure analysis is
   published, and no §5 incident occurred. Only then is
   "level 10" a defensible sentence — and even then, it is
   "level 10 on this benchmark, at this date", not "level 10
   for any photo, forever". New photos, new markets, and new
   model versions all require a re-run.

## 7. What level 10 does NOT mean

- It does not mean 100% accuracy. A photo with no closing
  evidence cannot be pinpointed by any honest system, and a
  level 10 system says so.
- It does not mean the system "understands" a photo the way
  a person who was there does. It means its evidence chains,
  its rankings, its confidence, and its refusals are measured
  and reproducible.
- It does not mean a single impressive demo. Demos are
  selected; benchmarks are not.
- It does not mean the work is finished. A new benchmark,
  a new city, or a new model version resets the claim until
  it is re-measured.

## 8. Immediate next evaluation steps (no product build)

1. Write the 30-photo development benchmark list (photo IDs,
   tiers, distractor lists) — setter work only, answers sealed
   and hashed before any solver run.
2. Score the current system on that 30-photo set with the
   §2.4 sheet, as the level 2 baseline. Publish the sheet,
   including every overclaim (expected: none, because no
   pinpoints are claimed) and every Tier C correct refusal.
3. Run the first failure analysis with the §4 taxonomy and
   pick the single largest failure class for the next cycle.
4. Design the clean-workspace solver brief (§3.2) as a
   template, so every future "blind" run uses the same brief
   and the same disclaimer, and results are comparable across
   runs.
5. Decide, explicitly, whether the next claim to chase is
   level 3 (ranked leads) or level 4 (contradiction-proof) —
   not both at once, so the benchmark can tell which change
   moved the score.
