# Level 10 brainstorm — Discriminating data sources
## Brainstorming only. No product code was built for this report.

## 0. The problem, stated precisely

### Where we are: level 2
For the Badamtoli fruit-market screenshot the honest current result is:

- Dhaka wholesale fruit-market truck corridor — supported.
- Top-2 candidate (Badamtoli / Karwan Bazar, 1 point apart in the blind
  elimination) — not a pinpoint.
- No coordinates, street, market hall, or exact spot proved.

### What level 10 must mean — a definition, or the word is meaningless
Level 10 is NOT "the model sounds more confident" and NOT "one more
agent agrees". Level 10 for a screenshot like this means ALL of:

1. **One candidate-specific marker** — something that exists at
   Badamtoli and does NOT exist, in that form, at Karwan Bazar,
   Komlapur/Kamalapur, or Shyambazar. Examples: the exact
   white-tower + unfinished-tower + checkered-walkway + guardrail
   composition in a street-level frame; a legible truck
   company/destination; a market sign; a river/bridge geometry
   that only fits one road.
2. **One independent corroboration** — a second source, different
   from the first, that points the same way (e.g. street-view
   composition AND market-atlas trade fit, or original-post
   metadata AND OSM road geometry).
3. **A margin** — the winner beats the runner-up on at least one
   hard point, not by 1 point on a 20-point soft score.
4. **Checkable evidence** — a link, a pano ID, an OSM node, a
   satellite tile, or a reference frame the user can open and
   verify, not a score hidden inside a model call.
5. **All other candidates ruled out on a hard point**, not just
   ranked lower.

If any of those five is missing, the honest label stays below 10,
however polished the report looks.

### The core insight: the photo itself has run out of markers
The blind evidence inventory is the key document here. What is
*not* visible in this frame is decisive:

- No fruit, crate, price board, scale, or auction crowd in the scene.
- No market gate, shop sign, street sign, building number, or flag.
- No vehicle cab, licence plate, container number, or shipping logo.
- No rail, station, ICD fence, crane, quay, sea, or river in frame.
- No unique landmark. The white tower is generic; the unfinished
  shell is generic; the tiled walkway is generic.

Everything visible — Bengali script, lungi, head-load porter, covered
vans, high-rise + shacks, clear tropical sun — is shared by every
Dhaka market corridor, and most of it by Mumbai too. Re-running the
same vision model harder, adding more agents to stare at the same
pixels, or scoring the same cues again cannot create a marker that
is not in the pixels. **Level 10 therefore has to come from outside
the photo: a reference dataset that supplies the missing marker,
and a match between the photo and that dataset.**

That is what this report ranks: external sources by whether they
can supply a candidate-specific marker, and how much effort each
one costs to prove on Badamtoli first.

---

## 1. Ranked sources — discriminating power per effort

Ranking rule: power = can it separate Badamtoli from Karwan Bazar
specifically (the hard pair, 1 point apart), not just Dhaka from
Hong Kong. Effort = access, cost, legal/terms friction, and work
to build a usable reference set. "Prove it first" means: test on
Badamtoli *before* wiring it into the product.

### Rank 1 — Google Street View / Barikoi Street360 composition match
**What it discriminates:** The single most discriminating thing
available for this photo. Not "is there a tower" — the *composition*:
white tower on the right, unfinished shell centre-background,
tarp-shack line on the right, concrete guardrail on the left,
checkered walkway running between them, lamp pole and sagging wires.
That exact spatial arrangement, seen from a pedestrian viewpoint
on one specific road, is a fingerprint. Karwan Bazar's grid, metro
station, and covered hall do not produce it; Kamalapur's rail yard
does not; Shyambazar's river warehouses do not.

**Why it is plausible for Dhaka:** Street View covers roads all
over Dhaka city, with a large expansion from November 2021 onwards,
and Bangladeshi company Barikoi offers Street360 for Dhaka as a
local alternative. The Badamtoli corridor itself is a main road —
the Sadarghat to Babubazar Bridge road — not a private yard, so
car-based coverage is plausible. That plausibility must still be
checked road by road (see test below); "Dhaka is covered" does not
mean "this walkway is covered".

