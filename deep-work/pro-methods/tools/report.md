# Professional photo-geolocation TOOLKIT inventory — research only

Date researched: 2026-10-30. Sources are cited by URL below.
Rule used throughout: a tool is listed only where a source confirms
its purpose. Where sources conflict on price or index size, both
figures are shown and flagged — do not quote one as settled.
Prices change; re-check the vendor page before buying.

## The professional method, in one paragraph

No single tool is enough. The method repeated across professional
guides is: preserve the original, read metadata, reverse-search the
image, list visible clues, query maps/OSM for combinations of clues,
compare candidates in street view and satellite imagery, use shadows
or weather only after the candidate list is small, and record how the
conclusion was reached so another person can reproduce it.

- https://cartelwatch.net/resources/finding-a-place-from-pixels-a-guide-to-geolocation-osint-tools/
- https://www.bellingcat.com/resources/2024/08/22/shadow-geolocate-geolocation-locate-image-tool-open-source-bellingcat-measure

A pin on a map is not evidence until the matching features are
written down. AI guesses are hypothesis generators, not proof.

## 1. Metadata / EXIF tools

### ExifTool
- What it is: free, open-source command-line tool by Phil Harvey
  that reads, writes and edits EXIF, IPTC, XMP and GPS metadata in
  hundreds of file types.
- Proves: GPS coordinates, capture timestamp (DateTimeOriginal),
  camera make/model, lens and software — *only if they survived in
  the file*.
- Does NOT prove: location of a screenshot, a reposted image, or
  any file whose metadata was stripped. Social platforms commonly
  delete GPS tags on upload. EXIF can also be edited, so a GPS
  value still needs a visual check against the scene.
- Cost: free, open source.
- Dhaka market-street use: first check on any camera original.
  On a phone screenshot it typically returns no GPS, no camera
  model and only a file/screenshot date — that date is NOT the
  scene date and must not be fed into shadow maths.
- Sources:
  - https://exiftool.org (via guides below)
  - https://www.redsecuretech.co.uk/blog/post/exiftool-practical-guide/868
  - https://cartelwatch.net/resources/finding-a-place-from-pixels-a-guide-to-geolocation-osint-tools/

### Online EXIF viewers — Metadata2Go, exif.tools, Jimpl, ExifMeta
- What they are: browser tools that display the same EXIF/GPS
  fields without installing software. Metadata2Go and exif.tools
  are repeatedly named as free viewers.
- Proves / does NOT prove: same as ExifTool, plus the privacy
  caveat that uploading a photo sends it to a third party.
  Prefer a local tool for sensitive images.
- Cost: free for basic viewing (sources differ on upload limits
  and paid extras; check the site).
- Dhaka use: quick GPS/timestamp triage on an original file only.
- Sources:
  - https://www.metadata2go.com/
  - https://undercodetesting.com/online-tools-for-extracting-and-analyzing-image-metadata-exif-data/

### FotoForensics, Forensically, Ghiro
- What they are: image-forensics tools. FotoForensics is named
  for error-level analysis (ELA) and metadata; Ghiro is an
  automated image-forensics/metadata tool.
- Proves: signs of recompression/editing and metadata — it can
  support or undermine trust in a file.
- Does NOT prove: location by itself, and ELA alone does not
  prove a photo is fake or real.
- Cost: FotoForensics basic use is described as free in the
  sources reviewed; Ghiro is open source.
- Dhaka use: check whether a market screenshot has been
  recompressed/cropped in a way that explains illegible truck
  lettering, before treating a blurry word as a reading.
- Sources:
  - https://fotoforensics.com/
  - https://github.com/techenthusiast167/D4rk_Intel-OSINT-Investigative-Toolkit

## 2. Reverse image search — find the image itself before guessing

Run more than one engine. Sources repeatedly stress that each
engine has a different index, so no two return the same results.

