# Failure taxonomy — log format and seeded log

Evaluation stream, Phase A. Source: HEAD-PROGRAMMER-PLAN.md §5.5
(9 classes) plus two extension classes marked [EXT] for step-level
failures the plan's 9 classes do not cover. The taxonomy drives the
next sprint, not the loudest anecdote.

## Classes

| Code | Class | Meaning |
|---|---|---|
| CL | Context leakage | Ground truth (true or false) reached the solver through conversation context, files, or prompts, so the result is an audit, not a blind test |
| HP | Hard point ignored | A candidate that contradicts a hard point (script, language, sea vs inland, trade, port vs market street) was kept or ranked anyway |
| SO | Stereotype overfit | A false general rule (e.g. "Old Dhaka = low-rise") was used as evidence |
| MD | Missing discriminator | The true place and its nearest rival cannot be separated with the evidence in frame; the system must say so, not guess |
| EM | Evidence misread | Text, a sign, a place name, or a scene element was read wrong, or a reporting wording mis-stated what was measured |
| MF | Model failure | Empty content, 429 / rate limit, malformed or truncated JSON, prose instead of JSON, refusal of strict JSON, unstable hypotheses across identical runs |
| CO | Cap / ordering artefact | A cap, sort order, or accumulation order dropped or promoted candidates for a reason unrelated to evidence |
| OC | Overclaim | A pinpoint (or a confident claim) was made that the evidence did not support |
| MN | Missed correct non-identification | The system claimed a location where the correct output was a refusal |
| [EXT] IF | Infrastructure / retrieval failure | A step failed for a non-model reason: OSM/Overpass timeout, satellite fetch failure, server down, job lost on restart |
| [EXT] RD | Reporting defect | The report or conclusion mis-stated what the system measured (wording bug), without changing the underlying decision |

## Log format (one row per failure)

`ID | date | photo | class | job/step | what happened | source | status`

* `source` must point at a repo record (history file section, job id,
  report file, or SCORE.md). A failure without a source does not enter
  the log.
* `status` is one of: open / fixed / mitigated / accepted (accepted
  only with a reason, e.g. "correct refusal, not a failure").
* Overclaim (OC) and missed non-identification (MN) rows are counted
  in every score report; a run with zero OC/MN rows is a result, not
  an absence of data, and is recorded as "no overclaim events".

## Seeded log — failures already recorded in the repo only

No new failures were invented for this log. Every row below comes
from `FULL-DEVELOPMENT-HISTORY.md`, `deep-work/LEVEL10-ROADMAP.md`,
`blind-test-20261030/SCORE.md`, or a recorded job id.

