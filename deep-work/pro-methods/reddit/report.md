# How real professionals find a photo location — Reddit-discussion research

Research only. No code was built, no private account was accessed, no
private data was used. All sources below are public web pages read
through text search / text fetch in this session.

## Important source limitation — read first

The search index used in this session returned very few direct
`reddit.com` thread URLs. Most Reddit material below is therefore
taken from a Bored Panda roundup that explicitly reproduces
r/wherewasthistaken threads, with Reddit usernames quoted, and from
OSINT/GeoGuessr guides that describe the same Reddit and GeoGuessr
community practice. Where a claim comes from a reproduction or a
secondary guide rather than a directly opened Reddit thread, this
report says so. Do not cite this report as "directly read on Reddit"
for those cases. No Reddit login, vote count, or private thread was
accessed.

Direct-Reddit evidence in this report is therefore strongest for:
the existence and style of r/wherewasthistaken, and the kinds of
answers its members give (coordinates, Street View links, older
Street View comparisons, local-knowledge corrections). The detailed
step-by-step method is corroborated across independent OSINT guides,
not by one Reddit post alone.

## 1. The workflow Redditors and OSINT practitioners actually repeat

Across the sources, the workflow is not "ask an AI where this is".
It is, in order:

### Step 0 — Get the best copy, check metadata first, and distrust it
- Use the highest-resolution original you can get.
- Check EXIF/GPS first: it is the fastest path if present, but social
  media, messaging apps and most web services strip GPS on upload, and
  EXIF can be edited or spoofed, so even a GPS hit must be verified
  against what is visible in the image.
- Sources:
  - https://www.osintguide.com/en/methods/geolocate-a-photo
  - https://www.osintcurio.us/2020/11/01/ten-minute-tip-image-geolocation-part-1/
  - https://www.rezaid.co.uk/how-to-find-the-location-of-a-photo-a-complete-guide/

### Step 1 — Extract every clue BEFORE touching a map
Make a written list first. The recurring clue list is:
- text and language: shop names, street signs, phone numbers, business
  logos, licence-plate format and colour, domain suffixes
- fixed anchors: a distinctive tower, bridge, mountain profile,
  stadium, unusual building, road/river bend, car-park shape
- road furniture: bollards, utility/telephone poles, kerb colours,
  road markings, driving side, pedestrian-crossing style, trash-can
  design, lamp posts
- vehicles: make, model, driving side, plate style
- vegetation, soil colour, terrain, climate, clothing
- sun: shadow direction and length, for hemisphere, time and
  later chronolocation — never as a lone proof
- what is NOT there: no water, no mountain, no snow, etc.

Sources:
- https://www.osintguide.com/en/methods/geolocate-a-photo
- https://www.osintteam.com/you-want-to-geolocate-an-image-a-guide-on-how-to/?sfnsn=mo
- https://cybergopal.medium.com/how-to-geolocate-a-photo-using-osint-a-beginners-guide-14e7d4f99990
- https://www.northcountrypublicradio.org/news/npr/1107628764/google-maps-has-become-a-game-with-geoguessr-and-trevor-rainbolt-has-mastered-it

### Step 2 — Go big to small: global clues, then local clues
This is the distinction made most clearly in the Nixintel Quiztime
write-up: "global" clues tell you roughly which city/region, "local"
clues only help once you are in the right area. Do not start by
searching for a street name you think you saw; start with country /
region, then city, then street, then exact camera position and floor.

Source:
- https://nixintel.info/osint/where-in-the-world-global-and-local-identifiers-quiztime-12th-sept-2019/

### Step 3 — Turn each clue into a searchable query, then eliminate
- Search readable text: a business name, a phone number, a slogan.
- Search a distinctive object + a place type: "red and white bus +
  city", "tall yellow building + Prague", "dog park + municipality".
- Use a municipal / official list when one exists (dog-park map,
  business register, address list) and delete candidates one by one
  when they fail a hard clue. This is explicitly called the
  "elimination method" in the OSINT Team guide.