### Google Lens / Google Images
- What it is: Google's reverse image search. Upload, paste a URL,
  or drag a selection box to search just one part of an image.
  Results are split into exact matches, visual matches and
  follow-up AI answers; it can also read/translate text in a photo.
- Proves: whether the same or a closely edited copy already
  exists online, and (if the source page names a place) a lead
  to check — not a location by itself.
- Does NOT prove: location from similarity alone, and it
  intentionally restricts face-based matching. In one tested
  comparison it was the only engine to find the original of both
  a tight crop and a mirrored/recoloured edit.
- Cost: free, no sign-up for basic search.
- Dhaka use: search the *scene crop only*, with all phone UI
  removed, and separately search a crop of the truck lettering.
  A match to a post that names a market is a lead to verify in
  street view, not a pinpoint.
- Sources:
  - https://geekflare.com/guides/best-reverse-image-search-tools/
  - https://cartelwatch.net/resources/finding-a-place-from-pixels-a-guide-to-geolocation-osint-tools/

### Yandex Images
- What it is: Yandex's reverse image search, with a drag-to-frame
  crop tool, other sizes of the same image, similar images and
  text recognition.
- Proves: copies and other sizes, especially from Russian-language
  and Eastern European sources; sources commonly cite it as
  stronger for facial similarity than Google Lens.
- Does NOT prove: location, and its labels can be wrong — in the
  Geekflare test it labelled an edited lion photo as a
  16th-century geographer. Never cite a Yandex label as a fact.
  Face matching also raises privacy/ethics issues: do not use it
  to identify private people.
- Cost: free web search.
- Dhaka use: second engine after Lens, mainly for other sizes
  of the same frame (a larger copy may make truck lettering
  legible). Weak value for a Dhaka market photo that has only
  ever lived on a local social post.
- Source: https://geekflare.com/guides/best-reverse-image-search-tools/

### TinEye
- What it is: a dedicated exact/near-exact copy finder, not a
  lookalike finder. It fingerprints an uploaded image and compares
  it with its crawled index.
- Proves: where the same image has appeared, and — uniquely
  among free tools in the sources — sorting by oldest, which
  helps establish first publication. It also shows when it first
  indexed an image.
- Does NOT prove: what is in the picture, a similar-looking
  place, or a face. It is weak on mirrored/heavily edited images
  in the Geekflare test, and sources note it does not usually
  index social-media-only images.
- Cost: free for non-commercial web search (one source reports
  ~150 searches/week; another reports daily limits — treat as
  limited, not unlimited). Commercial API: sources agree on
  $200 for 5,000 searches as a bundle; monthly API pricing is
  reported differently across sources, so check tineye.com.
  Index size is reported as 67–86+ billion across sources —
  do not quote one figure as settled.
- Dhaka use: sort by oldest on a scene crop. If the earliest
  copy is a market page naming a place, that is provenance to
  verify, not proof.
- Sources:
  - https://geekflare.com/guides/best-reverse-image-search-tools/
  - https://www.quickonlinetips.com/archives/2008/05/tineye-image-search-match-photoshopped-photos-online/

### Bing Visual Search
- What it is: Microsoft's reverse image search — upload, paste a
  link, or take a photo; shows visual matches, pages with the
  image and readable text.
- Proves: a second opinion, especially for products, landmarks
  and text.
- Does NOT prove: much on its own for source tracing — in the
  Geekflare test it could not find any source pages for either
  edited version, though it recognised the photo in visual matches.
- Cost: free, no account for basic use.
- Dhaka use: cheap second opinion after Lens/TinEye; a null
  result here proves nothing.
- Source: https://geekflare.com/guides/best-reverse-image-search-tools/

### Lenso.ai, Copyseeker (second tier, named repeatedly)
- Lenso.ai: AI reverse search sorted into Duplicates, Related,
  Similar, Places and People, with alerts. Basic search free;
  sources report $19.99/month for source links and unlimited
  searches. Free results hide source links in the Geekflare test.
