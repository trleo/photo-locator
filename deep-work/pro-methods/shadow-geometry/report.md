# Shadow, sun, terrain and geometry: how professionals locate a photo

Research only. No code was built for this report, and no API key was used.
This is a plain-language explanation of the methods, not a list of tool
names. The core idea, repeated in every professional guide below, is:

> A shadow is a measurement, not a vibe. If you can measure it honestly,
> and you know enough of the other variables, the sun's position narrows
> where — or when — the photo could have been taken. If you do not know
> enough of the other variables, the honest answer is a range, a filter,
> or "cannot run this method", not a precise pin.

## 1. The two sun angles, in plain terms

Imagine you are standing at the spot where the photo was taken, looking
at the sun.

- **Azimuth** = the compass direction of the sun, measured clockwise
  from north. North = 0°, east = 90°, south = 180°, west = 270°.
  A shadow points in the *opposite* direction to the sun: if the sun is
  in the east, shadows point west.
- **Altitude (elevation)** = how high the sun is above the horizon.
  0° is on the horizon, 90° is straight overhead.

A shadow gives you both, in principle:

- **Shadow direction → azimuth.** Point a line along the shadow on the
  ground, then reverse it by 180°. That is the sun's compass direction
  — but only if you know which way the photo itself was facing, or you
  can work out north from something in the scene (a road that runs
  north–south on a map, a building whose orientation is known).
- **Shadow length → altitude.** A tall sun makes a short shadow. A low
  sun makes a long shadow. The exact relationship is a right-angled
  triangle: the object is vertical, the ground is flat, the shadow is
  the horizontal side.

```
        sun
         \
          \  shadow length = ?
           \
      top of object (height H)
            |
            | H
            |
      base of object ———— tip of shadow
                  shadow length L
```

The formula is:

```
tan(altitude) = H / L
altitude = arctan(H / L)
```

You do **not** need to know H and L in metres. You only need their
*ratio*, because the triangle scales. Measure both in pixels, centimetres
on a printout, or any single unit, and the ratio is the same. This is
why Bellingcat's guides stress: "what matters is only the proportional
length of the shadow compared to the object."

Worked numbers, so the arithmetic is visible:

- If the shadow is exactly as long as the object is tall (L = H),
  H/L = 1, altitude = arctan(1) = 45°.
- If the shadow is 1.61 times the object height (a real example quoted
  in OSINT shadow guides, L/H = 1.61), then H/L = 1/1.61 = 0.621, and
  altitude = arctan(0.621) ≈ 31.8°. The sun was about a third of the
  way up the sky.
- If the shadow is only 0.38 times the object height (Bellingcat's
  Shadow Finder beach example: object 273 pixels, shadow 104 pixels,
  L/H = 104/273 ≈ 0.38), then H/L ≈ 2.63, altitude ≈ 69°. The sun was
  high — near midday, or in the tropics.

Sources for the method and examples:

- https://www.bellingcat.com/resources/2021/05/18/unsure-when-a-video-or-photo-was-taken-how-to-tell-by-measuring-the-length-of-shadows
- https://sector035.nl/articles/chronolocation-of-media
- https://www.suncalc.org

## 2. What professionals actually do, step by step

### Step 1 — Pick a usable object, or stop

The ideal object is:

1. **Vertical** — a person standing, a lamp post, a fence post, a
   building edge. A leaning person, a truck, or a container lying
   sideways does not work cleanly.
2. **On flat ground** — the shadow must fall on a surface level with
   the horizon. A shadow climbing a wall, a slope, or steps is not a
   clean triangle.
3. **Fully visible** — base, top, and shadow tip must all be visible.
   If the shadow runs off-frame, under a truck, or into a crowd, you
   cannot measure L.
4. **Roughly at right angles to the camera** — the object and its
   shadow should be seen side-on, not foreshortened by looking almost
   along the shadow. Perspective is the biggest silent error: a shadow
   pointing towards or away from the camera looks shorter than it is.

Bellingcat lists exactly these four conditions as the conditions for
the technique to "work well": location and date known, object and
shadow roughly at right angles to the camera, shadow on a flat surface,
and no strong lens distortion such as a fish-eye lens.