- Use OpenStreetMap feature search (Bellingcat OSM Search /
  Overpass Turbo) for combinations: e.g. waterway + bridge + 10+
  storey building + road, inside one city. A single feature is weak;
  a combination is strong.

Sources:
- https://www.osintteam.com/you-want-to-geolocate-an-image-a-guide-on-how-to/?sfnsn=mo
- https://hackernoon.com/how-i-accepted-a-osint-geolocation-challenge-and-won
- https://cartelwatch.net/resources/finding-a-place-from-pixels-a-guide-to-geolocation-osint-tools/

### Step 4 — Match against satellite, then street level, then a second feature
- Satellite / Google Earth 3D first, to check layout: streets,
  buildings, rivers, bridges, car parks, terrain.
- Street View / Mapillary / photo spheres second, to check the
  photographer's exact viewpoint: building faces, angles, signs,
  road markings, poles, even cracks and discolouration in the road.
- Never conclude on one match. The OSINT Guide rule, repeated in
  several guides, is: at least two independent, fixed features must
  match the same spot, and nothing in the image may contradict it.
  Record coordinates and a screenshot of the matching imagery so
  someone else can reproduce the result.

Sources:
- https://www.osintguide.com/en/methods/geolocate-a-photo
- https://newsinitiative.withgoogle.com/en-gb/resources/trainings/google-street-view/
- https://firstdraftnews.org/articles/stunt-geolocation%E2%80%8A-%E2%80%8Averifying-the-unverifiable/

### Step 5 — Chronolocation (time) only if date/time are trustworthy
- SunCalc / Bellingcat ShadowFinder / ShadowTrace: given a known
  date and time, an object's height and its shadow length/angle give
  a ring / range of possible places, or confirm / reject a candidate.
- This fails if the date/time is a screenshot time, a UI clock, or
  a social-media upload time. Several guides warn that SunCalc
  itself is accurate, but the input values taken from open sources
  are often questionable.
- A mirrored/flipped image reverses text and layout; check text
  reads the right way round before using it.
- Season matters: vegetation, snow and satellite imagery may be
  from a different year/season than the photo.

Sources:
- https://bellingcat.gitbook.io/toolkit/~gitbook/pdf?page=YH2BaiGFm1nu1dHnBMEW&only=yes&limit=100
- https://tekkix.com/articles/security/2024/09/in-pursuit-of-shadows-image-geolocation-usi
- https://www.osintguide.com/en/methods/geolocate-a-photo

### Step 6 — If you are stuck, hand it to the crowd with context
r/wherewasthistaken / r/whereisthis, r/geoguessr, r/RBI and
Facebook travel groups are repeatedly named as the crowd layer.
The advice that recurs is: do not just dump a photo. Give era,
what you already know, what you have ruled out, and any family /
trip context. Specialists in those communities often know one
narrow thing very well — a train station in Japan, London brickwork,
a Welsh hotel — and that one local fact cracks a case that a
general model cannot.

Sources:
- https://www.boredpanda.com/where-was-this-photo-taken/
- https://www.rezaid.co.uk/how-to-find-the-location-of-a-photo-a-complete-guide/
- https://wintercyclingcongress2016.org/finding-a-location-from-a-picture-how-the-pros-actually-do-it-23s
- https://www.siberoloji.com/crowdsourcing-geolocation-on-social-platforms-for-osint-image-tracking/

## 2. Tools named repeatedly