- Copyseeker: finds copies, ranks pages by site authority, adds
  AI-image detection and text extraction. Free; premium reported
  as $9/month.
- Dhaka use: Lenso's Places category is a lead generator only;
  Copyseeker's authority ranking can surface an original source
  above reposts. Neither replaces a street-view match.
- Source: https://geekflare.com/guides/best-reverse-image-search-tools/

### InVID-WeVerify (video, and therefore screenshots from video)
- What it is: a free, open-source browser extension (Chrome/Firefox)
  built for journalists and fact-checkers. It extracts keyframes
  from a video URL or upload and lets each keyframe be searched
  on Google, Yandex, TinEye and Bing, plus metadata and forensic
  filters.
- Proves: provenance and other frames of the same video — a
  different frame may show a sign, a crate, or a street name
  that the screenshot frame does not.
- Does NOT prove: location from one frame alone, and some
  advanced detectors are limited to registered fact-checkers,
  journalists and researchers.
- Cost: free.
- Dhaka use: if the market screenshot came from a video, run
  the video through InVID, extract 1 frame per second, and
  reverse-search every frame. This is the single highest-value
  step for a screenshot that is otherwise unseparable.
- Sources:
  - https://montage.app/blog/best-reverse-video-search-tools-free-and-paid
  - https://visualping.io/blog/ai-tools-for-journalists
  - https://dev.to/mixpeek/is-there-a-reverse-video-search-how-it-works-how-to-build-one-4g0e

## 3. Sun and shadow — SunCalc, ShadowFinder / ShadowTrace

### SunCalc
- What it is: a free web app (suncalc.org) that models sun and
  moon position for any location, date and time, with sunrise,
  sunset, altitude, azimuth and shadow length for an object
  height you enter.
- Proves: whether shadows/lighting in a photo are *consistent*
  with a claimed place and time — a hypothesis test, not a
  discovery tool. Bellingcat's toolkit says the same: SunCalc
  will not geolocate for you; it validates.
- Does NOT prove: a location on its own, a date on its own, or
  anything at all if the scene date/time is unknown. It needs
  two of {azimuth, elevation, time} to solve for the third, and
  a measured object/shadow ratio on a flat surface.
- Cost: free web use.
- Dhaka use: ONLY if a real scene date/time and a measurable
  shadow are available. A screenshot UI clock (e.g. 2:09) and a
  screenshot file date are NOT scene time — using them for sun
  maths is a category error and must be refused. For the Dhaka
  market screenshot, SunCalc is therefore currently unusable
  as evidence, however tempting the shadows look.
- Sources:
  - https://www.suncalc.org/
  - https://bellingcat.gitbook.io/toolkit/
  - https://osintbench.com/tools/suncalc-sun-and-moon-position-calculator-for-geolocation/
  - https://www.bellingcat.com/resources/2023/09/07/measuring-up-how-to-calculate-the-size-of-objects-in-open-source-material/

### Bellingcat ShadowFinder (and ShadowTrace implementations)
- What it is: an open-source tool that takes a measured object
  height and shadow length plus date/time and calculates where
  on Earth that shadow geometry could occur, narrowing the
  globe to a handful of bands/countries.
- Proves: a compatibility band — places where the shadow could
  occur at that time.
- Does NOT prove: a street, a market, or a city, and it fails
  without a reliable date/time and a shadow measured at right
  angles to the camera on flat ground. A second photo at a
  different time from the same place sharpens it by intersection.
- Cost: open source / free web implementations reported.
- Dhaka use: same gate as SunCalc — no real scene time, no
  shadow evidence. Use it to *falsify* a rival (e.g. a claimed
  morning auction time that cannot produce those shadows in
  Dhaka), never to invent a pinpoint.
- Sources:
  - https://github.com/bellingcat/ShadowFinder
  - https://www.bellingcat.com/resources/2024/08/22/shadow-geolocate-geolocation-locate-image-tool-open-source-bellingcat-measure
  - https://www.videomap.it/mediainsight/forum/d/28-image-osint-curated-tools-resources