**Cost / access:** Google Street View imagery is viewable free in
Maps; programmatic use goes through paid Google Maps APIs, needs an
API key and billing, and is governed by Google's terms — do NOT
scrape panoramas. Barikoi is a local commercial API; pricing and
terms need a direct check, no key is recorded here. For the
*proof test* below, manual pano links in a browser are enough and
cost nothing.

**Failure modes (all real, all must be handled):**
- Viewpoint mismatch: the photo is a pedestrian viewpoint between
  trucks. A car-mounted pano on the carriageway sees a different
  angle, and the walkway/guardrail may be out of frame or occluded
  by parked trucks.
- Time mismatch: trucks move, stalls change, buildings are finished.
  A 2022 pano may show the unfinished shell finished, or vice versa.
  Date of the pano must be recorded and shown to the user.
- Coverage gap: market-interior lanes, footpaths, and the exact
  truck-parking stretch may never have been driven. Then Street View
  can rule out a candidate ("this road's buildings do not match")
  but cannot confirm one, and that negative result must be reported
  as such, not silently dropped.
- Terms risk: embedding or redistributing Google panoramas in a
  product has licensing limits. The product should link out to the
  pano, not re-host it, unless the licence is checked.

**Concrete test to prove it on Badamtoli (do this first, by hand,
before any code):**
1. List the four candidate road segments: Badamtoli =
   Sadarghat–Babubazar Bridge road; Karwan Bazar = its main market
   road/grid; Kamalapur = ICD/station approach road; Shyambazar =
   its river road.
2. For each, open Street View / Street360 and find the closest pano
   to the market frontage. Record pano link + capture date.
3. Blind-score each pano against the photo's composition, without
   looking at the road name while scoring: tower position, unfinished
   shell, shack line, guardrail, walkway direction, lamp pole.
   Require at least 3 of 6 elements to match, in the same relative
   positions.
4. Pass condition: Badamtoli's pano matches ≥3 and beats every other
   candidate by ≥2 elements, OR the test is declared failed and
   Street View is demoted. A tie is a failure, not a win.
5. If it passes, the product version is: for each candidate, store
   3–5 reference pano links + dates, and show the best-matching pano
   side-by-side with the query photo in the report.

### Rank 2 — Curated Dhaka market atlas (trade-pattern database)
**What it discriminates:** Trade pattern is the only cue in this
photo that already separates the candidates, and it is currently
wasted because it lives in model memory, not in a checkable table.
Badamtoli: fruit-specific, grape/imported-fruit-specific, auction
from trucks, trucks from ~1 a.m. from Chattogram port and land
ports, auctions ~6:30 a.m. to noon, ~2 km of road, selling directly
from covered vans. Karwan Bazar: largest general wholesale market,
vegetables core, fruit section, 350–400 trucks a night, head-load
porters — but not a grape-auction market. Shyambazar: vegetables
and dry staples, river + truck, stall auctions. Kamalapur/Komlapur:
rail ICD (built 1987, ~32 acres, Chattogram–Kamalapur container
trains) — a freight/rail area, not a documented fruit-auction market.

**Cost / access:** Free to build from public reporting (newspapers,
market associations, government market lists). No API key. The cost
is human curation and maintenance: markets change, names have
multiple spellings (Badamtoli / Badamtali, Karwan / Kawran), and
sources conflict. Every atlas row needs a source link and a date.

**Failure modes:**
- Trade fit is necessary but not sufficient. A photo *of* a grape
  auction could still be filmed at Karwan Bazar's fruit section.
  Trade fit alone can never be the level-10 marker; it can only
  be the corroboration for a geographic marker (Rank 1, 3, or 4).
- The caption is post metadata, not scene evidence. If the video
  was reposted, the caption's market could be wrong. The atlas
  match must be labelled "post-layer trade fit", not "scene proof".
- Spelling and boundary drift: "Badamtoli" as a neighbourhood, a
  ghat, and a market are three different footprints. The atlas must
  store road segments, not just point names, or it will match
  everything in Old Dhaka.

