# How Bellingcat-style professionals geolocate a photo

Research only. No code was built for this report. Sources are the
published guides and case studies listed at the end; tool URLs are
copied from those sources, not guessed.

## The one-sentence rule

A professional geolocation is not a guess with a pin. It is a
candidate location that survives being tested against independent
reference material — satellite imagery, street-level imagery, maps,
and physics — and is shown side by side so a reader can check it.
An AI guess, a caption, a social-media tag, or even EXIF coordinates
are leads, never proof on their own.

## Workflow, in order

### 0. Verification before geolocation

Before asking "where?", professionals ask: is this file what it
claims to be, and where did it first appear?

- Archive the original file immediately, in its original form, and
  keep a hash. Social posts are deleted, platforms compress and
  strip metadata, and screen recordings degrade quality.
- Trace provenance: first appearance, original uploader, reposts,
  captions, comments, and the uploader's history. A caption that
  names a place is a claim to test, not evidence.
- Ask, in the GIJN/Poynter framing used by visual-investigation
  teams: where was this taken, when, by whom, why, what is
  happening, and how do you know?
- Do not publish a detail you cannot hold across frames. In the
  Star Tribune work cited by GIJN, a detail visible in some clips
  but lost for a few frames between clips was held back, not
  reported.

This step matters because every later step can be poisoned by a
wrong starting assumption — a wrong town, a wrong date, or a
caption that was copied with a repost.

### 1. EXIF and other file metadata — useful, never trusted alone

- Read metadata with a tool such as ExifTool: GPS, timestamps,
  camera model, software traces, and whether the file looks edited
  or re-saved.
