# How GeoGuessr professionals identify a location from a single frame

Research only. No code was built for this report.
Method note first, because it limits what this report can claim:
web search and text fetching were used. A `site:reddit.com` search
returned no results in this session, and no individual Reddit thread
was retrieved in full. Facebook posts were not read — Facebook is
largely login-walled and, as a generic subagent, I cannot do live
browser sign-in, clicking, or form work; that portion would need
delegation by the parent to a live-browser task. YouTube videos
themselves were not watched; this report uses a published
transcript/summary of a beginner guide and a transcript summary
of a Rainbolt/WIRED piece, plus the written guides below.
Nothing here is presented as a visited Facebook post or Reddit
thread. Where a source is a summary, it is labelled as one.

## 1. The core method: elimination, not recognition

The single most repeated professional habit is not "I recognise
this place". It is a structured elimination funnel, run in the
same order every round, so that each clue removes a chunk of
the planet until one country — and then one road — is left.

The clearest published version is the 6-level funnel in
"How to Think Like a Pro":

1. Hemisphere — under 2 seconds, from sun/shadows/satellite dishes.
2. Continent — under 5 seconds, from script, biome, road style,
   driving side.
3. Country — under 15 seconds, from language details, bollards,
   utility poles, plate colour/shape, road markings, camera type.
4. Region — under 60 seconds, from area codes, regional road
   numbering, sub-national plate variations, regional vegetation/
   soil, regional architecture.
5. Town or road — remaining time, from town signs, kilometre
   markers, route numbers matched on the map, landmarks,
   intersection shape.
6. Pinpoint — final seconds, from road orientation via compass,
   house counting on the zoomed map, bend matching, and
   structure alignment.

Source: https://geoguessrguide.com/free-sample.html

The same guide's first-5-seconds checklist is: writing/signs
first, then script type, sun/shadows, road markings, driving
side, vegetation/terrain, and infrastructure (bollards, poles,
guardrails, road surface). It stresses that pros process most
of these simultaneously, and that beginners should practise
them in order until they become automatic. It also stresses
confidence rating at each level, hedging when genuinely torn
between two or three countries, and committing only on a
definitive clue such as a town name.

The same elimination idea is stated independently in other
guides: "You get better by learning a fixed checklist of clues
and running it the same way every round, not by memorizing
locations", and "Driving side cuts the map in two. Script and
language cut it again. Bollards, plates, and the camera narrow
it to a region. You're not 'guessing,' you're filtering."

Sources:
- https://whereamigame.app/blog/how-to-get-better-at-geoguessr/
- https://geotips.net/
- https://techwiser.com/geoguessr-tips-and-tricks/

A hand-tagged study of 140 no-moving rounds gives a useful
reality check on which clues are even present to use:
vegetation/trees/grass in 100% of rounds, dirt/soil in 96%,
utility poles in 81%, buildings/roofs in 80%, fences in 78%,
sign fronts in 71%, hills/mountains in 71%, writing in 62%,
visible road markings in 61%, bollards/delineator posts in
only 40%, guardrails in 20%, flags in 13%, area codes in 9%,
and domain names in 2%. Prevalence is not utility — a lawn
in one country can look like a lawn in another — but it
explains why pros lean on poles, buildings, and signs
rather than on rare clues such as flags.

Source: https://github.com/bariumbitmap/geoguessr-features-analysis

## 2. Clue by clue, as pros use it

### Language and script — the strongest opening clue

Pros look at text first, every time. If full words are not
readable, the script family alone still narrows things
dramatically. The guides list the families every beginner
should learn first: Latin, Cyrillic, Arabic, Devanagari,
Hangul, plus Chinese/Japanese kana, Thai, and others.
Within Latin script, diacritics are country fingerprints:
cedillas point to Turkish/Romanian, carons to Czech/Slovak
and other Slavic languages, ø to Scandinavian languages.
Within South Asia, the distinction that matters most for
this project is Bengali vs Devanagari: Bengali is described
as having a horizontal line over its letters with small
triangles pointing left, while Hindi/Devanagari letters are
described as resembling upside-down/backwards 'h' and
backwards 'F'. Bangladesh is listed as Bengali-speaking,
left-driving, with cycle rickshaws common; India is listed
as Hindi/English, left-driving, with a distinctive
low-quality, slightly "foggy" unofficial Street View camera
and a very large circular blur when panning down.