**Concrete test to prove it on Badamtoli:**
1. Build a one-page table for the four candidates with exactly
   these columns: commodity specialty, auction form, auction hours,
   truck origin, truck count, road segment, river/rail adjacency,
   source link + date.
2. Score the photo's post-layer trade (grape auction, covered vans,
   porters) against the table blind — cover the market names while
   scoring.
3. Pass condition: Badamtoli wins on trade by a clear margin AND
   Kamalapur scores 0 on fruit auction (as the blind elimination
   already found). If the table cannot separate Badamtoli from
   Karwan Bazar on trade alone, say so and do not use it as a
   primary marker.

### Rank 3 — Mapillary / KartaView crowdsourced street-level imagery
**What it discriminates:** Same composition idea as Rank 1, but
from pedestrian/phone viewpoints — which is exactly what this
photo is. Mapillary has real Dhaka coverage: Dhaka Thrive collected
over 10,000 street-level images in Dhaka informal settlements in
2025, and a Dhaka study used ~14,000 Mapillary images from
2023–2025. That makes a pedestrian-view match plausible where a
car pano fails.

**Cost / access:** Mapillary API is free with an access token
(no key recorded here), imagery is CC BY-SA. KartaView is the
other crowdsourced option, also CC BY-SA. Cost is API plumbing and
coverage checking, not imagery licensing.

**Failure modes:**
- Coverage is patchy and opportunistic: Mirpur and Ashulia are well
  covered by mapping drives; the Sadarghat–Babubazar market road
  may have few or no sequences, and sequences that exist may be
  from a different year or a different stretch of the same road.
- Quality varies: phone images, motion blur, night images, wrong
  GPS. Every candidate frame needs a GPS accuracy check and a
  manual sanity look before it enters the reference set.
- Same time-mismatch problem as Street View, plus contributor
  bias: mappers photograph what is mappable, not necessarily the
  truck-parking stretch at auction hour.

**Concrete test to prove it on Badamtoli:**
1. Query the Mapillary API by bounding box for each of the four
   candidate corridors (100 m buffer around the market road).
   Record: image count, date range, and whether any image is within
   50 m of the market frontage.
2. Pass condition: Badamtoli's bbox returns ≥5 usable daytime
   images showing the road + buildings, and at least one shows a
   composition element from the query photo (tower, guardrail,
   walkway). If all four bboxes return near-zero, Mapillary is
   demoted for Dhaka markets and the effort stops there.
3. If it passes, the product version is a reference-frame library
   (see Rank 6) sourced from Mapillary first, Street View second.

### Rank 4 — OpenStreetMap geometry fingerprint (roads, footprints, water, rail)
**What it discriminates:** Not "is there a marketplace node" —
that is already in the product and only gives a point. A *fingerprint*
is the shape of the place:
- Badamtoli: a ~2 km linear market road running roughly parallel
  to the Buriganga, Sadarghat at one end, Babubazar Bridge at the
  other, warehouses on one side, river on the other, trucks parked
  along the road.
- Karwan Bazar: inland grid, metro station (MRT Line 6, opened
  31 Dec 2023) and large covered market hall, no river adjacency.
- Kamalapur: rail sidings, ICD rectangles, station building —
  a rail fingerprint nothing else in the set has.
- Shyambazar: river-adjacent but a different road angle and
  warehouse pattern, and a vegetable/dry-goods market, not a
  fruit-auction road.

From the query photo, the usable geometric cues are narrow but
real: flat ground, a straight walkway/road corridor, no river
visible (so the camera is NOT looking at the river — it is looking
along the road or inland), a guardrail separating footpath from
vehicle lane, and a tall building close to the road. A fingerprint
match would ask: at which candidate does a road segment have this
orientation, this distance to the river, this building setback,
and this walkway width?

**Cost / access:** Free. OSM data via Overpass (already wired in
the MVP, via the egress proxy on this VM) and Nominatim. Building
footprints: OSM itself (a Dhaka building import covered Old Dhaka
wards 67–69, with floor counts for ~12,000 buildings), plus open
building-footprint datasets — e.g. the Radiant Earth / RAMP Dhaka
dataset with 189,057 buildings at 30 cm Maxar imagery, and
Microsoft/Google Open Buildings. No key for OSM; footprint datasets
are downloads, not live APIs.

