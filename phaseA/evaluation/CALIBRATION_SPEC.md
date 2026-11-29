# Calibration spec — claimed confidence vs actual accuracy

Evaluation stream, Phase A. Source: HEAD-PROGRAMMER-PLAN.md §2 and
§8 Gate C/D; `deep-work/level10-brainstorm/evaluation/report.md` §1
(levels 5, 8, 10).

## 1. Why calibration is a separate metric

Accuracy alone does not make a system trustworthy. A system that
pinpoints 80% correctly but is "high confidence" on its wrong
pinpoints is dangerous: the user acts on the confidence, not on the
accuracy. Calibration asks one question per confidence band: **when
the system said this confident, how often was it right?**

## 2. Confidence bands (the only bands the solver may claim)

| Band | Meaning the user should be able to rely on |
|---|---|
| high | "Act on this." The evidence closes the case. |
| medium | "A strong lead." Worth checking, not worth acting on alone. |
| low | "A guess / a lead." Do not act on this. |

The solver's confidence is a claim about the *output*, and it is
scored against the *outcome* of that output:

* For a `pinpoint` output: correct = coordinates within 200 m of
  truth (Tier A), or inside the truth corridor where only a corridor
  is known (recorded, never counted as a 200 m pinpoint).
* For a `lead` output: correct = the truth is in the ranked top 5
  and no pinpoint was claimed (Tier B).
* For a `refusal` output: correct = the photo is Tier C (or Tier B
  with no separator in frame) and the refusal lists the missing
  evidence.

## 3. How to compute (per scored run)

For each band, over all scored photos whose solver output claimed
that band:

```
accuracy(band) = correct outputs in band / all outputs in band
n(band)        = all outputs in band
```

Report as a table, one row per band, plus an overall row. Also
report the same table split by tier (A / B / C), because a system
can look calibrated overall while being badly wrong on one tier.

## 4. Targets (from the plan)

| Gate | high | medium | low |
|---|---|---|---|
| Gate C (Set A) | claimed pinpoints ≥ 90% correct overall | — | — |
| Level 8 (Set B) | high-confidence claims ≥ 90% correct | — | — |
| Level 10 (Set C) | high-confidence claims ≥ 95% correct | medium claims ≥ 80% correct | low claims reported, never acted on |

Calibration tolerance (roadmap L8): reported confidence must be
within ±10 points of measured accuracy in each band. A band that
claims "high" and measures 60% is a calibration failure even if
overall accuracy looks fine.

## 5. Minimum sample rule (do not report a rate from nothing)

* A band with fewer than 5 scored outputs is reported as
  "insufficient data (n < 5) — no rate reported", not as 0% or 100%.
* A tier split with fewer than 5 scored outputs is reported the
  same way.
* Set A at full size (30 photos) is the smallest set on which a
  per-band rate is meaningful at all. With the current 3 seeded
  photos, **no calibration rate can be reported** — see REPORT.md.

## 6. What counts as a calibration failure

* High-confidence pinpoint that is wrong (> 200 m, or wrong place).
* Medium-confidence pinpoint claimed as if it were a proof.
* Low-confidence output presented in the UI as a location (a lead
  shown with a pin is a pinpoint, whatever the label says).
* Any band whose measured accuracy is more than 10 points below
  the confidence the band implies (high ≈ ≥90%, medium ≈ 50–80%,
  low ≈ <50%).

Each calibration failure is also logged in the failure taxonomy:
a wrong high-confidence pinpoint is class OC (overclaim); a
systematically overconfident band is class SO (stereotype overfit)
if a false rule drives it, or MF (model failure) if the model
supplies the confidence.
