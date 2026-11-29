# How real professionals find a photo location — from Facebook and other social posts

Research only. No code was built for this report, no private account was
accessed, no API key was used, and no private personal data is included.
All methods below are public-only. Where a public guide suggests a
technique that could breach a platform's terms, bypass a login, or
identify a private person, this report flags it as out of scope for the
Photo Locator, even if the guide mentions it.

## 1. The professional rule before any tool

Professionals do not start with a guess and then look for support.
The repeated professional pattern, in the sources below, is:

1. **Extract** — list what is actually visible and what metadata
   actually exists, separately from what a caption claims.
2. **Research** — turn those clues into candidate places, using
   search and maps.
3. **Verify** — prove a candidate with an independent visual match,
   and record the steps so someone else can repeat them.

The OSINT At Home teaching series states this as "extract, research,
verify" for every image, however simple or complex the task looks.

The Global Investigative Journalism Network (GIJN) version, for
bystander video, starts with questions before tools: provenance
(where did this first appear, can the original upload be traced?),
time and date (do weather, lighting and shadows match the claimed
time and place?), location (are landmarks, signage and street layouts
consistent with the claimed location?), technology, behaviour, and
physics (do reflections, shadows and fine details hold up?).

A beginner geolocation guide puts the same test in one line: a
finding is only complete if at least three independent pieces of
evidence support it, no evidence contradicts it, and someone else
could repeat the steps and get the same result.

That last point is the difference between a professional result and
a model guess: a guess cannot be repeated from the evidence, because
there is no evidence trail.

## 2. Archive first — social posts disappear, and platforms degrade them

GIJN's first practical instruction is to save the material
immediately, in its original form, because social posts get deleted,
platforms compress and strip metadata, and screen recordings degrade
quality and strip metadata further. Suggested public archiving routes
in that guide are the Wayback Machine, Archive.today, and tools that
log and timestamp pages visited during an investigation.

For the Photo Locator this means, before any analysis:

- Keep the exact file the user supplied, with its hash, size and
  format, and note whether it is a camera original, a downloaded
  social copy, or a screenshot of a post.
- Do not treat a screenshot's phone UI as scene evidence. In the
  fruit-market screenshot already tested in this project, the status
  bar, likes, Follow button, comment bar and "2:09" clock are viewer
  and app state, not the photographed scene. The same warning applies
  to any Facebook screenshot: the UI layer, the caption layer, and
  the photographed scene are three different layers, and only the
  third is location evidence.
- Record the post URL, page/group name, post date and caption
  separately from the image, and mark each as "post metadata, not
  scene evidence" until it is corroborated.

## 3. Metadata: check it in 30 seconds, then expect it to be gone

EXIF (Exchangeable Image File Format) can contain camera make and
model, exposure, date/time, and, if location was on, GPS coordinates.
Tools named in the guides include ExifTool and Jeffrey's Image
Metadata Viewer.

The crucial Facebook-specific fact, repeated across independent
sources, is:

- Facebook strips most EXIF metadata, including GPS, camera model
  and timestamp, from photos uploaded to feed posts, Pages, Groups,
  Marketplace and Reel covers, when it recompresses and resizes them
  for display.
- The same is reported for Instagram and X/Twitter. A downloaded
  Facebook copy therefore normally carries no GPS to read.
- Stripping the public copy does not prove the platform deleted the
  original from its own servers, and it does not mean the platform
  cannot infer location from other signals (check-ins, captions,
  image recognition, past behaviour). An investigator must not claim
  "no EXIF, therefore no location risk" or "no EXIF, therefore the
  photo is untraceable".

And a warning that applies to every EXIF hit, even from a camera
original: EXIF is unsigned, editable and forgeable. One recent EXIF
guide puts it bluntly: metadata is a lead, never a verdict. It must
be corroborated against the pixels and against the world. A GPS tag
that contradicts the visible scene (wrong language, wrong vegetation,
wrong architecture) should be distrusted, not obeyed.

For the Photo Locator, the correct handling is already in the MVP:
EXIF GPS is a fast path only when present in the supplied original;
a Facebook/social copy with no GPS is not a failure, it is the
normal case, and the investigation must then move to visual and
social evidence.

## 4. Visual anchors: what professionals actually read in the pixels