Sources:
- https://geoguessrguide.com/free-sample.html
- https://geoguessrguide.com/blog-geoguessr-country-identification.html
- http://geometas.com/metas/regions/south_southeast_asia/
- https://geopinning.space/en/rule/asia/india/
- https://www.summarize.tech/www.youtube.com/watch?v=ia-8yD5vbAg
  (summary of a YouTube "recognise EVERY country" video;
  Bangladesh is noted there for Bengali language and
  green tuk-tuks, India for multiple languages and
  yellow plates — treat the summary, not the video
  itself, as the source read here)

Practical pro rule: do not trust a single word. A generic
trade label ("Fruit Market") is not a place name, and a
familiar proper name filled in by a model is not a
transcription. Pros read the script, then the words, then
check whether the words are a sign, a company, a town, or
just a slogan.

### Road markings — a continent filter, then a country clue

Centre-line colour is the fastest continent filter in the
guides: yellow centre lines appear across virtually all of
the Americas (USA, Canada, Mexico, Brazil, Argentina,
Colombia, and most others); white centre lines point to
Europe, most of Asia, Africa, or Oceania. Norway is the
noted European exception with yellow centre lines.
Beyond colour, edge-line style matters: dashed white edge
lines are common in Europe, solid white edge lines more
common in the Americas; South Korea uses pink-tinted
centre lines in some areas.

Country-level examples from the Geometas street-markings
catalogue: yellow dashed edge lines suggest Ireland; long
white side dashes suggest France (Corsica has shorter
dashes); Chile sometimes has all-yellow lines, unique in
South America; Uruguay has triple lines (double yellow
with white dashes between), not found elsewhere in the
Americas; double white centre lines often point to Greece
or Malaysia; Malaysia also has black-and-white markings
and guardrails, and occasionally thick yellow lines
perpendicular to the road; Poland commonly has double
middle lines; Czechia often has solid outer lines with no
centre line, useful against Slovakia; Denmark often has
short-dashed edge markings; Sweden has white dashed side
lines with gaps longer than the dashes.

Sources:
- https://geoguessrguide.com/blog-how-to-get-better-at-geoguessr.html
- http://geometas.com/metas/categories/street_markings/
- http://cheatsheets.one/education/geoguessr

### License plates — colour, shape, and proportions, not text

Google blurs plate text in Street View, but colour, shape,
and proportions survive, and pros read those. The repeated
examples: yellow front and rear = Netherlands, Colombia,
or Israel (then use script/continent to separate them);
white front + yellow rear = United Kingdom; a blue stripe
on the left edge = an EU country; blue stripes on both
edges = Italy; blue left + yellow right = Portugal;
red plates = Bhutan, the only country with red plates;
black background with white text in three sections =
Indonesia, in two sections = Malaysia; nearly square
plates = Japan or Hong Kong (Hong Kong: white front,
yellow rear); North American plates are wider and shorter
than European plates; Switzerland lacks the EU blue stripe
and its front plates are less elongated; Norway uses green
plates for commercial vehicles; Denmark uses yellow plates
for commercial vehicles; Brazil's pre-2018 plates are
entirely white, newer ones have a blue strip on top, and
Brazilian commercial vehicles use red plates; Tunisia has
narrow, long black plates; Kenya has yellow square rear
plates and long white front plates; Sri Lanka has
differently coloured front and back plates.

Sources:
- https://geoguessrguide.com/blog-how-to-get-better-at-geoguessr.html
- https://geoguessrguide.com/blog-sample.html
- http://geometas.com/metas/categories/license_plate/

### Bollards — nationally standardised fingerprints

