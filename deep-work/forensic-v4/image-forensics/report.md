# Image forensics — phone screenshot, not a camera photo

## Scope and method

- **File examined, and only this file:**
  `~/workspace/user/files/0BBFEEE3-F766-4E67-B2E1-77312F581271-photo-D039C6A7-0929-4FBF-BC7C-68B9F667535F.jpg`
- **Method:** visual read of the file itself, plus Python/Pillow file
  metadata. No other file was read for this report, no API key was
  used, and no location was assumed from any earlier work.
- **Rule applied throughout:** evidence first, conclusion last.
  Anything that cannot be read clearly in this file is marked
  “not legible / not usable”, not guessed.
- **No pinpoint is claimed in this report.** The verdict at the end
  is a cue-strength verdict, not a coordinate or a street address.

## 1. File and metadata — what the file itself says

| Item | Value found in this file |
|---|---|
| Format | JPEG, RGB |
| Pixel size | 1170 × 2532 |
| Aspect ratio | 0.462 (tall phone portrait, approx. 19.5:9) |
| File size | 577,501 bytes (as read; 564 KB on disk listing) |
| SHA-256 (as reported by the file read) | `e4fd179d1ed307b1af7295703a69082e9e88330fa1a6c716dde5d75a46de0205` |
| EXIF tag count | 6 only |
| EXIF tags present | ResolutionUnit = 2; ExifOffset = 122; Orientation = 1; DateTime = `2026:10:30 14:09:46`; XResolution = 144.0; YResolution = 144.0 |
| EXIF tags absent | Make, Model, LensModel, DateTimeOriginal, exposure, aperture, ISO, focal length, GPS — all absent |
| GPS IFD (tag 34853) | Empty `{}` — **no GPS, no latitude, no longitude** |
| JFIF / DPI | JFIF 1.1, 144 dpi (screen resolution metadata, not a print or camera-sensor value) |

**What this metadata proves, and what it does not:**

- It proves this is a **screenshot file**, not a camera original.
  A camera original from a phone normally carries Make/Model and
  DateTimeOriginal, and often GPS. This file carries none of those.
- The only date in the file, `2026:10:30 14:09:46`, is therefore
  read as a **screenshot / file-creation date**, not as the date
  the scene was filmed. The scene video could be older, reposted,
  or filmed on a different day.
- The status-bar clock in the picture itself reads **2:09**,
  which is consistent with 14:09 in 12-hour form. That consistency
  supports “screenshot taken at about 14:09 on 2026-10-30” — it
  does **not** support “scene filmed at 14:09 on 2026-10-30”.
- Orientation = 1 means no rotation correction is hidden in the
  file; the tall portrait orientation is the image as saved.
- No conclusion about the phone model, the app version, or the
  poster can be drawn from these 6 tags alone.

## 2. What kind of image this is

This is a **screenshot of a vertical social-video / post viewer**,
not a still photograph taken in the app’s camera.

Evidence for “screenshot of a viewer” (all visible in the frame):

- A phone status bar across the top.
- A viewer header (back arrow, search, profile/menu icon) overlaid
  on the video.
- A right-hand engagement rail (like, comment, share, bookmark,
  more-options) overlaid on the video.
- A poster header, caption, and “Follow” control overlaid on the
  lower video.
- A bottom comment-input bar on a black background, outside the
  video area.
- A tall 1170 × 2532 frame that matches a phone screen, not a
  camera sensor’s usual still-photo ratio.

Consequence: **there are two layers in this one file** — (a) the
video scene underneath, and (b) the viewer/phone UI on top of it.
Every later section keeps those layers separate. Mixing them is
the main error this kind of file invites: UI text is not scene
signage, and a poster’s account name is not a street sign.

## 3. Complete UI inventory — every overlay element

Position is given as seen in the 1170 × 2532 frame, top-to-bottom.

### 3a. Phone status bar (top edge, dark gradient strip)

| Element | Reading in this file | Layer | Trust for location |
|---|---|---|---|
| Time, top left | `2:09` | Phone UI | Screenshot time only; see §1. Not scene time. |
| Mobile signal, top right | Signal bars icon | Phone UI | No location value. |
| Wi-Fi, top right | Wi-Fi icon | Phone UI | No location value. |
| Battery, top right | `79` with battery icon (79%) | Phone UI | No location value. |