The guides converge on the same clue categories, in roughly this
order of discriminating power:

- **Static clues (best):** mountains, rivers, building shapes,
  bridges, road layout, skyline, distinctive roofs, intersections.
- **Cultural clues:** language and script on shop boards, vehicle
  lettering, currency, uniforms, flags, shop names, logos.
- **Infrastructure clues:** electric poles, road markings, bollards,
  traffic lights, rail tracks, guardrails, lamp posts, pavement tiles.
- **Nature clues:** plant species, soil colour, climate, sea or lake,
  terrain.
- **Dynamic clues (weakest, use with caution):** parked vehicles,
  posters, crowds, temporary stalls. They can help with time, but
  rarely pinpoint a place, because they move.

The working method is general-to-specific: continent/country from
script, driving side, vegetation and architecture; region/city from
regional signs, terrain and building style; street/building only
from satellite and street-level matching. A partial business name,
a pharmacy logo, or a bus-stop design is repeatedly cited as enough
to identify a city, because those designs are locally specific in a
way that "containers and a high-rise" are not.

For a market photo, the professional question is therefore not
"does this look like Dhaka?" but "what in this frame exists on one
road and not on the rival road?" — a sign, a company name, a
warehouse front, a bridge, a rail line, a riverbank, a specific
tower-and-shell skyline from one viewpoint. If no such separator is
in the frame, the honest output is a ranked corridor, not a pinpoint.
That is exactly where the Badamtoli test landed.

## 5. Reverse image search: provenance before geography

Reverse search answers "where has this image appeared before?",
which is often more valuable than "what does this look like?":

- **Google Lens** — general results and landmarks.
- **TinEye** — earliest known appearance, useful for catching a
  reused old photo under a new caption.
- **Yandex Images** — repeatedly described as strong for scenes and
  for visually similar locations, and for OCR of text in images.
- **Bing Visual Search** — a second index, in case the first misses.

The professional use is: if the same image appeared last year with a
different caption, the new claim is already false. If nothing
appears, that does not prove the claim true — it only means the
investigator moves to manual matching.

Two limits that matter for this project:

1. A screenshot frame, especially a cropped social-video frame, is
   rarely indexed as an exact match. Similar images are not matches.
   Only an exact or near-duplicate, with a source page that itself
   names a place, counts as provenance evidence.
2. Reverse search must be run on the **scene, cropped of UI and of
   faces**, for a location question. Running a face-recognition
   search to identify a private person in the photo is a different,
   far more sensitive act, and is out of scope for a location tool.
   Several guides mention face-search engines; this report does not
   recommend them for the Photo Locator, because the question here
   is "where is this place?", not "who is this person?"

## 6. Facebook-specific methods: posts, pages, groups, comments, events

Facebook is different from a general web search because so much of
its useful material is inside posts, pages, groups and comments, and
because its own search has been deliberately narrowed over time.

### 6.1 What changed, and why old tutorials mislead

- Facebook paused key Graph Search features in June 2019.
- Meta switched off CrowdTangle after 14 August 2024.
- A 2026 Facebook OSINT guide notes that investigators now find
  public profiles, posts and groups mainly through search-engine
  operators, DuckDuckGo `inurl:` queries (Google is reported to no
  longer execute `inurl:` reliably), keyword tools and web archives,
  and only then read the profile or post itself.
- Facebook's own search is reported to be incomplete: it will not
  necessarily show every result matching the criteria. Absence from
  Facebook search is therefore not evidence of absence.

Any Photo Locator feature that depends on "search Facebook and you
will find it" must be designed around that incompleteness, not
around the old Graph Search promise.

### 6.2 Facebook's own search filters (public content only)

The PageFreezer Facebook OSINT guide documents Facebook's built-in
filters, which are the legitimate starting point:

- **Posts:** recent posts, posts you have seen, date posted (year),
  posts from (you, friends, anyone, pages/groups you follow, public
  posts), tagged location.
- **Photos:** posted by (anyone, friends, you, friends and groups),
  photo type, tagged location, date posted.
- **Videos:** relevance or most recent, date posted, live.
- **Pages:** location (anywhere or a city), category (local business
  or place, company, brand, artist, public figure, and others).
