# Level 10 brainstorm — Computer vision and image evidence

Scope: brainstorming only. No product code built here.
Photo in question: the Badamtoli fruit-market screenshot, 1170×2532
JPEG, a phone screenshot of a social video/post, not a camera
original. No GPS, no camera EXIF, no legible place sign in the
single frame. The current system is at level 2 because it mostly
does one thing — a free vision model looks at the whole frame and
guesses a place name — and then tries to verify that guess with
satellite patches that cannot see what the ground photo shows.

Core claim of this report: level 10 does not come from a better
guess. It comes from turning the image itself into measurements,
then matching those measurements against an independent database
(street view, a map, a company register, a road project) that the
model did not generate. Every technique below is judged on that
test: does it produce a checkable measurement, or just a more
confident sentence?

## 0. What this photo actually wastes today

The single frame already contains at least six independent
fingerprint layers, and the current pipeline uses roughly one
and a half of them (script presence, containers, high-rise):

1. Painted text on at least three trucks — company, slogan,
   possibly destination or phone number — never read in full.
2. A building fingerprint: tall white block (10–12+ floors, open
   balconies, top cropped) + unfinished concrete shell behind it
   + lower grey blocks, in one skyline, from one viewpoint.
3. A ground fingerprint: checkered mustard-yellow / reddish-brown
   tiles, concrete guardrail profile, rusted lamp post with a
   curved arm, sagging wires, litter pattern.
4. A human-scale reference set: two porters, a head-carried box,
   a guardrail, a tile grid — all usable for size and distance
   estimation.
5. A light fingerprint: clear sky, hard shadows, shadow direction
   and length, photographer shadow, sun behind the photographer.
6. A video fingerprint, if the source video exists: other frames,
   camera motion, parallax, audio, and text that is illegible in
   this one frame but legible in another.

A free model throws most of this away because it is asked for a
place name, not for measurements. Level 10 is the opposite order:
measure first, name last, and only if the measurement matches.

## 1. Crop OCR of truck lettering — company / destination / phone

### What it is
Stop OCR-ing the whole screenshot. Cut the image into the
text-bearing regions, rectify perspective, enhance contrast, and
run Bangla-specific OCR on each crop separately, with a human-
readable crop shown alongside every reading.

Crops that matter, in priority order:
- Left blue container, upper large pale Bangla letters
  (oblique, faded, cut at frame edge — hardest, highest value).
- Left container tan/mustard band, smaller black Bangla text
  (medium confidence reading already suggested a "your market"
  slogan — that must be re-proved, not repeated).
- Centre blue/yellow/red unit, yellow Bangla on blue.
- Right blue unit, yellow Bangla, partly hidden by tarp.
- The carried box side, and any distant blue sign — currently
  illegible, listed as negative evidence until a better frame
  or crop proves otherwise.

### What it needs
- The original-resolution frame, not a downscaled chat copy.
  If the user only has the screenshot, that is the ceiling.
- Perspective rectification: the left container is seen at an
  angle, so its letters are compressed horizontally. A
  quadrilateral warp to a fronto-parallel view is a precondition
  for any OCR claim, not an optional polish.
- Bangla OCR ensemble, not one model: e.g. Tesseract with
  Bengali trained data, plus EasyOCR or PaddleOCR Bangla, plus
  a vision model asked only to transcribe the crop, never to
  guess a place. Agreement of two independent engines on a
  character sequence is evidence; a single engine's guess is not.
- A confusion table for Bangla: characters that blur into each
  other at screenshot compression (e.g. ং/গ/ঝ, short vs long
  vowel signs, ফলের vs ফাল্গুন — the exact error that turned a
  generic "Fruit Market" page name into a fake place name).
  Any reading that depends on one ambiguous stroke must be
  marked uncertain, not silently resolved.

### What it could prove
- A company name, a destination town, a phone number, or a
  market association name painted on a truck. Any one of those
  is a direct identifier: it can be searched in a business or
  transport register, and it either matches a Badamtoli-area
  operator or it does not. That is a level-10 style proof, not
  a similarity score.
- Even a partial reading narrows the search: a first word plus
  a phone prefix, or a district name, cuts the candidate list
  from "all Dhaka" to a handful of operators.

### What it cannot prove
- That the truck is at its home market. Trucks travel. A
  Chattogram-based truck at Badamtoli proves a route, not a
  photograph location, unless the truck is parked in a market
  queue with other corroborating evidence (walkway, stalls,
  auction context).