The status bar sits over the sky. It does not hide a landmark,
but it does cut the top of the sky and the top of the right-hand
building.

### 3b. Viewer header (just below the status bar)

| Element | Reading | Layer | Trust |
|---|---|---|---|
| Back arrow, top left | `<` (white chevron) | Viewer UI | Navigation only. |
| Search, top right | Magnifying-glass icon | Viewer UI | No location value. |
| Profile / menu, top right | Circle with three dots inside | Viewer UI | No location value; not a person’s face. |

### 3c. Right-hand engagement rail (right edge, over the scene)

| Element | Reading | Layer | Trust |
|---|---|---|---|
| Like | Thumbs-up icon, count `109` below it | Viewer UI | Engagement only. 109 likes do not locate the scene. |
| Comment | Speech-bubble icon, count `5` below it | Viewer UI | Engagement only. |
| Share | Curved share arrow, no count legible in this file | Viewer UI | No location value. |
| Bookmark / save | Bookmark outline icon | Viewer UI | No location value. |
| More options, lower right | `...` (three dots) | Viewer UI | No location value. |

The rail overlaps the right edge of the scene for most of its
height: it covers part of the right-hand wall, tarp, debris edge,
and the lower tiled walkway on the far right. It does not cover
the two men or the central containers.

### 3d. Poster header (lower left, over the scene)

| Element | Reading | Layer | Trust |
|---|---|---|---|
| Profile avatar, lower left | Circular avatar with a blue ring, showing red round fruit (apples/tomatoes-like) on green foliage | Poster UI | Supports “fruit” theme only. Not a location proof, and not a person’s face. |
| Account name | Bangla text: `ফলের বাজার` — read in this file as “fruit market” (literally: fruit’s market) | Poster UI | **Lead only, not scene evidence.** An account can be named after a trade or a market without the video being filmed in that market, and an account can repost a video filmed elsewhere. Do not treat this as a street sign. |
| Globe / visibility icon | Small globe icon after the account name | Poster UI | Public-post indicator only. |
| Post age | `Today` (English) | Poster UI | Relative to the post/screenshot day (2026-10-30 by file date). Does not prove the scene was filmed that day. |
| Follow control | Pill button labelled `Follow` | Viewer UI | No location value. |

### 3e. Caption (bottom, over the scene)

| Element | Reading | Layer | Trust |
|---|---|---|---|
| Caption text, white Bangla | `আজকে সাদা আঙ্গুর নিলামে কত বিক্রি কর...` followed by `more` | Poster UI | **Lead only.** In plain terms as read here: “today, white grapes at auction, how much sold for…” — truncated by `...` / `more`, so the full sentence, price, and any place name that might have followed are **not in this file**. The caption supports a fruit-auction theme; it does not name a city, market, or street in the visible portion. |
| `more` | English word `more` after the truncated caption | Viewer UI | Means the caption is cut off in the viewer. Do not invent the hidden remainder. |

### 3f. Bottom comment bar (black strip, below the video)

| Element | Reading | Layer | Trust |
|---|---|---|---|
| Comment input | `Add a comment` in a dark pill | Viewer UI | No location value. |
| Emoji button | Smiley-face icon | Viewer UI | No location value. |
| GIF button | `GIF` in a rounded box | Viewer UI | No location value. |

The black strip is outside the video. It crops the bottom of the
walkway: the walkway’s lower end, and anything that might have
been below it in the original video, are not in this file.

## 4. Scene inventory — what is underneath the UI

This is the video scene itself, ignoring all UI in §3.

**Setting and surface:**

- A narrow, straight, paved walkway running away from the camera
  toward the centre of the frame, in a checkered pattern of
  yellow-brown and reddish-brown tiles. The pattern is large and
  clear in the foreground and gets smaller with perspective.
- On the right edge of the walkway: dirt, loose debris, litter,
  and broken ground, next to a low grey wall.
- On the left edge: a grey concrete barrier / guardrail running
  alongside the walkway.