- **Places:** open now, delivery, takeout, location, visited by
  friends, price.
- **Groups:** city, near me, public groups, my groups.
- **Events:** dates, location, category, popular with friends, online.
- **Marketplace:** category, location radius, price, condition.
- **People:** friends / anyone / friends of friends, city, education,
  work.

For location work, the useful filters are tagged location, date
posted, pages by city and category, places by location, and public
groups by city. A tagged location is a claim by the poster, not a
measurement: it can be wrong, old, or a business page location
rather than the photo's location, so it must be corroborated with
the scene.

### 6.3 Search-engine operators and historical post search

When Facebook's own search is insufficient, professionals use:

- `site:facebook.com` plus a quoted name, username, keyword or
  place, to find publicly indexed profiles, pages and groups.
- Keyword + date tools for historical posts. The best-known example
  in the journalism literature is **Who Posted What?**
  (whopostedwhat.com), created by Bellingcat investigator Henk van
  Ess. It lets an investigator search for a keyword on a specific
  day, month or year, and, from a profile URL, derive a numeric
  Facebook ID that can then be used to search that profile's posts
  for the same keyword. GIJN's toolbox describes exactly this use:
  take the local word for a town, search it on the date of an event,
  and shortlist posts that might be relevant, pending further
  verification.
- Related historical tools named in the guides include graph.tips
  (the successor interface to the old Graph Search style queries)
  and "Search is Back" style filters for people and events by
  location, gender, job, school or language. These tools' availability
  changes frequently; a professional checks whether a tool still
  works before relying on it, and never treats a tool's absence of
  results as proof.

For the Photo Locator, the legitimate Facebook-specific addition
is therefore narrow and user-gated:

- Only if the user supplies the original post link, or explicitly
  asks for a public-post search for a named public page, search
  that page's public posts for the same scene, caption, or market
  name, with date filters.
- Never search a private profile, a private/hidden group, or
  friends-only content. Never join a group to extract material that
  was not public. Never use a scraped or leaked dataset.

### 6.4 Pages, groups, comments and events as location evidence

- **Pages** are the most useful Facebook object for a place
  question: a market, shop, warehouse or transport company page is
  a public business/place, with a category, a city, and often a
  history of posts from the same location. The same scene posted by
  the same page on other dates can supply the missing separator
  (a sign, a crate, a bridge) that one frame lacks.
- **Groups as a phonebook:** investigative journalists quoted by
  GIJN/ProPublica describe using visible community groups to find
  people on the ground who care about a local issue — for example,
  searching a neighbourhood name, street name or district to find
  eyewitnesses, or a local community page for that area. For a
  market photo, the equivalent is a public local-traders or
  market-area group, read as a source of local knowledge, not as
  proof by itself.
- **Comments often reveal more than the post.** Guides on deep
  social investigation stress that public comments show opinions,
  communication style and circles of interest far better than a
  curated main post, and that check-ins and mentions in comments
  can reveal movement patterns. For location, a comment naming a
  road, bridge, warehouse or neighbouring market is a lead to be
  checked against maps, not a conclusion. A comment can also be
  wrong, joking, or about a different photo.
- **Events and Marketplace** are useful only when the place is the
  point: an event with a date and a location, or a Marketplace
  listing with a location radius, can corroborate a corridor, but
  neither proves that a specific photo was taken there.
- **Profiles, timelines and friend lists** are the most sensitive
  Facebook material. A profile can show biography, workplace,
  education, timeline activity, photo collections, check-ins and
  group memberships, and friend lists are often public even when a
  profile is otherwise private. Professionals use this for
  accountability journalism about public figures, with editorial
  oversight. For a general photo-location tool, profiling a private
  person to locate their photo is out of scope. The tool's question
  is about a place; it should stop at the place.

### 6.5 Cross-platform pivots — useful, and the easiest place to overreach

Guides describe pivoting from one public identifier to another:
the same username, the same profile photo, the same rare phrase or
emoji, the same photo on another platform, an archived version of a
profile that was later edited or deleted (Wayback Machine,
Archive.today). A subject who listed one city two years ago and
another today, or who reposts the same photo under a different name,
leaves a trail that can be followed across platforms.