- Treat GPS as a lead to confirm on the ground, not as proof.
  Metadata can be manipulated, and most social platforms strip it
  on upload. Some platforms (Telegram/WhatsApp/Signal file-as-
  document uploads, in HRW's account) can preserve it, which is
  why the original file matters more than a screenshot of it.
- A missing GPS tag proves nothing. A present GPS tag still has
  to be checked against what is visible in the image.
- Screenshot/UI text is not scene metadata. A phone clock, a
  like count, or an app label is viewer state, not capture time
  or place — the same category error as trusting a screenshot
  timestamp for a sun calculation.

### 2. Reverse image search — find the photo before you place it

- Run the image, and crops of it, through Google Lens/Images,
  Bing Visual Search, Yandex Images, and TinEye. Look for an
  earlier upload, a cropped version, or the original photographer's
  post.
- This is often faster than geolocating from scratch. If the same
  photo already appeared with a town name, the investigation is
  half done — but that earlier caption still has to be checked
  against the image itself.
- A similar image is not a match. Only an exact or near-duplicate
  whose source can be checked counts, and a repost does not prove
  the reposter's location.

### 3. Read the image: big-picture details, then micro-details

Bellingcat's Aric Toler, quoted in the Znamenka case below, puts
it as two lists:

- **Big-picture details:** what kind of buildings, roads, terrain,
  vegetation, and layout to look for on satellite imagery. These
  narrow the search area.
- **Micro-details:** wall patterns, brick colours and joints,
  signage, road markings, poles, cracks, drains, curb notches,
  tree shapes, and other small features. These confirm an exact
  spot, because individually they are common and together they
  are rare.

Work the list in that order. A single generic feature — a
container, a high-rise, a shack, a sunny sky — narrows nothing.
A combination — a specific stair shape plus a brick pattern plus
a gutter drain plus a reflected colonnade — does.

Other reading cues professionals use at this stage:

- Language and script on signs, vehicles, and shopfronts, and
  what working language that implies at city level, not just
  country level.
- Road design: markings, lane widths, bollards, traffic lights,
  utility poles, and street furniture, which vary by country and
  sometimes by city or road project. Bellingcat's OSM search tool
  exists precisely to turn a combination such as "a church near a
  bridge near a gas station" into a short list of map candidates.
- Vegetation, climate, clothing, and vehicle types as regional
  filters — strong for ruling regions out, weak for naming a
  street.

### 4. Narrow with maps: OSM feature combinations, then satellite

- Turn the big-picture list into a structured map query:
  Bellingcat OpenStreetMap Search (osm-search.bellingcat.com)
  and Overpass Turbo let an investigator ask for places where
  two or three mapped features coexist — a mosque near a rail
  crossing, a hospital beside a river bend, a roundabout next to
  a water tower. This shrinks a country to a handful of points.
- Then check each candidate on satellite imagery: Google Earth
  Pro (including historical imagery and 3D terrain), Bing, Yandex,
  or Copernicus/Sentinel viewers. Check building footprints, road
  geometry, river/rail lines, and whether the feature existed on
  the claimed date. Historical imagery is a date check, not just
  a location check.
- Measure, don't eyeball, where measurement is possible.
  Bellingcat's measurement guide stresses an "object of
  reference": an object in the same image, on the same image
  plane, whose real size is known, used to estimate the size of
  the object of interest. Google Earth Pro's ruler is used the
  same way for flat objects on satellite imagery, averaged over
  several dates where possible. A measurement is an estimate with
  error bars, not an exact size.

### 5. Terrain and elevation — the skyline as a fingerprint

- Where a horizon, ridge, or mountain skyline is visible, it is
  a fingerprint. Tools in the wider OSINT toolkit for this are
  PeakVisor/PeakFinder for mountain identification, Google Earth
  Pro's 3D terrain and elevation profiles, and, in desktop work,
  QGIS overlays of satellite tiles, elevation, and measured
  points.
- The logic is the same as the micro-detail logic: one hill is
  generic; a ridge profile with several peaks at specific
  relative heights and angles, seen from one viewpoint, is not.
- Terrain also falsifies: a claimed flat coastal site cannot
  have a mountain skyline, and a claimed mountain town cannot
  sit on a flat river plain. No terrain guide specific to
  Bellingcat was opened for this report; this step is drawn from
  the wider OSINT guides cited below, and should be labelled as
  such when it is reused.

### 6. Shadow and sun — chronolocation, and a location test

Shadow work does two jobs, and they must not be confused:

1. **Chronolocation (when?):** given a known location and date,
   SunCalc simulates the sun's path. Enter coordinates, date,
   and the height of the object casting the shadow, then move
   the time slider until the simulated shadow direction and
   length match the photo. HRW's October 7 work is the textbook
   example: men standing in a road were taken as 1.7 m tall, the
   shadow direction was matched in SunCalc, and the video was
   placed at around 7 a.m. — then cross-checked against a watch
   face read frame by frame (7:14) and against witness accounts
   of a 6:30 a.m. start.
2. **Location test (where?):** given a measured shadow ratio and
   azimuth and a date/time, only some latitudes can produce that
   shadow. Bellingcat's ShadowFinder tool formalises this: shadow
   length versus object height, plus date/time, narrows the world
   to compatible geographic bands. It does not, on its own, name
   a town.

Hard requirements, repeated in every serious account:

- The location must be known (or hypothesised and then tested)
  before a shadow can give a time, and the date must be known
  before a shadow can give a location. Shadow math with a
  screenshot clock, a post timestamp, or an upload date as if it
  were capture time is a category error.
- The object must be tall enough, on flat ground, with its whole
  shadow visible. A shadow on a slope, a cropped shadow, or an
  estimated height with no error range gives a range, not a time.
- Clocks, watches, and camera timestamps can be wrong or set to
  another timezone or daylight-saving state. HRW found a CCTV
  stamp an hour out from a wall clock in the same frame, and a
  dawn video stamped 5:55 a.m. that SunCalc showed could not
  predate 6:45 a.m. sunrise. Every time source is cross-checked
  against at least one other.

### 7. Street View — the ground-truth match

- Google Street View, Yandex Panorama, Apple Look Around,
  Mapillary, and KartaView are the ground reference. They match
  street-level details satellite cannot see: storefronts, road
  markings, utility poles, gates, curb notches, tree shapes, and
  building facades.
- Always check the date of the street imagery. Google and Yandex
  offer historical frames; Apple gives month/year of the latest
  pass. A feature that appeared after the photo, or vanished
  before it, breaks a match that looks perfect at first glance.
- Where street coverage is missing, the same job is done by
  geotagged social photos (VK, Yandex Photos, Google user photos),
  tourist/review-site photos, and, in Bellingcat's MH17 work,
  crowdsourced fresh photos taken from the same spot to confirm
  or refute a candidate. A fresh photo from the same viewpoint
  is the strongest possible confirmation short of visiting.

### 8. Prove it: side-by-side, multiple independent clues

A published Bellingcat geolocation does not end with "this looks
like Donetsk." It ends with annotated comparisons:

- The same feature marked in both images — a gate through a
  low-loader, a tree and its slanting branch, a rock, curb
  notches — with the reference image dated and sourced.
- A map showing the camera position and facing direction, not
  just a town pin.
- A list of what matched, and, in the better reports, what did
  not match or changed between dates, with an explanation.
- At least two independent clue types agreeing: for example,
  satellite layout plus street-level micro-details, or street
  imagery plus a witness account plus a shadow time. One clue
  type, however vivid, is a lead.

This is also why professionals publish their working: a reader
can re-walk the same steps and find the same spot, or find the
mistake.

### 9. Handle uncertainty honestly

- State the radius, not just a pin. A city-centre pin for a
  corridor-level match is a false precision, and Bellingcat-style
  reports avoid it by naming the intersection, road segment, or
  building, or by saying the match is area-level only.
- Say what would falsify the match, and what is still missing.
  A candidate that beats its rivals by one soft point is not a
  pinpoint; a candidate that survives because every rival fails
  a hard point is much stronger, and the report should show the
  failures, not just the winner.
- Refuse where the evidence runs out. The correct output for a
  photo with no candidate-specific marker is a ranked corridor
  with a missing-evidence list, not a confident pin. In the
  GIJN framing, holding back a detail that cannot be held across
  frames is what makes the rest of the investigation credible.
- AI geolocation is treated the same way. Bellingcat's test of
  24 large language models, cited by GIJN/Poynter, found AI Mode
  best among models tested, with the explicit caution that AI
  geolocation still requires human verification. In practice:
  AI generates candidates; maps, street view, and at least one
  independent visual match prove them. A model that verifies its
  own guess is not verification.

## Real published cases — the clue that cracked each

### Case 1. Znamenka 19, Moscow — the three-sided stairs

- **Photo:** a 2013 group photo, sent anonymously, said to show
  a Russian cruise-missile crew at the Ministry of Defence's
  Znamenka 19 facility. Bellingcat had to prove the place, not
  trust the claim.
- **Big-picture clue:** a three-sided staircase up to a building
  entrance, a shape that could plausibly be spotted on satellite
  imagery. Scanning satellite imagery found a potential match.
- **Micro-details that closed it:** the intersection of an upper
  brick pattern with a lower, lighter-red brick, a white path
  along the wall with a gutter drain, barred windows, a grey door
  to the right of the group, and white columns reflected in a
  window behind the photographer.
- **The jackpot:** a high-resolution geotagged photo on VK, taken
  by a professional roofer standing on the facility's north wall
  facing the same entrance, eight years later. Almost every item
  on the checklist matched — stair count and colour, brick
  colours, gutter drain, barred windows, grey door, white
  columns. That independent, same-viewpoint photo is what turned
  a satellite candidate into a confident confirmation.
- Source: https://petapixel.com/2022/11/09/a-russian-missile-crew-was-geolocated-from-just-this-photo/

### Case 2. MH17 Buk 332, Donetsk — trees, a gate, and curb notches

- **Photo:** a photograph of Buk 332 on a red low-loader,
  published by the Dutch-led Joint Investigation Team in 2017
  as "probably taken on July 17, 2014 in Makeevka." Bellingcat
  showed it was not Makeevka at all.
- **Lead:** previous witness accounts of a Buk convoy at
  78 Prospekt Ilycha, Donetsk, at the intersection with
  Shakhtostroiteley, around 9 a.m. on July 17, 2014.
- **Clues that cracked it:** in Google Street View and Yandex
  Panorama of that intersection, the same two foreground trees,
  a gate visible beneath the low-loader, a rock next to the
  nearest tree, and notches in the curb blocks — all marked in
  side-by-side comparisons in the Bellingcat report.
- **Conclusive step:** locals in Donetsk took fresh photographs
  from the same spot the same day the Bellingcat piece ran,
  explicitly to confirm or refute the candidate, and shared them
  publicly. The fresh photos matched, and the official Makeevka
  guess was corrected to 78 Prospekt Ilycha, Donetsk, with the
  camera facing south from building 78.
- Source: http://www.bellingcat.com/news/uk-and-europe/2017/10/20/new-mh17-photograph-geolocated-donetsk/

### Case 3. Rossosh, Russia — a crack in a dashed line

- **Photo:** a 9S470 command-post vehicle, shared on Twitter,
  whose VK original already carried a tag for Rossosh, Russia
  (50.202944, 39.510314). Bellingcat, via First Draft, treated
  the tag as unproven and verified it anyway.
- **Method:** first, camera position from road markings — the
  vehicle sits between two sets of dashed lines, the farther set
  extending further right, which fixes the camera on the left
  side of the road pointing across it. The same dashed-line
  pattern appears in Google Street View.
- **Clue that cracked it:** individually common features — a
  white pole behind a tyre, a pole in the top-left corner — plus
  one unusual feature: a crack running through the middle dashed
  line, with a patch of discolouration around it, matching
  exactly in Street View. A crack pattern is effectively a
  fingerprint; combined with the other matches, it established
  the exact spot, even though the photo at first looked as if it
  contained almost no usable information.
- Source: https://firstdraftnews.org/articles/stunt-geolocation%E2%80%8A-%E2%80%8Averifying-the-unverifiable/

### Case 4. Route 242, south of Kibbutz Kissufim — a road number, not the caption

- **Video:** a near-nine-minute video posted to an anonymous
  Telegram channel, captioned as Route 232 in the Gaza Envelope.
  HRW needed the exact road and the exact time.
- **Clue that cracked the place:** the caption was wrong. Road
  signs in the video read 242, not 232. Tracing Route 242 on
  Apple Maps Look Around found the same road signs, bus stop,
  and shelter 750 m south of Kibbutz Kissufim, 2.3 km from the
  Gaza border. Telecommunication towers, a junction, and the bus
  stop were listed as the satellite-only fallback clues.
- **Clue that cracked the time:** with the location fixed,
  SunCalc was used with men 1.7 m tall as the shadow-casting
  objects; matching shadow direction and length put the video
  at around 7 a.m., consistent with a 6:30 a.m. assault start and
  with a watch face read frame by frame at 7:14.
- **Lesson:** do not take any information at face value — not a
  caption, not a road number in a caption, not a timestamp, not
  a street-view date. Check the street imagery's date (Apple's
  pass was February 2021, over two years old) and re-confirm on
  more recent satellite imagery.