Bollards are, in several guides, called the pro's "secret
weapon" because most countries standardise their design
and rarely change it, and bollards are rarely blurred.
Examples: Denmark — short white bollards with slanted
tops and green reflectors (green reflectors are rare
globally); Austria — black hat with a dark red reflector;
Italy — diagonal black strip with a red rectangle on the
front and white on the back; UK — large red reflector
rectangle at the very top; New Zealand — red strip around
the upper part, reflectors on front and back, versus
Australia — white bollards with a red reflector on the
front and grey on the back, often only on one side;
Bangladesh — cylinder bollards with alternating red and
white sections (also noted for red-and-white fences near
water); Turkey — bollards resembling Australian/Dutch
ones but with a slightly fatter rectangle; Qatar — black
and white curbs that look freshly painted.

Sources:
- https://geoguessrguide.com/blog-sample.html
- https://whereamigame.app/blog/how-to-get-better-at-geoguessr/
- http://geometas.com/metas/regions/oceania/
- http://geometas.com/metas/regions/middle_east/
- https://geopinning.space/en/rule/oceania/new-zealand/

The transferable lesson is not "learn Danish bollards".
It is: look for the one piece of street furniture that a
country or municipality standardises, photograph it
square-on, and compare it to a reference catalogue —
rather than describing it vaguely as "a pole".

### Utility poles — shape, holes, rings, and wiring

Poles are present in 81% of the sampled rounds above, and
the guides treat pole shape as a country clue in its own
right. Examples: Romania and Hungary — "holey poles" with
large holes running down their length (Romania's are
noted as punched metal); Poland — holy poles with holes
only in the middle, not top or bottom; Latvia — wooden
poles with hooks in an alternating pattern; Brazil —
poles with a ladder-like bottom section; Taiwan —
cylindrical poles with diagonal black and yellow stripes;
Uruguay — poles with three upward-facing bulbs like a
trident; Turkey — metal poles with large holes, distinct
from Romanian/Hungarian/Polish poles; Tunisia — metallic
wire-style poles; New Zealand — poles with a silver/white
metal ring wrapped around the upper part, plus holed poles
in the far south of the South Island and Stewart Island;
Australia's Northern Territory — metal poles with holes;
South Australia — Stobie poles; Guam — octagonal poles;
Laos — "pinecone" poles; India — a top that splits into
three like a mountain/anchor, plus famously messy,
unorganised wiring; France — thin ladder-like concrete
poles with small spaces; Belgium — square poles that
thin towards the top with tiny holes.

Sources:
- https://geoguessrguide.com/free-sample.html
- http://geometas.com/metas/regions/oceania/
- http://geometas.com/metas/regions/middle_east/
- https://geopinning.space/en/rule/oceania/new-zealand/
- https://geopinning.space/en/rule/asia/india/

### Signs — colour, shape, wording, and numbering

Sign colour and shape are often more reliable than sign
text, because text may be blurred, distant, or in an
unknown language. Repeated examples: blue directional
signs in most of Europe, Japan, and Thailand; green
highway signs in the USA, Canada, and Australia; yellow
diamond warning signs in the USA, Canada, and Australia;
New Zealand green directional signs with red highway-number
shields, yellow regulatory signs, white square sign posts,
and red lettering on GIVE WAY signs (black lettering =
Australia); Australian speed limits on white rectangular
plates versus New Zealand circular speed signs; France's
"D" road numbers and short dashed lines; Germany's white
signs with blue highways; Israel's colour-coded sign
system; Turkey's blue or green directional signs and red
and white road arrows, with Ankara's curved-top street
signs as a city-level clue; Guam's blue highway shields
that literally say "Guam"; Australia's 'C' roads in
Tasmania and Victoria; state-specific sign posts such as
Western Australia's yellow posts.

Region-level sign work is what separates country from
region: phone area codes on billboards/shopfronts, regional
road numbering where the first digit indicates a region,
and sub-national plate variations.

Sources:
- https://geoguessrguide.com/free-sample.html
- http://geometas.com/metas/regions/oceania/
- http://geometas.com/metas/regions/middle_east/
- http://cheatsheets.one/education/geoguessr

### Sun position, shadows, and satellite dishes — hemisphere first