- A slogan ("your market") proves nothing about place. Only a
  proper name, a number, or a destination does, and only if
  the reading is independently confirmed.

### Concrete test
Test V-OCR-1: take the left-container crop, warp it to
fronto-parallel, run three independent Bangla OCR passes, and
report character-by-character agreement. Success = at least one
proper name or digit sequence agreed by two engines, with the
crop published alongside. Failure = all three disagree, or the
only agreed text is a slogan. Either outcome is reported; a
disagreement is not smoothed over by picking the prettiest
reading.

## 2. Super-resolution — useful servant, dangerous witness

### What it is
Upscaling (classical interpolation, or a learned model such as
a Real-ESRGAN-style super-resolver) applied to a crop before OCR
or before a human reads it.

### What it needs
- The same crop discipline as section 1. Super-resolving the
  whole screenshot wastes compute on UI and sky.
- A non-generative baseline first (bicubic / Lanczos) so any
  improvement from a learned model can be compared, not assumed.

### What it could prove
- Nothing by itself. Super-resolution does not create
  information; at best it makes existing information legible to
  an OCR engine or a human eye.

### What it cannot prove — and why it is dangerous
- A generative upscaler can invent Bangla strokes that look
  plausible and are wrong. That is the worst failure mode for
  this project: a hallucinated letter turns into a hallucinated
  company name, which turns into a hallucinated pinpoint, with
  a crisp-looking crop as false evidence.
- Rule for level 10: an upscaled crop is never evidence on its
  own. It is a reading aid. A reading counts only if it is also
  visible, however faintly, in the original pixels, or if two
  independent upscalers agree on the same strokes.

### Concrete test
Test V-SR-1: run the same left-container crop through (a)
original, (b) bicubic 3×, (c) learned super-resolution 3×, and
OCR all three. Success = the learned version recovers a reading
that is also faintly present in (a) on close inspection.
Failure = the learned version invents strokes absent from (a).
Publish all three crops side by side so the user can see the
difference, not just the winning reading.

## 3. Multi-frame analysis — if the source was a video, this is the biggest unlock

### What it is
The screenshot is one frame of a social video. The video, if
recoverable (original post link, downloaded video file, or a
screen recording), contains dozens to hundreds of frames, plus
audio, plus camera motion.

### What it needs
- The original post or video file, supplied by the user or
  found by reverse search. This cannot be invented from the
  screenshot alone. If the user cannot supply it, this technique
  scores zero for this photo, and that must be said, not worked
  around.
- Frame extraction at intervals, plus motion-based frame
  selection: keep frames where the camera moves, not duplicates.
- Audio transcription and dialect listening, kept separate
  from image evidence (see section 9).

### What it could prove
- Text that is illegible in this frame but legible in another:
  a truck side passing the camera, a sign entering frame, a
  board revealed when a person moves. Frame-to-frame voting
  (the same word read in three frames) is far stronger than a
  single-frame reading.
- Parallax and depth: as the camera moves, near objects
  (guardrail, tiles) move faster than far objects (tower,
  unfinished shell). That gives a scene layout — distances and
  ordering — that a single frame can only guess.
- A panorama by stitching: the walkway, the container line,
  and the tower together, wider than any one frame, which is
  exactly what a street-view match needs (section 4).
- Audio: auctioneer calls, Bangla dialect and vocabulary,
  market announcements, vehicle horns, background calls to
  prayer or traffic patterns. Audio does not pinpoint a street,
  but it can corroborate a market type and a region, and it can
  contradict a foreign hypothesis outright.

### What it cannot prove
- That the video was filmed where it was posted. A repost,
  a compilation, or a video filmed elsewhere and captioned
  later would still show the true filming location in the
  frames, but the post's location tag, if any, is not evidence
  for the filming location. Frames prove the filmed scene;
  metadata proves the post. Keep those apart.

### Concrete test
Test V-VID-1: obtain the source video, extract one frame per
second, run crop OCR on the truck lettering across all frames,
and report the best frame for each text region plus a
frame-vote (how many frames agree). Success = a proper name or
number that is illegible in the screenshot frame but agreed in
two or more video frames. Failure = no new legible text, in
which case the video adds only panorama and audio value.

## 4. Skyline / building fingerprint matching — the pinpoint technique

### What it is
Treat the white block + unfinished shell + lower blocks, seen
from this exact viewpoint, as a fingerprint, and search for that
fingerprint in street-level imagery of the candidate corridor
(Sadarghat to Babubazar Bridge, and the competing corridors
Karwan Bazar and Kamalapur), rather than asking a model to
name the city.