- Source: https://www.hrw.org/news/2024/07/17/time-will-tell-how-human-rights-watch-identifies-time-through-analyzing-videos

### Case 5 (bonus). Al-Hurriyah, Baghdad — a tree pattern, not a street sign

- **Footage:** three videos and four photos of a car bomb in
  Baghdad's Al-Hurriyah district, October 30, 2016, initially
  presented with a staged-looking aftermath.
- **Clues that cracked it:** the pattern of a line of trees, a
  five-storey building in the background, a single high palm tree
  on what proved to be a school site, and a billboard — matched
  to 33.3534106, 44.3075556 in northwest Baghdad.
- **Confirmation:** a Twitter user who visited the scene days
  later shared photos and video showing the exact surveillance
  camera position and the same pile of garbage near a wall, plus
  a yellow tanker truck visible in both the original and the
  later footage. Same-spot revisit, again, is what closes a case.
- Source: https://www.bellingcat.com/news/mena/2016/11/04/remarkable-case-iraqi-car-bomb/

## What this means for a photo-location tool

Translated into tool requirements, the professional method is:

1. Intake that preserves the original, hashes it, and separates
   scene evidence from post/UI metadata before any model sees it.
2. EXIF and reverse-image search first, as leads, with their
   results labelled as leads.
3. A big-picture/micro-detail checklist, written down before a
   candidate is named, so a later match can be audited.