Sun in the southern sky = Northern Hemisphere; sun in the
northern sky = Southern Hemisphere; shadows pointing
north = Northern Hemisphere, pointing south = Southern
Hemisphere. Satellite dishes point towards the equator
(geostationary orbit), so dishes pointing south = Northern
Hemisphere, pointing north = Southern Hemisphere. Two
independent hemisphere checks in the first seconds.
Caveats stated in every guide: unreliable near the
equator, when the sun is high/overhead, in overcast
conditions, and without a trustworthy compass heading.
One hand-tagged study found solar azimuth discernible in
95% of rounds and correct for hemisphere in 81% of its
sample — useful, not decisive.

Latitude/region from nature is the next layer, not a
pinpoint: eucalyptus + red soil suggests Australia;
tropical palms + right-hand traffic + Mercosur plate
suggests Brazil; birch forest + long shadows suggests
Scandinavia/Russia; arid scrub + snorkel car suggests
Kenya/Namibia; flat horizon + irrigation channels +
rice paddies is listed as a Bangladesh cue; red earth +
lush green vegetation is listed for Uganda/Rwanda.
Soil colour is a named Rainbolt cue: light grey arid soil,
red dirt, soil texture and pebbles are read as regional
signatures, not as decoration.

Sources:
- https://geoguessrguide.com/free-sample.html
- https://geoguessrguide.com/blog-how-to-get-better-at-geoguessr.html
- https://whereamigame.app/blog/how-to-get-better-at-geoguessr/
- https://github.com/bariumbitmap/geoguessr-features-analysis
- https://www.fanbyte.com/legacy/geoguessr-tips-guide-8-things-the-game-doesnt-tell-you
- https://finechat.ai/blog-Every-Trick-a-Pro-GeoGuessr-Player-Uses-to-Win-ft-RAINBOLT-WIRED-25384
  (transcript summary of a WIRED/Rainbolt piece, not
  the video itself)

### Vegetation, architecture, soil, and terrain

Vegetation is a biome clue first, a region clue second,
and almost never a street clue. Tropical rainforest,
temperate deciduous forest, arid desert, steppe, and
tundra each map to latitude bands and continents.
Region examples in the guides: radiata pine plantations
(uniform height, straight boundaries, clear-cut plot
beside young saplings, brown needle floor) in New
Zealand; shelterbelts on the Canterbury Plains;
eucalyptus in Australia; palm trees in tropical and
Mediterranean zones; conifers in colder climates;
scrubland in Australia, South Africa, and the US
Southwest; red soil in Africa, Australia, and the
American South; rich black soil in Ukraine, the US
Midwest, and Argentina; mountains, coastlines, plains,
and dense forest as elevation/region cues.