**Failure modes:**
- OSM building heights are incomplete in Dhaka; many footprints
  have no height, so "tall white tower" cannot be matched by height
  alone. Footprint *shape and position* must carry the match.
- Informal stalls, guardrails, and tiled walkways are almost never
  mapped. The fingerprint can only use roads, buildings, water,
  and rail — so it is a coarse filter, not a fine match.
- Old Dhaka is extremely dense (one study: 77% building blocks,
  23% open space). In that density, many road segments look alike
  in footprint data alone. A fingerprint match without a street-level
  image (Rank 1/3) will over-match.

**Concrete test to prove it on Badamtoli:**
1. For each candidate, extract from OSM: road segment geometry,
   distance to nearest river centreline, distance to nearest rail
   siding, building footprint density within 100 m, and the
   marketplace node location.
2. Define the query's geometric constraints in advance: road
   corridor, river NOT visible in frame (so camera axis is not
   river-facing), tall building within ~50 m of the road.
3. Pass condition: Badamtoli is the only candidate satisfying all
   constraints, OR the fingerprint is declared a filter only and
   never used as a primary marker. If two or more candidates pass,
   it stays a filter.

### Rank 5 — Original post metadata and same-account video history
**What it discriminates:** Everything the single frame cannot.
The account is generic ("Fruit Market"), but the *account's other
videos* may show: the same truck line from another angle, a river
or bridge view, a market sign, a warehouse name, audio naming the
market, comments from viewers naming the place, or a location tag.
One such frame from the same shoot is worth more than any model
score on the single frame, because it is the same shoot, not a
similar place.

**Cost / access:** Free to check manually if the user supplies the
original post link; programmatic access is heavily restricted by
platform (no stable public API for this, and scraping is against
most platforms' terms). This source therefore works as a
*user-assisted* step — "paste the original post link and we will
check its other videos" — not as an automatic pipeline step.

**Failure modes (and ethical lines):**
- Repost: the account that posted the screenshot may not be the
  filmer. Its other videos may be from other markets. Every
  same-account frame must be treated as a lead, not proof, until
  it shares a verifiable element with the query frame (same truck
  paint, same tower, same walkway).
- Privacy: do NOT identify the filmer, the people in the video,
  or any private account. Use only public post metadata the user
  provides, and only for location. No facial recognition, no
  person identification, no doxxing.
- Availability: the original post may be deleted, private, or
  geo-tagged nowhere. Then this source contributes zero, and the
  report must say so.

**Concrete test to prove it on Badamtoli:**
1. With the user's original post link (only if they choose to
   supply it), list the account's other public videos from the
   same period. Record for each: does it show a sign, river,
   bridge, warehouse name, or the same tower/walkway?
2. Pass condition: at least one same-account frame shares ≥2
   verifiable elements with the query frame AND names or shows
   Badamtoli (or a Badamtoli-specific landmark). Otherwise this
   source is recorded as "checked, no corroboration" — not as
   a failure of the photo, but as an absent source.

### Rank 6 — Visual-embedding reference library (the scalable version of Ranks 1 + 3)
**What it discriminates:** Once Ranks 1 and 3 prove that reference
frames exist for the four candidates, this is how the match scales
beyond one photo. Build a small, curated reference library:
for each candidate corridor, 10–30 reference frames (Street View
pano crops + Mapillary frames, with licence respected — link, do
not re-host Google frames), each labelled only with its corridor
and date. Embed query and references with a general visual
embedding (CLIP/DINO-style, run locally or via a hosted model),
and rank by similarity. The query photo's scene (cropped to remove
screenshot UI first — UI is a poison for embeddings) is matched
against the library, not against the whole internet.

**Cost / access:** Medium. Embedding models are available open
weight; the cost is curation, not compute. The library for four
Dhaka markets is a day's work, not a research project. For the
whole of Bangladesh it becomes a real dataset project — do NOT
start there.