4. Candidate generation by map search (OSM feature combinations),
   not by a model inventing a city.
5. Satellite layout check, then street-level check, with dated
   reference imagery and side-by-side annotated comparisons.
6. Shadow/sun work only when location and date are independently
   known; otherwise it is refused, not estimated.
7. A decision gate: pinpoint only when at least two independent
   clue types agree and the runner-up fails a hard point;
   otherwise a ranked corridor with a named missing-evidence
   list. A 1-point soft-score lead is not a pinpoint.
8. An uncertainty statement on every output: radius, date of
   reference imagery, what matched, what changed, and what would
   falsify the result.

The recurring pattern in every case above is worth stating
plainly: the crack, the curb notch, the roofer's photo, and the
fresh same-spot photo are not "better AI guesses." They are
independent reference frames that the original photo is matched
against. A tool that only generates a guess, however confident,
is still at the starting line of this workflow.

## Sources

- Bellingcat, "New MH17 Photograph Geolocated to Donetsk":
  http://www.bellingcat.com/news/uk-and-europe/2017/10/20/new-mh17-photograph-geolocated-donetsk/
- PetaPixel, "A Russian Missile Crew Was Geolocated From Just
  This Photo" (reporting Bellingcat's Znamenka 19 investigation):
  https://petapixel.com/2022/11/09/a-russian-missile-crew-was-geolocated-from-just-this-photo/
