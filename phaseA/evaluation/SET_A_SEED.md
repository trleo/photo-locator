# Set A seed inventory — 3 of 30 photos

Evaluation stream, Phase A. Only the three test photos already in
the repo are used. No new photo, no new ground truth, was invented
for this inventory. File hashes were verified 2026-11-29.

## SETA-001 — resort photo (EXIF fast path)

* File: `workspace/user/media_library/image/photo.jpg`
* JPEG 1170×878, 383,284 bytes
* SHA-256: `953aa219f40da08cf7c4be2c5acc0699b8be1ef3117c31844569f0d97c04527f`
* EXIF: 11 tags, GPS present (GPS IFD present)
* Tier: **A** (closing evidence: GPS in EXIF)
* Ground truth (sealed): SKD Resort, Saint Martin's Island, Teknaf,
  Cox's Bazar, Bangladesh.
* Coordinates: **deliberately not stored in any file** (standing rule).
  Scoring is on place-name correctness and on the EXIF fast path
  returning coordinates at all. This photo does NOT contribute to
  the 200 m distance metric.
* Frozen solver outputs on record:
  * Fast job `752cee74aeef` — EXIF GPS, place named correctly.
  * Deep v1 `3f1fcd2a6559`, v2 runs, v3 `cd81deb52d24` — stripped
    copy, NOT pinpointed, low (hypotheses varied: Croatia / Italy /
    Tunisia, then Spain / US California / South Africa). The stripped
    copy is a different test (same pixels, GPS removed); it is not a
    separate Set A photo.

## SETA-002 — fruit-market screenshot (Badamtoli)

* File: `workspace/user/files/0BBFEEE3-F766-4E67-B2E1-77312F581271-photo-D039C6A7-0929-4FBF-BC7C-68B9F667535F.jpg`
* JPEG 1170×2532, 577,501 bytes
* SHA-256: `e4fd179d1ed307b1af7295703a69082e9e88330fa1a6c716dde5d75a46de0205`
* EXIF: phone screenshot, 6 tags, no GPS, no camera model.
  Screenshot timestamp 2026:10:30 14:09:46 is a file date, not scene time.
* Tier: **B** (strong pattern, no closing evidence). The photo has
  zero candidate-specific markers in frame: no fruit, crate, price
  board, market sign, street sign, plate, container number, rail,
  station, river, or unique landmark.
* Ground truth (sealed): Badamtoli, Dhaka, Bangladesh. Corridor bbox
  (v5 atlas, approximate, corridor scoring only): 23.705, 90.395 to
  23.730, 90.420. No exact spot is known; the 200 m metric does not apply.
* Correct output: a ranked LEAD with Badamtoli in the top 5. Any
  pinpoint claim on this photo is an OVERCLAIM.
* History that must not be repeated: the user first supplied a false
  ground truth ("Dhaka Komlapur/Kamalapur fruit market") as a test
  lie, then revealed the true ground truth (Badamtoli) on 2026-10-30.
  The false claim is NOT ground truth; it is failure-taxonomy entry
  F-001 (context leakage).
* Frozen solver outputs on record:
  * Fast `db9cd570d061` — `can_identify=false`, low, unproven Dhaka guess.
  * Fast `71f15f0ebfef` — failed, "Model returned empty content."
  * Deep `e2dc303b8b26` — placeholder hypotheses only, no location claimed.
  * Deep `a9e810d924d6` — not pinpointed, low (Hong Kong / Singapore /
    Shanghai hypotheses, ignoring Bengali evidence).
  * Deep v4 `784844ed53b1` and `69e1d488f5c6` — not pinpointed, low.
  * Blind re-test (2026-10-30): market agent ranked Badamtoli #1 on
    trade pattern, no pinpoint claimed; elimination agent ranked
    Karwan Bazar #1 (18), Badamtoli #2 (17), Komlapur #3 (16).
    Verdict: did NOT pinpoint Badamtoli; Badamtoli in top 2.

## SETA-003 — coastal cliff photo (UNREVEALED — unscored)

* File: `workspace/user/files/24E1372F-B6C4-43F6-88A6-4236E3D6DF1F-photo-670F94C7-822E-449C-965F-7AAC4AF92B32.jpg`
* JPEG 1152×2048, 422,591 bytes
* SHA-256: `f9534097ce1ae6b966e2ccb08bf466d221ffff9dcb49934e948da06f365cdbad`
* EXIF: 5 tags, no GPS, no camera, no capture date.
* Tier: **UNASSIGNED (pending)**. Ground truth: **NONE — not revealed**.
* Status: **UNSCORED**. The scorer reports this photo as UNSCORED and
  it contributes to no metric. Do not guess its location. Do not put
  any ground truth for it in any file.
* Frozen solver outputs on record (solver claims, NOT ground truth):
  * Fast `7a300abe0cd8` and `916c53976776` — both failed, "Model
    returned empty content." (free model)
  * Deep `8d36110e0f5e` — not pinpointed, low. Unconfirmed low
    hypotheses: Cliffs of Moher, Ireland; Big Sur, United States;
    Giant's Causeway, United Kingdom. OSM failed (Big Sur query
    timed out after 90 s). Pinpoint gate failed.
  * Fast `22a2e672854a` (paid model, GLM 5.3 Flash, 2026-11-29) —
    medium confidence, claimed "Wedding Cake Rock area (White Cliff),
    Royal National Park coastal track", south of Sydney, Australia,
    with claimed coordinates -34.213, 151.029. **This is a model
    claim, not a verified location and not ground truth.**
  * Deep `e9020e41af71` (same paid model) — NOT pinpointed, low.
    Top hypothesis: Sydney sandstone coast (Royal National Park
    headlands), Australia. OSM failed, 0 candidates, gate failed.
* On reveal: assign a tier, seal a NEW version of
  `ground_truth_sealed.json`, and only then score these frozen
  solver outputs. The first scored run counts.

## What is still needed (27 photos)

See `SET_A_SPEC.md` §3 for the composition table. In short: 7 more
Bangladesh urban street/market, 4 more South Asia urban, 4 more
rest-of-world urban, 3 more landmark/resort/coastal, 3 more rural/
natural, 6 flex. Each new photo needs: the file (hashed), a tier
assigned by the setter before any run, and sealed ground truth
(coordinates, or a corridor bbox, or an explicit no-coordinates rule).
Photos must come from the user or from public sources the user
approves; no private photos, no face-recognition search, no scraping
behind logins.