| ID | Date | Photo | Class | Job / step | What happened | Source | Status |
|---|---|---|---|---|---|---|---|
| F-001 | 2026-10-30 | SETA-002 market | CL | forensic v4 elimination | False ground truth ("Komlapur/Kamalapur fruit market") supplied in chat was inherited by agents; Komlapur ranked 20/20 (#1), Badamtoli 11/20 | History §10/§11; LEVEL10-ROADMAP §2 | mitigated (blind re-test; sealed-set protocol now forbids ground truth in test conversations) |
| F-002 | 2026-10-30 | SETA-002 market | CL | blind re-test | Re-test ran in the same chat AFTER the true answer was revealed, so it was blind-er, not blind; elimination picked Karwan #1, not Badamtoli, which is evidence it did not simply copy the answer, but not proof of blindness | blind-test-20261030/SCORE.md | open (needs a fresh-session harness) |
| F-003 | 2026-10-30 | SETA-002 market | MF | fast `71f15f0ebfef` | "Model returned empty content." (free model) | History §13.2 | open at v5; paid model now configured (separate stream) |
| F-004 | 2026-10-30 | SETA-003 cliff | MF | fast `7a300abe0cd8`, `916c53976776` | Both fast jobs failed, "Model returned empty content." (free model, twice in a row) | History §13.3 | open at v5; paid-model fast job `22a2e672854a` later answered |
| F-005 | 2026-10-30 | SETA-002 market | MF | deep v4 run 1 + run 2, candidate-verification | Satellite verifications failed: model returned reasoning instead of JSON (run 1: 2 failures; run 2: 3 JSON failures, no scores) | History §9.3/§9.4 | open (model 0-10 satellite scoring is to be replaced by geometric verification) |
| F-006 | 2026-10-30 | SETA-002 market | MF | deep `e2dc303b8b26` | Hypotheses produced only placeholder `{"place": "...", "country": "..."}`; POI/OSM/verification skipped | History §9.2 | fixed (parser got the `"..."` filter; prompts broadened) |
| F-007 | 2026-10-29 | resort (stripped) | MF | VyceAI, various | `gpt-6-luna` refused strict JSON geolocation; image requests tokenised at >100,000 prompt tokens; account-wide chat-completion 429s | History §4.4 | mitigated (provider changed to OpenRouter, then to a paid model) |
| F-008 | 2026-10-29/30 | resort, market | MF | deep v1–v3, multiple runs | Unstable hypotheses across identical runs: resort Croatia/Italy/Tunisia vs Spain/US California/South Africa; market Hong Kong/Singapore/Shanghai | History §4.4, §13.1/§13.2 | open (single free model as sensor + retriever + matcher + judge) |
| F-009 | 2026-10-30 | SETA-002 market | CO | deep `69e1d488f5c6`, osm-candidates | First-20 cap dropped all Dhaka candidates; final 20 were all Mumbai | History §9.3 | fixed same day (round-robin cap per area) |
| F-010 | 2026-10-30 | SETA-002 market | HP | deep `a9e810d924d6` | Hypotheses Hong Kong, Singapore, Shanghai — all ignoring the Bengali script evidence in frame | History §13.2 | mitigated (v4 forensic filter, then v5 market-level filter) |
| F-011 | 2026-10-30 | SETA-002 market | HP | deep v4 run 1 | Mumbai, India passed the Bengali filter because the rule was country-level; Mumbai is not primarily Bengali-speaking | History §9.4 | fixed (v5 market-level hard filter) |
| F-012 | 2026-10-30 | SETA-002 market | SO | market agent, forensic v4 | "Old Dhaka = low-rise" stereotype rated Badamtoli's architecture fit worst; bridge-end Badamtoli has modern towers (e.g. Haji Tower, 13-14 storeys), so the rule was false | History §10; LEVEL10-ROADMAP §4.2 | fixed (atlas corrected; rule removed) |
| F-013 | 2026-10-30 | SETA-002 market | MD | all runs | Badamtoli vs Babubazar: same road, only commodity separates them, and the photo shows no commodity, market name, or other separator; also zero candidate-specific markers in frame | LEVEL10-ROADMAP §2; History §13.2 | open (needs a reference frame from the right road + atlas row; correct output is a lead, not a pinpoint) |
| F-014 | 2026-10-30 | SETA-002 market | EM | fast `db9cd570d061`, deep runs | "Falgun Bazar" misreading of ফলের বাজার ("Fruit Market", a generic trade label, not a place name); "Kamalapur fruit market" treated as a named hall, but no such hall is documented — Kamalapur is a rail ICD | History §11.2; language agent report | fixed (correct transcription recorded; generic marker never counts as a marker in the v5 gate) |
| F-015 | 2026-10-30 | SETA-003 cliff | [EXT] IF | deep `8d36110e0f5e`, osm-candidates | OSM find failed for Big Sur: script timed out after 90 s; no candidates, satellite verification skipped | History §13.3 | open (needs per-step timeout budget + partial report, Phase A Gate A) |
| F-016 | 2026-10-30 | SETA-003 cliff | EM | deep `8d36110e0f5e`, forensic-checklist | Checklist captured only 1 point ("clear sky") for a coastal photo — checklist is market-focused and does not cover cliff geology, rock colour/layering, or shoreline shape | History §13.3 | open (scene-type checklists, Phase A) |
| F-017 | 2026-10-30 | SETA-003 cliff | [EXT] RD | deep `8d36110e0f5e`, pinpoint-gate | Missing-evidence list is market-worded ("market sign", "commodity crate") for a photo with no market in it | History §13.3 | open (scene-type-generic wording, Phase A) |
| F-018 | 2026-10-30 | SETA-002 market | [EXT] RD | deep v4 run 1, conclusion + OSM evidence | Conclusion said "OSM hotel/resort candidate(s)" and evidence said "20 hotel/resort(s)" even for marketplace queries | History §9.3 | fixed (neutral "OSM candidate(s)" wording) |

## Overclaim record (to date)

No overclaim (OC) and no missed correct non-identification (MN)
events are recorded in the repo to date: the app has claimed no
false pinpoint on any test photo. Deep runs on SETA-002 and SETA-003
correctly refused to pinpoint. This is a result to protect, not a
gap in the log: every score report must state the OC/MN count
explicitly, including zero.
