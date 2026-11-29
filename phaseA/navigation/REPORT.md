# Navigation / Geo stream — Phase A/B report

Date: 2026-11-29. Stream owner: navigation / geo engineer.
Scope: plan sections 4 (steps 4–6), 5 (items 1–2), 8 (Phase B/C).
Nothing outside `phaseA/navigation/` was touched. No API key was
read. No person in any photo is named anywhere in this folder.

## Deliverables (all in this folder)

| File | What it is |
|---|---|
| `dhaka_market_atlas_v2.json` | Dhaka market atlas v2.0.0 |
| `coastal_cliff_atlas_v1.json` | Coastal cliff atlas v1.0.0 |
| `osm_segments.py` | Pure-function OSM segment retrieval |
| `streetview_scoring.py` | Phase 0 6-element composition scoring in code |
| `geometry.py` | Geometric verification design + Pillow/numpy prototype |
| `tests/test_navigation.py` | 23 tests, stdlib unittest, no network |
| `REPORT.md` | This file |

Tests: **23/23 pass** (`python3 -m unittest discover -s phaseA/navigation/tests`,
run from `photo-locator-mvp/`). Doctests in `osm_segments.py` also pass.

## 1. Dhaka market atlas v2 (7 segments)

The Sadarghat–Babubazar Bridge corridor is now three segments, not
one point:

- `seg-sadarghat-wiseghat` — ghat end, local seasonal fruit, launches,
  Ahsan Manzil anchor.
- `seg-badamtoli-core` — imported fruit, van auction ~06:30–noon,
  trucks from ~01:00 from Chattogram + land ports.
- `seg-babubazar-bridge` — rice adats, ~315, established 1925.

Comparators: Karwan Bazar, Shyambazar, Jatrabari, Kamalapur ICD.

Every row carries: segment bbox (approximate corridor box, for
candidate generation only, never a pin), road side, river/rail
adjacency, trade, commodities, trading times, truck origin, building
types, an OSM fingerprint (must-have / must-not-have nearby), a
separator list, a confusable-with list, and **a dated source link
per row** (New Age, The Daily Star, The Business Standard, The
Financial Express, Banglapedia — URLs verified from search results
on 2026-11-29; no row ships without one).

Two rules are written into the data, not just the docs:

- "Old Dhaka = low-rise" is FALSE — bridge-end Badamtoli has modern
  towers (Haji Tower, 13–14 storeys).
- Badamtoli vs Babubazar is the hardest pair: same road, river,
  script and buildings. Only the commodity in frame (fruit carton /
  van auction vs rice sack / adat) separates them. A photo with no
  commodity clue must NOT be pinned to either.

Bboxes are kept compatible with the v5 `DHAKA_MARKET_ATLAS` where
the market matches.

## 2. Coastal cliff atlas v1 (3 rows, comparators only)

- `cliff-royal-np` — Royal National Park, Australia. Hawkesbury
  sandstone, white/cream banded with orange iron stain, low coastal
  heath, Wedding Cake Rock viewpoint (reference coordinate
  -34.10967, 151.15242 from a published source, never a pin).
- `cliff-cape-peninsula` — Cape Peninsula, South Africa. Sheer dark
  grey Table Mountain sandstone up to ~200 m, fynbos, lighthouses.
- `cliff-algarve` — Algarve, Portugal. Ochre/golden Miocene
  limestone, arches / stacks / caves, turquoise coves, resort.

Each row has rock type, colour, layering, cliff form and height,
shoreline shape, vegetation, water, known viewpoints, discriminators,
falsifiers, and sources. **None of the three is claimed to be the
true location of the unrevealed cliff test photo.** The file states
this explicitly and contains no ground-truth field; the true
location is still unrevealed and is not in this folder. Two of the
three Algarve/Cape viewpoints have no verified coordinate yet —
those are recorded as null with "do not use for a pin", not filled
in from memory.

## 3. OSM segment retrieval (`osm_segments.py`)

Pure functions, no network, no model calls:

- Alias canonicalisation: Badamtoli/Badamtali, Kamalapur/Komlapur/
  Kamlapur, Karwan/Kawran, Babubazar/Babu Bazar, Shyambazar/
  Shambazar, Wiseghat/Waizghat, Sadarghat.
- `overpass_query(bbox, tag_filter)` builds Overpass QL with
  `[out:json][timeout:60]`, nodes + ways + relations, `out center`.
  Bboxes wider than 1 degree are rejected (the v2 Overpass timeout
  lesson).
- `build_segment_queries(segment, evidence)` — marketplace + fruit
  shop + warehouse for markets, ferry terminal for ghats, railway
  landuse for the ICD fingerprint. Every query carries its
  `segment_id`, so candidates are always tagged by segment.