Architecture works the same way: building style varies
by region within a country (Andalusia vs Basque Country
in Spain is the guide's example), roof material, window
style, shopfronts, and housing density are region clues,
while a unique landmark, church steeple, river crossing,
or distinctive hill is a town/road clue that can be
matched directly on the map.

Sources:
- https://geoguessrguide.com/free-sample.html
- https://geopinning.space/en/rule/oceania/new-zealand/
- https://gocybernaut.com/geoguessr-guide/
- https://www.geoguessrgame.com/free-geoguessr/

### Street View meta — powerful in-game, useless outside it

A whole category of pro clues exists only because the
image came from Google Street View: camera generation
(four generations, each with distinctive artefacts;
Generation 1 low quality exists only in the USA,
Australia, and New Zealand), the Google car itself
(Mongolia's camping gear on the roof, Kenya's snorkel
on the right, Nigeria's following police car, Ghana's
black tape on the roof, Bangladesh's visible bars under
the car and side mirrors in many parts, India's
low-quality unofficial camera), and coverage itself
(if a place is in GeoGuessr, it must be from a covered
country — about 90 countries have no official Street
View, so China, Egypt, Venezuela, Paraguay and others
should rarely or never be guessed on official maps).

Sources:
- https://geotips.net/
- https://geoguessrguide.com/free-sample.html
- http://geometas.com/metas/regions/south_southeast_asia/
- https://thepostcalvin.com/how-to-be-remarkably-mid-at-geoguessr/
- https://youtubetotranscript.com/transcript?v=H3L9bZ8s3yE
  (transcript of zi8gzag, "Beginners Guide to
  Geoguessr in 2025"; Plonkit/Plonk It is named
  there as the best single site to improve, created
  and curated by pros)

## 3. How pros narrow country → region → street

The funnel above is the theory. In practice, the guides
describe a second, map-based half that does most of the
pinpointing work:

1. **Do a full 360° pan before moving.** The starting
   position contains roughly 80% of the clues needed.
   Moving immediately is listed as the top beginner
   mistake.
2. **Place a preliminary pin early** in timed/duel modes,
   as soon as there is even a rough idea, so a timeout
   cannot leave the round blank.
3. **Move towards information, not randomly.** In
   moving modes: go opposite the Google car's direction,
   go downhill (settlements are in valleys, not on
   ridges), and remember the direction travelled and
   the street/road name at the start.
4. **Find the three things that close a round:** the
   country/state/region, a road number, and a settlement
   name. A town name sign or kilometre marker is called
   "the holy grail" because it can be searched on the
   map directly.
5. **Match geometry, not vibes, for the final pin:**
   road orientation via compass matched to the map,
   intersection shape and angle, road bends, coast/
   river direction, landmark position, and house
   counting (small dark-grey rectangles on the zoomed
   map = structures, counted and matched).
6. **Use the compass deliberately.** Point the camera
   straight north, read the road direction, and check
   it against the map. The same compass check is used
   for intersections, landmarks, coast orientation,
   and river direction. One caveat: in photospheres
   (360° user panoramas) the compass cannot always be
   trusted for true north.

Sources:
- https://geoguessrguide.com/free-sample.html
- https://geotips.net/
- https://www.fanbyte.com/legacy/geoguessr-tips-guide-8-things-the-game-doesnt-tell-you
- https://finechat.ai/blog-Every-Trick-a-Pro-GeoGuessr-Player-Uses-to-Win-ft-RAINBOLT-WIRED-25384

Rainbolt's public method, as summarised in the WIRED
piece and in press coverage, is the same funnel at
speed: road direction and angle first, then signage
(town names, highway numbers), then road-numbering
systems (Denmark is named as an example where the
system makes pinpointing easier), then the memorised
micro-metas — telephone poles, bollards, soil colour,
vegetation, road lines, sign fonts, pedestrian-crossing
mark styles, car types, and licence-plate colour/length.
Press coverage notes he spent about eight hours a day
studying maps to reach that level, and that he can
identify locations from music videos and other
non-Street-View frames by the same method: terrain
framework first, then angle matching to find a place
to stay/stand that reproduces the frame.

Sources:
- https://finechat.ai/blog-Every-Trick-a-Pro-GeoGuessr-Player-Uses-to-Win-ft-RAINBOLT-WIRED-25384
- https://entertainment.slashdot.org/story/22/07/08/1929229/expert-geoguessr-players-know-that-google-maps-spot-instantly
- https://en.namu.wiki/w/GeoGuessr

## 4. How pros practise

No guide recommends memorising locations. Every guide
recommends the same loop, in different words:

- **Learn one clue category at a time, then drill it.**
  Start with the five fundamentals: full 360° pan,
  yellow vs white centre lines, five script families
  (Latin, Cyrillic, Arabic, Devanagari, Hangul),
  camera generation, and panning down to check the
  Google car. Then add bollards, poles, plates, and
  regional clues. "Learn one or two clues, jump back
  into GeoGuessr, and try to spot them yourself" is
  the TechWiser formulation.
- **Practise with restrictions that force the macro
  clues.** One interviewed player (ranked top 450 US,
  2025) reports 30 minutes daily of No Move, No Pan,
  No Zoom on custom country maps, then switching to
  unrestricted play; the contrast, he says, ingrains
  macro-clues and improves pattern recognition.
- **Drill confusing pairs, not the whole world.**
  Romania vs Hungary, Argentina vs Chile, Thailand vs
  Cambodia, Australia vs New Zealand vs South Africa,
  Brazil vs Mexico — build a mental flashcard for each
  pair with the specific clue that separates them.
  MetaPlonk formalises this as 50/50 comparison
  quizzes, NMPZ snapshot drills (one still, no move/
  pan/zoom, first-pass country call, review the missed
  clue), country-streak warmups, region-guessing
  reviews, and 5K pinpointing routes.
- **Review every loss.** The single biggest jump, in
  the Where Am I guide, comes from replaying a round
  and finding the clue that was missed — five minutes
  of review per session, compounding. The same point
  is made for duels: replay analysis shows opponent
  movement and reveals what they saw that you did not.
- **Use curated maps and flashcards, not random play
  alone.** Plonkit/Plonk It country guides, GeoTips'
  interactive map (click a region, read its metas,
  then its regional/department hints), GeoHints as a
  visual reference library for bollards/poles/signs/
  plates, Anki decks for country meta, and community
  maps such as "A Diverse World" are the named tools.
  GeoTips is described as made by a selected team of
  the best players, free; Plonkit is described in the
  zi8gzag transcript as "created by Pros, curated by
  Pros" and the best single site to improve.
- **Know the coverage map before guessing.** Check
  Google Maps' Street View coverage (the orange
  pegman) to learn which countries can even appear.
  Guessing an uncovered country is a wasted guess.
