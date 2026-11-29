# How real professionals find a photo location — YouTube tutorials

Research only. No code was built for this report.

## Retrieval honesty — read this first

This report is based on pages actually retrieved with the text-fetch
tool on 2026-10-30: YouTube video description pages, and the companion
articles published by the same creators. **The video streams themselves
were not watched.** Where a claim comes only from a description page,
a search snippet, or a companion article, that is stated. No video is
described as "watched" when only its description page was fetched.
YouTube video IDs below are copied verbatim from search results and
opened pages, not guessed.

That limitation matters for the photo-locator project: a description
page proves what a tutorial *says* it teaches, not every frame of the
demo. The companion articles for OSINT Curious are the strongest
evidence here, because their full text was retrieved.

---

## 1. The shared professional workflow (every serious tutorial agrees)

Almost every source below teaches the same loop, in different words:

1. **Extract** — list everything visible, including peripheral and
   blurry details, before judging anything.
2. **Research** — search the strongest, most permanent clues first
   (street name, house number, business name, landmark), not the
   most eye-catching temporary clue (a truck, a crowd, roadworks).
3. **Verify** — compare the candidate against Street View, satellite
   imagery, or another reference photo, feature by feature. A match
   that is not checked is not a finding.

A beginner guesses from the first plausible place name. A pro treats
the first plausible place name as a hypothesis to be falsified, and
keeps the other candidates alive until one is ruled out by a hard
point (wrong language, wrong road layout, wrong landmark).

---

## 2. OSINT Curious — "Ten Minute Tip: Image Geolocation" Parts 1 and 2

- **Creator / series:** OSINT Curious, "Ten Minute Tip" series.
- **Part 1 video:** https://www.youtube.com/watch?v=X7E6zinrkno
  (embedded on the companion article; description page retrieved via
  the article, video stream not watched)
- **Part 1 companion article (full text retrieved):**
  https://www.osintcurio.us/2020/11/01/ten-minute-tip-image-geolocation-part-1/
- **Part 2 video:** https://www.youtube.com/watch?v=roH2fQDSo-w
- **Part 2 companion article (full text retrieved):**
  https://www.osintcurio.us/2021/04/06/ten-minute-tip-image-geolocation-part-2/

### What Part 1 teaches, step by step

1. Check EXIF first. Phones and some cameras embed GPS coordinates,
   plus date/time. Tools named: Firefox "Exif Viewer", Chrome
   "Exif Viewer Pro", Jeffrey's EXIF viewer (exif.regex.info),
   Forensically (29a.ch), and the offline ExifTool command-line
   program.
2. Do **not** stop at the coordinates. EXIF can be edited and GPS can
   be spoofed, so the coordinates are a lead, not proof.
3. Verify in Google Maps, then in Google Street View (the "stickman"):
   compare distant mountains, telegraph poles, road signs, and the
   road turning off to the left. Only when the original features
   match the Street View features is the location treated as
   confirmed.
4. Warning that matters for our project: almost every social media
   site, web service, or messaging app strips GPS from images it
   processes, so a web/screenshot image rarely still has useful EXIF.
   Work with an original image when possible.

### What Part 2 teaches, step by step

1. When there is no EXIF, extract with your eyes, not software.
   Treat the image as "a repository of raw data", not as an aesthetic
   picture. Look at peripheral details, background, and blurry signs
   the photographer did not focus on.
2. Force thoroughness: **write down 20 pieces of information** from
   the image before researching anything. The worked example lists,
   among others: a "Halls Ish & Chips" sign (read as Fish and Chips),
   a road sign "Masham B6268", a street name "Market Place", a house
   number "42A", and several town-name signs including "Bedale",
   "Bedale Leisure Centre", and "Thorp Perrow Arboretum".
3. Research permanent features first. In the example, "Bedale" is
   searched, then confirmed by checking that Thorp Perrow Arboretum
   is nearby, then refined with "Market Place" + "42A" + the cafe
   name, until Google returns the exact spot.
4. Show the same method without the road sign: a Boolean-style search
   for the partial shop name ("Halls *ish & chips") still returns only
   a handful of matches, the first leading to the same place. Road
   signs help, but are not essential.