In practice, a professional marks three points in an image editor
(GIMP is the example used in the Bellingcat guides): base of the
object, top of the object, tip of the shadow. Then they measure the
two distances in the same unit and write down the ratio, with an
error range — for example, "L/H = 1.7 ± 0.2", not "L/H = 1.73 exactly".

### Step 2 — Decide which question the shadow can answer

There are three unknowns that trade against each other: **where**
(latitude/longitude), **when** (date), and **what time of day**.
One shadow measurement gives you two sun angles (azimuth + altitude).
That is enough to solve for **one** of the unknowns if the other two
are already known, or to narrow a range if only one is known. It is
never enough, on its own, to solve for all three at once.

| What you already know | What the shadow can give you | Example from the guides |
|---|---|---|
| Location + date | Time of day (chronolocation) | Al Aqsa compound, Jerusalem, 14 Oct 2019: object height entered in SunCalc as 2.33 m, shadow matched at 3.53 m → 09:37, against a true EXIF time of 09:43 — 6 minutes off. |
| Location + date | Time of day, from a video still | Zabid, Yemen, 12 May 2015: a man measured 5.67 cm in the image, his shadow 9.84 cm, ratio 1.74 → 16:14. Shifting ±15 minutes gives ratios 1.51 and 2.02, so the honest result is a window, roughly 15 minutes either side, not a minute. |
| Date + time | A ring of possible locations (geolocation) | See Shadow Finder below: at one instant, every place where the sun sits at the same altitude lies on a ring around the subsolar point (see section 4). |
| Location + time | A date window | The same altitude/azimuth occurs on two dates a year (spring/autumn symmetry) and twice a day (morning/afternoon) — so expect two answers, and use shadow *direction* to kill the morning/afternoon duplicate. |

The guides are explicit about the duplicates: a given shadow length
occurs twice a day (morning and afternoon) and, for a given time of
day, on roughly two dates a year. A professional therefore always
reports a **window** ("between 09:20 and 10:00", "March or September"),
and uses a second clue — shadow direction, vegetation, clothing,
a building that did not exist yet — to break the tie.

### Step 3 — Run it in SunCalc (manual, one candidate place at a time)

SunCalc (https://www.suncalc.org) simulates the sun's path for a
chosen place, date and time. The manual workflow used in the guides is:

1. Put the pin on the candidate location.
2. Set the date.
3. In the sidebar, use the "object level" / object-height field: type
   the object's height (in the Bellingcat examples, the measured
   image height is entered as if it were metres — 2.33, 5.67 — because
   only the ratio matters, so the unit is arbitrary as long as it is
   consistent).
4. Slide the time until SunCalc's simulated shadow length matches the
   measured ratio, and check that the simulated shadow *direction*
   also matches the photo.
5. Slide ±15 minutes either side and record how fast the ratio changes.
   If the ratio barely moves, the time window is wide and the method
   is weak for that photo. If it moves fast (as in the Zabid example,
   1.51 → 1.74 → 2.02 across 30 minutes), the window is tight.

SunCalc also shows the sun's path as a curve for the day, and the
yellow band of where the sun can be at any date in the year. That band
is useful for a quick falsification: if a photo claims "winter morning
in Oslo" but the shadows are short and point north, the claim fails
before any number is calculated.

Sources:

- https://www.bellingcat.com/resources/2021/05/18/unsure-when-a-video-or-photo-was-taken-how-to-tell-by-measuring-the-length-of-shadows
- https://sector035.nl/articles/chronolocation-of-media
- https://www.suncalc.org

### Step 4 — Or run it as a ring search (Shadow Finder)

When the **date and time are known but the place is not**, checking
one SunCalc pin at a time is too slow. Bellingcat's Shadow Finder
tool automates the same physics over the whole Earth:

1. At any instant there is exactly one point on Earth where the sun
   is directly overhead — the **subsolar point**. A vertical stick
   there casts no shadow.
2. Move away from that point and the sun sits lower, so shadows get
   longer. The distance from the subsolar point fixes the sun's
   altitude exactly.
3. Therefore, for a given date, time, and measured shadow ratio, every
   place on Earth with that altitude lies on a **ring** (a circle
   centred on the subsolar point). Shadow Finder draws that ring on a
   world map.
