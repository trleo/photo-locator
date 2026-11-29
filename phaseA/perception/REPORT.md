# Perception stream — Phase A report

## Task

Fix the two v5 flaws exposed by the cliff test photo (2026-10-30),
as specified in the Head Programmer Plan (sections 4 steps 2-3,
8 Phase A). Work confined to
`~/workspace/photo-locator-mvp/phaseA/perception/`. No edits to
`app.py`, `deep.py`, or any other stream's files. No API key or
config file read. The cliff photo's true location is unrevealed
and was never used; the only fixture is the scene already recorded
by the app.

## What was built

### checklist_v2.py (pure module, stdlib only, no network, no model)

1. **Scene-type classifier** — `classify_scene_type(description,
   ocr_text, ensemble_text)`. Keyword-weighted scoring over
   market / coast / street / building / desert / forest, ties
   broken by a fixed priority (market, coast, street, building,
   desert, forest). Returns the type, per-type scores, matched
   keywords, and a reason. Zero matches -> "unknown".

2. **Scene-type checklists** — `build_checklist_v2(...)`. Generic
   rules apply to every scene (Bengali script hard constraint,
   checked on raw Unicode, not on the word "Bengali"; sky/light;
   screenshot UI exclusion), plus the classified type's own rules:
   - market: the full v5 set (trade, containers, high-rise,
     shacks, walkway, people, clothing, vehicles, road furniture,
     unfinished concrete, no water, no vegetation)
   - coast: cliff geology / layering, rock colour and staining,
     cliff height and form, shoreline shape and waves, ocean and
     horizon, low coastal shrubs / heath, absence of buildings /
     vehicles / signs, sky and cloud form
   - street: road layout, markings and driving side, road
     furniture, vehicles and plates, street frontage, people
   - building: style / material / facade, height and form,
     entrance and signage, surroundings
   - desert: sand and dune form, rock and outcrop, vegetation
     state, human traces
   - forest: canopy and tree form, undergrowth, path / clearing /
     water, light through canopy
   - unknown: one fallback item, the scene description as a whole

3. **Scene-type-generic missing evidence** —
   `build_missing_evidence_v2(gate, hypotheses, scene_type,
   description, ocr_text)`. Rewrites each v5 gate missing item
   into the scene's language: market-specific sign -> place-specific
   sign (coast: named coastal feature), candidate road -> candidate
   coastline / viewpoint (coast) or candidate place (other types),
   commodity crate / price board -> the same distinctive feature
   from another angle (coast: same cliff / shoreline / landmark).
   Market wording is kept verbatim only when the scene really is
   a market. Adds a scene-specific extra item on a no-marker
   failure (coast: a named coastal feature matching the cliff
   profile). Infers the scene type itself when none is supplied.
   A passing gate still returns an empty list.

4. **Shadow refusal** — `shadow_assessment(trusted_capture_datetime,
   vertical_reference, shadow_fully_visible, is_screenshot)`.
   Allowed only when all four hold: not a screenshot, trusted
   capture date/time, clean side-on vertical reference, fully
   visible shadow. Each refusal names the failing condition.
   `sun_altitude_degrees(height, shadow_length)` implements
   tan(altitude) = height / shadow length, for use only after
   the assessment allows it (H == L -> 45 degrees, verified).

## Test results

`test_checklist_v2.py`: **17 tests, 17 passed, 0.002 s.**

- Classify: cliff -> coast, market -> market, empty -> unknown,
  street and building distinguished.
- Checklist: cliff fixture gets **9 points** (v5 got 1) —
  layering, rock colour, cliff height/form, shoreline/waves,
  ocean/horizon, shrubs, no buildings/signs, sky/light — and
  zero market points. Market fixture keeps all v5 market points
  (trade, clothing, vehicles, Bengali script, UI excluded).
  Unknown scene falls back to one whole-scene item.
- Missing evidence: coast wording contains no "market-specific"
  and no "commodity crate", and mentions a coastal feature and a
  coastline match; market wording is kept verbatim for market
  scenes; street wording is generic; passing gate returns [].
- Shadow: screenshot refused, no trusted time refused, partial /
  no vertical reference refused, all conditions held allowed.

Existing v5 suite was not re-run from here (other stream's files
were not touched); the merge notes give the expected post-merge
total of 30/30 (13 existing + 17 new).

## Files delivered

- `checklist_v2.py` — the pure module
- `test_checklist_v2.py` — 17 deterministic tests
- `MERGE-NOTES.md` — exact patch instructions for `deep.py`
  (copy module, import, replace the checklist call site at
  ~line 1059, replace the missing-evidence call site at ~line 1585,
  optional shadow wiring), in order, with verification
- `REPORT.md` — this file

## Known limits (not hidden)

- The classifier is keyword-based on the model's scene description
  and OCR text; it cannot classify what the description does not
  mention. A coast photo described without the words cliff, ocean,
  or rock would fall back to "unknown".
- The pinpoint gate itself is still market-marker based; this
  patch fixes the checklist and the missing-evidence wording only.
  Making the gate scene-type aware belongs to the Retrieval stream.
- The old v5 `build_forensic_checklist` and `build_missing_evidence`
  are deliberately kept in `deep.py` until the merged suite passes;
  the merge notes say to delete them in a follow-up patch.