## 4. Maps, street view and satellite — the verification layer

### Google Earth Pro + Google Maps / Street View
- What they are: Google Earth Pro (desktop, free; new desktop
  downloads end 25 June 2027 per Bellingcat's toolkit note, web
  version continues) gives satellite imagery, 3D terrain,
  historical imagery and measurement tools. Google Maps Street
  View gives ground-level 360° views, including historical
  Street View frames in many places.
- Proves: a visual match — the same building, road, guardrail,
  walkway or skyline from the same viewpoint. Historical frames
  can show whether a building existed at a claimed date.
- Does NOT prove: a location from satellite alone (satellite
  cannot see facades, tiles or truck lettering), and Street View
  coverage and date vary — a missing pano proves nothing, and
  an old pano may not match a changed street.
- Cost: free to view (Google Earth Pro desktop free; Google
  Earth web free Standard tier; paid Professional tiers
  reported at $75/$150 per user/month for advanced features —
  not needed for manual verification). Imagery is licensed,
  not free to redistribute commercially.
- Dhaka use: the decisive test for a market street. Walk the
  Sadarghat–Babubazar road and rival roads in Street View and
  score the same composition elements (white block, unfinished
  shell, shack line, guardrail, walkway direction, lamp pole).
  A match on 3+ elements that beats rivals by a margin is a
  marker; a single similar building is not.
- Sources:
  - https://bellingcat.gitbook.io/toolkit/
  - https://tompatrickjarvis.medium.com/google-earth-pro-isnt-dead-yet-but-we-should-prepare-c09579880bbc
  - https://cartelwatch.net/resources/finding-a-place-from-pixels-a-guide-to-geolocation-osint-tools/

### Mapillary and KartaView
- What they are: crowdsourced street-level imagery platforms.
  Mapillary (Meta) hosts 2.4+ billion images, free to explore,
  with computer-vision extraction of signs and objects and a
  free API/SDK. KartaView (Grab, formerly OpenStreetCam) is a
  free and open street-level platform, images under CC BY-SA 4.0.
- Proves: ground-level views where Google has thin coverage —
  rural roads, industrial sites, fast-changing neighbourhoods —
  including pedestrian viewpoints Google cars never took.
- Does NOT prove: a location if coverage is absent or old, and
  crowdsourced images vary in quality, date and GPS accuracy.
  Dhaka market-lane coverage must be checked per corridor,
  not assumed.
- Cost: free to explore/use (Mapillary: free; KartaView: free
  to download and use, CC BY-SA images).
- Dhaka use: check Mapillary/KartaView coverage along each
  candidate market road before claiming a street-view match is
  impossible. A pedestrian frame from the same walkway is
  stronger than a car pano from the main road.
- Sources:
  - https://help.mapillary.com/hc/en-us/articles/115001770269-An-Introduction-to-Mapillary
  - https://wiki.openstreetmap.org/w/index.php?title=KartaView&oldid=2720505
  - https://www.dutchosintguy.com/post/crowd-sourced-mapping-tools-for-osint-investigations

### OpenStreetMap, Overpass API, Nominatim, Bellingcat OSM Search / SPOT
- What they are: OpenStreetMap is the free, user-maintained
  geographic database. Overpass API queries it with Overpass QL
  (e.g. all `amenity=marketplace` nodes in a bounding box, or
  features within a radius of a point). Nominatim is OSM's
  geocoder (place name → coordinates, and reverse). Bellingcat
  OSM Search / SPOT lets investigators search OSM by
  combinations of observed features, in natural language.
- Proves: which mapped features coexist where — a market next
  to a river, a rail line, a bridge, a station — and therefore
  which candidates survive a geometric filter.