- First Draft / Bellingcat, "Stunt geolocation: Verifying the
  unverifiable" (Rossosh 9S470):
  https://firstdraftnews.org/articles/stunt-geolocation%E2%80%8A-%E2%80%8Averifying-the-unverifiable/
- Human Rights Watch, "Time Will Tell: How Human Rights Watch
  Identifies Time Through Analyzing Videos" (Route 242, SunCalc):
  https://www.hrw.org/news/2024/07/17/time-will-tell-how-human-rights-watch-identifies-time-through-analyzing-videos
- Bellingcat, "The Remarkable Case of an Iraqi Car Bomb":
  https://www.bellingcat.com/news/mena/2016/11/04/remarkable-case-iraqi-car-bomb/
- Bellingcat, "Measuring Up: How to Calculate the Size of Objects
  in Open Source Material":
  https://www.bellingcat.com/resources/2023/09/07/measuring-up-how-to-calculate-the-size-of-objects-in-open-source-material/
- Global Investigative Journalism Network, "How to Verify
  Bystander Video" (Bellingcat toolkit, Google Earth Pro, Street
  View, SunCalc, Bellingcat OSM search):
  https://gijn.org/stories/how-verify-bystander-video/
- Bellingcat OpenStreetMap Search tool, as linked in the guides
  above: https://osm-search.bellingcat.com/
- Wider OSINT toolkit guide, for terrain/elevation, reverse
  search, and AI-as-candidate-generator framing:
  https://cartelwatch.net/resources/finding-a-place-from-pixels-a-guide-to-geolocation-osint-tools/