**Left foreground — large container / truck trailer:**

- A very large, blue, vertically corrugated container or truck
  trailer fills the left side, from top to mid-frame.
- It has a tan / light-brown lower band with dark Bangla writing
  on it. That writing is **partially cropped at the left edge and
  angled away from the camera**; in this file it is not reliably
  transcribable in full, and no full transcription is claimed here.
- Above the tan band, large pale lettering on the blue container
  is also angled, partly cropped, and soft from distance/compression.
  It is **not reliably legible** in this file.
- Dark space and a wheel/axle area are visible under the container,
  consistent with a parked trailer, but the cab, licence plate,
  and full vehicle are not in frame.

**Centre background — second container / truck:**

- Further down the walkway, a second container/truck is seen
  end-on: blue upper section, bright yellow lower section, and a
  red section to its right.
- Yellow Bangla writing is visible on its blue section, but at
  this distance and compression it is **small and blurred and is
  not reliably transcribable** in this file.
- No licence plate, fleet name, or route marking is legible on it.

**Right side — stalls, wall, and buildings:**

- Right foreground/mid-ground: low makeshift structures with a
  dark, sloped, tarp / corrugated-metal roof, a grey wall below
  it, and a hanging translucent plastic sheet on the right edge.
- Right background: a tall, white, multi-storey residential
  building with repeated balconies and windows, laundry/clothes
  visible on some balconies, and a blue board with yellow Bangla
  writing on its lower side. That board is **cropped at the right
  edge and not reliably legible** in this file.
- Centre background: a taller, unfinished-looking concrete
  high-rise with a grid of small window openings, plus lower
  mid-rise buildings behind it.
- A tall street-lamp pole with overhead wires runs down the right
  side. No street-name plate, shop sign, or building number is
  legible on any building in this file.

**People (described only as scene elements; no identification attempted):**

- Two men in the mid-distance on the walkway, both small in frame.
  - One, back to the camera, wearing a red sports jersey with
    `40` on the back and light-coloured trousers, walking away
    from the camera on the left side of the walkway.
  - One, facing toward the camera, wearing a reddish-brown shirt
    and light-coloured loose trousers, carrying a yellow-topped
    box on his head with one arm raised to steady it.
- A third, much larger shadow on the lower tiles is the
  photographer’s own shadow (person holding a phone up), not a
  third person standing in the scene.
- Faces are distant, small, and soft in this file. **No person is
  identified, and no face in this file is usable for identification.**
  Skin tone, age, and other personal attributes are not assessed
  here: they are not location evidence in this frame, and the
  resolution does not support a reliable reading.

**Sky, light, and shadows:**

- Sky: clear, solid blue, no cloud visible in the exposed sky area.
- Light: bright, direct daylight, high contrast between sunlit
  tiles and shadow.
- Shadows: the two men cast shadows to their own left; the
  photographer’s shadow falls forward onto the tiles toward the
  centre of the frame. That is consistent with sun behind and
  somewhat to the right of the photographer, but **no compass
  direction, no sun angle, and no scene time can be derived from
  this single frame** — there is no compass, no known time of
  filming, and the screenshot clock is not the scene clock.
- Vegetation: no tree, lawn, or significant planting is visible
  in the scene area. Water/shoreline: none visible. Those absences
  are noted as “not in frame”, not as proof the wider area has no
  water or vegetation.

**What the scene is, in plain terms:**

An urban, working, market/logistics edge: parked container
trailers, a tiled pedestrian path, informal stalls, porters
carrying goods on foot, and dense multi-storey housing behind it.
That combination fits a wholesale market / transport yard fringe
in a dense South Asian city. It does not, by itself, name a city,
a market, or a street.

## 5. Cropped, covered, or obscured — what is missing from this file