- Does NOT prove: a photo's location from a name alone (a
  city-centre point is not a market), and OSM completeness varies
  by region: an unmapped stall, walkway or market is invisible
  to Overpass. A null result is not a falsification.
- Cost: free, with strict fair-use limits on public servers:
  Nominatim public service is max 1 request/second, with a
  genuine User-Agent and caching required; bulk use needs a
  self-hosted instance. Overpass public instances are a few
  hundred moderate queries/day; self-host for heavy use.
  OSM data is under the ODbL licence, attribution required.
- Dhaka use: query marketplaces, warehouses, ghats, bridges
  and stations per road segment (not per city centre), and
  test river/rail adjacency for each candidate. This is a
  filter, not a fine match: it can rule out a railway-ICD
  candidate that has no market, but it cannot pick between
  two markets on the same road.
- Sources:
  - https://dev.overpass-api.de/overpass-doc/en/preface/preface.html
  - https://www.videomap.it/mediainsight/forum/d/28-image-osint-curated-tools-resources
  - https://geekflare.com/guides/geocoding-maps-api-solution/
  - https://publicapis.io/open-street-map-api

### Satellite: Copernicus / Sentinel Hub, Esri World Imagery + Wayback, Zoom Earth, NASA Worldview, USGS EarthExplorer
- What they are: free satellite viewers and archives.
  Copernicus Browser / Sentinel Hub EO Browser give Sentinel-2
  (10 m pixels, new image roughly every 5 days) and Landsat,
  with band combinations. Esri World Imagery is a stitched
  basemap (1 m or better in many towns) with a Wayback archive
  of dated releases. Zoom Earth, NASA Worldview and USGS
  EarthExplorer are free browsing/download portals.
- Proves: road/building/river geometry, land use, and change
  over time at the scale the sensor allows. Sentinel-2 at 10 m
  shows a plot, not a fence, a tile or a truck.
- Does NOT prove: facades, walkway tiles, truck lettering,
  market identity, or anything transient (trucks move; a
  satellite pass is hours to days old, never live). Scoring a
  satellite tile 0–10 against a ground photo description, as
  some AI tools do, is not geometric verification.
- Cost: free to view (Copernicus: free with account for
  download; Esri World Imagery: free to view, free ArcGIS
  Developer account for API use per sources; commercial
  high-resolution imagery from Planet/Maxar is paid and not
  covered here).
- Dhaka use: geometric filter only — road width, building
  line, river/bridge position for Badamtoli vs Karwan vs
  Komlapur corridors, with the image date stated. Never use
  it to score a market by "looks like" similarity.
- Sources:
  - https://xrtechgroup.com/how-to-get-free-updated-satellite-imagery-of-your-property/
  - https://ts2.tech/en/live-satellite-views-on-the-internet-platforms-tools-and-trends/
  - https://www.youtube.com/watch?v=OONjbRAR-TM

### QGIS, PeakVisor, GeoHints, weather/fire layers
- QGIS: free desktop GIS. Proves nothing on its own; it makes
  measurement reproducible — overlay satellite tiles, draw
  distances, import GPS points, keep a project file.
  https://cartelwatch.net/resources/finding-a-place-from-pixels-a-guide-to-geolocation-osint-tools/
- PeakVisor: identifies mountains from a skyline photo. Proves
  a mountain match where a skyline is the only distinctive
  feature. Does NOT help a flat Dhaka market street (no
  mountains in frame) — listed here only to avoid misusing it.
- GeoHints: a catalogue of regional tells (traffic lights,
  bollards, poles, road lines) that vary by country. A reference
  for training the eye, not a search engine.
- Ventusky / Windy / NASA FIRMS: weather and fire detections.
  Proves consistency of a claimed date (cloud, rain, snow line)
  after candidates are small. Does NOT locate a photo alone.
- Sources: same Cartel Watch guide above.

## 5. AI location finders — candidates only, never proof