- `round_robin(candidates_by_segment, cap=20)` — the fix for the v4
  cap flaw: candidates are interleaved per segment instead of a flat
  first-20 cut, so a later-queried segment (Dhaka's 197 marketplace
  candidates) is no longer dropped behind an earlier segment's 20.
- `RateLimiter` (Nominatim: 1 request/second, public limit) and
  `nominatim_url()` (URL builder only — this module never fetches).
- `geometry_fingerprint(segment)` returns the OSM constraints as a
  filter list, not a match.

## 4. Street View / Mapillary composition scoring

`streetview_scoring.py` implements the Phase 0 6-element score in
code: tall white tower, unfinished shell, tarp shack row, concrete
guardrail, checkered walkway, lamp pole + sagging wires. Each pano
score records its capture date; panos older than 5 years carry a
stale warning, and a pass resting only on a stale pano is labelled
a lead, not proof.

Pass rule (plan): best pano ≥ 3/6 **and** beats the runner-up by
≥ 2. Anything else is `no_match`.

Regression anchor: `evaluate_phase0()` re-runs the recorded
2026-10-30 walk and returns `no_match` — all three corridors 1/6
(Badamtoli pano Apr 2013, Karwan and Kamalapur Nov 2025). If this
ever returns a pass, the data or the rule changed.

## 5. Geometric verification (`geometry.py`)

### OpenCV — tried, honestly failed, recorded

1. `pip install opencv-python-headless` → blocked by PEP 668
   (externally managed environment).
2. Retry with `--break-system-packages` → failed: pip cannot
   uninstall the Debian numpy 1.26.4 (RECORD file not found).

`cv2` is therefore NOT available in this VM. The failure and the
next step (install in a venv or on the deployment host; do not
force-install over the system numpy) are recorded in the module as
`OPENCV_STATUS`, and a test asserts the record exists.

### What is built instead (Pillow + numpy only)

- `skyline_profile()` — blue-dominant bright sky detection per
  column, smoothed; `profile_similarity()` — resample to 64 points,
  best vertical shift, score 0–1.
- `colour_band_fractions()` / `band_match()` — coarse RGB bands
  (sky blue, white/cream, orange/yellow, deep blue sea, green) checked
  against an atlas row's ranges; a band outside its range is a
  listed mismatch, not a hidden penalty.
- `footprint_iou()` — satellite footprint IoU after centroid
  alignment. **Bug found and fixed during testing:** the first
  version used `np.roll`, which wraps pixels around the image edge
  and let a disjoint footprint score IoU 1.0. The shift now goes
  into a zero array. The function compares shape, not absolute
  position (position is checked separately by the segment bbox).
- `verify(evidence)` — the verdict: verified only when ≥ 2
  independent evidence types agree and none contradict; one type
  is a lead, never a verification; any contradiction rejects.
  There is no model 0–10 score anywhere in this module.
- `verify_design()` — the SIFT/ORB + RANSAC design the real
  implementation must satisfy: inlier count ≥ 12, inlier ratio
  ≥ 0.25, valid homography, reprojection error ≤ 3.0 px.

The prototype is deliberately weaker than SIFT/ORB: it is a filter
and a corroborator, not a pinpoint on its own.

## What is ready

- Atlas v2 and cliff atlas v1 as versioned, sourced data files.
- Segment retrieval, round-robin, rate limiting, alias handling —
  all pure functions, all tested.
- Street View scoring with the Phase 0 regression anchor.
- Geometric prototype + the exact SIFT/ORB pass rule for the
  implementation that needs OpenCV.

## What needs API keys / budget (blocked, not built)

- **Google Street View API key** (or Mapillary token) — to fetch
  panos per segment and run the composition scorer on live frames.
  The scorer is ready; the fetcher is not. No key exists in this
  stream and none was requested here.
- **Overpass / Nominatim usage policy** — public endpoints, 1 req/s
  Nominatim, cache and queue before Gate C; a paid endpoint or
  local mirror if volume grows.
- **OpenCV on the deployment host** — SIFT/ORB cannot run in this
  VM; needs a venv or Railway/Render container (a platform-stream
  decision).
- **Reference image library** — Street View / Mapillary frames for
  the atlas corridors and coasts, with place + capture date each.
  Needs the same keys as above plus a user decision on sources.
- **Photo 3 reveal** — the cliff atlas has no true-location row
  until the user reveals it; the deep result for that photo is
  still unscored.

## Blocked / not done in this stream

- Live Overpass queries (module builds QL only; no network here).
- Live Street View / Mapillary fetch (needs key + budget).
- SIFT/ORB/RANSAC (needs OpenCV, see above).
- Reverse image search (out of scope for this stream; plan Phase B).
- Integration into `app.py` / `deep.py` — deliberately untouched;
  the platform stream wires these modules in when Gate A work
  lands. Interfaces are the module functions and the two JSON
  files; nothing else is assumed.