4. The ring alone does not pinpoint anything — it crosses many
   countries. The professional then cuts it down with other clues:
   "it must be coastline" (Bellingcat's beach example: the ring left
   Algeria, Italy, Croatia, Yemen, Somalia, Djibouti as coastal
   candidates, and ruled out Portugal, South Africa and India),
   "it must be in this district", "it must have this language on signs".
5. With **two photos from different times** (same place, different
   sun position), you get two different rings. Their overlap is
   usually just two spots on Earth. In Bellingcat's worked example,
   the overlap was Cameroon and Croatia; Cameroon was inland, so
   Croatia remained, and street view then confirmed the beach near
   Split.

Important caveats from the same guide: the date and time must be
known first (from a livestream timestamp, a clock in frame, or
metadata — and metadata can be wrong, so it must be treated as a
claim to check, not as proof). If you enter local time instead of
UTC, the tool converts it per location and you do not get a clean
ring. And the four ideal conditions from Step 1 still apply: a bad
measurement gives a confident-looking but wrong ring.

Source:

- https://www.bellingcat.com/resources/2024/08/22/shadow-geolocate-geolocation-locate-image-tool-open-source-bellingcat-measure

## 3. What happens when inputs are missing — the screenshot case

This is the case that matters for the Photo Locator's fruit-market
screenshot, and it is where most amateur attempts go wrong. The
screenshot has:

- A UI clock reading "2:09" at the top of the phone screen.
- A file/screenshot date in EXIF, 2026-10-30 14:09:46.
- Clear shadows: men's shadows falling to image-left, the
  photographer's phone shadow at bottom-right, bright hard sunlight,
  a clear blue sky.

What a professional does with each of those:

**The UI clock is not a scene time.** It is the time on the phone
that took the screenshot, or the time shown by the app's player UI.
It tells you when the screenshot was taken (or when the viewer
watched the video), not when the scene was filmed. Feeding "2:09"
into SunCalc or Shadow Finder as if it were the scene time is a
category error: you would be computing the sun for the wrong moment,
and the ring or time you got out would be meaningless, however
precise it looked.

**The screenshot EXIF date is not a scene date.** A screenshot file
carries the date the screenshot was created, not the date the
original video was shot. Social platforms also strip or replace
EXIF on upload. Sector035's guide warns explicitly: treat EXIF as
corroborating information, verify it against the content, and
remember that camera clocks are often set to the wrong timezone.

**No heading, no scale, no right-angle object.** In the market
screenshot, no single vertical object is cleanly side-on with a
fully visible shadow on flat ground and a known compass bearing.
The walkway recedes in perspective, so shadows pointing along the
walkway are foreshortened. The men's shadows are usable only as a
*relative* clue: sun behind the photographer, shadows to the left,
sun moderately high — i.e. "bright, clear, daytime, sun not low".
That is a scene-type filter (it rules out dawn, dusk, overcast,
night), not a SunCalc input.

**So what is the honest output?** Exactly what the guides recommend
when inputs are missing: do not run the calculation. Report:

- Sun: clear, hard, direct, moderately high, behind the photographer.
- Time band: late-morning to early-afternoon *type* of light, with
  no clock time claimed.
- Date/season: not determinable from light alone.
- Location from shadows alone: not determinable. No ring, no time,
  no latitude.

What *would* unlock the method for this photo, in order:

1. The original video, not a screenshot — with a real capture
   timestamp, or at least a post/upload timestamp that can be
   checked against the video's own content.
2. A second frame from the same shoot at a different time (two rings
   → overlap → two candidates).
3. A known compass bearing for the road/walkway (from a map: which
   way does this stretch of road run?), so shadow direction in the
   photo can be turned into an azimuth.
4. A clean vertical reference at right angles to the camera with a
   fully visible shadow — a lamp post is the classic choice, and this
   photo's lamp post is partly cropped and its shadow is not cleanly
   measurable.

Without at least (1) or (3), any SunCalc/Shadow Finder number for
this screenshot would be invented precision.

## 4. Terrain, skyline and building geometry — confirming a viewpoint

Shadows narrow *when* or *where in a ring*. Terrain and geometry
confirm *which exact viewpoint*. Professionals use them in a
different order: first narrow the search area with language, signs,
vegetation and other clues, then test candidate viewpoints one by
one against a rendered view. The test is always a visual overlay:
does the rendered skyline sit on top of the photo's skyline?