### Picarta, GeoSpy / Raven, GeoSeer, GeoAxis, Oceanir
- What they are: AI services that estimate a location from
  pixels alone (architecture, vegetation, signage language,
  road design, terrain) and return coordinates with a
  confidence score, sometimes with a Street View side-by-side.
- Proves: a ranked candidate list to test — nothing more.
  Bellingcat's LLM tests found performance swings hard between
  versions, and police guidance cited in sources treats such
  output as preliminary leads, not conclusive evidence.
- Does NOT prove: a pinpoint, even with a high confidence
  score, and even a "within 1 km" benchmark figure does not
  transfer to a specific market street. A model can be
  impressive and still be wrong by a country.
- Cost (as reported, re-check before buying — sources conflict):
  - Picarta: 1 free search; $15.90 for 20 searches (wallet),
    $59.90/month for 100 searches; API enterprise only.
    https://geoaxis.ai/picarta-alternative
  - GeoSpy (consumer web): sources report $39 lifetime and a
    free iPhone trial in one comparison, and $499/month Scale
    (10,000 lookups) in another — the product has split into
    consumer GeoSpy and enterprise Raven, so do not quote one
    price. Raven is not public: vetted agencies only, on request.
    https://geoaxis.ai/best-ai-image-location-finders
    https://geoimagetagger.com/blog/best-ai-photo-location-finder-tools
  - GeoAxis: free searches; Pro $29.99/month unlimited,
    Business $79.99/month; benchmark cited is GeoSeer's own
    62-photo test (GeoAxis 87% within 1 km, GeoSeer 94%,
    Oceanir 79%, Picarta 62%) — a vendor benchmark, not an
    independent one.
  - GeoSeer: 1 free search/day; $19/month.
  - Oceanir: free tier; $10/month for 30 credits.
- Dhaka use: generate a candidate list, then discard it unless
  street view, OSM geometry or a reference frame confirms it.
  Never let an AI pin be the report's conclusion, and never
  let it verify its own guess.
- Sources:
  - https://geoaxis.ai/best-ai-image-location-finders
  - https://cartelwatch.net/resources/finding-a-place-from-pixels-a-guide-to-geolocation-osint-tools/
  - https://www.osiztechnologies.com/news/geo-spy-ai-photo-geolocation

## 6. The professional workflow, applied to a Dhaka market-street screenshot

1. Preserve the original file and its hash; note it is a
   screenshot, not a camera photo.
2. EXIF (ExifTool, local): expect no GPS, no camera, only a
   screenshot date. Record that as a limit, not a scene date.
3. Separate scene from UI: phone status bar, likes, Follow and
   comment bar are NOT scene evidence. Caption/account are post
   metadata — leads, not signs.
4. Reverse-search the scene crop (UI removed) on Lens, TinEye
   and Yandex; if the source was a video, extract keyframes
   with InVID first and search every frame.
5. List visible clues: Bengali script on trucks, fruit-auction
   caption, covered vans at road level, white block + unfinished
   shell, tarp shacks, checkered walkway, guardrail, lamp pole,
   porter with a box, no water, no vegetation, clear sun.
6. Query OSM/Overpass per road segment for marketplaces,
   warehouses, ghats, bridges and stations; test river/rail
   adjacency for each candidate.
7. Walk candidate roads in Google Street View and Mapillary/
   KartaView and score the same composition elements side by
   side. This is the step that can separate two markets on
   nearby roads; everything before it can only rank them.
8. Use SunCalc/ShadowFinder only if a real scene date/time
   and a measurable shadow become available; otherwise refuse
   that step explicitly.
9. Use satellite only for road/building/river geometry, with
   the image date stated.
10. Report: ranked candidates, per-point matches and
    contradictions, hard rejections, the exact next photo or
    frame that would separate the top two, and — if no
    separator exists in the frame — an honest "corridor, top
    candidate, not pinpointed" instead of a pin.

## 7. What each tool does NOT do — the traps