| Tool / source | What it is used for | Caveat from the sources |
|---|---|---|
| ExifTool / EXIF viewers (Jeffrey's EXIF viewer, Forensically, browser EXIF extensions) | GPS, timestamp, camera model from the original file | Stripped by most social platforms; can be spoofed; verify visually |
| Google Lens / Google Images, Yandex Images, TinEye | Reverse image search; find where an image, or a similar image, already exists online | Works best for public / famous places; TinEye described as depreciated in one 2026 guide; Yandex noted as stronger for non-Western / Russian images; similar ≠ same |
| Google Maps / Google Earth Pro, satellite + 3D view | Layout matching, terrain, building shape, road/river geometry | Satellite date may differ from photo date |
| Google Street View, Mapillary, KartaView, photo spheres | Exact viewpoint matching, signs, poles, road markings, cracks | Coverage gaps; imagery may be newer/older than the photo and erase key features |
| Bellingcat OSM Search, Overpass Turbo | Query mapped features in combination (bridge + waterway + tall building, address number + city) | Needs a narrowed city/area first; raw OSM data has no heights or stalls |
| SunCalc, ShadeMap, Bellingcat ShadowFinder / ShadowTrace | Sun position, shadow length/direction, chronolocation | Needs a trustworthy date/time; perspective measurement is error-prone |
| GeoHints / GeoGuessr meta lists, geopinning.space, geometas.com | Country "metas": bollards, poles, plates, road lines, sign fonts, Google car colour | A meta is a country hint, not a street proof; look-alikes exist across neighbours |
| Maxar / Sentinel / Copernicus imagery | High-resolution satellite where Street View is absent | Cost / access varies; still cannot see facades or signs |
| InVID / WeVerify (video) | Keyframes, metadata, reverse search of video frames | Video only; not a photo locator by itself |

Sources for the table:
- https://www.osintguide.com/en/methods/geolocate-a-photo
- https://proxidize.com/blog/what-is-osint/
- https://maxintel.org/geolocation-osint-guide-2026.html
- https://ctf.support/osint/
- https://cartelwatch.net/resources/finding-a-place-from-pixels-a-guide-to-geolocation-osint-tools/

## 3. The GeoGuessr "meta" habit — why professionals memorise street furniture

Trevor Rainbolt (Georainbolt), the most cited practitioner in
these sources, is quoted as saying the first thing to learn is
bollards and telephone poles: each country has a pretty distinct
design. Other quoted metas: road-line style (triple white, dashed,
yellow vs white centre lines), sign colour and font, pedestrian
crossing style, licence-plate colour/format, driving side, soil
colour, vegetation, Google Street View car colour/generation, and
trash-can design for a city.

Concrete examples from the sources:
- Denmark: yellow top on a bollard.
- Netherlands / Luxembourg: yellow licence plates (in the EU-plate
  example in the OSINT Team guide).
- UK / Singapore: double yellow road lines.
- Thailand: left-hand driving, angular bollards, small holes running
  vertically up utility poles; Sri Lanka: yellow rear plates and
  holey poles — a look-alike trap.
- Uruguay: white plates, white-painted wooden sign posts with
  square holes, white-based bollards, pampas grassland, mountain-
  shaped utility poles.
- Concrete poles in Australia are, in one quoted tip, mostly in
  Victoria; a black sticker + left-hand driving + tropical look
  points to mainland Malaysia; a blue sticker on a pole points to
  France.

These are public advice, not laws of nature. Every meta list in the
sources also warns about neighbours sharing a meta, and about
Street View generation / year changing the look.

Sources:
- https://www.northcountrypublicradio.org/news/npr/1107628764/google-maps-has-become-a-game-with-geoguessr-and-trevor-rainbolt-has-mastered-it
- https://theprint.in/world/meet-trevor-rainbolt-the-geolocation-whiz-who-can-find-anything-even-your-will-to-live/1632828/
- https://geopinning.space/en/rule/cs_america/uruguay/
- https://geopinning.space/en/rule/asia/thai/
- http://geometas.com/learn/south_east_asia

## 4. Concrete solved cases — what clue actually cracked each one

### Case 1 — Amsterdam rooftop: a business logo + OSM feature combination
- Photo: a rooftop view with a waterway, a bridge, a large 10+
  storey building and a road.
- Cracking clues: (a) a building logo read, with enlargement, as
  "YVIE.COM" — searched, found to be an Amsterdam apartment-rental
  company; (b) a second sign, "CBOX" / "CONSTRUCTION", also with an
  Amsterdam facility.
- Method: Bellingcat OSM Search inside Amsterdam for waterway +
  bridge + 10+ storey building + road; result 11 matched, checked in
  satellite view: courtyard, tall circular building (the camera
  building), bridge, tall building, and the river's left bend.
- Answer given in the write-up: rooftop of the Sir Adam Hotel,
  Overhoeksplein 7, 1031 KS Amsterdam, Netherlands,
  52.38405739914624, 4.902283051785693.
- Lesson: one readable business name narrows to a city; a feature
  combination, not the logo alone, gives the exact viewpoint.
- Source (secondary write-up, not a Reddit thread):
  https://hackernoon.com/how-i-accepted-a-osint-geolocation-challenge-and-won

### Case 2 — Spain dog park: vegetation + a word + a municipal list + elimination
- Photo: mountains, pavement, Mediterranean vegetation, a sign
  with a dog symbol and the word "Canino".
- Cracking clues: (a) vegetation searched by image search →
  Mediterranean region; (b) "Parque Canino" = dog park, Spanish →
  Spain; (c) reverse image search gave a similar image from
  San Lorenzo de El Escorial — a lead, not a proof.
- Method: elimination. The municipality had an interactive map of
  all its dog parks; the author deleted dog parks one by one until
  one remained, then confirmed it in Google Street View / Google
  Earth with a side-by-side comparison.
- Lesson: a generic place type ("dog park") becomes solvable only
  when an official list turns it into a finite elimination set.
  The author stresses this took hours and patience, and that
  Street View imagery can also erase key features.
- Source (secondary guide, describing a challenge image):
  https://www.osintteam.com/you-want-to-geolocate-an-image-a-guide-on-how-to/?sfnsn=mo

### Case 3 — Rossosh, Russia: road markings + poles + a crack in the road
- Photo: a 9S470 self-propelled command post vehicle, apparently
  with almost no useful background. A VK version already carried
  coordinates for Rossosh (50.202944, 39.510314), but the author
  insists coordinates alone are not proof.
- Cracking clues, in Street View: (a) the vehicle sits between two
  sets of dashed lines, the far set extending further right than
  the near set — that fixes camera side and direction; (b) a white
  pole barely visible behind a tyre, also in Street View; (c) a
  pole in the top-left corner, also in Street View; (d) the
  decisive, unusual feature: a crack running through the middle
  dashed line, with a patch of discolouration around it, matching
  Street View exactly.
- Lesson, quoted in the article: individually these features are
  not uncommon; combined, and with one unusual feature, they
  establish the exact location. This is the "two independent
  features + nothing contradicts" rule in practice, and it works
  even when the photo looks empty.
- Source (Bellingcat / First Draft republication):
  https://firstdraftnews.org/articles/stunt-geolocation%E2%80%8A-%E2%80%8Averifying-the-unverifiable/

### Case 4 — Prague, Centrum Chodov: global bus + yellow tower, local bus-station roof
- Photo: a view from inside a building, with a red-and-white bus,
  a tall yellow tower group, a green motorway sign with a
  single-digit number, and a strange tent-like roof leading to a
  bridge over the motorway. The aim was not only the city but the
  floor the photo was taken from.
- Cracking clues: (a) global: bus livery searched country by
  country (Poland, Slovakia, Czech Republic) — Prague, Brno and
  Bratislava all survived at first; (b) motorway sign eliminated
  Brno; (c) the tall yellow building searched as "tall yellow
  building + Prague" → Hotel Opatov; (d) Google Maps 3D around
  Hotel Opatov gave motorway + tower blocks + single-digit
  motorway → Centrum Chodov, Prague.
- Local confirmation: the "tent" was the bus-station roof, matched
  in Street View with a bus in the same place and colour scheme;
  the motorway sign matched in Street View, showing exit for
  motorway 2; the floor was narrowed by a centre floor plan
  (only cafes on floors 1–2) and a Facebook photo of Page Cafe,
  Centrum Chodov, matching tables, chairs, bus-station roof and
  book cages.
- Lesson: a hunch ("Eastern Europe, concrete tower blocks") is
  allowed as a starting direction, but the author insists the
  conclusion must be reproducible from objective evidence, and
  that working big→small, then confirming with local indicators,
  is what makes it reproducible.
- Source (Quiztime / Nixintel write-up):
  https://nixintel.info/osint/where-in-the-world-global-and-local-identifiers-quiztime-12th-sept-2019/

### Case 5 — Jack Harlow album cover, Louisville: trash cans + a house number + OSM addresses
- Photo: rapper Jack Harlow's "Jackman" album cover, shot in a
  back alley with trash cans and a shed numbered "1948".
- Cracking clues: (a) hometown hypothesis: Harlow represents
  Louisville, Kentucky; a background plate looked vaguely like a
  Kentucky plate; (b) trash cans are city-specific — a search for
  "Louisville trash cans" confirmed the cans in the photo belong
  to that city; (c) "1948" as a street number, fed to Overpass
  Turbo (OpenStreetMap) to list all 1948 addresses in Louisville.
- Method: take those coordinates into Google Maps / Street View
  and check each one, looking at building shape and remembering
  the photo was in an alley behind the addresses, not on the main
  street.
- Lesson: a house number is useless alone and powerful combined
  with a city hypothesis + a municipal-style dataset (OSM
  addresses) + Street View checking. Rainbolt himself is quoted
  as saying most cases do not give you an address this cleanly
  and take much more research.
- Source (PetaPixel report of Rainbolt's tutorial video):
  https://petapixel.com/2023/07/28/youtuber-shows-how-to-find-the-location-of-any-photo-in-two-minutes/

### Case 6 — r/wherewasthistaken, reproduced: Kalkan Bay, Turkey, via photo spheres
- Photo: a person silhouetted by the ocean at sunset.
- Cracking clue: a Reddit user (Broken_Syntax_01, as reproduced)
  pointed to photo spheres close to the location and gave the
  answer as the bay just northwest of Kalkan Beach Park, with
  coordinates 36°15'31"N 29°24'10"E.
- Lesson: user-generated photo spheres on Google Maps are a
  separate imagery layer from Street View cars, and for coasts,
  bays and viewpoints they are often the layer that cracks the
  case.
- Source (Bored Panda reproduction of r/wherewasthistaken threads;
  direct Reddit thread not opened in this session):
  https://www.boredpanda.com/where-was-this-photo-taken/

### Case 7 — r/wherewasthistaken, reproduced: Herengracht, Amsterdam, via building shape
- Photo: an old snowy street / canal scene with a horse-drawn
  carriage.
- Cracking clues, as given by user boxtylad (reproduced): the
  corner building faces left, not into the canal to the right;
  it is an unusual double-gabled building, not two separate
  buildings; the buildings to its left have flat roof profiles,
  unusual in Amsterdam where stepped/peaked gables are normal;
  a kiosk with a conical top in the foreground is still there,
  as is the lamp in front of it; the canal is a T-intersection,
  seen along its curve, not just across it.
- Answer given: Herengracht, near 384, just north of the
  intersection with Leidesgracht, Amsterdam, with an approximate
  Street View link and a note that the exact original angle
  cannot be reproduced in Street View, so several nearby
  viewpoints must be bounced between.
- Lesson: old photos are solved by shape anomalies (double gable,
  flat roofs, kiosk, T-junction), not by colour or by a sign, and
  an honest answer admits when the exact angle is unavailable.
- Source (same Bored Panda reproduction):
  https://www.boredpanda.com/where-was-this-photo-taken/

### Case 8 — r/wherewasthistaken, reproduced: Crescent Road, Poole, via older Street View
- Photo: an old house captioned on the back "Raithby, Branksome,
  Dorset", belonging to a relative.
- Cracking clue: user Figusto (reproduced) gave Crescent Road,
  Poole (the Branksome area of Poole), noting the current Street
  View shows the house with scaffolding, but an older Street
  View shows the house that used to be known as Raithby, plus a
  historical note about a former resident.
- Lesson: always check older Street View dates. The current view
  can hide the match; the historical view can reveal it.
- Source (same Bored Panda reproduction):
  https://www.boredpanda.com/where-was-this-photo-taken/

## 5. Common mistakes — repeated across Reddit-style threads and guides

1. **Concluding on one match.** A building, a mountain or a road
   shape alone is not a proof. Coincidental resemblance is common.
   Require a second independent feature.
2. **Trusting the caption / post metadata as scene evidence.**
   A caption, account name, or "Today" label is post metadata, not
   a street sign. A repost, a wrong caption, or a deliberate lie
   (the parent project's Komlapur test is a live example of this
   failure mode) will mislead any method that treats text on the
   post as text in the scene.
3. **Trusting EXIF without verification.** GPS can be stripped,
   edited, spoofed, or simply from a different file. Verify against
   visible features.
4. **Using a screenshot clock / UI as a scene time.** Phone UI
   (time, battery, likes, Follow, comment bar) is not scene
   evidence and must never feed a shadow / SunCalc calculation.
5. **Reading a generic label as a proper name.** The parent
   project's "Fruit Market" → "Falgun Bazar" misreading is the
   same class of error as reading a slogan fragment as a place
   name. If a word is not legibly readable, do not quote it.
6. **Ignoring season, date drift, and Street View age.** Buildings
   are demolished, scaffolding appears, satellite imagery is from
   another year, and a market road can look different in the
   morning (auction) vs the afternoon (empty).
7. **Applying a country-level rule at city level.** "India is
   allowed" does not save Mumbai for a Bengali market street;
   "Old Dhaka is low-rise" does not rule out a modern tower at
   the bridge end of a 2 km market corridor. Stereotypes overfit.
8. **Accepting an AI / model score as verification.** Multiple
   guides warn that AI geolocation performance swings between
   model versions, and that a model score (e.g. satellite 0–10)
   is not a geometric match. Use AI / models to generate
   candidates; prove them with maps, Street View and at least one
   independent visual match.
9. **Posting private photos or identifying people.** Several guides
   explicitly limit this workflow to public / own photos, news
   verification, and historical puzzles — not tracking private
   individuals, homes, or children. The crowd layer is powerful
   precisely because it is public; that power is also the risk.
10. **Hiding the denominator.** Cherry-picking solved cases,
    tuning on the test photo, or reporting only the run that
    worked is treated in the OSINT community as invalidating the
    result. The first scored run is the run.

Sources for this section:
- https://www.osintguide.com/en/methods/geolocate-a-photo
- https://www.osintteam.com/you-want-to-geolocate-an-image-a-guide-on-how-to/?sfnsn=mo
- https://cartelwatch.net/resources/finding-a-place-from-pixels-a-guide-to-geolocation-osint-tools/
- https://www.boredpanda.com/where-was-this-photo-taken/

## 6. What this means for the parent project's photo-locator

Translated into rules that match the Reddit / OSINT practice above:

- **Evidence list first, map second.** No candidate before a
  written clue list, with scene text, post text and UI text kept
  in three separate columns.
- **Global → local, never city-centre guessing.** Country/region
  from script/plates, city from a business/address/object list,
  street from a feature combination (OSM / Overpass), exact
  viewpoint from Street View / photo spheres / Mapillary.
- **Two independent fixed features, or no pinpoint.** A road
  crack + a pole (Rossosh), a tower + a river bend (Amsterdam),
  a bus-station roof + a motorway sign (Prague) — that is the
  bar. A single "looks like" score is not a pinpoint.
- **Elimination is a first-class output.** A municipal list
  (dog parks, addresses, markets) that lets you delete candidates
  is more valuable than another model guess.
- **Older Street View is a tool, not a footnote.** Check it
  whenever the current view does not match.
- **Photo spheres and Mapillary matter where Street View cars
  do not go** — coasts, market lanes, pedestrian walkways.
- **Shadow work needs a real date/time.** Never feed a screenshot
  clock into SunCalc / ShadowFinder.
- **Crowd + local knowledge is a legitimate last step**, with
  context supplied, not a failure of the tool — provided the
  answer is then verified with a map link, not just upvoted.

## 7. Public advice vs unverified claims — separation table

| Claim | Status in this report |
|---|---|
| EXIF first, then verify visually; social platforms strip GPS | Public advice, corroborated by multiple independent guides |
| Two independent features + no contradiction = geolocated | Public advice, stated as a rule in the OSINT Guide and demonstrated in Rossosh / Amsterdam / Prague cases |
| Bollards / poles / plates / road lines as country metas | Public advice, with named examples, but look-alike traps explicitly noted (Thailand vs Sri Lanka, etc.) |
| Rainbolt's Louisville trash-can + 1948 + Overpass method | Reported tutorial, via PetaPixel; method is reproducible, exact alley not independently re-verified in this session |
| r/wherewasthistaken cases (Kalkan, Herengracht, Crescent Road) | Reproduced Reddit answers via Bored Panda, with usernames; direct Reddit threads not opened, so treat coordinates / street names as reproduced, not as independently re-checked here |
| Crowdsourced anecdotes in secondary articles (e.g. a Ping An skyscraper floor, a New Zealand beach found over days) | Unverified anecdotes from a secondary article; NOT used as concrete solved cases above, because no primary thread or map link was opened to check them |
| Any claim that a free AI model alone "pinpoints" a photo | Contradicted by the guides above; AI is treated as candidate generation, not proof |

## Sources — every URL used in this report

- https://www.osintguide.com/en/methods/geolocate-a-photo
- https://www.osintcurio.us/2020/11/01/ten-minute-tip-image-geolocation-part-1/
- https://www.osintteam.com/you-want-to-geolocate-an-image-a-guide-on-how-to/?sfnsn=mo
- https://hackernoon.com/how-i-accepted-a-osint-geolocation-challenge-and-won
- https://nixintel.info/osint/where-in-the-world-global-and-local-identifiers-quiztime-12th-sept-2019/
- https://firstdraftnews.org/articles/stunt-geolocation%E2%80%8A-%E2%80%8Averifying-the-unverifiable/
- https://petapixel.com/2023/07/28/youtuber-shows-how-to-find-the-location-of-any-photo-in-two-minutes/
- https://www.boredpanda.com/where-was-this-photo-taken/
- https://www.northcountrypublicradio.org/news/npr/1107628764/google-maps-has-become-a-game-with-geoguessr-and-trevor-rainbolt-has-mastered-it
- https://theprint.in/world/meet-trevor-rainbolt-the-geolocation-whiz-who-can-find-anything-even-your-will-to-live/1632828/
- https://www.rezaid.co.uk/how-to-find-the-location-of-a-photo-a-complete-guide/
- https://cybergopal.medium.com/how-to-geolocate-a-photo-using-osint-a-beginners-guide-14e7d4f99990
- https://newsinitiative.withgoogle.com/en-gb/resources/trainings/google-street-view/
- https://proxidize.com/blog/what-is-osint/
- https://maxintel.org/geolocation-osint-guide-2026.html
- https://ctf.support/osint/
- https://cartelwatch.net/resources/finding-a-place-from-pixels-a-guide-to-geolocation-osint-tools/
- https://bellingcat.gitbook.io/toolkit/~gitbook/pdf?page=YH2BaiGFm1nu1dHnBMEW&only=yes&limit=100
- https://tekkix.com/articles/security/2024/09/in-pursuit-of-shadows-image-geolocation-usi
- https://geopinning.space/en/rule/cs_america/uruguay/
- https://geopinning.space/en/rule/asia/thai/
- http://geometas.com/learn/south_east_asia
- https://wintercyclingcongress2016.org/finding-a-location-from-a-picture-how-the-pros-actually-do-it-23s
- https://www.siberoloji.com/crowdsourcing-geolocation-on-social-platforms-for-osint-image-tracking/

No other file was written. No API key, private account, or private
data was used or recorded.