5. Verify in Street View again, accepting that temporary features
   (roadworks in the original photo) will be absent in Street View,
   while street names, building numbers, business names, and street
   layout must match exactly.

### Beginner vs pro, from this series

- Beginner: looks at the centre of the photo, picks the biggest sign,
  searches it, and stops at the first town that matches.
- Pro: extracts 20 points including edges and background, starts
  from permanent features, cross-checks a second independent point
  (a nearby landmark), refines with street + number + business, and
  only then does a side-by-side Street View verification.

### What this means for the photo locator

Our current pipeline extracts a handful of scene points and lets a
model guess a city. The OSINT Curious method would instead demand a
20-point inventory, a permanent-feature search (street/business/
number, not just "market"), and a Street View side-by-side before
any pinpoint is claimed. For the Badamtoli screenshot, that standard
explains the failure: the frame has no legible street name, house
number, or market sign to refine with — so the honest output under
this method is a ranked corridor, not a pinpoint.

---

## 3. OSINT At Home (Benjamin Strick / Bendobrown) — the full tutorial series

- **Creator:** Benjamin Strick (Bendobrown), "OSINT At Home" series.
- **Series overview (retrieved):**
  https://www.classcentral.com/course/youtube-osint-at-home-tutorials-on-digital-research-verification-and-open-source-investigations-65843
- **#1 — Starting an investigation with image reverse search
  (description page retrieved):**
  https://www.youtube.com/watch?v=qW96515QG6Y
- **#4 — Identify a location from a photo or video, geolocation
  (description page retrieved):**
  https://www.youtube.com/watch?v=RoqWbpZUOSo

### Series map (from the retrieved course listing)

- #1: image reverse search
- #2: five ways to find EXIF/metadata in a photo or video
- #3: advanced search operators with Translate
- #4: identify a location from a photo or video (geolocation)
- #5: creating a panorama from a video for geolocation
- #6: find when an image was taken with satellite imagery
- #7: satellite image time lapse
- #9: top 4 free satellite imagery sources
- #11: six street view applications to explore the world
- #12: how to pull text from an image and use it in search
- #13: using mountains to geolocate a photo or video
- Plus a worked case: "FINDING: MODI — find where & when a photo
  was taken (geolocation & chronolocation)".

### What #1 (reverse search) teaches

Reverse search is presented as the *first* step of any investigation,
not as a last resort, because one upload can reveal where else an
image has been used, by whom, in what context, and at what location.
Tools named on the retrieved description page: Google image reverse
search, Yandex image reverse search, Bing visual search, TinEye,
Duplichecker, and the InVID verification plugin. It is used to
identify the origin of logos on clothing, military symbols, and
store signs — i.e. small, distinctive details, not the whole scene.

### What #4 (geolocation) teaches, from its retrieved description

- Do not use #4 alone. The first three videos (reverse search,
  metadata, advanced search with Translate) are prerequisites: all
  of that context adds to the image being geolocated.
- Main tool named: Google Maps. The description explicitly says the
  method is "not a definitive learning resource" and should be
  complemented with other resources.
- How to get good, in the creator's own advice: follow accounts that
  are transparent in their methodology, and practise — by
  geolocating images from social media and news, or through games
  such as GeoGuessr.
- Accounts named as transparent practitioners to follow (from the
  description page): obretix, il_kanguru, bendobrown, john_marquee,
  y_vdw.

### Beginner vs pro, from this series

- Beginner: opens one video, tries one tool, and treats its answer
  as the result.
- Pro: chains tools in order — reverse search, then metadata, then
  translated text search, then map/street-view matching — and treats
  each step's output as context for the next, not as a verdict.
  Practise is part of the method, not an afterthought: GeoGuessr and
  social-media/news images are the training set.

### What this means for the photo locator