- A similar-looking photo is not the same photo (Lens/Yandex
  similarity ≠ TinEye exact match).
- A social post's caption is not a street sign (reposts exist).
- A screenshot clock is not a scene clock.
- A city-centre geocode is not a market (Nominatim point ≠
  market hall).
- A satellite score is not a facade match.
- An AI confidence score is not a measurement.
- A null result (no Street View pano, no OSM node, no reverse
  match) is not a falsification — it may be a coverage gap.
- Identifying a private person from a face search is a privacy
  harm, not a location proof; professional practice in the
  sources stays with public events, public infrastructure and
  already-published material, and avoids publishing precise
  personal locations without a clear public-interest reason.
  https://cartelwatch.net/resources/finding-a-place-from-pixels-a-guide-to-geolocation-osint-tools/

## Sources consulted (verbatim URLs)

- https://cartelwatch.net/resources/finding-a-place-from-pixels-a-guide-to-geolocation-osint-tools/
- https://geekflare.com/guides/best-reverse-image-search-tools/
- https://dev.to/kylebrennan_dev/reverse-image-search-mastery-find-anyone-from-a-photo-3kid
- https://medium.com/@niamonx/geolocation-2026-how-osint-ai-and-satellite-forensics-are-rewriting-the-map-and-niamonx-osint-0bc30fc49746
- https://spyboy.blog/2026/04/09/what-can-be-discovered-from-just-one-photo-the-power-of-osint-image-recon/
- https://www.redsecuretech.co.uk/blog/post/exiftool-practical-guide/868
- https://undercodetesting.com/online-tools-for-extracting-and-analyzing-image-metadata-exif-data/
- https://github.com/techenthusiast167/D4rk_Intel-OSINT-Investigative-Toolkit
- https://fotoforensics.com/
- https://bellingcat.gitbook.io/toolkit/
- https://www.suncalc.org/
- https://osintbench.com/tools/suncalc-sun-and-moon-position-calculator-for-geolocation/
- https://www.bellingcat.com/resources/2023/09/07/measuring-up-how-to-calculate-the-size-of-objects-in-open-source-material/
- https://github.com/bellingcat/ShadowFinder
- https://www.bellingcat.com/resources/2024/08/22/shadow-geolocate-geolocation-locate-image-tool-open-source-bellingcat-measure
- https://www.videomap.it/mediainsight/forum/d/28-image-osint-curated-tools-resources
- https://tompatrickjarvis.medium.com/google-earth-pro-isnt-dead-yet-but-we-should-prepare-c09579880bbc
- https://help.mapillary.com/hc/en-us/articles/115001770269-An-Introduction-to-Mapillary
- https://wiki.openstreetmap.org/w/index.php?title=KartaView&oldid=2720505
- https://www.dutchosintguy.com/post/crowd-sourced-mapping-tools-for-osint-investigations
- https://dev.overpass-api.de/overpass-doc/en/preface/preface.html
- https://geekflare.com/guides/geocoding-maps-api-solution/
- https://publicapis.io/open-street-map-api
- https://xrtechgroup.com/how-to-get-free-updated-satellite-imagery-of-your-property/
- https://ts2.tech/en/live-satellite-views-on-the-internet-platforms-tools-and-trends/
- https://www.youtube.com/watch?v=OONjbRAR-TM
- https://montage.app/blog/best-reverse-video-search-tools-free-and-paid
- https://visualping.io/blog/ai-tools-for-journalists
- https://dev.to/mixpeek/is-there-a-reverse-video-search-how-it-works-how-to-build-one-4g0e
- https://geoaxis.ai/best-ai-image-location-finders
- https://geoaxis.ai/picarta-alternative
- https://geoimagetagger.com/blog/best-ai-photo-location-finder-tools
- https://www.osiztechnologies.com/news/geo-spy-ai-photo-geolocation
- https://www.quickonlinetips.com/archives/2008/05/tineye-image-search-match-photoshopped-photos-online/