### What it needs
- A viewpoint-cleaned crop: UI removed, trucks and people
  masked out or noted as occlusions, skyline edges extracted
  (building outlines, window grid rhythm, balcony pattern,
  the unfinished shell's unglazed openings).
- A candidate image database: Google Street View panoramas,
  Mapillary / KartaView community photos, and user-supplied
  photos of the corridor, all along the same road. This is the
  hard dependency: if a corridor has no street-level coverage,
  this technique cannot be run for it, and that coverage gap
  must be reported per candidate, not hidden by falling back
  to a model guess.
- A matching method in two stages: (a) coarse — building
  height, width, colour, and relative position of the two main
  blocks; (b) fine — window/balcony rhythm, the unfinished
  shell's opening pattern, and the angle between the two blocks
  from the camera position. A match must pass both stages.
- A human check on any algorithmic match: show the candidate
  street-view frame and the photo frame side by side, with the
  same buildings outlined, and let a human confirm or reject.

### What it could prove
- A pinpoint, or a very short candidate list: the combination
  of a specific white tower, a specific unfinished shell, and
  their relative angle from a footpath viewpoint is unlikely
  to repeat exactly in two different markets. If it matches
  one corridor viewpoint and no other, that is level-10
  evidence.
- A falsification: if the Sadarghat–Babubazar corridor has
  complete street-view coverage and no viewpoint in it matches
  the skyline, Badamtoli becomes weaker, not stronger, and the
  report must say so.

### What it cannot prove
- A match from a single building alone. White apartment blocks
  are common in Dhaka. The fingerprint is the combination and
  the viewpoint, not any one tower.
- Anything if the tower has been completed, repainted, or
  demolished since the photo was taken, or if street view is
  years out of date. Date mismatch is a real failure mode and
  must be checked: street-view capture date vs photo era.

### Concrete test
Test V-SKY-1: manually walk the Sadarghat–Babubazar corridor in
street view (or Mapillary), collect every viewpoint where a
tall white block and an unfinished concrete shell appear
together, and score each against the photo's skyline on the
coarse + fine criteria above. Success = one viewpoint matches
on both stages and no other corridor viewpoint does.
Failure = zero matches, or matches in two corridors — both
outcomes are reported, and a zero-match outcome downgrades,
not upgrades, the leading hypothesis.

## 5. Photogrammetry and scale — turning the frame into measurements

### What it is
Use known-size references in the frame to estimate real-world
sizes and distances, then compare those numbers to candidate
sites measured on a map or in street view.

References available in this frame:
- Tile grid: if the tile size is a standard Dhaka footpath tile
  (measure it at a known site, or read it from a road-project
  specification), the number of tiles across the walkway gives
  walkway width.
- Guardrail: standard height and segment length, if the
  municipal specification can be found.
- Container / covered van: standard body height (around 2.6 m
  for a road freight body) gives a scale bar for the tower
  behind it.
- Porter height: roughly 1.6–1.8 m, with wide error bars —
  useful only as a coarse scale, never as a precise measurement.
- Vanishing points: the walkway edges, the guardrail line, and
  the building edges converge to vanishing points that reveal
  camera heading and focal length, which in turn constrain the
  viewpoint geometry.

### What it needs
- At least one reference size confirmed independently (tile
  size from a site visit or specification, not assumed from
  the photo).
- A candidate site measurement to compare against: walkway
  width, guardrail-to-building distance, tower height, all
  measured from satellite, street view, or OSM building
  footprints with heights where available.

### What it could prove
- A falsification: if the photo's walkway is, say, 4–5 m wide
  and a candidate corridor's walkway is 2 m or 8 m, that
  candidate is weakened, regardless of how similar the buildings
  look.
- A corroboration: if walkway width, guardrail position, and
  tower height all match one corridor within measurement error,
  and no other corridor matches all three, that is supporting
  evidence for a pinpoint, in combination with section 4.

### What it cannot prove
- A pinpoint alone. Measurements have error bars, and many
  Dhaka roads share standard tile and guardrail dimensions.
  Photogrammetry narrows and falsifies; it rarely identifies
  by itself.

### Concrete test
Test V-PHO-1: estimate walkway width from the tile grid using
two independent tile-size assumptions, and compare to walkway
widths measured in street view for the Badamtoli corridor, the
Karwan Bazar corridor, and the Kamalapur corridor. Success =
one corridor matches within error and the others do not.
Failure = all three match within error — in which case this
technique is reported as non-discriminating for this photo,
not as supporting evidence.

## 6. Tile / guardrail / lamp-post fingerprint — the municipal project clue

### What it is
The checkered tile pattern, the concrete guardrail profile, and
the lamp-post arm shape may not be generic. They may belong to
a specific road or footpath project, a specific contractor, or
a specific ward's standard, installed along one stretch of road
at one time.

### What it needs
- Close crops of each element, with dimensions and colours
  recorded, not just described ("mustard-yellow / reddish-
  brown checkered tiles, textured anti-slip surface").
- Comparison photos of the same elements at known sites:
  Sadarghat–Babubazar road, Karwan Bazar roads, Kamalapur
  roads, and other Dhaka footpaths. This is a field or
  street-view collection task, not a model task.
- Caution: many Dhaka footpaths were renovated to similar
  standards, so a match may narrow to "a renovated Dhaka
  footpath", not to one market.

### What it could prove
- A corridor-level narrowing: if this exact tile + guardrail +
  lamp combination occurs only along the Sadarghat–Babubazar
  stretch in the comparison set, that is strong corridor
  evidence, even without a building match.
- A date bracket: if the tile pattern was installed in a
  known year, the photo cannot predate that installation.

### What it cannot prove
- A market name by itself. A road project runs past many
  places; the fingerprint locates a road, and the market
  must be located by the other fingerprints (buildings,
  trade, text) on that road.

### Concrete test
Test V-MUN-1: collect the same three elements (tile, guardrail,
lamp) from street view at five known points on each of the
three candidate corridors, and score exact vs similar vs
different. Success = one corridor matches all three exactly
and the others do not. Failure = all corridors share the same
standard — in which case this technique is retired for this
photo, not kept as vague support.

## 7. Shadow / sun geometry — a falsifier, not a locator

### What it is
From shadow direction and length, plus a known date, time, and
camera heading, compute the sun's position and check whether
it is consistent with a candidate location. Conversely, from
an observed shadow ratio and a known heading, constrain the
possible date/time/latitude combinations.

### What it needs — and why this photo is hard
- A scene date and a scene time. This photo does NOT have
  them. The screenshot EXIF date (2026-10-30 14:09) is the
  screenshot date. The UI clock (2:09) is the phone's clock
  at screenshot time. Neither is the filming time. Using
  either for a sun calculation would be a category error, and
  any level-10 pipeline must refuse to do it.
- A camera heading, from vanishing points or from a street-
  view match (section 4). Without heading, shadow direction
  gives only a relative direction ("sun behind photographer"),
  not a compass bearing.
- A post date as a weak proxy: if the original post date is
  known, and the video was posted the same day it was filmed
  (unproven, must be stated as an assumption), then the sun
  geometry can be checked against that date, not used to
  derive a location from nothing.

### What it could prove
- A falsification: for a given candidate and a given assumed
  date/time/heading, the predicted shadow direction either
  matches the photo or it does not. A mismatch kills that
  candidate-date combination.
- A consistency check: if Badamtoli's road runs in a known
  direction, and the photographer stood on a known side of
  the road, the observed shadow direction should be consistent
  with a morning auction (around 6:30 a.m. to noon, the
  documented Badamtoli auction window) — but only if the
  filming time is independently known or assumed explicitly.

### What it cannot prove
- A city, a latitude, or a date from shadows alone. Many
  latitude/date/time combinations produce the same shadow
  angle, and this frame has no measurable shadow ratio of
  publication quality (no flat ground reference of known
  height in clean shadow, perspective distortion, screenshot
  compression).
- Anything at all if the date/time/heading are guessed. A sun
  calculation with guessed inputs is a guess with trigonometry
  on top, not evidence.

### Concrete test
Test V-SUN-1: IF the original post date and a camera heading
from a street-view match become available, compute predicted
shadow direction for Badamtoli, Karwan Bazar, and Kamalapur at
the auction-window times on that date, and compare to the
observed shadow direction (men's shadows to image-left,
photographer shadow forward). Success = one candidate matches
and the others do not, under the stated assumptions.
Failure / refusal = no post date and no heading, in which case
the test is recorded as "not runnable for this photo", not
fudged with the screenshot time.

## 8. Colour / material matching to satellite — the weakest visual link

### What it is
Comparing colours and materials in the ground photo (container
blue, tile yellow/brown, tower white, tarp grey) to satellite
imagery of a candidate site.

### What it needs
- A satellite patch at the highest available resolution, with
  a known capture date, and an understanding of what satellite
  can and cannot see: roofs, road surfaces, container tops,
  and large colour blocks — not facades, balconies, tiles at
  footpath scale, or truck side lettering.

### What it could prove
- Very little on its own. A satellite patch can confirm that a
  candidate site has a wide road, a container line, and a tall
  building in roughly the right arrangement. It can falsify a
  candidate that has no such arrangement (no road, no tall
  building, a river where the photo has a road).
- A layout match: the relative positions of road, walkway,
  building line, and container queue, seen from above, matching
  the ground photo's layout after perspective is accounted for.
  That is a supporting check, not a confirmation.

### What it cannot prove
- A facade colour, a tile pattern, a balcony pattern, or a
  truck lettering match. Satellite does not see those. Any
  satellite "score" that claims to verify them is measuring
  something else (usually generic urban texture) and must not
  be presented as verifying the ground photo.
- A pinpoint from colour alone. Blue containers and white
  towers are everywhere in Dhaka.

### Concrete test
Test V-SAT-1: for each candidate corridor, produce a satellite
layout sketch (road width, building line offset, container
queue position) and score it against the ground photo's layout
on those three layout points only, ignoring colour and facade.
Success = one candidate matches all three layout points and
the others fail at least one. Failure = all match on layout —
in which case satellite is reported as non-discriminating
here, and no satellite score is quoted as evidence.

## 9. Audio and reverse search — image-adjacent, not image-only, but level-10 relevant

### What it is
Two techniques that do not analyse pixels, but that the image
pipeline currently ignores and that can break a tie between
Dhaka candidates:
- Reverse image / video search: the same frame or video may
  exist elsewhere with a location tag, a comment thread naming
  the market, or a poster whose other posts are geotagged.
  A match must be verified as the same video, not a similar
  market scene.
- Audio: auctioneer dialect, market announcements, and
  background sounds from the source video (section 3).

### What they could prove
- A direct lead: a comment naming Badamtoli, a poster location,
  or a second post from the same account at the same market.
  Leads are not proofs, but they can direct the street-view
  search (section 4) to the right corridor first, which is
  where the proof is then earned.
- A contradiction: if the audio is in a dialect or language
  inconsistent with Dhaka, or if reverse search finds the same
  video posted as a different market, the leading hypothesis
  must be re-examined.

### What they cannot prove
- A location from a post tag alone. Tags are user-entered,
  reposts inherit tags, and a poster can tag a market they
  visited, a market they source from, or a market they wish
  to promote. Tag = lead, street-view match = proof.

### Concrete test
Test V-REV-1: reverse-search the screenshot frame and, if the
video is obtained, its first distinctive frame, and record
every match with its source, date, and claimed location, plus
a same-video vs similar-scene verdict for each. Success = a
match that is provably the same video and names a market.
Failure = no match, or only similar scenes — both reported.

## 10. Why free-model guessing alone will never reach level 10

This is not a complaint about one model. It is structural:

1. No grounding. A free vision model has no access to a
   street-view database, a company register, a road-project
   specification, or a satellite layout for the candidate it
   names. It generates a plausible place name from visual
   similarity, not from a database lookup. Similarity is not
   identification.
2. No measurement. It does not measure tile width, building
   height, shadow angle, or letter strokes, and it does not
   report error bars. A measurement can be checked; a sentence
   cannot, except by another sentence.
3. No stability. The same photo has produced Hong Kong,
   Singapore, Shanghai, Mumbai, Chittagong, and Dhaka across
   runs, and unstable JSON, empty content, and rate limits in
   between. A system whose answer changes with sampling
   temperature and server load cannot be level 10, however
   good any single answer looks.
4. No falsification. A model that is asked "where is this?"
   will answer something. A level-10 system must be able to
   answer "I cannot separate these three candidates from this
   image, and here is exactly what would separate them."
   That refusal, with a shopping list of missing evidence,
   is more valuable than a confident guess.
5. No provenance. A model cannot show its work in a checkable
   form: which pixels, which crop, which database row, which
   measurement. The techniques in sections 1–8 can, because
   each produces an artefact (a crop, a measurement, a
   side-by-side match) that a human can inspect and reject.

Free models still have a place at level 10, but only in
subordinate roles: transcribing a crop (with ensemble voting),
describing a scene for a human to check, and generating
candidate lists to be tested — never as the decider, and
never as the verifier of their own guess.

## 11. Ranking by discriminating power per effort

Effort: Low = testable today with existing tools and the
screenshot alone. Medium = needs a dataset, an API, or a
user-supplied original. High = needs a custom pipeline or a
field/street-view collection effort.

| Rank | Technique | Discriminating power | Effort | Why this rank |
|---|---|---|---|---|
| 1 | Crop OCR + Bangla ensemble (section 1) | Highest single-step: a company / destination / phone is a direct identifier | Low–Medium | Needs only crops, rectification, and existing OCR; testable today; failure is visible (disagreement) rather than hidden |
| 2 | Multi-frame video recovery (section 3) | Highest overall, if obtainable: unlocks OCR, panorama, parallax, audio | Medium, but zero if video unavailable | One new data source multiplies every other technique; effort is in obtaining it, not in analysing it |
| 3 | Skyline / building fingerprint vs street view (section 4) | Highest for a pinpoint: combination + viewpoint rarely repeats | High | Needs street-view coverage and manual candidate walking; the only technique that can pinpoint a corridor viewpoint from buildings alone |
| 4 | Municipal fingerprint: tile + guardrail + lamp (section 6) | Medium–High for corridor narrowing | Medium | Needs comparison photos per corridor; may collapse to a generic Dhaka standard, in which case it is retired, not kept as support |
| 5 | Photogrammetry + scale (section 5) | Medium as falsifier / corroborator | Medium | Needs one confirmed reference size; rarely identifies alone, but kills wrong corridors cleanly |
| 6 | Shadow / sun geometry cross-check (section 7) | Medium as falsifier, only with date + heading | Medium–High, and currently not runnable | Powerful when inputs exist, useless and dangerous when they are guessed; must be refused without them |
| 7 | Satellite layout matching (section 8) | Low–Medium, layout only | Low | Cheap, already partially built, but satellite cannot see facades, tiles, or lettering; must be restricted to layout or it becomes false evidence |
| 8 | Super-resolution alone (section 2) | Low alone; Medium as OCR pre-step | Low | Cheap, but hallucinates Bangla strokes; only counts when the reading is also in the original pixels or agreed by two methods |
| 9 | Reverse search + audio (section 9) | Medium as lead generator, Low as proof | Low–Medium | Can direct the search to the right corridor, but a tag or a comment is not a proof; proof still comes from sections 1, 3, or 4 |
| — | Free-model place guessing (section 10) | None as proof, however confident it sounds | Low | No grounding, no measurement, no stability, no falsification, no provenance; subordinate roles only |

Reading the ranking: do 1 first, in parallel with trying to
obtain 2. If 2 succeeds, redo 1 on video frames. Then run 3
and 4 on the corridors that 1 and 2 point to, using 5 and 7
as falsifiers and 6 only when its inputs exist. Quote 8 only
as a reading aid, and 9 only as a lead. Never let a model guess
outrank a measurement.

## 12. What "level 10" would actually look like for this photo

Not a higher confidence number on the same guess. A dossier
that a sceptical reader can check, line by line:

- A crop of the truck lettering, rectified, with a company or
  destination reading agreed by two OCR engines, and the
  original pixels visible alongside the enhanced crop.
- A side-by-side street-view match: the photo's white block +
  unfinished shell + guardrail + tile walkway, outlined in
  both frames, from the same viewpoint, with a capture-date
  check.
- A layout check: walkway width and building-line offset
  measured in the photo and in the candidate corridor, within
  stated error bars.
- A trade check: the candidate market's documented pattern
  (fruit-specific, grape auction, trucks from Chattogram,
  auction window) matching the caption and the truck queue,
  with sources cited, not asserted.
- A falsification table: Karwan Bazar, Kamalapur, Shyambazar,
  Chittagong port, Mumbai, and the foreign candidates, each
  with at least one point on which they fail, not just a lower
  score.
- A missing-evidence list: whatever is still not proved
  (e.g. the exact stall, the exact filming date), stated
  plainly, with the test that would prove it.

If that dossier cannot be built from the screenshot alone,
level 10 for this photo requires the source video, a street-
view walk of the corridor, or a field photo of the same
viewpoint — and the honest level for the screenshot alone is
"top-2 corridor candidate, not a pinpoint", which is where
the blind re-test already landed (Karwan Bazar 18, Badamtoli
17, no clear winner). Level 10 is not a model upgrade. It is
that dossier, or an honest statement that it cannot yet be
built.