Two gaps this series exposes in our MVP: (a) we have no reverse-search
step at all — no Google/Bing/Yandex/TinEye lookup of a cleaned,
scene-only crop; (b) we have no panorama step — if the source was a
video, stitching frames (#5) could reveal a legible sign that a
single screenshot hides. Both are prerequisites in this series, not
optional extras.

---

## 4. OSINT At Home, "Let's Geolocate #5" — reconstructing a location from architecture

- **Video (description page retrieved):**
  https://www.youtube.com/watch?v=vyCsWFF1S9Y
- **Title:** "How I found the home of an 'FBI Most Wanted' gang lord
  – Let's Geolocate #5"
- **Tools named on the description page:** Google Earth Pro and
  Canva (or another image-creation tool for building a mock-up).

### What it teaches, step by step (from the retrieved description)

1. Identify routes of travel from publicly available footage.
2. Use reference points such as mountains and landmarks to narrow
   the search area.
3. Reconstruct the area — build a mock-up of the house/area in
   Canva — and use that reconstruction to match architectural
   points against satellite imagery, identifying the final location.
4. Use shadows to reveal the precise location, or at least to make
   the geolocation work easier.
5. Practise alongside the tutorial, using the linked CNN footage,
   rather than only watching: the series is presented as a hands-on
   guide for enthusiasts, professionals, photographers tracing a
   mysterious photo, and OSINT analysts.

### Linked tutorials named on the same description page

- OSINT At Home #16 — top five tools in Google Earth Pro
- OSINT At Home #8 — calculate time using shadows (chronolocation)
- OSINT At Home #4 — identify a location from a photo or video
- OSINT At Home #20 — four best image reverse search methods
- SunCalc: https://www.suncalc.org/ (link given on the page)

### Beginner vs pro, from this video

- Beginner: looks for a landmark that is already famous, and stops
  when one building looks similar.
- Pro: reconstructs the scene (a mock-up of rooflines, roads, and
  relative positions), then matches that reconstruction against
  satellite imagery, and uses shadows as a second, independent check
  on the match — not as decoration.

### What this means for the photo locator

This is the closest professional analogue to our "white block +
unfinished tower + walkway + guardrail" composition problem: a pro
does not score that composition with a 0–10 model vote; they draw
it, then look for the same composition in satellite/street-view
imagery. Our satellite step currently asks a free model to score a
tile. Under this method, the tile score would be replaced by a
drawn, checkable layout match.

---

## 5. David Bombal / OSINT Curious — "OSINT tools to track you down. You cannot hide."

- **Video (description page retrieved, full chapter list):**
  https://www.youtube.com/watch?v=OsY32K1s51Y
- **Host:** David Bombal, with OSINT Curious members Steven (nixintel)
  and Lizette (technisette). The video is a worked demo: Steven and
  Lizette try to track down David from his photos.
- **Companion page (retrieved):**
  https://davidbombal.com/osint-tools-to-track-you-down-you-cannot-hide/

### What it teaches, step by step (from the retrieved chapter list)

1. Reverse image search first, across several engines — Bing, Google,
   Yandex, TinEye — because results vary by engine, and one engine
   may succeed where another fails. A browser "search by image" /
   RevEye add-on is used to speed this up.
2. Clean the image before searching: remove.bg to remove a person /
   background, and cleanup.pictures to erase unwanted elements, so
   the search focuses on a distinctive detail (e.g. one piece of a
   wall) instead of the whole scene. The worked example removes David
   from a photo in front of an Egyptian wall, then re-searches the
   cleaned image.
3. Use Bing Visual Search's adjustable frame to search only a
   cropped part of the photo.
4. Confirm with 360° photos and Street View: a reverse-search hit is
   not the end; the location is confirmed by matching the photo
   against Street View / 360° imagery.
5. Only after observational matching, use EXIF as a separate,
   exact-location check — and note that results vary, and that a
   single clue (e.g. "the sea looks too blue, so it cannot be the
   UK") can mislead if it is not checked.
6. A closing section, "How to Get Good" (55:51 in the chapter list),
   plus a warning that runs through the whole video: photos posted
   on Facebook, Instagram, Flickr, or other platforms can be located
   surprisingly easily — which is why the video frames geolocation
   as a privacy lesson as well as a skill.

### Beginner vs pro, from this video

- Beginner: uploads the whole photo to one reverse-search engine,
  takes the first similar image, and stops.
- Pro: tries several engines, cleans/crops the image to isolate the
  distinctive detail, re-searches, cross-checks engines against each
  other, and then confirms the hit in Street View/360° photos. The
  demo's own lesson is that "results may vary" — the same photo can
  fail on one engine and succeed on another.

### What this means for the photo locator

This is the strongest argument in the YouTube set for adding a
cleaned-crop reverse search to our pipeline: crop out the person
and the phone UI, keep only a distinctive scene detail (truck
lettering, building face, walkway pattern), and run it through
several engines. Our current pipeline does none of that — it never
reverse-searches at all, and it feeds the whole screenshot, UI
included, to a model.

---

## 6. OSINT Dojo — "OSINT Geolocation Challenge Walkthrough: Red Sign and Underpass"

- **Video (description page retrieved):**
  https://www.youtube.com/watch?v=-SNwV-KAIzA
- **Channel resources named on the page:**
  https://www.osintdojo.com and https://www.osintdojo.com/resources/

### What it teaches, step by step (from the retrieved description)

1. Start from one distinctive visual clue: a red railway sign.
2. Use reverse image search to identify what the sign belongs to —
   in the walkthrough, the State Railway of Thailand — which narrows
   the search to Bangkok's Airport Rail Link.
3. Examine individual rail stations one by one, comparing
   architectural features against the original photo.
4. Use Google Street View imagery (including Street View history,
   named in the video's keywords) to match the structures in the
   original photo to the real-world location, station by station,
   until one matches.

### Beginner vs pro, from this walkthrough

- Beginner: searches the whole scene ("railway station Asia") and
  drowns in candidates.
- Pro: anchors on the single most distinctive, searchable clue
  (the red sign), lets that clue choose the system (Thailand's
  Airport Rail Link), and then eliminates stations one by one by
  architectural comparison — a funnel, not a guess.

### What this means for the photo locator

Our funnel is currently inverted: we generate city-level hypotheses
first, then look for candidates inside them. The Dojo method
generates candidates from the most distinctive clue first (a sign,
a logo, a station design), then eliminates. For the Badamtoli photo,
the analogue would be: anchor on the most distinctive legible
detail (truck lettering, if it can be read at all), not on "fruit
market" as a category.

---

## 7. Bellingcat + GeoRainbolt — "How to find a location using only the shadow"

- **Video (description page retrieved; the page itself is short —
  tool link and credits only, video stream not watched):**
  https://www.youtube.com/watch?v=pQIjDPFgdJA
- **Title:** "how to find a location using only the shadow"
- **Tool linked on the page:** Bellingcat's Shadow Finder Tool
  (Google Colab notebook, linked from the page).
- **Tool developers credited on the page:** Galen Reich
  (@galen_reich) and Gabor Friesen (@gabor_friesen).
- **Full companion article (full text retrieved):**
  https://www.bellingcat.com/resources/2024/08/22/shadow-geolocate-geolocation-locate-image-tool-open-source-bellingcat-measure
  — "Chasing Shadows: Geolocate Images with Bellingcat's Shadow
  Finder Tool", Bellingcat, 2024-08-22.

### What the Shadow Finder method teaches, step by step

1. First, establish the date and time the image was taken — from a
   clock in frame, or from metadata (tools named: Metadata2go,
   EXIFmeta). The article warns explicitly: it is not always
   possible, and metadata may not be accurate, so check before
   going further.
2. Pick a clear, vertical object with a clear shadow on a near-flat
   surface, ideally at roughly a right angle to the camera, so
   perspective distortion is small.
3. Measure object height and shadow length in the same units
   (pixels are fine — the worked example measures 273 px height
   and 104 px shadow, using GIMP or a ruler). The ratio, not the
   absolute size, is what matters.
4. Enter height, shadow length, date, and time into the Shadow
   Finder Tool. It searches the whole Earth and returns a ring of
   places where the sun was at that angle at that moment.
5. Narrow the ring with other clues: in the worked example, the
   ring includes several landlocked areas and only a few coastlines,
   so the beach photo is narrowed to Algeria, Italy, Croatia,
   Yemen, Somalia, or Djibouti — ruling out Portugal, South Africa,
   and India as a waste of time.
6. Advanced step: repeat with a second image from the same place at
   a different time, overlay the two rings, and keep only the
   overlap. In the article's example, two rings overlap at only two
   places (Cameroon and Croatia); Cameroon is inland, so it is
   eliminated, leaving the coast/islands around Split, Croatia —
   after which "there's no substitute for hard work" searching
   beaches and Street View for the exact spot.

### Ideal conditions (from the article, verbatim in substance)

1. The time and date of the image must be known.
2. The object and its shadow must be roughly at right angles to
   the camera.
3. The shadow must be cast on a surface level with the horizon
   (a flat floor).
4. The image should not be significantly distorted by the camera
   lens (e.g. no fish-eye).

### Beginner vs pro, from this method

- Beginner: sees a shadow, guesses a time of day from it, and treats
  that guess as a location clue.
- Pro: refuses to run the tool without a trusted date/time, measures
  in consistent units with perspective in mind, treats the output
  as a *ring* (a narrowed search area, not a pinpoint), and then
  eliminates ring segments with independent clues — and, when
  possible, intersects two rings from two different times.

### What this means for the photo locator — and a hard limit

This method **cannot** be run on the Badamtoli screenshot as it
stands, and the Bellingcat article itself explains why: the
screenshot's EXIF date (2026-10-30 14:09:46) is a screenshot/file
date, and the phone UI clock "2:09" is phone UI, not a scene
capture time. Feeding either into Shadow Finder or SunCalc would
be a category error — exactly the kind of false precision a pro
refuses. Shadow analysis becomes usable for us only if a trusted
scene date/time is ever recovered (original video metadata, a
verifiable post timestamp, or a second frame at a known time).
Until then, shadows in our pipeline should be used only as a
qualitative filter (clear daytime, sun behind photographer), never
as a computed location ring.

---

## 8. GeoGuessr pros — Trevor Rainbolt and the "memorised infrastructure" school

No single Rainbolt tutorial video page was retrieved in full for
this report, so this section is labelled accordingly: it is based
on retrieved secondary reporting of Rainbolt's method, not on a
watched Rainbolt tutorial. Do not cite it as a watched video.

- **Secondary reporting retrieved:**
  - https://petapixel.com/2023/07/28/youtuber-shows-how-to-find-the-location-of-any-photo-in-two-minutes/
  - https://www.northcountrypublicradio.org/news/npr/1107628764/google-maps-has-become-a-game-with-geoguessr-and-trevor-rainbolt-has-mastered-it
  - https://www.boredpanda.com/finding-places-from-pictures-georainbolt-4/
- **Person:** Trevor Rainbolt (@georainbolt), professional GeoGuessr
  player and Google Maps expert, known for locating follower photos
  (family photos, album covers, viral videos) from a few clues.

### What Rainbolt's method is, as reported

1. Start from context the photo itself does not show, when it is
   legitimate: e.g. a rapper representing his hometown suggests his
   home city as a first hypothesis — then test it, don't trust it.
2. Look for region-specific infrastructure, not landmarks: trash
   cans are the famous example — a search for "Louisville trash
   cans" confirmed the cans in a Jack Harlow album-cover photo
   belonged to that city. Other memorised infrastructure, as
   reported: bollards and telephone poles (each country has a
   distinct design; Denmark's yellow-topped bollard is one example),
   road lines (spacing, colour, triple-white vs dashed), sign fonts
   and colours, pedestrian-crossing designs, licence plates, car
   types, vegetation, and soil colour.
3. Turn a number into a candidate list with a map query: the album
   cover showed a shed numbered "1948". Rainbolt fed that number
   into Overpass Turbo (OpenStreetMap data) — with ChatGPT used to
   generate the query for non-coders — to list every 1948 address
   in Louisville, then checked each one in Google Street View
   against the photo, knowing the photo was shot in an alley
   *behind* the addresses, not on the main street.
4. The whole process is presented as fast only because the
   memorisation is pre-loaded: years of GeoGuessr play built a
   mental library of "what does this country's pole / bollard /
   plate / road line look like?".

### Beginner vs pro, from this school

- Beginner: searches for a landmark, or asks "what country is this?"
  from the overall look.
- Pro: reads the boring infrastructure first (pole, bollard, plate,
  bin, road line, sign font), because infrastructure is standardised
  per country/region and therefore discriminates where landmarks
  do not. Then turns a number or a name into an exhaustive
  candidate list (Overpass Turbo, not a model guess), and eliminates
  candidates one by one in Street View.

### What this means for the photo locator

Our pipeline currently has no "memorised infrastructure" layer and
no Overpass candidate-list step driven by a number/name from the
photo. The Rainbolt method suggests two concrete additions: (a) an
infrastructure clue library (for Bangladesh: pole/wire style,
guardrail style, tile pattern, truck paint style — each with a
photo example and a region it discriminates); (b) an
Overpass-driven candidate list whenever the photo yields a number,
a business name, or a market name — list *all* matching candidates
in the region, then eliminate in Street View, instead of asking a
model to name one city.

---

## 9. The beginner-vs-pro pattern, synthesised

|  | Beginner | Professional |
|---|---|---|
| First move | Guess a place from the overall look | Extract 20+ points, including edges/background |
| Clue priority | Biggest / most eye-catching | Most permanent and most searchable (street, number, business, sign) |
| Reverse search | One engine, whole photo | Several engines, cleaned/cropped detail, re-search |
| Text | Reads the caption as a place name | Separates scene text, post text, and UI text; translates and searches the scene text |
| Shadows | "It looks like afternoon" | Refuses without a trusted date/time; otherwise computes a ring, then intersects/eliminates |
| Verification | Stops at the first match | Side-by-side Street View / satellite match, feature by feature |
| Failure mode | One guess, stated confidently | Ranked candidates, hard rejections, and an explicit "cannot pinpoint" when no candidate separates |
| Practice | Watches tutorials | Practises daily: GeoGuessr, news/social images, with methodology published so others can replicate it |

The through-line from Bellingcat, OSINT At Home, OSINT Curious,
OSINT Dojo, and Rainbolt is the same: **a location is proven when
someone else can repeat the steps and reach the same place — from
the same clues, in the same reference imagery — without trusting
the person who claimed it.** That is the standard our photo
locator's report format should be judged against.

---

## 10. What to steal for the photo locator, in priority order

1. **20-point extraction, with permanent-first ranking.** Before any
   hypothesis, list 20 observable points, rank permanent features
   above temporary ones, and show the list in the report.
2. **Cleaned-crop reverse search, several engines.** Crop out people
   and phone UI; search a distinctive scene detail (truck lettering,
   building face, walkway) on Google, Bing, Yandex, and TinEye; report
   per-engine results, including "no match" — a no-match is evidence
   too.
3. **Overpass candidate lists from numbers/names in the photo.**
   When a number, business, or market name is legible, list *all*
   matching candidates in the region and eliminate them in Street
   View, instead of letting a model name one place.
4. **Street View side-by-side verification as the gate.** No pinpoint
   without a side-by-side feature match (buildings, road layout,
   signs, poles) shown in the report. Satellite scoring by a model
   is not a substitute.
5. **Shadow analysis only with a trusted timestamp — otherwise refuse.**
   Never feed a screenshot date or a UI clock into SunCalc/Shadow
   Finder. If no trusted time exists, say so and use shadows only
   qualitatively.
6. **Infrastructure clue library for Bangladesh.** Pole/wire style,
   guardrail, tile pattern, truck paint, plate style — each with a
   reference photo and what it discriminates. This is the Rainbolt
   lesson, localised.
7. **Practice set, published methodology.** A benchmark of known
   photos, solved in public with steps shown, so a user can check
   the method instead of trusting a score. This is what makes the
   YouTube creators credible: their methodology is transparent and
   replicable.

## 11. What NOT to copy from YouTube

- Speed as a virtue. Rainbolt's "two minutes" is fast because of
  years of memorised infrastructure, not because the method is
  short. A tool that rushes to a confident answer in seconds is
  copying the performance, not the method.
- Single-engine reverse search presented as proof. Every tutorial
  that is careful says results vary by engine.
- Shadow math without a trusted time. Every careful source refuses
  this, and our screenshot case is the textbook example of why.
- Presenting a guess as a pinpoint because it "looks right". The
  professional standard in all of the above is the opposite:
  publish the steps, show the side-by-side, and refuse when the
  candidates do not separate.

---

## Sources retrieved for this report

All URLs below were returned by search or opened as pages on
2026-10-30. Video streams were not watched; descriptions and
companion articles were retrieved as text.

- https://www.youtube.com/watch?v=X7E6zinrkno — OSINT Curious, Ten
  Minute Tip: Image Geolocation Part 1 (embedded video; companion
  article retrieved in full)
- https://www.osintcurio.us/2020/11/01/ten-minute-tip-image-geolocation-part-1/
- https://www.youtube.com/watch?v=roH2fQDSo-w — OSINT Curious, Ten
  Minute Tip: Image Geolocation Part 2 (embedded video; companion
  article retrieved in full)
- https://www.osintcurio.us/2021/04/06/ten-minute-tip-image-geolocation-part-2/
- https://www.youtube.com/watch?v=qW96515QG6Y — OSINT At Home #1,
  Starting an investigation with image reverse search (description
  page retrieved)
- https://www.youtube.com/watch?v=RoqWbpZUOSo — OSINT At Home #4,
  Identify a location from a photo or video, geolocation
  (description page retrieved)
- https://www.youtube.com/watch?v=vyCsWFF1S9Y — OSINT At Home, Let's
  Geolocate #5, How I found the home of an 'FBI Most Wanted' gang
  lord (description page retrieved)
- https://www.youtube.com/watch?v=OsY32K1s51Y — David Bombal / OSINT
  Curious, OSINT tools to track you down. You cannot hide.
  (description page retrieved, full chapter list)
- https://www.youtube.com/watch?v=-SNwV-KAIzA — OSINT Dojo, OSINT
  Geolocation Challenge Walkthrough: Red Sign and Underpass
  (description page retrieved)
- https://www.youtube.com/watch?v=pQIjDPFgdJA — Bellingcat /
  GeoRainbolt, how to find a location using only the shadow
  (description page retrieved; short page, tool link and credits)
- https://www.bellingcat.com/resources/2024/08/22/shadow-geolocate-geolocation-locate-image-tool-open-source-bellingcat-measure
  — Bellingcat, Chasing Shadows: Geolocate Images with Bellingcat's
  Shadow Finder Tool (full text retrieved)
- https://www.bellingcat.com/resources/2020/12/03/using-the-sun-and-the-shadows-for-geolocation/
  (search result; SunCalc chronolocation/geolocation method)
- https://www.classcentral.com/course/youtube-osint-at-home-tutorials-on-digital-research-verification-and-open-source-investigations-65843
  — OSINT At Home series listing (retrieved)
- https://petapixel.com/2023/07/28/youtuber-shows-how-to-find-the-location-of-any-photo-in-two-minutes/
  — secondary reporting of Rainbolt's album-cover method (retrieved)
- https://www.northcountrypublicradio.org/news/npr/1107628764/google-maps-has-become-a-game-with-geoguessr-and-trevor-rainbolt-has-mastered-it
  — secondary reporting of Rainbolt's memorised-infrastructure
  method (retrieved)
- https://www.boredpanda.com/finding-places-from-pictures-georainbolt-4/
  — secondary reporting of Rainbolt's follower-photo work
  (retrieved)
- https://davidbombal.com/osint-tools-to-track-you-down-you-cannot-hide/
  — companion page for the Bombal/OSINT Curious video (retrieved)

Not claimed: watching any video stream in full; a Rainbolt tutorial
video page retrieved in full (his method above is from retrieved
secondary reporting, labelled as such); any Facebook post, Reddit
thread, or other platform source — those are outside this task's
YouTube scope and are not cited here.