The professional discipline is to pivot only as far as the
location question requires, and to stop before the pivot becomes a
profile of a private person: their routine, their home, their
family, their workplace. The OSINT ethics literature is explicit
that aggregation across platforms can create a far more detailed
picture than any one post intended, and that this is precisely
where a location investigation can slide into surveillance. The
Photo Locator should therefore log only place-relevant pivots
(same photo on a public market page, same market name in a public
group, same road in a public video) and discard person-relevant
pivots.

## 7. Map verification: the step that turns a candidate into a location

Once a candidate area exists, professionals verify it against the
world, not against another guess:

- **Google Earth Pro** — compare terrain, buildings and landmarks
  against satellite imagery, including historical imagery to check
  whether a scene matches a claimed date.
- **Google Street View** — match street-level details: storefronts,
  road markings, utility poles, guardrails, pavement, building
  fronts. Historical Street View can show how a location changed.
- **OpenStreetMap and Overpass Turbo** — search for combinations
  of mapped features near each other (for example, a market next
  to a river bend, a station next to a road, a bridge next to a
  warehouse). Bellingcat's OpenStreetMap search tool is built for
  exactly this: narrowing a search when the clues are limited.
- **Mapillary / KartaView** — crowdsourced street-level imagery,
  especially useful where Google coverage is thin, for rural roads,
  industrial sites, and neighbourhoods that change faster than
  camera cars revisit them.
- **SunCalc, ShadowMap, and Bellingcat's ShadowFinder /
  ShadowTrace** — use shadow angle and sun position to test time
  and, sometimes, latitude. ShadowFinder needs a measured object,
  its shadow, and a reliable date and time. This is a powerful
  falsifier, and also the easiest to misuse: a screenshot UI clock
  is not a capture time, a post date is not a capture date, and a
  screenshot EXIF date is a file date. Without a trustworthy
  capture time, shadow math must be refused, not fudged.
- **Satellite archives** — Copernicus, NASA Worldview, EarthExplorer
  and similar viewers supply land use, road and building layout,
  and change over time. Satellite layout can filter candidates; it
  cannot see a shop sign, a pavement tile, or a truck's lettering,
  so a satellite "score" is never, by itself, a location proof.

The GIJN/Poynter summary of the professional standard is that
60–70% of visual forensics is human, not tech: reporters who look
closely and ask the right questions, not a tool that outputs a pin.
AI geolocation is now part of the workflow — a recent Bellingcat
test of 24 large language models found one model outperforming the
others on photo location — but the same researchers cautioned that
AI geolocation still requires human verification. The correct role
for AI in this project is therefore candidate generation and
transcription, never final verification of its own guess.

## 8. Crowdsourcing: Reddit, Discord, and community geolocation

When an investigator is stuck, the community route is well
documented:

- **Reddit:** r/whereisthis and r/geopuzzle for dedicated
  geolocation challenges, r/OSINT and r/Intelligence for tool and
  technique discussion. Threaded discussion and upvoting surface
  the strongest analysis, but the process is slower than real-time
  platforms and requires active engagement.
- **X/Twitter hashtags** such as #geolocation, #whereisthis and
  #osint for quick queries, at the cost of character limits and
  shallow discussion.
- **Discord servers** dedicated to OSINT and geolocation challenges,
  and specialised Facebook groups for geolocation techniques.
- **Practice communities:** GeoGuessr for regional clues,
  Bellingcat tutorials and challenges, Quiztime social puzzles,
  and Trace Labs events that use OSINT skills to help find missing
  people.

The professional rules for crowdsourcing a photo are:

- Share a high-quality, clearly visible image, with context, but
  remove geotags and identifiable information first.
- Do not post a private person's photo, a photo of a home, or a
  photo that could identify a vulnerable person, to a public
  puzzle community.
- Treat community answers as leads, not verdicts: a popular answer
  can be wrong, and a biased crowd can converge on a wrong place
  (the same failure mode as a biased agent in the earlier tests).
- Record who proposed what, and what evidence they cited, so the
  final report can show the chain, not just the winning guess.

For the Photo Locator, crowdsourcing is not a feature to build
into the MVP, but it is a useful external check: a photo that the
system cannot separate (Badamtoli vs Karwan Bazar, 1 point apart)
could be posted, with the user's permission and with faces and
personal data removed, to a geolocation community, and the
community's cited evidence — not its vote — could then be tested
against maps.