- **Time discipline.** Aim for 90% accuracy in 20% of
  the time; if a location yields nothing useful in
  15 seconds, change approach (move for a sign, or
  make the best educated guess and move on); do not
  let one bad round change the method for the next.

Sources:
- https://geoguessrguide.com/free-sample.html
- https://techwiser.com/geoguessr-tips-and-tricks/
- https://whereamigame.app/blog/how-to-get-better-at-geoguessr/
- https://www.geoguessrgame.com/geoguessr-gameplay/
- https://geotips.net/
- https://www.metaplonk.com/
- https://youtubetotranscript.com/transcript?v=H3L9bZ8s3yE
- https://steamcommunity.com/sharedfiles/filedetails/?id=3479420076

## 5. What transfers to a non-Street-View market screenshot — and what does not

This is the section that matters for the Photo Locator.
A market screenshot is not a Street View frame: it is
narrow, cropped, often low-resolution, taken from a
phone video, with no 360° pan, no movement, no compass,
no Google car, and with phone/social UI overlaid on it.
The transfer table below is therefore conservative:
a clue transfers only if it can be read from the
screenshot itself, without inventing a second angle.

### Transfers directly

- **Script/language, with the pro discipline.**
  Bengali script on trucks is the same kind of clue as
  Bengali script on a Street View sign — a regional
  hard constraint, not a street address. What pros add
  is the discipline: read the script family first,
  then the words, then check whether the words are a
  sign, a company, a slogan, or a place. A generic
  label ("Fruit Market") must not be promoted to a
  place name, and a slogan fragment ("your market")
  must not be promoted to a destination.
- **Elimination funnel, in order.**
  Hemisphere (sun/shadows, with the equator caveat)
  → continent/region (script + biome + driving side)
  → country (script details + poles + plates +
  road markings) → region (trade pattern, vegetation,
  soil, architecture) → town/road (only if a town
  sign, road number, or landmark is actually legible)
  → pinpoint (only if geometry can be matched to a
  map). The funnel is exactly what the current
  Photo Locator lacks when it jumps from "containers
  + high-rise" to a city name.
- **Standardised street furniture, photographed
  square-on.** A lamp pole, guardrail, tile pattern,
  or bollard in the market photo is the analogue of
  a GeoGuessr bollard/pole meta — but only if it is
  compared to a reference catalogue for that
  municipality/road project, not described vaguely.
  "A rusted lamp pole with sagging wires" is a vibe;
  "this lamp-pole arm + guardrail profile matches
  corridor X in Street View/Mapillary, and not
  corridors Y and Z" is a pro clue.
