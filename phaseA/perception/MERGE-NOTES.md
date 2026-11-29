# Merge notes — Perception stream, Phase A

Target file: `~/workspace/photo-locator-mvp/deep.py` (v5).
Source file: `phaseA/perception/checklist_v2.py` (pure, stdlib only,
no network, no model calls, no config, no credentials).

## What this patch does

1. Replaces the market-only v5 `build_forensic_checklist` with a
   scene-type checklist: classify first (market / coast / street /
   building / desert / forest / unknown), then build that type's
   checklist. Cliff fixture goes from 1 point (v5) to 9 points (v2).
2. Replaces v5 `build_missing_evidence` with the scene-type-generic
   version. Market wording survives only for market scenes.
3. Adds the shadow-refusal rule as a callable, for the later step
   that currently suggests a sun/shadow check in the conclusion text.

## Patch order (apply in this order, run tests after each step)

### Step 1 — copy the module into the project root

```
cp phaseA/perception/checklist_v2.py ~/workspace/photo-locator-mvp/checklist_v2.py
cp phaseA/perception/test_checklist_v2.py ~/workspace/photo-locator-mvp/tests/test_checklist_v2.py
```

Fix the import in the copied test file: it does `sys.path.insert(0, HERE)`
where HERE is the test file's own folder. When the test lives in
`tests/`, change the path insert to the project root, exactly like
`tests/test_phase1.py` does:

```python
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
```

### Step 2 — import the v2 functions in deep.py

Near the top of `deep.py`, after the other imports, add:

```python
from checklist_v2 import (build_checklist_v2, build_missing_evidence_v2,
                          classify_scene_type, shadow_assessment)
```

### Step 3 — replace the checklist call site (deep.py, ~line 1059)

Current code in `run_deep()`:

```python
forensic_checklist = build_forensic_checklist(
    description, ocr_text, ensemble_text)
job.__dict__["forensic_checklist"] = forensic_checklist
```

Replace with:

```python
_checklist_v2 = build_checklist_v2(description, ocr_text, ensemble_text)
forensic_checklist = _checklist_v2["items"]
job.__dict__["forensic_checklist"] = forensic_checklist
job.__dict__["scene_type"] = _checklist_v2["scene_type"]
job.__dict__["scene_classification"] = _checklist_v2["classification"]
```

Keep the existing `job.log_step("forensic-checklist", ...)` call
unchanged, except it now reports the v2 point count. The log line
already prints `len(forensic_checklist)`; no change needed there.

Do NOT delete the old `build_forensic_checklist` function in this
patch. Keep it in `deep.py` as a fallback until the full test suite
passes with v2, then delete it in a follow-up patch.

### Step 4 — replace the missing-evidence call site (deep.py, ~line 1585)

Current code:

```python
_missing = build_missing_evidence(_gate, job.hypotheses)
```

Replace with:

```python
_scene_type = job.__dict__.get("scene_type") or classify_scene_type(
    description, ocr_text)["scene_type"]
_missing = build_missing_evidence_v2(_gate, job.hypotheses,
                                     scene_type=_scene_type,
                                     description=description,
                                     ocr_text=ocr_text)
```

`build_missing_evidence_v2` also infers the scene type itself when
`scene_type` is "unknown", so passing the stored value is an
optimisation, not a requirement.

Do NOT delete the old `build_missing_evidence` function in this
patch, for the same reason as Step 3.

### Step 5 — wire the shadow rule (optional, same patch or next)

`shadow_assessment()` is not called by `deep.py` yet. The v5
conclusion text at ~line 1570 suggests "capture time for a
sun/shadow check (geo-sleuth sun.py)". Before any future code runs
sun/shadow math, it must call:

```python
_shadow = shadow_assessment(
    trusted_capture_datetime=bool(trusted_datetime),
    vertical_reference="clean_side_on",  # or "partial" / "none"
    shadow_fully_visible=bool(shadow_visible),
    is_screenshot=bool(is_screenshot))
if not _shadow["allowed"]:
    # log _shadow["reason"] and skip the sun step entirely
```

`trusted_capture_datetime` must be False for screenshots and for
any date taken from a UI clock or a screenshot file date.

## What must NOT change in this patch

- `evaluate_pinpoint_gate` and `_find_marker` are untouched. The
  gate is still market-marker based; making the gate itself
  scene-type aware is a Retrieval stream job, not this patch.
- `separate_evidence_layers` is untouched.
- The public deep-job JSON shape is unchanged, except for two new
  additive fields: `scene_type` and `scene_classification`.
- No API key, token, or config file is read by `checklist_v2.py`.

## Verification

```
cd ~/workspace/photo-locator-mvp
python3 -m unittest discover -s tests -v
```

Expected: existing 13/13 (4 original + 9 Phase 1) still pass, plus
17/17 new `test_checklist_v2` tests, total 30/30. The new tests
include the cliff fixture (9 points, coast, no market points) and
the market fixture (market points kept, Bengali script, UI excluded).