## 9. YouTube and tutorial learning: what professionals actually teach

The most cited free tutorial series in the sources is Bellingcat's
**OSINT At Home** (YouTube playlist), including:

- #1 starting an investigation with image reverse search
- #2 five ways to find EXIF/metadata in a photo or video
- #4 identify a location from a photo or video (geolocation)
- #5 creating a panorama from a video for geolocation
- #6 find when an image was taken with satellite imagery
- #8 calculate time using shadows in a photo or video
- #9 top free satellite imagery sources
- #12 pull text from an image and use it in search
- #13 using mountains to geolocate
- #16 top five tools in Google Earth Pro
- #20 four best image reverse search tools
- #24 find where, when, what and who in a photo

Other tutorial sources in the same tradition teach the same
sequence with Google Earth Pro and Canva reconstructions, SunCalc
for shadow time, and practice on real footage (for example, CNN
footage in a "Let's Geolocate" episode) rather than on theory
alone. The recurring teaching point is to practise on known
photos first — your own library, GeoGuessr, Bellingcat challenges —
so that you learn what clues you are accidentally giving away, and
what a strong anchor looks like, before you are trusted with an
unknown photo.

For this project, the tutorial lesson that matters most is
**panorama and multi-frame recovery**: a single screenshot frame
is the weakest possible input. If the source was a video, other
frames, a stitched panorama, parallax, and audio can supply the
separator that one frame lacks. A level-10 tool should therefore
ask, when the input is a screenshot, "is there an original video
or a second angle?" — and treat a single frame as a capped-evidence
case until that question is answered.

## 10. What professionals warn NOT to do

This section is as important as the methods above, because most
public guides mix legitimate techniques with risky ones.

**Do not doxx.** Publishing a private person's home address, phone
number, daily routine, or other identifying information, with the
intent to harass, threaten or extort, is the clearest misuse of
OSINT. The journalism ethics protocol cited here draws the line
explicitly: identifying a public figure responsible for a
documented atrocity, or the owner of a shell company linked to
corruption, is accountability journalism; publishing a private
individual's home address or routine is not. The same rule applies
to a photo-location tool: a place (a market, a road, a warehouse)
is a legitimate answer; a person's home, routine or identity is
not.

**Do not stalk or surveil.** Do not use geolocation to find where
a private individual is, to track their movements, or to expose
their home. Do not geolocate images of people's homes to hassle
them. The beginner guide's ethics list is short and direct: do not
use it to find out where private individuals are, do not expose
homes, be cautious with unconfirmed claims because a wrong
location can put innocent people at risk, and follow platform
rules and data-protection law (GDPR, India's DPDP Act, and local
law in general).

**Do not publish an unconfirmed location as a fact.** OSINT
findings are a lead, not a conclusion, until they are corroborated.
Crowdsourced investigations have a documented history of biased
results, misidentifications, doxxing, and even sabotaging ongoing
investigations when a crowd is unsupervised. Expert supervision,
tight control of information, and a rule that a finding is not
published until it is verified, are the mitigations named in the
research literature.

**Do not bypass access controls.** Do not hack, break the law,
scrape behind a login, use a leaked dataset, or use a tool that
requires circumventing a platform's authentication to reach
private content. Some public guides describe scraping tools and
proxy rotation to evade Facebook blocking; those techniques are
out of scope for this project, even if they are described as
"OSINT tools". Public-only means: if a normal user, without a
login trick, cannot see it, the tool does not use it.

**Do not use face recognition on private people.** Face-search
engines that match a face across the web are powerful for
catfishing and impersonation cases, and dangerous for location
work: they answer "who is this?" when the question was "where is
this?", and they create a person-profile as a side effect. For
the Photo Locator, faces in a market photo should be treated as
population-level context at most, and never as an identifier to
search.

**Do not trust a single source, a single model, or a single
caption.** EXIF can be forged, captions can be reused, check-ins
can be old, reposts can carry a new location, and AI geolocation
models vary sharply between versions. The professional standard is
multiple independent sources, a falsification check (what evidence
goes against the theory?), and a repeatable evidence trail. A
model that always answers something, with no error bars and no
provenance, fails that standard by design.