**Failure modes:**
- Viewpoint and transient-object dominance: embeddings love trucks
  and sky and will match "any truck line" over "this road". The
  library must be scored on *layout* elements, not raw similarity:
  require the top match to also pass the Rank 1 composition check
  (tower, guardrail, walkway) by human or VLM review.
- Date drift: a reference from 2022 and a query from 2026 may
  legitimately differ (shell finished, stalls moved). Similarity
  thresholds must be calibrated on known pairs, not guessed.
- Overfitting to the test photo: if the library is built *from*
  Badamtoli frames chosen because they look like the query, the
  test is circular. The library must be built from corridor
  coverage (all frames on the road), not from cherry-picked
  lookalikes, and the scorer must be blind to corridor labels
  while scoring.

**Concrete test to prove it on Badamtoli:**
1. Build the 4-corridor library from corridor coverage only
   (all usable frames on each road segment, no cherry-picking).
2. Run the query (scene-cropped, UI removed) against it blind.
3. Pass condition: Badamtoli frames rank top AND the top frame
   passes the Rank 1 composition check (≥3 of 6 elements), AND
   the margin over the second corridor is visible in the score
   distribution, not a single lucky frame. Otherwise the embedding
   step is a ranking aid only, never a pinpoint.

### Rank 7 — Satellite layout matching (top-down fingerprint)
**What it discriminates:** The road/river/rail geometry from
above, at a scale the photo cannot show. Badamtoli's road runs
along the Buriganga for ~2 km; Karwan Bazar is inland with a metro
line; Kamalapur has rail sidings and ICD rectangles; Shyambazar
sits at a different river bend. A satellite tile can confirm
"this corridor is river-parallel and 2 km long" and can reject
"this is an inland grid" — but it cannot see walkway tiles,
guardrails, or facades, which is why the MVP's satellite scoring
already failed (0/10, JSON failures) when asked to do the opposite
job: judging a ground photo from a top-down tile.

**Cost / access:** Free to low. Esri tiles (already used in the
MVP), Sentinel (free, 10 m — too coarse for a walkway, fine for a
road/river pattern), Maxar/Google high-resolution tiles (licensed,
costly at scale). No key for Esri/Sentinel viewing.

**Failure modes:**
- Resolution: at 10 m, a walkway, guardrail, and tarp stall are
  invisible. At sub-metre, trucks are visible but transient — a
  tile from another day shows different trucks, or none.
- The current failure mode must not be repeated: asking a vision
  model to "score how well this satellite tile matches this ground
  description" is the wrong task. The right task is geometric:
  road angle, river distance, building block pattern, bridge
  position. Score geometry, not vibes.
- Cloud, shadow, and tile date must be recorded; an undated tile
  is not evidence.

**Concrete test to prove it on Badamtoli:**
1. For each candidate, take one dated satellite tile at the same
   zoom and draw: road centreline, river centreline, rail (if any),
   and the largest building footprints.
2. Ask: does the query's implied geometry (straight road corridor,
   river not in frame, tall building close to road) fit only
   Badamtoli's tile? Pass condition: Badamtoli is the only fit on
   river distance + road length + building density combined.
   Otherwise satellite stays a coarse filter.

### Rank 8 — Reverse image search (cropped scene only)
**What it discriminates:** Provenance, not geography directly.
If this exact frame — or a frame from the same video — was posted
elsewhere with a caption, location tag, or comment naming the
market, that post is a candidate-specific marker. TinEye is the
most reliable for exact/edited matches; Yandex is strongest on
cropped/flipped images; Google Lens has the largest index but no
public API (programmatic access goes via Google Cloud Vision Web
Detection or third-party SERP APIs, both paid); Bing Visual Search
has an official API.

**Cost / access:** TinEye API is enterprise/custom pricing (no
free tier for product use); Lens via SERP APIs is pay-per-query;
Bing Visual Search is paid with a limited free tier. For a proof
test, the free web UIs are enough.

**Failure modes — severe for this photo, and the reason it ranks
low despite sounding powerful:**
- The input is a *screenshot of a video frame*, not a published
  photo. The frame itself may never have been indexed as a still.