| Area | What is lost / covered | Why it matters |
|---|---|---|
| Top | Sky and building tops cut by the status-bar gradient and the viewer header | No skyline, no roof sign, no full building outline to match. |
| Left edge | Left container’s writing and body cropped at the frame edge; cab and front of the trailer out of frame | The most legible Bangla on the container is cut off, so it cannot be used as a sign. |
| Right edge | Right building, blue board, wall, and tarp cut by the frame edge and by the engagement rail | The blue board’s Bangla is cut off; the rail also covers the right walkway edge. |
| Bottom | Walkway’s lower end cut by the caption and the black comment bar | No foreground context, no street junction, no shopfront at the camera’s feet. |
| Centre distance | Distant container writing, building signs, and faces soft/blurred by distance + compression | No legible distant sign to read. |
| Caption | Caption truncated with `...` / `more` | Any place, price, or detail after the cut is not in this file. |
| Whole video | Only one frame of a video is present | No motion, no pan, no second angle, no audio, no comments thread. A single frame cannot show what the video showed before or after. |

In short: this file is a **tight, UI-covered crop of a larger
video**, not a full, clean photograph of a place.

## 6. Image quality and compression

- **Resolution is high for a screenshot, low for reading distant
  text.** 1170 × 2532 is enough for the foreground tiles, the
  `40` jersey, the `109` / `5` counts, and the poster header, but
  distant Bangla on containers and boards breaks up into soft,
  blocky letterforms. That is a combination of distance, video
  compression (this is a frame from a compressed social video,
  re-saved as JPEG), and a second JPEG save as a screenshot.
- **Foreground is sharp enough to describe; background is not
  sharp enough to read.** The checkered tiles, container
  corrugation, tarp folds, and balcony grid are clear. Small
  lettering, faces, and distant signs are not.
- **Colour is saturated daylight colour** (blue sky, blue/yellow
  containers, red jersey, white buildings), with no colour cast
  that would suggest a filter or night mode. No colour-based
  location claim is made: container paint colours are generic
  fleet colours.
- **No obvious manipulation is visible in this file** — no cloned
  areas, no pasted sign, no mismatched lighting between the scene
  and the UI that would suggest the UI was faked onto a different
  photo. That is a negative observation (“nothing seen”), not a
  forensic authentication: a single JPEG read cannot prove a file
  is unedited, and no such claim is made here.
- **Faces and text that look readable at a glance are not
  reliably readable on inspection.** In particular: do not quote
  the left container’s tan-band writing, the distant container’s
  yellow writing, or the right blue board as if they were fully
  transcribed — in this file they are partial, angled, cropped,
  or blurred.

## 7. How screenshot status changes what can be trusted

| Evidence type | Status in this file | How to use it |
|---|---|---|
| EXIF GPS / camera / DateTimeOriginal | Absent | **Unusable.** No coordinate, no camera, no scene date can be taken from metadata. |
| File DateTime `2026:10:30 14:09:46` + status clock `2:09` | Present, consistent with each other | **Screenshot time only.** Use for “when this screenshot was taken”, never for “when the scene happened”. |
| Poster account name `ফলের বাজার` (fruit market) | Present, in UI layer | **Lead only.** Supports a fruit-trade theme. Does not prove the video was filmed in any particular market. |
| Caption (white grapes at auction, truncated) | Present, in UI layer, cut off | **Lead only.** Supports fruit-auction theme. The hidden remainder must not be invented. |
| Bangla script on scene containers (left tan band, distant container, right board) | Present in scene layer, but cropped/blurred | **Strong for language, weak for place.** It proves Bangla is written on vehicles/boards in the scene. Bangla alone proves a Bengali-language area, not a single country or city — Bengali is used in Bangladesh and in parts of India — so script alone cannot pinpoint a city. |
| Like `109`, comment `5`, Follow, share, bookmark | Present, in UI layer | **Unusable for location.** Engagement and viewer controls only. |
| `Today` post age | Present, in UI layer | **Weak.** Relative to post/screenshot day only; a reposted older video can still show as a new post. |
| Scene: containers, tiled walkway, stalls, high-rises, porters | Present, in scene layer | **Moderate for setting type.** Fits an urban wholesale-market / transport fringe. Does not name a market. |
| Scene: clear sky, shadows, no water, no vegetation in frame | Present, in scene layer | **Weak / negative only.** Describes this frame; it does not rule out water or trees just outside the frame. |
| Any street name, shop name, building number, landmark, licence plate | Absent / not legible | **Absent.** This is the main reason a pinpoint cannot be made from this file alone. |