### Mountain / natural skyline: PeakVisor PhotoFit

PeakVisor was built for mountaineers, and Bellingcat's guide shows
it used for geolocation precisely because its terrain rendering is
more detailed than Google Earth's smoothed rendering in jagged
country. The workflow is:

1. Narrow to a search area first (in Bellingcat's Tajikistan
   example: east of Rushon village, on sloping ground near the
   foothills, not on a steep summit — because the mourners wore
   trainers, not climbing gear).
2. Use the 2D contour map (contours 10 metres apart) to exclude
   areas that are too high, too steep, too low, or too flat for what
   the photo shows, and to prioritise "green" areas that could match.
3. Drop the pin at a candidate viewpoint and open the 3D panorama.
   This renders the surrounding terrain from that exact spot, with
   peaks labelled with name and distance.
4. Use **PhotoFit**: overlay the rendered terrain silhouette (a red
   line in the guide's screenshots) onto the source photo. Slide the
   viewpoint, heading, and field of view until the silhouette's
   peaks, notches and ridges sit on the photo's skyline. A match
   needs *several* features to line up at once — one peak is not
   enough, because many valleys share one similar peak.
5. Check distances: PeakVisor labels each peak with its distance
   from the viewpoint (for example, a peak shown as 17.3 km away).
   A small close hill and a large distant mountain can look the
   same size in a photo; the distance label, cross-checked on a
   map, breaks that ambiguity. Field of view matters here too: a
   wide-angle render stretches the skyline, a telephoto compresses
   it, so the analyst must match the photo's apparent field of
   view, not just its peaks.
6. If a candidate viewpoint does not match, cross it off and move
   to the next prioritised area. The guide is frank that this is
   painstaking: in mountainous districts the view changes fast over
   short distances, so many viewpoints must be tested.

PeakVisor's limit, stated in the same guide: it renders *natural*
features well, but does not recognise buildings. For an urban photo,
it is the wrong tool for the buildings themselves — it is useful
only if the photo also contains a natural skyline, a river valley,
or a coastline.

Sources:

- https://www.bellingcat.com/resources/2023/07/13/more-than-mountaineering-using-peakvisor-for-geolocation/
- https://bellingcat.gitbook.io/toolkit/more/all-tools/peakvisor.md

### Google Earth 3D and historical imagery: the urban equivalent

For cities, the equivalent of PeakVisor's panorama is Google Earth
Pro's ground-level / 3D view, plus its historical imagery slider:

1. **Drop a pin and tilt.** Search the candidate coordinates, then
   tilt the view from top-down to ground level and rotate it until
   the viewing direction matches the photo's heading. In the
   mountain example above, Bellingcat compared the same viewpoint
   in PeakVisor and in Google Earth Pro side by side — Google's
   terrain was smoother and less distinctive, which is why the
   choice of renderer matters.
2. **Match the building geometry, not just one building.** A
   professional checks a *constellation*: the relative positions,
   heights, roof shapes, and gaps between several buildings; the
   angle of a road or river; the bend in a road; the position of a
   bridge or tower relative to the foreground. One white tower
   matches a thousand cities. A white tower *plus* an unfinished
   concrete shell at a specific angle *plus* a road running a
   specific way is a fingerprint.
3. **Use historical imagery to date the scene.** Google Earth Pro's
   clock slider shows archived satellite/aerial views for the same
   place on different dates. If a building in the photo did not
   exist in the 2022 view but does in the 2024 view, the photo
   cannot be from 2021. Conversely, a building demolished before
   the claimed date falsifies the claim. The guides stress that
   historical imagery is dated overhead imagery, not a live feed,
   and that 3D buildings are switched off while it is active.
4. **Measure on the map.** Distance between two landmarks, road
   width, building footprint size, and elevation can all be
   measured in Google Earth / Google Maps and compared with what
   the photo implies. An elevation profile along a road (Google
   Earth Pro's elevation-profile tool) tells you whether the ground
   in the photo should be flat, sloping, or stepped — a useful
   falsifier for a photo claimed to be on a hillside.
5. **Then go to street level.** Where Street View or Mapillary
   covers the road, the final confirmation is a ground-level
   panorama from the same spot, matched frame-to-frame: same
   shopfronts, same lamp posts, same road markings, same building
   edges. Satellite alone rarely closes an urban case; street
   level does.

Sources:

- https://googletreks.org/guides/google-earth-historical-imagery/
- https://usersearch.com/resources/intel-hub/blog/image-geolocation-face-matches-case/

### Building height from a satellite shadow (the reverse use)

The same triangle works in reverse on satellite imagery, and it is
how analysts estimate building heights without visiting the site:

```
height = shadow length × tan(sun elevation)
```

The satellite image's metadata gives the sun elevation, sun azimuth,
and the sensor's off-nadir angle (how far from straight-down the
satellite was looking). The analyst measures the building's shadow
on flat ground, corrects for the sensor angle (if the satellite was
not looking straight down, the building's own side hides part of
its shadow, and the visible shadow is shorter than the true shadow),
and multiplies. Apollo Mapping's worked example: a WorldView-2
image with sun elevation 46.733° and a measured shadow of
746.421 m gives a height of 746.421 × tan(46.733°) ≈ 793 m — the
Burj Khalifa, whose published height is in the same range, which
validates the method to first order.

The same cautions apply: the shadow must be on flat ground, its tip
must be visible, and the sun elevation must be known for the
satellite image's own date/time, not for the ground photo's date.
A height estimated this way is a *check* on a candidate ("is this
tower about 10–12 storeys, as the photo suggests?"), not a proof
on its own.

Source:

- https://apollomapping.com/blog/shadows-angles-measuring-object-heights-satellite-imagery

## 5. Worked logic: how the pieces combine on a real case

Take the Bellingcat Shadow Finder beach case as the template,
because it shows every stage and its limits:

1. **Time known exactly** (a livestream snapshot, 2024-07-10
   10:30:46 UTC) — not guessed from a UI clock.
2. **Object chosen carefully** — a beach shower, vertical, shadow
   on near-flat ground, almost at right angles to the camera.
   Measured in the image: height 273 pixels, shadow 104 pixels,
   ratio 0.38 → sun altitude ≈ 69°.
3. **Ring drawn** — every place on Earth with that altitude at that
   instant. Result: a band crossing many countries.
4. **Cut by another clue** — "it is a beach", so only coastal
   sections of the ring survive: Algeria, Italy, Croatia, Yemen,
   Somalia, Djibouti.
5. **Second time, second ring, overlap** — a photo from the next
   day, a few hours later, gives a different ring. Overlap: only
   Cameroon and Croatia. Cameroon is inland → Croatia.
6. **Street view closes it** — searching beaches near Split finds
   a street-view image in which the webcam itself is visible.

Note what did *not* happen: nobody claimed a pinpoint from the
shadow alone. The shadow gave a ring, the coastline gave a short
list, the second ring gave two candidates, and street view gave
the exact spot. Each stage only narrowed; the last stage confirmed.

For an urban market photo with no mountains, the same template
translates to:

1. Language/script and trade pattern narrow to a region and a
   market type (already done for the Badamtoli photo: Bengali,
   fruit auction, covered vans).
2. A candidate *road segment*, not a city centre point, is chosen
   (for example, the Sadarghat–Babubazar Bridge road).
3. Google Earth / Street View / Mapillary is walked along that
   segment, viewpoint by viewpoint, checking the building
   constellation: white tower, unfinished shell, shack line,
   guardrail, walkway direction, lamp pole.
4. Shadows are used only as a *check* on a candidate viewpoint
   once a real scene date/time is known — or, if no date/time is
   known, as a filter ("sun behind the photographer, moderately
   high") that a candidate viewpoint must not contradict.
5. If no viewpoint matches, the answer stays "corridor, top
   candidate, not pinpointed" — and the report lists exactly which
   viewpoint element is missing (a legible sign, a second frame,
   a street-view panorama of that segment).

## 6. Common mistakes professionals explicitly warn against

- **Using a UI clock, a screenshot date, or an upload date as the
  scene time.** All three are about the file or the viewer, not
  the scene. Sector035's guide treats EXIF as corroboration only,
  to be verified against content.
- **Reporting a minute when the method gives a window.** The Zabid
  example's ±15-minute sensitivity check is the model: slide the
  time until the ratio clearly stops matching, and report that
  window.
- **Ignoring the morning/afternoon and spring/autumn duplicates.**
  A shadow length alone always has a twin. Shadow direction, or
  an independent date clue, must break it.
- **Measuring a foreshortened shadow as if it were side-on.**
  Perspective shortens shadows pointing towards/away from the
  camera. If the object is not roughly at right angles to the
  camera, the ratio is biased and the altitude is wrong.
- **Using a smoothed renderer where a detailed one is needed.**
  Google Earth's ground-level view smooths jagged terrain; PeakVisor
  renders it in detail. Using the wrong renderer and concluding
  "no match" is a tool error, not evidence.
- **Claiming a satellite score as a geometric match.** A satellite
  image cannot see a facade, a tiled walkway, or painted lettering.
  It can only check layout: road width, building line, footprint
  positions. Any "match score" that pretends otherwise is false
  evidence.
- **One feature = one place.** A single peak, a single tower, or a
  single shadow ratio matches many places. Professionals require
  several independent features to agree, and they record which
  rival candidates each feature rules out.

## 7. Checklist for the Photo Locator (what to add, in order)

1. **Provenance gate first.** Separate scene / post metadata / UI
   before any geometry. UI clock and screenshot date must be
   labelled "not a scene time" in the report, never fed to a sun
   calculator.
2. **Shadow measurement only when the four conditions hold.**
   Vertical object, flat ground, full shadow visible, roughly
   side-on, plus a known date/time *or* a known location. Otherwise
   record only the qualitative filter (sun high/low, behind/ahead
   of photographer) and stop.
3. **SunCalc as a falsifier, not a finder, when time is unknown.**
   For a candidate place, check: could the sun have been where the
   photo shows it, on any plausible date? If no, rule the candidate
   out. If yes, that is support, not proof.
4. **Shadow Finder / ring search only when date + time are known
   from a trustworthy source** (livestream timestamp, verified
   original file, a clock *in the scene*). Two times → two rings →
   overlap, as in the beach case.
5. **Terrain/skyline overlay for natural skylines** (PeakVisor
   PhotoFit: rendered silhouette over the photo, several peaks
   lining up, distances checked).
6. **Building-constellation overlay for urban photos** (Google
   Earth 3D + Street View/Mapillary, walked segment by segment,
   historical imagery used to check that buildings existed at the
   claimed date).
7. **Building height as a check, not a claim** (satellite shadow ×
   tan(sun elevation), with off-nadir correction, compared with
   the photo's storey count).
8. **Report format:** for each candidate, state which inputs were
   known, which were missing, the measured ratio with its error
   range, the time window (never a minute), the ring or viewpoint
   tested, and what would falsify the conclusion. A method that
   cannot run must say so, in the report, rather than being
   quietly skipped.

## Sources

- SunCalc — https://www.suncalc.org
- Bellingcat, shadow length / chronolocation — https://www.bellingcat.com/resources/2021/05/18/unsure-when-a-video-or-photo-was-taken-how-to-tell-by-measuring-the-length-of-shadows
- Bellingcat, Shadow Finder — https://www.bellingcat.com/resources/2024/08/22/shadow-geolocate-geolocation-locate-image-tool-open-source-bellingcat-measure
- Sector035, Chronolocation of Media — https://sector035.nl/articles/chronolocation-of-media
- Bellingcat, PeakVisor for Geolocation — https://www.bellingcat.com/resources/2023/07/13/more-than-mountaineering-using-peakvisor-for-geolocation/
- Bellingcat Toolkit, PeakVisor — https://bellingcat.gitbook.io/toolkit/more/all-tools/peakvisor.md
- Apollo Mapping, Shadows and Angles (building height from satellite shadow) — https://apollomapping.com/blog/shadows-angles-measuring-object-heights-satellite-imagery
- Google Earth Historical Imagery guide — https://googletreks.org/guides/google-earth-historical-imagery/
- Image Geolocation and Verification Guide (SunCalc workflow, Google Earth Pro historical imagery, Street View/Mapillary) — https://usersearch.com/resources/intel-hub/blog/image-geolocation-face-matches-case/