- Screenshot UI (status bar, like counts, caption bar) pollutes
  matching. The scene must be cropped to remove all UI first, and
  even then the crop is low-resolution, compressed, and motion-soft.
- Similar-image results are not matches: Lens will return "similar
  truck markets" that look alike and are in other cities. A similar
  image is not evidence; only an exact/near-duplicate with a
  location-bearing caption counts, and it must be verified by
  opening the source page, not by trusting a thumbnail.
- Privacy/terms: do not upload a user's photo to a third-party
  reverse-search service without their explicit choice for that
  photo. This is a user-gated step, not an automatic one.

**Concrete test to prove it on Badamtoli:**
1. Crop the query to the scene only (remove all UI, caption bar,
   and engagement rail). Run the crop through TinEye, Lens, and
   Yandex web UIs.
2. Pass condition: at least one exact/near-duplicate result whose
   source page names Badamtoli (or shows a Badamtoli-specific
   landmark) AND shares a verifiable element with the query frame.
   Similar images do not count. If no exact match appears in
   10 minutes of checking, reverse search is declared unproductive
   for screenshot-frames and dropped from the pipeline.

### Rank 9 — Truck identity, routes, and auction/trade records
**What it discriminates:** In theory, a truck's company paint,
route, or auction record could tie a vehicle to a market. In
practice for this photo: almost nothing. The visible lettering is
a slogan fragment ("your market") and illegible paint, not a
company name, plate, or destination. The same covered vans serve
Badamtoli, Karwan Bazar, and every other Dhaka market from the
same Chattogram-port supply chain, so "a fruit truck from
Chattogram" does not separate markets at all.

**Cost / access:** High for low return. Company registries,
transport association lists, and port/ICD manifests are mostly
not public, and manifests are commercially sensitive. Newspaper
trade reporting (truck counts, auction hours, Tk 40 crore/day at
Badamtoli) is public and already feeds Rank 2 — that is the
usable form of this source, not vehicle-level tracing.

**Failure modes:**
- Illegible paint + shared fleet = no discrimination, however
  much the lettering is enlarged. Enlargement beyond legibility
  creates hallucinations (the "Falgun Bazar" error was exactly
  this: a confident reading from an illegible fragment).
- Privacy: licence plates, if ever legible in a future photo,
  must be treated as personal data, not displayed in a report.

**Concrete test to prove it on Badamtoli (and the bar for
keeping it):**
1. Enlarge the three truck lettering regions and attempt a
   transcription with a confidence label per character. If no
   company/destination word reaches medium confidence, stop.
2. Pass condition: a legible company or destination that appears
   in a public source tied to Badamtoli specifically. Otherwise
   this source is closed for this photo type, and the report
   says "truck lettering illegible — no discrimination", not
   "trucks suggest Badamtoli".

### Rank 10 — Everything that should NOT be invested in first
These sources sound discriminating and are not, for this photo
type. Listing them explicitly so the next sprint does not waste
effort on them:

- **Skin tone / clothing / appearance, scored harder:** already at
  its ceiling. It separates South Asia from East Asia, not Dhaka
  markets from each other. More agents on the same two people
  adds no market discrimination.
- **Sun / shadow geometry:** needs a trustworthy capture date,
  time, and camera heading. This is a screenshot; the UI clock
  is not a capture time and the EXIF date is a screenshot date.
  Sun can only say "daytime, tropical, flat" — already known.