## 8. Ambiguities and reading limits (stated, not smoothed over)

1. **Account-name reading:** the poster name is read here as
   `ফলের বাজার` (fruit market). Earlier automated OCR in this
   project read a similar string differently (as a month-name +
   market). That disagreement is itself evidence: at screenshot
   resolution, Bangla letterforms in UI text are close enough to
   be misread by a model. The visual reading in this report —
   fruit + market, consistent with the red-fruit avatar and the
   grapes-auction caption — is the more coherent reading, but it
   is still a **reading of a UI label, not a scene sign**, and it
   must not be promoted to a location.
2. **Container writing:** no full transcription is offered for
   the left tan band, the distant yellow writing, or the right
   blue board. Any future claim that quotes those strings in full
   would need a higher-resolution original frame, not this file.
3. **“Fruit market” vs “a market that sells fruit”:** the file
   shows a fruit-trade post and a container yard with porters,
   but it does not show fruit stalls, fruit crates, or a market
   sign in the scene itself. The market conclusion comes from the
   post layer (account + caption), not from a visible market
   sign in the scene. That distinction must be kept in any
   downstream hypothesis.
4. **Vehicle type:** the large blue object on the left is described
   as a container / truck trailer, not as a specific make, model,
   or fleet. No cab, plate, or fleet logo is legible, so no
   vehicle-based location claim is made.
5. **People:** two men are described by clothing and activity
   only. No identity, age, or personal attribute is inferred, and
   none is needed for a location verdict from this file.

## 9. Verdict and cue strength

**Verdict — from this file alone, with no outside assumption:**

> This is a phone screenshot, taken about 14:09 on 2026-10-30,
> of a social video/post about a fruit auction. The scene inside
> the screenshot is a dense urban wholesale / transport fringe
> in a Bengali-language area: container trailers, a checkered
> tiled walkway, informal stalls, porters on foot, and multi-storey
> housing. **No specific city, market, street, or coordinate can
> be determined from this file alone.** There is no GPS, no camera
> metadata, no legible street or market sign, and no unique
> landmark in frame. Any city or market name attached to this
> photo from this file alone would be a guess, not a forensic
> finding.

**Cue strength (for downstream hypotheses — use as weights, not as answers):**

| Cue | Strength | Reason in one line |
|---|---|---|
| Language area is Bengali-speaking | Strong | Bangla script in scene containers and in post text, read in the file itself. |
| Trade context is fruit / wholesale, with auction and porters | Moderate–Strong | Poster name + grapes-auction caption + porter carrying a box, but market proof comes from the post layer, not a scene sign. |
| Setting is a dense urban market / transport fringe | Moderate | Containers + tiled walkway + stalls + high-rises together, not any one element alone. |
| Country is Bangladesh (as opposed to a Bengali-speaking part of India) | Weak–Moderate, **not proven** | Bangla alone does not decide country; no Bangladesh-specific sign, flag, plate, or landmark is legible in this file. |
| Specific city, market, or street | Absent | No legible sign, no GPS, no landmark, no metadata. |
| Scene date / time | Absent / unusable | Only screenshot date/time are present; scene date is not in this file. |
| Person identification | Not attempted / unusable | Faces are distant, small, and soft; one man is seen from behind. |

**What would raise this file from a lead to a location:**

1. A higher-resolution original video frame in which the left
   container’s tan-band writing, the distant container’s writing,
   or the right blue board is fully legible.
2. The un-truncated caption (after `more`), or the post’s own
   location tag / comments, from the original post — not from
   this screenshot.
3. A second angle, a street-view match, or a market candidate
   whose satellite / street layout matches the tiled walkway,
   container line, and high-rise arrangement together — not a
   single element alone.
4. A camera original (not a screenshot) with GPS or a verifiable
   capture date, if one exists.

**Bottom line for the level-10 dossier:** this file is strong
evidence for *what kind of place* (Bengali-language urban
fruit-trade fringe, photographed as a social video and screenshotted
on 2026-10-30) and **no evidence at all, on its own, for *which*
market or street**. Treat every UI element as post metadata, every
scene element as setting evidence, and keep the two layers apart
in every downstream hypothesis.