**Do not strip privacy by accident.** Before sharing a photo for
help, or before publishing a report, remove EXIF yourself (do not
rely on the platform to do it), crop or blur house numbers, plates
and identifying features in sensitive images, do not post while
still at the location, and do not post a photo whose background
reveals a home, school, or workplace that was not the subject.

## 11. What this means for the Photo Locator, concretely

Mapping the professional workflow onto the current MVP, the
Facebook/social additions that are legitimate, public-only, and
actually discriminating are:

1. **Provenance layer (new, cheap):** archive the supplied file,
   record its source type (original / social download /
   screenshot), separate UI, caption and scene into three layers,
   and never let UI text or caption text enter the scene-evidence
   score.
2. **Reverse search on the cropped scene (new, user-gated):**
   Google Lens, TinEye and Yandex on the scene only, UI and faces
   cropped out, with exact/near-duplicate as the only provenance
   hit. Do not upload a user's photo automatically; ask first.
3. **Public-page search (new, user-gated):** if the user supplies
   a public page link, search that page's public posts by keyword
   and date (Who Posted What style, or Facebook's own filters) for
   the same scene, and treat any hit as a lead to map-check, not
   as proof.
4. **Public-group local knowledge (new, manual, not automated
   scraping):** a public local group or market-area page can be
   read as a source of local names (road, bridge, warehouse), which
   are then tested against OSM and Street View. The group post is
   not the verification.
5. **Map closing evidence (the level-10 gate, already identified
   in earlier brainstorming):** a Street View / Mapillary
   composition match (tower + unfinished shell + walkway +
   guardrail + lamp post from one viewpoint) plus a market-atlas
   row (commodity, auction form, truck origin, road segment), with
   a stated margin over the runner-up and a hard-falsification
   table. Without that, the output stays "corridor, top candidate,
   not pinpointed" — which is the honest level the blind re-test
   reached for Badamtoli (top-2, 1 point behind Karwan Bazar).
6. **Refusal as a first-class output:** when the frame contains no
   separator, when the capture time is unknown (so shadow math is
   refused), or when the only evidence is a caption, the tool must
   say so and list exactly what next photo, frame, or sign would
   separate the candidates. That refusal is a professional result,
   not a failure to guess.

What should **not** be added, even though it appears in some
public guides: private-profile search, friends-only or
private-group extraction, scraping behind a login, face search to
identify people in the photo, publication of a person's routine
or home, or an AI pin presented without a map match and an
evidence trail.

## 12. Sources

Public articles, guides and posts read for this report. URLs are
copied verbatim from search results; no URL was guessed or
shortened.

- Facebook OSINT, search operators and what changed in 2026:
  https://maxintel.org/facebook-osint.html
- Facebook OSINT / SOCMINT investigation guide, including
  Facebook search filters, profiles, pages, groups, events and
  geolocation data:
  https://blog.pagefreezer.com/facebook-osint-socmint-investigation-guide?hs_amp=true
- How to verify bystander video, GIJN/Poynter: archive first,
  geolocate and chronolocate, Google Earth Pro, Street View,
  SunCalc, Bellingcat OSM search, AI needs human verification:
  https://gijn.org/stories/how-verify-bystander-video/
- How to geolocate a photo using OSINT, beginner guide: EXIF,
  reverse search, visual clues, maps and satellite, shadows,
  validation, ethics and practice:
  https://cybergopal.medium.com/how-to-geolocate-a-photo-using-osint-a-beginners-guide-14e7d4f99990
- Does Facebook remove metadata from photos? EXIF stripping on
  upload, and what survives around it:
  https://www.lilachbullock.com/does-facebook-remove-metadata-from-photos/
- Does Facebook remove EXIF data? Tested stripping, and the
  warning that a stripped public copy does not prove the original
  was deleted from the platform's servers:
  https://www.watermarkstrip.com/does-facebook-remove-exif-data
- Does social media strip metadata? Platform-by-platform guide:
  https://www.pngmetadataviewer.online/blog/does-social-media-strip-metadata
- Image OSINT curated tools and resources: reverse search, Street
  View, Bellingcat ShadowFinder, Bellingcat OSM search / SPOT,
  historical imagery, forensic analysis:
  https://www.videomap.it/mediainsight/forum/d/28-image-osint-curated-tools-resources
- Finding a place from pixels, geolocation OSINT tools: visual
  matching, chronolocation, Mapillary, satellite archives, OSM
  queries, shadow tools, AI as candidate generator only:
  https://cartelwatch.net/resources/finding-a-place-from-pixels-a-guide-to-geolocation-osint-tools/
- Who Posted What and Facebook historical search, GIJN toolbox:
  https://archive.gijn.org/tag/who-posted-what/feed/
- Facebook post search engines, including Who Posted What keyword
  and date filters:
  https://winninghunter.com/blog/search-engine-for-facebook-posts
- Tools to find sources and stories in Facebook, including groups
  as a phonebook and Who Posted What:
  https://mailchi.mp/thegroundtruthproject/tools-to-find-sources-and-stories-in-facebook-fellowships-with-propublica-and-nieman?e=2c470678c0
- Monitoring Facebook with OSINT tools, including Who Posted What,
  Search is Back, Graph Searcher and Facebook Directory:
  https://liferaftlabs.com/blog/monitor-facebook-with-osint-tools
- Crowdsourcing geolocation on social platforms: Reddit
  r/whereisthis and r/geopuzzle, X hashtags, Facebook groups,
  Discord, and the structured sharing method:
  https://www.siberoloji.com/crowdsourcing-geolocation-on-social-platforms-for-osint-image-tracking/
- EXIF and image metadata for OSINT: metadata as a lead, never a
  verdict; platforms strip it; corroborate against pixels and the
  world:
  http://secjuice.com/exif-image-metadata-for-osint/
- OSINT sources, social media and geolocation: profiles, public
  posts and comments, social geolocation, crowdsourcing and
  collaboration:
  https://www.neotas.com/osint-sources-social-media-osint/2/
- OSINT sources, geolocation: mapping tools, IP geolocation,
  crowdsourcing, Reddit and X communities:
  https://www.neotas.com/osint-sources-geolocation-osint/
- The need for an OSINT protocol for journalists: do not doxx, do
  not hack, fact-check, treat findings as a lead not a conclusion:
  https://pitg.gitlab.io/news/techdive/2026/03/23/osint.html
- OSINT Research Studios, crowdsourcing framework: biased results,
  misidentifications, doxxing and sabotage in unsupervised crowds,
  and the need for expert supervision:
  https://arxiv.org/html/2401.00928v1/
- OSINT At Home tutorial playlist, Bellingcat: reverse search,
  EXIF, geolocation, panorama from video, satellite timing,
  shadows, text extraction, mountains, Google Earth Pro tools:
  https://www.youtube.com/playlist?list=PLrFPX1Vfqk3ehZKSFeb9pVIHqxqrNW8Sy
- OSINT geolocation workflow, from EXIF to map verification:
  stage 1 metadata (expect none from social media), stage 2 visual
  anchors, stage 4 AI estimation to rank candidates only:
  https://oceanir.ai/blog/product/complete-image-geolocation-workflow
- How investigators find a location from a photo, social media
  reverse search and cross-platform work:
  https://shadowdragon.io/resources/osint-techniques/
- Using a photo's metadata to find a location, Police Magazine:
  EXIF fields, Facebook erasing EXIF on upload, GPS accuracy when
  present:
  https://www.policemag.com/blogposts/using-a-photos-meta-data-to-find-a-location

## 13. Method note and limits

- This report is a synthesis of public guides, not a test of each
  tool. Tool availability changes: Facebook search, Who Posted
  What, graph.tips and reverse-search indexes are all reported to
  change or degrade over time, and any Photo Locator feature built
  on them must be re-checked at build time, not assumed from a
  guide.
- No Facebook, Reddit, YouTube or other account was accessed for
  this report, and no post, comment, profile or video was opened
  in a logged-in session. YouTube tutorials are cited by playlist
  and by the teaching sequence described in the sources, not by
  a claim of having watched a specific video in a browser session,
  which this research route cannot do.
- No person, page or group in this report is named as a target.
  The only named market in the application section is Badamtoli,
  because it is the already-established ground truth for the
  project's own test photo, not because it was found through a
  social search in this task.