- **Satellite scoring by a vision model ("rate this tile 0–10
  against the ground description"):** already failed twice
  (0/10 placeholder, JSON failures). Replace it with geometric
  scoring (Rank 7) or drop it.
- **Re-running the same free vision model with a better prompt:**
  the bottleneck is not prompt wording, it is the absence of a
  candidate-specific marker in the pixels. A better prompt cannot
  invent a sign that is not legible.
- **Asking the user for the answer and then confirming it:**
  that is what the Komlapur lie exposed. Any source that depends
  on the user stating the location is not a detection source.

---

## 2. The level-10 sequence — what to build, in order

### Phase 0 — Prove it by hand, in one day, free (do not code yet)
1. **Market atlas table** (Rank 2) for the four candidates.
2. **Manual Street View check** (Rank 1 test) for the four road
   segments, blind-scored on composition.
3. **Mapillary bbox counts** (Rank 3 test) for the four corridors.
4. **OSM fingerprint** (Rank 4 test) for the four candidates.
5. Decision gate: if Street View + atlas agree on Badamtoli AND
   at least one of Mapillary/OSM supports it, the path to level 10
   is real. If Street View has no usable pano for Badamtoli's
   road, the path runs through Mapillary + OSM + post metadata,
   and level 10 gets harder and slower — say that now, not after
   building.

### Phase 1 — Build the smallest checkable pipeline
1. Candidate corridors as road segments (not points) in the
   database, with OSM geometry + atlas row + reference pano/frame
   links + dates.
2. Report format change: every candidate shows its marker evidence
   (pano link, OSM geometry, atlas row) and its hard-point
   failures, not just a score. A candidate with no marker evidence
   is labelled "no marker found", never promoted by soft points.
3. Scoring gate for "pinpoint": marker (Rank 1/3/5/6) AND
   corroboration (Rank 2/4/7) AND margin over runner-up AND all
   other candidates hard-ruled-out. If the gate fails, the report
   says "Dhaka corridor, top candidate X, not pinpointed" — the
   current honest label, with better evidence attached.

### Phase 2 — Scale only what passed Phase 0
1. Reference-frame library (Rank 6) for Dhaka markets that passed,
   built from corridor coverage, blind-scored.
2. Reverse search + post metadata (Ranks 5, 8) as user-gated
   steps, never automatic, never with private data.
3. Satellite geometry (Rank 7) as a filter, with dated tiles and
   geometric scoring only.

### Phase 3 — Do not start until Phase 1 passes on a blind set
A benchmark set of 10–20 known-location Dhaka photos (different
markets, different streets, ground truth sealed from the scorers)
is the only way to know whether level 10 is real or whether
Badamtoli was a lucky match. Build the benchmark *before* claiming
level 10 for any new photo. The Komlapur lie is the reason this
rule exists: a system that can be talked into the wrong answer
by a user claim has not been tested at all.

---

## 3. Summary table

| Rank | Source | Separates Badamtoli vs Karwan? | Cost / access | Key failure mode |
|---|---|---|---|---|
| 1 | Street View / Street360 composition | Yes — exact road composition | Free to view; paid API for product; terms-limited | Viewpoint / date / coverage gap on market lanes |
| 2 | Curated market atlas (trade pattern) | Yes, on trade — but corroboration only | Free; human curation + maintenance | Trade fit is not a place proof; repost risk |
| 3 | Mapillary / KartaView pedestrian frames | Yes, if coverage exists on that road | Free API + token; CC BY-SA | Patchy coverage, variable quality/date |
| 4 | OSM geometry fingerprint | Filter, not fine match | Free (Overpass/Nominatim) | No heights, no stalls/walkways mapped; dense Old Dhaka over-matches |
| 5 | Original post + same-account videos | Yes, if same-shoot frame shows a marker | Free manual, user-gated; no stable API | Repost; deleted/private; privacy lines |
| 6 | Visual-embedding reference library | Yes, if built from corridor coverage | Medium curation; open-weight models | Viewpoint/transient dominance; circular library risk |
| 7 | Satellite layout (geometric) | Coarse filter only | Free (Esri/Sentinel); high-res licensed | Cannot see walkway/facade; trucks transient |
| 8 | Reverse image search (cropped scene) | Only via provenance, if exact match exists | TinEye enterprise; Lens via paid SERP APIs | Screenshot-frame rarely indexed; similar ≠ match |
| 9 | Truck identity / routes / manifests | No, for this photo | High; mostly non-public | Lettering illegible; same fleet serves all markets |
| 10 | Skin/clothing/sun/re-prompting | No | Low, but wasted | Already at ceiling; no market discrimination |

## 4. One-sentence version

**Level 2 to level 10 is not "look harder at the same pixels" —
it is "match the photo's composition against a reference frame
from the right road, and corroborate that match with a market
atlas row, and show both links to the user, and refuse to call
it a pinpoint until the runner-up is hard-ruled-out."**