- **Vehicle colour/shape/plate discipline.**
  Plate colour, shape, and proportions survive blur
  in Street View and survive low resolution in a
  screenshot in the same way — but only if a plate
  is actually visible. In the market photo, no plate
  is legible, so this clue correctly contributes
  nothing, rather than being guessed. Truck paint
  style (hand-painted Bengali lettering on covered
  vans, road-level queue, no stacked ISO boxes, no
  cranes) is the screenshot analogue of vehicle
  meta: it separates a market street from a port
  terminal, which is a real, checkable distinction.
- **Sun/shadow as a hemisphere filter only.**
  Sun behind the photographer, shadows to one side,
  clear sky, dry ground — this rules out
  beach/desert/snow/mountain/rainy/dawn/dusk scene
  types, exactly as in GeoGuessr. It does not give a
  city, date, or clock time, especially when the only
  "time" in the frame is phone UI (2:09) or a
  screenshot EXIF date. Pros would refuse sun math
  without a real scene date/time and a compass
  heading; the Photo Locator must refuse it too.
- **Vegetation/soil/terrain as region filters.**
  No vegetation in frame, flat lowland urban ground,
  dirt/litter — these are weak region filters, not
  street clues, and the guides are explicit that
  prevalence (vegetation in 100% of rounds) is not
  utility.
- **Architecture as a region filter, not a street
  proof.** A white concrete block + unfinished shell
  + tarp shacks is a South Asian megacity market
  corridor pattern, in the same way Andalusian vs
  Basque architecture is a region pattern. It does
  not separate two markets on the same road unless
  a specific building composition is matched to a
  reference frame from that road.
- **Practice method.**
  The pro practice loop transfers whole: one clue
  category at a time, confusing-pair drills
  (Badamtoli vs Karwan Bazar vs Komlapur, with the
  specific separator for each pair), loss review
  (replay every wrong guess and name the missed
  clue), and a fixed checklist run in the same order
  every photo. The current Photo Locator's failure
  mode — a different city on every run — is exactly
  what a fixed checklist and loss review are meant
  to prevent.

### Transfers only with an external reference — the missing half

- **Road orientation, bend matching, intersection
  matching, house counting.** In GeoGuessr these close
  the round, but they require a map and a known road
  direction. For a screenshot, they transfer only if
  the tool does the same work manually: take the
  photo's composition (white block + unfinished tower
  + walkway + guardrail + container line), walk the
  candidate corridors in Street View/Mapillary, and
  score each corridor on the same composition
  elements, with links to the matching pano. Without
  that reference walk, "looks like Dhaka" is not a
  pro pinpoint.
- **Town signs, road numbers, kilometre markers.**
  These are "the holy grail" in GeoGuessr because
  they can be searched on the map directly. In a
  market screenshot they are usually absent — no
  street sign, market gate, or building number is
  legible — so the honest output is a ranked lead,
  not a pinpoint. A tool that invents a town name
  from a generic caption is doing the opposite of
  the pro method.
- **Area codes, regional plate variations, regional
  road numbering.** These narrow country → region in
  GeoGuessr. They transfer only if the screenshot
  contains a phone number, plate, or road number to
  read. If it does not, they contribute nothing.

### Does NOT transfer — do not import these into a screenshot tool

- **Google car / camera generation meta.** There is
  no Google car in a phone screenshot, and no camera
  generation to read. Any "camera meta" claim for a
  screenshot is fabrication.
- **Coverage map as a guess filter.** "If it's in
  GeoGuessr it must be covered" has no analogue for
  a user-uploaded photo, which can come from anywhere,
  including uncovered countries.
- **Movement.** Pros move down the road to find a
  sign. A single screenshot cannot move. The analogue
  is not "guess harder" — it is "get a second frame,
  the source video, or a reference walk", and if none
  is available, say so.
- **In-game compass.** A screenshot has no trustworthy
  compass. Shadow direction gives a relative direction
  (sun behind the photographer) only, not a bearing.
- **Photosphere compass caveat, in reverse.** In
  GeoGuessr, photospheres can mislead the compass.
  In a screenshot, the equivalent trap is phone UI:
  status-bar time, battery, likes, Follow, and comment
  bars are not scene evidence, just as a photosphere
  artefact is not geography.
