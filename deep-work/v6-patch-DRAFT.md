# DRAFT ONLY — NOT APPLIED to the app (v6 fix for the coastal test)

Purpose: fix the two flaws the 2026-10-30 coastal test (deep job
`8d36110e0f5e`) exposed in Photo Locator v5, without changing the
already-run job's result. Apply only after the user reveals that photo's
true location and the app result is scored — the main agent should ask
first, then apply, run the tests, and restart the port-8001 server.

## Flaw 1 — checklist is market-only (reproduced in code)

`build_forensic_checklist` in `~/workspace/photo-locator-mvp/deep.py`
(around line 105) matched only 1 point for the coastal scene
("layered pale-yellow / orange / white rock, taller brownish-grey cliff,
deep blue ocean, low green shrubs, bright clear sky, short shadows"):
only "Clear blue sky". Words like cliff, ocean, rock, layering and
shrubs have no checklist branch, so a non-market photo gets almost no
every-point coverage.

### Patch — add these branches in `build_forensic_checklist`,
after the unfinished-shell branch, before the "no water" branch:

```python
    if any(w in low for w in ("cliff", "headland", "bluff")):
        _add("Coastal cliff / headland in the scene",
             "Cliff/headland mentioned in the description. Compare cliff "
             "height, profile and rock colour as a composition, not alone.")
    if any(w in low for w in ("ocean", "sea ", "coast", "shoreline", "beach")):
        _add("Ocean / sea shoreline visible",
             "Ocean/sea/coast mentioned in the description. A coastal "
             "scene, not an inland market street, unless explained.")
    if any(w in low for w in ("rock", "layered", "basalt", "sandstone", "limestone")):
        _add("Rock colour and layering",
             "Rock/layering mentioned in the description. Record colour "
             "bands and layering — these separate cliff coasts from each other.")
    if any(w in low for w in ("shrub", "scrub", "bushes")):
        _add("Low shrubs / coastal scrub, no tree canopy",
             "Shrub/scrub mentioned in the description. Low coastal "
             "vegetation cue, not forest or farmland.")
```

Expected result on the coastal description: 5 points (cliff, shoreline,
rock layering, shrubs, clear sky) instead of 1. No market branch is
changed, so market photos are unaffected.

## Flaw 2 — gate missing-evidence wording is market-worded for every photo

`evaluate_pinpoint_gate` in `deep.py` (around line 313) returns the same
no-marker missing list for every scene, including the coastal report
(`deep-report-new-cliff.html`): "a legible market-specific sign…",
"a second frame… showing a commodity crate, price board, or sign".
That wording is wrong for a non-market photo.

### Patch — make the no-marker branch scene-aware

In `evaluate_pinpoint_gate`, before the `if not marker:` return, detect
a market scene from the combined text:

```python
    _market_scene = any(w in (f"{ocr_text or ''}\n{description or ''}").lower()
                      for w in ("market", "bazar", "bazaar", "fruit", "auction"))
```

If `_market_scene` is False, return instead:

```python
    return {"pass": False, "marker": None, "candidate": None,
            "confidence": "low", "evidence_types": [],
            "missing": ["a legible place-specific sign, street name, "
                        "or landmark name in the photo",
                        "a street-view / Mapillary composition match for "
                        "the candidate viewpoint",
                        "a second frame or original frame showing a "
                        "distinctive feature (sign, building, rock formation) "
                        "that separates the candidates"]}
```

If `_market_scene` is True, keep the existing wording unchanged.
The gate itself does not change: it still refuses a pin with no marker,
no OSM candidate, or a contradicting satellite score.

## Tests to add (draft, in `tests/test_phase1.py` or a new test file)

1. Coastal checklist: `build_forensic_checklist` on the coastal
   description above returns >= 5 points and includes cliff, shoreline
   and rock-layering points.
2. Generic gate wording: `evaluate_pinpoint_gate("", coastal_desc, [], [])`
   returns `pass == False` and none of its `missing` strings contains
   "market-specific" or "commodity crate".
3. Market wording unchanged: the existing market gate test still passes.

## Verification done for this draft (baseline, app untouched)

- Existing suite: 13/13 pass (`python3 -m unittest discover -s tests`,
  2026-10-30, before any edit).
- Both flaws reproduced against the unmodified code: checklist = 1 point;
  gate missing list = the market-worded list quoted above.
- No file in `~/workspace/photo-locator-mvp/` was edited for this draft;
  the live server on port 8001 and job `8d36110e0f5e` are untouched.

## Out of scope for this draft (observed, not patched)

- Fast jobs `7a300abe0cd8` / `916c53976776` failed with "Model returned
  empty content" — free-model instability, not a checklist/gate bug.
- OSM step for Big Sur timed out after 90 s — a separate reliability
  issue, not one of the two flaws named in the test report.
