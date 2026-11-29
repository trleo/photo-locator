# Level 10 roadmap — from level 2 to a verified pinpoint

Sources: level-10 brainstorm (5 reports, 3,227 lines, deep-work/level10-brainstorm/)
+ professional methods research (8 reports, 4,338 lines, deep-work/pro-methods/).
No product code built in either research round. Nothing below is
approved to build until the user approves it.

## 1. The professional workflow, in order (all sources agree)

Pros do NOT guess a place and then look for support. They:

1. **Archive and provenance first** — hash the original, separate
   phone UI, post caption/account, and photographed scene. Never mix them.
2. **EXIF first, distrust it** — GPS is the fast path if present, but
   social platforms strip it, and a screenshot date is not a scene date.
3. **Extract 20+ clues BEFORE touching a map** — permanent, searchable
   clues first (street name, house number, business, number on a shed),
   temporary clues last. Text first, then script family, then road
   furniture, poles, plates, vegetation, sun.
4. **Big to small: elimination funnel** — hemisphere → continent →
   country → region → town/road → exact camera position. At each level,
   hard contradictions eliminate, soft similarities do not confirm.
5. **Turn each clue into a searchable query** — business name, phone
   number, slogan, and OSM/Overpass feature combinations ("waterway +
   bridge + 10+ storey building + road, inside one city"). A single
   feature is weak; a combination is strong.
6. **Satellite first for layout, street level second for viewpoint**
   — satellite checks roads/buildings/rivers; Street View / Mapillary /
   Yandex Panorama / Apple Look Around checks the exact viewpoint:
   building faces, angles, signs, poles, even cracks in the road.
7. **Shadow/sun only with a trusted date/time** — SunCalc and
   Bellingcat ShadowFinder are hypothesis testers, not discoverers.
   They need a real scene date/time plus a measurable shadow on flat
   ground, side-on to the camera. A screenshot UI clock (2:09 here)
   or an upload date must be refused as scene time — feeding either
   in is a category error every guide warns against.
8. **Proof = side-by-side + second independent clue** — annotated
   comparison, camera position + facing direction on a map (not just
   a town pin), what matched, what changed between dates, and at
   least two independent clue types agreeing. Nothing in the image
   may contradict the match.
9. **Uncertainty as a first-class output** — a radius, what would
   falsify the match, and what is missing. A 1-point soft-score lead
   is not a pinpoint. The correct output for a photo with no
   candidate-specific marker is a ranked corridor + missing-evidence list.
10. **AI is a candidate generator only** — Bellingcat's 24-model test
    (cited by GIJN/Poynter) requires human verification. AI may
    transcribe a crop or generate candidates; it must never verify
    its own guess.

## 2. Why the current tool caps at level 2

- One free vision model is simultaneously sensor, retriever, matcher
  and judge, so every later step inherits the first guess.
- No reverse-search step, no panorama/multi-frame step, no street-view
  composition match, no geometric verification — only a 0-10 model
  satellite "score" that has already failed twice (placeholder matches,
  JSON failures).
- Candidates are invented from a model city, then OSM is queried
  around a city centre — not retrieved from a feature combination
  or a market atlas row.
- Ground truth leaked into the test conversation twice (false
  Komlapur, then true Badamtoli), so earlier rankings were audits,
  not blind tests. A fresh-session harness is a prerequisite for
  any level 8+ claim, not an afterthought.
- The Badamtoli photo itself has ZERO candidate-specific markers in
  frame (blind inventory): no fruit, crate, price board, market sign,
  street sign, plate, container number, rail, station, river, or
  unique landmark. Bengali script, porters, containers, high-rise
  and sun are shared by every Dhaka market corridor. More agents
  staring at the same pixels cannot create a marker that is not there.
  Level 10 must come from outside the photo: a reference frame from
  the right road, plus a corroborating atlas row.

## 3. Level ladder (observable, not vibes)

- L2 (now): broad corridor, honest non-pinpoint, ~0 overclaims because
  almost no pinpoints are claimed. Top-2 on blind re-test.
- L4: deterministic foundation + sealed 20-photo benchmark. Pass =
  no malformed JSON accepted, no UI as scene evidence, no ground-truth
  leakage, top-3 city/corridor ≥80%, false-pinpoint rate 0%.
- L6: retrieval + geometric v1. Pass = top-1 within 1 km ≥50%,
  top-3 within 1 km ≥75%, false-pinpoint ≤5%, every pinpoint has a
  drawn feature-match artefact.
- L8: street-view + footprint + calibrated confidence, 30 photos,
  blind, fresh session. Pass = top-1 within 200 m ≥60% where claimed,
  false-pinpoint ≤2%, calibration within ±10 points.
- L10 (system property, not one photo): ≥80% pinpoint within 200 m
  on a fresh held-out set, ≥90% of claimed pinpoints correct,
  overclaim ≤10%, holding on a second independent set. Refusing on
  unseparable photos (Badamtoli vs Karwan with no separator in frame)
  is part of the level, not a failure of it.

## 4. Ranked steals for the Badamtoli photo — each with a pass/fail test

1. **Street View / Mapillary composition match (highest)** — blind-score
   panos from the 4 candidate road segments on 6 elements (white tower,
   unfinished shell, shack line, guardrail, walkway direction, lamp pole).
   Pass = Badamtoli ≥3 matches and beats others by ≥2, else demoted.
2. **Curated Dhaka market atlas, segment-level** — Sadarghat-end vs
   mid-corridor vs bridge-end, warehouse-side vs river-side; Badamtoli
   (imported fruit, van auction 06:30-noon), Karwan (vegetables, night,
   tukri baskets), Babubazar (rice sacks, same road — hardest pair),
   Shyambazar (onion/garlic warehouses), Jatrabari (fish/highway),
   Komlapur ICD (rail + stacks + customs, NOT a fruit market).
   Pass = Badamtoli wins on trade and Kamalapur scores 0 on fruit auction.
   Note: "Old Dhaka = low-rise" is a false rule — bridge-end Badamtoli
   has modern towers (e.g. Haji Tower, 13-14 storeys).
3. **Cleaned-crop reverse search, several engines** — scene cropped of
   UI/faces, via Google Lens, Yandex, TinEye, Bing; report no-matches
   too. Pass = exact/near-duplicate whose source page names a place;
   similar images do not count.
4. **20-point extraction, permanent-first, shown in the report** —
   OSINT Curious method: inventory before map, rank permanent features
   above temporary ones, then Street View verify side-by-side.
5. **Overpass candidate lists from numbers/names in the photo** —
   Rainbolt method: a number (e.g. shed "1948") → all matching addresses
   → Street View elimination from the alley side. Needs a legible
   number/name; the Badamtoli truck lettering is currently only a
   slogan fragment, so this is a future-photo method, not a fix for this one.
6. **Multi-frame / panorama recovery, if the source video exists** —
   InVID keyframes, 1 frame/sec, frame-vote on truck lettering, panorama
   stitching, audio. Zero value if only the screenshot exists.
7. **Crop OCR ensemble (Bangla, 2+ engines, perspective-rectified)** —
   a company name/destination/phone on a truck would be a direct
   identifier. Pass = character-by-character agreement published with
   the crop. Super-resolution alone is NOT evidence — generative
   upscalers can invent plausible Bangla strokes.
8. **Geometric verification (the actual L10 step)** — SIFT/ORB feature
   matching with RANSAC inlier counts, homography/layout consistency,
   skyline matching, satellite *footprint* alignment with a diagram.
   Never a 0-10 model score. Verified only if ≥2 independent evidence
   types agree.
9. **OSM geometry fingerprint as a filter, not a match** — road/river/
   rail/footprints per road segment. Pass = Badamtoli is the ONLY
   candidate satisfying all geometric constraints, else it stays a filter.
10. **Sun/shadow — refused for this photo** — no trusted scene date/time,
    so ShadowFinder/SunCalc must not run on the screenshot clock.
    Powerful falsifier only when a real date/time + heading exist.

## 5. Phased build (nothing built yet — approval gate)

- **Phase 0 (1 day, free, by hand):** market atlas one-pager + manual
  Street View / Mapillary walk of Sadarghat–Babubazar corridor +
  OSM fingerprint. Decision gate: if Street View + atlas agree on
  Badamtoli, the path is real; if no usable Badamtoli pano exists, say so now.
- **Phase 1:** corridors as road segments (not points) with OSM geometry
  + atlas row + dated reference links; new report format (marker evidence
  + hard failures); pinpoint gate = marker AND corroboration AND margin
  AND all others hard-ruled-out, else honest "corridor, top candidate,
  not pinpointed".
- **Phase 2:** scale only what passed — embedding reference library
  built from corridor coverage (not cherry-picked lookalikes),
  user-gated post/reverse search, geometric satellite as filter.
- **Phase 3 (no L10 claim before this):** 10-20 photo blind benchmark,
  ground truth sealed from scorers, fresh session, first scored run counts.

## 6. What NOT to build / anti-goals

More checklist points alone; more agents guessing the same photo;
prompt fixes for architecture failures; model satellite scoring called
"verification"; candidates invented from a model city; screenshot UI
as scene evidence; ground truth in any test conversation; cherry-picking
runs; tuning on the held-out set; pins more precise than the evidence;
face-recognition search on private people; doxxing; scraping behind
logins; public deployment/SaaS/payments before the benchmark passes;
"level 10" marketing before the benchmark passes.

## 7. Honesty limits of the research itself

- Reddit: search index returned very few direct reddit.com thread URLs;
  most Reddit material is via a Bored Panda roundup reproducing
  r/wherewasthistaken threads and via OSINT guides. Do not cite it as
  "directly read on Reddit" for those cases.
- YouTube: description pages and companion articles retrieved as text;
  video streams were NOT watched. Rainbolt material is secondary reporting.
- Facebook: largely login-walled; no logged-in session was used, so
  Facebook search/Graph tools are described from guides, not tested live.
- Prices and index sizes for tools conflict across sources and must be
  re-checked before buying anything.