- **"Vibe guesses" at speed.** Rainbolt's 0.1-second
  guesses work because they rest on thousands of hours
  of map study and on Street View's standardised
  viewpoints. A model that mimics the speed without
  the reference library is just guessing faster.
  Speed is not a level-10 property; checkability is.

## 6. The pro method, rewritten for the Photo Locator

If the Photo Locator adopted the GeoGuessr pro method
literally, a run would look like this:

1. 360°-equivalent inventory first: list everything
   visible, mark partial/uncertain/not visible, and
   separate scene from UI. No location conclusion yet.
2. Funnel, in order, with a confidence rating at each
   level and an explicit "what would falsify this"
   check: hemisphere → continent/region → country →
   region → town/road → pinpoint. Stop at the level
   the evidence actually supports.
3. For each level, require convergence: no country
   call on a single clue; require three or four clues
   pointing the same way.
4. For the final step, do not score a satellite image
   0–10 and call it verification. Match geometry:
   road orientation, intersection shape, building
   composition, and walkway/guardrail/lamp profile
   against a dated Street View/Mapillary reference
   from that exact corridor, with links, and show
   the side-by-side.
5. If no reference frame separates the top two
   candidates (Badamtoli vs Karwan Bazar on this
   photo, for example), return "top-2, no clear
   winner" with the exact missing evidence named
   (a legible truck company/destination, a crate
   type, a market sign, a second angle) — and count
   that refusal as a correct output, not a failure.
6. After every wrong guess, do a loss review: name
   the missed clue, add it to a confusing-pair card,
   and re-run the same photo only after the fix is
   in place. Do not tune on the test set, and do not
   present a non-blind result as blind.

That last point is where GeoGuessr practice and the
Photo Locator's recent history meet: pros improve by
reviewing losses, not by re-running the same photo
until a preferred answer appears. A benchmark that
leaks ground truth into the solver's context — the
Komlapur lie, then the Badamtoli reveal in the same
chat — is the opposite of a pro drill, however many
agents are used.

## Sources — full list, verbatim URLs only

- https://geoguessrguide.com/free-sample.html
- https://geoguessrguide.com/blog-how-to-get-better-at-geoguessr.html
- https://geoguessrguide.com/blog-sample.html
- https://geoguessrguide.com/blog-geoguessr-country-identification.html
- https://geoguessrguide.com/
- http://geometas.com/metas/categories/street_markings/
- http://geometas.com/metas/categories/license_plate/
- http://geometas.com/metas/regions/oceania/
- http://geometas.com/metas/regions/middle_east/
- http://geometas.com/metas/regions/south_southeast_asia/
- https://geotips.net/
- https://geopinning.space/en/rule/oceania/new-zealand/
- https://geopinning.space/en/rule/asia/india/
- https://github.com/bariumbitmap/geoguessr-features-analysis
- http://cheatsheets.one/education/geoguessr
- https://thepostcalvin.com/how-to-be-remarkably-mid-at-geoguessr/
- https://www.fanbyte.com/legacy/geoguessr-tips-guide-8-things-the-game-doesnt-tell-you
- https://whereamigame.app/blog/how-to-get-better-at-geoguessr/
- https://techwiser.com/geoguessr-tips-and-tricks/
- https://www.metaplonk.com/
- https://umatechnology.org/how-do-geoguessr-pros-do-it/
- https://www.geoguessrgame.com/geoguessr-gameplay/
- https://www.geoguessrgame.com/free-geoguessr/
- https://gocybernaut.com/geoguessr-guide/
- https://steamcommunity.com/sharedfiles/filedetails/?id=3479420076
- https://youtubetotranscript.com/transcript?v=H3L9bZ8s3yE
- https://www.summarize.tech/www.youtube.com/watch?v=ia-8yD5vbAg
- https://finechat.ai/blog-Every-Trick-a-Pro-GeoGuessr-Player-Uses-to-Win-ft-RAINBOLT-WIRED-25384
- https://entertainment.slashdot.org/story/22/07/08/1929229/expert-geoguessr-players-know-that-google-maps-spot-instantly
- https://en.namu.wiki/w/GeoGuessr

No other file was written. No API key was read or used.
