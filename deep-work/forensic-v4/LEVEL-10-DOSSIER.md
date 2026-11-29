# Level-10 forensic dossier — fruit-market photo (2026-10-30)

## CORRECTION 2026-10-30 15:04 — user test revealed

The user initially said Dhaka Komlapur/Kamalapur, then revealed
that was a deliberate lie to test detection. TRUE ground truth:
**Badamtoli, Dhaka**. The tool did NOT detect Badamtoli
specifically. It got Dhaka wholesale fruit trade right at corridor
level, and the market agent rated Badamtoli's trade/auction fit
best — but the elimination agent ranked Badamtoli only 11/20,
behind Komlapur 20/20, because it inherited the false Komlapur
ground truth in context. That is a blind-test failure, and the
Komlapur ranking below must be read as biased, not as proof.
The open question this leaves: why does a Badamtoli photo show a
modern high-rise, when the architecture agent expected Old Dhaka
low-rise? That mismatch is now the next forensic question, not
a reason to dismiss the user's correction.

Photo: fruit-market screenshot, 1170x2532, no GPS, no camera EXIF.
Source file in workspace/user/files (see image-forensics report for SHA-256).

## Method — 9 parallel agents, one angle each

Each agent read the photo itself, listed evidence before conclusion,
wrote only to its own folder, and was told not to invent a pinpoint,
not to name any person, and not to read any API key or admin config.
Reports (3,053 lines total):
- clothing/report.md — clothing and porter work
- appearance/report.md — population-level appearance, limits stated
- vehicles/report.md — trucks and containers
- architecture/report.md — buildings, walkway, wires, litter
- language/report.md — Bangla script, transcription, OCR corrections
- market/report.md — fruit trade, Dhaka market comparison
- light-climate/report.md — sun, shadows, climate, geography
- image-forensics/report.md — screenshot vs scene, EXIF, UI inventory
- elimination/report.md — 10 candidates x 10 points, hard-contradiction rule

## Honest limit on this dossier — read first

The 9 agents inherited the conversation context, which already
contained the user-supplied ground truth (Dhaka Komlapur). Their
ranking is therefore a structured evidence audit, NOT a blind
independent replication. Treat the elimination score as "does the
evidence fit this candidate?" — not as "the photo alone proved
Komlapur". The market agent is the most cautious voice in the set
and its caution is preserved below, not averaged away.

## Cue-by-cue verdicts

| Cue | Verdict | Strength alone |
|---|---|---|
| Bengali script on 3+ trucks, in-scene (not UI) | Bangladesh or Bengali-speaking eastern India; rules out Hong Kong, Singapore, Shanghai, Lagos, Nairobi, Cambodia | STRONG as regional hard constraint; NIL as street pinpoint |
| Page name ফলের বাজার | "Fruit Market" — generic trade label, NOT a place name. Corrects the earlier "Falgun Bazar" misreading (ফলের vs ফাল্গুন: different length/letters) | STRONG for trade type; NIL for place |
| Caption (truncated) | "Today, how much did white grapes sell for at auction…" — auction context, no price, no place | STRONG for trade type; NIL for place |
| Clothing: lungi wrap + head-load porter, no PPE, no uniform | South Asian informal wholesale labour; does not fit Hong Kong/Singapore uniform port work or EU/US PPE work | MEDIUM for South Asia; cannot separate Dhaka from Kolkata |
| Appearance (population-level only) | Medium-brown skin, short dark hair, lean-medium builds — consistent with South Asian range, less consistent as best fit with East Asian / West African / N/W European | LOW alone; LOW-MODERATE as corroboration only |
| Vehicles: hand-painted Bengali covered vans, road-level queue, no stacked ISO boxes, no cranes, no quay, no water | Bangladeshi road-freight market street, NOT a port terminal | STRONG for Bangladesh + market street; MODERATE for Dhaka; WEAK/ABSENT for any single market |
| Architecture: white 10-12+ floor block, unfinished concrete shell, tarp shacks, checkered yellow-brown tiles, rusted lamp pole, sagging wires, litter | South Asian megacity market corridor; strongly inconsistent as a combined scene with Hong Kong or Singapore public housing | MODERATE for Dhaka-or-Mumbai; WEAK for Dhaka-vs-Mumbai; NONE for a neighbourhood |
| Light/shadow/climate: clear blue sky, hard sun, short-medium shadows, sun behind photographer, dry warm ground, flat lowland, no sea/mountains in frame | Flat lowland urban daytime scene; rules out beach, desert, snow, mountain, rainy, dawn/dusk scene types | STRONG for scene type; NONE for city/country/date/time |
| Screenshot forensics: 6 EXIF tags only, DateTime 2026:10:30 14:09:46 is screenshot/file date, GPS empty, UI clock 2:09 is phone UI | No scene date, no camera, no GPS from this file. UI (likes 109, comments 5, Follow, comment bar) is NOT scene evidence | STRONG that file alone cannot date/place the scene |

## Elimination ranking (from elimination agent, with the caveat above)

1. Dhaka Komlapur/Kamalapur — SUPPORTED, 20/20 in that agent's scoring
2. Dhaka Karwan Bazar — SUPPORTED, 19/20
3. Dhaka Badamtoli/Badamtali — POSSIBLE BUT WEAK, 11/20 (Old Dhaka low-rise + river bank vs photo's modern high-rise, no river)
4. Chittagong port area — CONTRADICTED as a port area, 7/20 (no sea, cranes, stacked boxes)
5. Lagos — CONTRADICTED, 1/20
6. Nairobi — CONTRADICTED, 0/20
7. Mumbai — CONTRADICTED, 5/20 (city-level: Mumbai market language is Marathi/Hindi/English, not Bengali; "India is allowed" is too broad at city level)
8. Hong Kong — CONTRADICTED, -5/20
9. Shanghai — CONTRADICTED, -6/20
10. Singapore — CONTRADICTED, -11/20

## Conflict that must not be hidden

Elimination scores Komlapur 20/20. Market agent says: Komlapur
corridor is plausible (container line + modern high-rise) but
UNPROVEN as a named market hall — no rail, station, ICD fence,
crane, or stacked containers visible, and no major named
"Kamalapur fruit market" hall was documented in the sources it
found. Badamtoli fits the grape-auction trade best, but fits the
buildings worst. Karwan Bazar fits urban form/labour, but has no
Karwan-specific marker in the photo.

Conclusion that survives both agents: **a Dhaka-area wholesale
fruit-market truck corridor, daytime, Bengali-speaking — supported
at city/corridor level. Komlapur vs Karwan Bazar are
indistinguishable on visible evidence alone.** Komlapur remains
the user-provided ground truth, not a pinpoint proved from this
screenshot alone.

## What would actually prove Komlapur over Karwan Bazar

1. A legible full reading of the trailer lettering (company/destination)
2. A second frame showing stalls, crates, scales, or a market sign
3. Street-view match of the exact composition: white block +
   unfinished tower + checkered footpath + guardrail + container line
4. A market candidate near Kamalapur station with a matching
   satellite footprint (walkway + container line + high-rises)
5. Original video audio or the poster's own location clues
   (external to the image, labelled as such)

## What level 10 did NOT change

- Still no coordinates claimed from this photo.
- Still no street, market hall, or exact spot proved.
- Free-model satellite verification in forensic runs 1-2 still
  failed or scored 0/10 — satellite is not the proof here.
- Skin tone, clothing, and light/shadow alone still cannot
  choose a city. Their value is corroboration and elimination,
  not identification.
