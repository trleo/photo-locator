# Forensic Elimination Matrix — Photo Locator, Level-10 Dossier

## Task, scope and limits

- **Photo examined:** `~/workspace/user/files/0BBFEEE3-F766-4E67-B2E1-77312F581271-photo-D039C6A7-0929-4FBF-BC7C-68B9F667535F.jpg`
  — a vertical phone screenshot, 1170 × 2532 px, containing a street scene
  inside a social-media interface.
- **Method:** evidence first, conclusion last. Every candidate below is scored
  against *every* point, not against its strongest point only.
- **What this report does NOT do:**
  - It does **not** claim a pinpoint, coordinates, or an exact street address.
  - It does **not** use EXIF, GPS, a prior ground-truth label, or any API key
    or config file. No config file was read for this report.
  - It does **not** identify any person in the image. People are described
    only by clothing, posture and activity, as location evidence.
  - It does **not** treat a single compatible point (e.g. "it has high-rises")
    as proof. A candidate must survive *all* points, especially hard points.
- **Screenshot vs scene — a forensic distinction that matters:**
  - **Excluded as scene evidence:** the phone UI itself — time "2:09",
    battery "79", signal/Wi-Fi icons, back arrow, search and profile icons,
    like "109", comment "5", share/bookmark icons, "Follow", "Today",
    "Add a comment", "GIF". None of these locate the street.
  - **Used, but as secondary evidence:** the poster's account name and
    caption, which are *poster-provided text*, not a sign in the street.
    They support the *type* of place (a fruit market, an auction) but they
    do not, on their own, prove the street in the video is that market.
  - **Used as primary scene evidence:** lettering painted on the trucks
    *in the street itself*. That lettering is Bengali, on at least three
    separate vehicles, and it survives even if the whole UI and caption
    are ignored. That is why the script point below is a hard point, not
    a soft clue.

## Scoring rules — read before the tables

| Symbol | Meaning | Score |
|---|---|---|
| ✅ Match | The point is directly present and typical for this candidate | +2 |
| ⚠️ Partial / compatible | The point is possible here, but not typical, or only partly present | +1 |
| ❓ Unexplained | The photo gives no evidence for or against this point at this candidate | 0 |
| ❌ Mismatch | The point is present in the photo but atypical / wrong in style for this candidate | −2 |
| ⛔ Hard contradiction | The point cannot be explained by this candidate at all, as defined | −10, and **verdict is CONTRADICTED regardless of total** |

**Hard-contradiction rule (ruthless, as instructed):** a single ⛔ does not
just lower a score. It eliminates the candidate. A candidate with a
positive-looking total but one ⛔ is still CONTRADICTED. Totals are shown
so the arithmetic is checkable, but the verdict is not the total alone.

**Verdicts used:**

- **SUPPORTED** — survives every point, no mismatch on a defining point.
  This still does *not* mean "proven exact spot" — see the caveat for
  Dhaka Komlapur/Kamalapur and Karwan Bazar, which are indistinguishable
  on visible evidence alone.
- **POSSIBLE BUT WEAK** — survives the hard points, but has one or more
  defining mismatches that make it unlikely.
- **CONTRADICTED** — at least one hard contradiction, or the candidate
  as *defined* (e.g. "port area", not "that city in general") cannot fit
  the scene.

**The ten points (P1–P10), in order, for every candidate:**

1. **P1 — Bengali script** (primary: truck lettering in the street)
2. **P2 — Fruit market / auction** (poster caption: white grapes at auction;
   account name literally "Fruit Market")
3. **P3 — Containers** (large covered truck trailers, not stacked sea containers)
4. **P4 — High-rise** (tall white apartment block, plus unfinished concrete tower)
5. **P5 — Shacks** (makeshift tarp / corrugated stalls on the right)
6. **P6 — Tiled walkway** (checkered mustard-yellow / reddish-brown footpath)
7. **P7 — Porters / clothing** (lungi, head-load porter, South Asian work clothing)
8. **P8 — No water** (no sea, river, shoreline, boats or port water in frame)
9. **P9 — No vegetation** (no trees, grass, or plants of note)
10. **P10 — Clear tropical sun** (cloudless bright blue sky, harsh direct sun,
    long hard shadows)

---

## 1. Evidence inventory — what is actually visible

### 1.1 Scene, left to right, foreground to background

- **Left foreground:** a very large blue corrugated covered truck trailer,
  vertical ribs, white Bengali lettering partly visible on the blue side,
  and a lower tan/brown band with black hand-painted Bengali text. A wheel /
  axle and a concrete guardrail / barrier separate it from the footpath.
- **Centre background:** a second covered truck, blue top, yellow lower
  section, red side panel, with yellow Bengali text on the blue. Further
  containers/trucks are visible behind it.
- **Right, mid-ground:** a blue container/truck with yellow Bengali text,
  partly behind the shacks.
- **Right foreground:** low makeshift structures — grey walls, corrugated
  metal and tarp roofs, a hanging plastic sheet, debris and litter along
  the edge of the path. These read as roadside stalls / shacks, not
  permanent shops.
- **Right background:** a tall white multi-storey apartment block, roughly
  10+ floors, with open balconies, railings, small windows, laundry hanging,
  and a ground-floor shop front. Behind / beside it, a mid-rise unfinished
  concrete tower with a grid of empty window openings, and other mid-rise
  blocks. A tall street-light pole with sagging, tangled overhead wires
  crosses the sky.
- **Ground:** a narrow footpath of square checkered tiles, alternating
  mustard-yellow and reddish-brown, running away from the camera between
  the truck on the left and the shacks on the right. The path edge is
  dirty, with rubble and litter. No road markings, no pavement markings
  for a port, no railway tracks in frame.

### 1.2 People, clothing and activity — in detail, because the parent
### request specifically asks for this, and it is often skipped

- **Two men only, both adult, both in the mid-ground, walking on the path.**
  No faces are identifiable at this resolution, and no attempt is made
  to identify them.
- **Man 1 (walking away, left of centre):** bright red short-sleeved
  sports-style shirt with a white number "40" on the back, light
  beige/khaki loose trousers, short black hair, medium-dark brown skin.
- **Man 2 (facing the camera, right of centre):** reddish-brown striped /
  checked short-sleeved shirt, light beige loose trousers in the style of
  a lungi worn as loose trousers, barefoot or in very flat sandals, and
  **carrying a box/crate on his head with one arm raised to steady it**.
  This is classic South Asian porter / head-load work. Medium-dark
  brown skin, short black hair.
- **Photographer's shadow** is visible bottom-right, holding a phone
  up — consistent with a phone video, not a professional camera.
- **What clothing does and does not prove:**
  - A lungi + head-load + loose shirt is **strongly compatible with
    Bangladesh and eastern India**, and with South Asian manual labour
    generally. It is **not** a country proof on its own.
  - Skin tone alone is **weak evidence and is never used as a hard
    point in this report**. Medium-dark brown skin occurs across South
    Asia, West Africa, East Africa and elsewhere. It is used only as
    "compatible with South Asian" and, combined with lungi + Bengali
    script, as part of a pattern — never as a sole identifier.
  - What *is* hard is the **combination**: lungi + head-load porter +
    Bengali as the *dominant* written language on every vehicle +
    Bengali auction caption. That combination does not occur as a
    normal local market scene in Hong Kong, Singapore, Shanghai,
    Lagos or Nairobi, and it does not occur as a normal *Mumbai-local*
    market scene either (see §3.5).

### 1.3 Vehicles — in detail, because "containers" is ambiguous

- The vehicles are **road covered trucks / covered vans**: long,
  corrugated, single trailers parked in a yard / alongside a footpath,
  with painted advertising lettering on the side, wheels visible, and a
  guardrail beside them.
- They are **not** ISO sea containers stacked in a terminal, **not**
  container-ship cargo, and there are **no cranes, no gantry, no port
  gate, no stacked rows, no ship, and no water** in frame.
- This distinction matters for Chittagong: a "port area" candidate
  that means "container terminal" fails on vehicle *style* and on
  missing port infrastructure, even though the word "container" is
  superficially present.

### 1.4 Buildings, ground, light

- **Architecture:** white/cream concrete apartment block with open
  balconies, plus an unfinished concrete tower — the ordinary Dhaka
  pattern of a finished apartment block next to an unfinished one, with
  tangled overhead wires. It is not the uniform, clean, high-density
  tower style of Hong Kong or Singapore, and not the glass / modern
  podium style of Shanghai.
- **Ground:** checkered tiles are a common Dhaka City Corporation
  footpath pattern (red/yellow squares). The same pattern exists in
  other South Asian cities, so it is a compatible point, not a proof.
- **Light:** cloudless bright blue sky, harsh direct sunlight, hard
  shadows cast to the left, photographer's shadow long on the tiles.
  Consistent with a tropical / subtropical midday, but it does not
  distinguish Dhaka from Mumbai, Lagos or Singapore on its own. It
  *does* rule out a claim that the scene is overcast, temperate, or
  northern — none of which is claimed by any candidate here, so P10
  is mostly a compatible point, not a discriminator, except where a
  candidate's typical scene would be greener / cloudier.

### 1.5 Language — the hard point, in full

- **On the trucks (primary, in-scene):** Bengali script, in white on
  blue, in black on tan, and in yellow on blue, on at least three
  vehicles. This is not a single stray sticker. It is the dominant
  written language of the vehicles in the street.
- **In the post (secondary, poster-provided):** account name
  "ফলের বাজার" — literally "Fruit Market" — and caption
  "আজকে সাদা আঙ্গুর নিলামে কত বিক্রি কর…" — "Today, how much did
  white grapes sell for at auction…". The profile picture shows red
  round fruit (tomatoes / apples).
- **Consequence:** any candidate whose normal local market language
  is not Bengali must explain why *every* vehicle and the auction
  caption are in Bengali. "A Bengali person could be there" is not
  an explanation for a whole market scene in Bengali. That is why
  P1 is a hard point for non-Bengali cities, and why the country-level
  "India is allowed" filter used in earlier code was too permissive:
  India as a country contains Bengali-speaking regions, but Mumbai
  as a city does not have Bengali as its market language.

---

## 2. Summary totals — checkable arithmetic

Scoring: ✅ +2, ⚠️ +1, ❓ 0, ❌ −2, ⛔ −10 and automatic CONTRADICTED.

| Rank | Candidate | P1 | P2 | P3 | P4 | P5 | P6 | P7 | P8 | P9 | P10 | Total | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Dhaka Komlapur / Kamalapur | +2 | +2 | +2 | +2 | +2 | +2 | +2 | +2 | +2 | +2 | **20** | **SUPPORTED** |
| 2 | Dhaka Karwan Bazar | +2 | +2 | +2 | +2 | +2 | +1 | +2 | +2 | +2 | +2 | **19** | **SUPPORTED** |
| 3 | Dhaka Badamtoli / Badamtali | +2 | +2 | +2 | −2 | +2 | −2 | +2 | +1 | +2 | +2 | **11** | POSSIBLE BUT WEAK |
| 4 | Chittagong port area | +2 | −2 | +1 | +1 | +1 | 0 | +2 | −2 | +2 | +2 | **7** | CONTRADICTED *as a port area* |
| 5 | Lagos | −10 | +1 | +2 | +1 | +2 | +1 | −2 | +2 | +2 | +2 | **1** | CONTRADICTED |
| 6 | Nairobi | −10 | +1 | +1 | +1 | +2 | +1 | −2 | +2 | +2 | +2 | **0** | CONTRADICTED |
| 7 | Mumbai | −10 | +1 | +2 | +2 | +2 | +1 | +1 | +2 | +2 | +2 | **5** | CONTRADICTED |
| 8 | Hong Kong | −10 | −2 | +1 | +1 | +1 | 0 | −2 | +2 | +2 | +2 | **−5** | CONTRADICTED |
| 9 | Shanghai | −10 | −2 | +1 | +1 | +1 | 0 | −2 | +2 | +2 | +1 | **−6** | CONTRADICTED |
| 10 | Singapore | −10 | −2 | +1 | +1 | −2 | +1 | −2 | +2 | −2 | +2 | **−11** | CONTRADICTED |

Notes on the ranking order: Lagos (1) and Nairobi (0) are listed above
Mumbai (5), Hong Kong (−5), Shanghai (−6) and Singapore (−11) on
*total alone*, but **all six are CONTRADICTED** — the total does not
rescue them. The rank order among contradicted candidates is for
reading convenience only; none of them survives. The only candidates
that survive are the three Dhaka candidates, and among those only
the first two are SUPPORTED. Badamtoli survives the hard point but
fails on building and walkway style, hence POSSIBLE BUT WEAK.

**Critical forensic caveat on ranks 1–2:** Komlapur and Karwan Bazar
are **not distinguishable on visible evidence alone**. No sign in
the photo says "Komlapur", "Karwan Bazar", a station name, or a
street name. Komlapur is ranked first only on a narrow tie-breaker
(see §3.1): a quiet truck yard with a separated checkered footpath
and guardrail fits a railway goods / truck yard better than the
chaotic main street of Karwan Bazar. That is a *preference*, not a
proof. A responsible dossier must say: **Dhaka market / truck-yard
area is supported; the exact market (Komlapur vs Karwan Bazar) is
not proven by this photo alone.**

---

## 3. Candidate-by-candidate matrix — every point, every candidate

### 3.1 Dhaka Komlapur / Kamalapur — SUPPORTED (leading, not proven exact spot)

| Point | Verdict | Reason |
|---|---|---|
| P1 Bengali script | ✅ Match | Bengali is the official language of Bangladesh and of Dhaka; Bengali truck lettering and a Bengali auction caption are exactly expected here. |
| P2 Fruit market / auction | ✅ Match | Fruit-market account, white-grapes auction caption, porters carrying crates, and a truck yard are all consistent with a Dhaka wholesale fruit / goods yard. The *type* matches; the exact market name is not in the photo (see caveat below). |
| P3 Containers | ✅ Match | Covered road trucks / covered vans parked in a yard, with painted side lettering — the ordinary Dhaka goods-truck form, not a sea terminal. |
| P4 High-rise | ✅ Match | Tall white apartment block with balconies + unfinished concrete tower beside it is the ordinary Dhaka skyline pattern. |
| P5 Shacks | ✅ Match | Makeshift tarp / corrugated stalls and debris along a market path are typical of Dhaka market yards. |
| P6 Tiled walkway | ✅ Match | Checkered red/yellow square tiles are a common Dhaka footpath pattern, and a separated footpath with a guardrail fits a truck yard. |
| P7 Porters / clothing | ✅ Match | Lungi-style loose trousers, head-load porter, loose shirts, South Asian work clothing — all directly typical. |
| P8 No water | ✅ Match | Komlapur is inland Dhaka; no water is expected in a truck-yard scene. |
| P9 No vegetation | ✅ Match | A paved truck yard with no trees is expected. |
| P10 Clear tropical sun | ✅ Match | Cloudless harsh sun and hard shadows fit Dhaka's tropical climate. |
| **Total** | **20 / 20** | **No mismatch, no hard contradiction.** |

**Caveat (must be stated):** nothing in the frame names Komlapur.
The support is for "a Dhaka truck-yard / fruit-market area of the
Komlapur type". Claiming the exact Komlapur spot from this photo
alone would be inventing a pinpoint, which this report refuses to do.

### 3.2 Dhaka Karwan Bazar — SUPPORTED (indistinguishable alternative)

| Point | Verdict | Reason |
|---|---|---|
| P1 Bengali script | ✅ Match | Same as Komlapur: Bengali is expected in Dhaka. |
| P2 Fruit market / auction | ✅ Match | Karwan Bazar is Dhaka's largest wholesale fruit and vegetable market, with truck unloading and auctions. This is, if anything, the *strongest* fruit-market match in Dhaka. |
| P3 Containers | ✅ Match | Fruit trucks / covered vans unloading at Karwan Bazar are typical. |
| P4 High-rise | ✅ Match | Tejgaon / Farmgate towers around Karwan Bazar match the tall white block. |
| P5 Shacks | ✅ Match | Market stalls, tarps and informal structures are typical. |
| P6 Tiled walkway | ⚠️ Partial | Karwan Bazar's main market streets are mostly busy asphalt, congested and chaotic, not a quiet checkered footpath with a guardrail. A side footpath could look like this, but the quiet, separated path is less typical of Karwan's main scene than of a truck yard. Hence +1, not +2. |
| P7 Porters / clothing | ✅ Match | Head-load porters in lungi / loose clothing are the classic Karwan Bazar workforce. |
| P8 No water | ✅ Match | Inland Dhaka market; no water expected. |
| P9 No vegetation | ✅ Match | Paved market area; no trees expected in the frame. |
| P10 Clear tropical sun | ✅ Match | Same as Komlapur. |
| **Total** | **19 / 20** | **Supported, one point down on walkway typicality only.** |

**Why it is ranked second, not first:** the only difference from
Komlapur is P6. The scene is quiet, with a single footpath and a
guardrail, not the dense, chaotic main Karwan Bazar street. That is
a weak tie-breaker. On visible evidence alone, Karwan Bazar cannot
be eliminated, and Komlapur cannot be proven over it.

### 3.3 Dhaka Badamtoli / Badamtali — POSSIBLE BUT WEAK

| Point | Verdict | Reason |
|---|---|---|
| P1 Bengali script | ✅ Match | Bengali expected in Old Dhaka. |
| P2 Fruit market / auction | ✅ Match | Badamtoli is Dhaka's largest wholesale fruit market, famous for truck auctions of imported fruit including grapes. The caption fits it very well. |
| P3 Containers | ✅ Match | Fruit trucks lined up on Old Dhaka roads are typical. |
| P4 High-rise | ❌ Mismatch | Badamtoli is Old Dhaka: dense, low- to mid-rise, riverbank buildings, narrow lanes. A tall modern white apartment block plus an unfinished concrete tower is *not* the Badamtoli skyline. This is a defining mismatch, not a detail. |
| P5 Shacks | ✅ Match | Informal stalls and tarps are typical. |
| P6 Tiled walkway | ❌ Mismatch | Old Dhaka lanes are narrow asphalt / brick, congested, and not a wide checkered-tile footpath with a modern guardrail. The walkway style points away from Old Dhaka. |
| P7 Porters / clothing | ✅ Match | Porters in lungi / loose clothing are typical. |
| P8 No water | ⚠️ Partial | Badamtoli sits on the Buriganga riverbank. A scene with no water is possible on the inland side of the market, but a riverbank market scene with *no* river, *no* boats and *no* riverbank infrastructure is less typical. Hence +1, not +2. |
| P9 No vegetation | ✅ Match | Paved market area; no trees expected. |
| P10 Clear tropical sun | ✅ Match | Same as other Dhaka candidates. |
| **Total** | **11 / 20** | **Possible but weak: survives the hard script point, fails on building and walkway style.** |

Badamtoli is not eliminated by language or market type — it is
downgraded because the *physical* scene does not look like Old
Dhaka. If a future photo showed low-rise riverbank lanes, Badamtoli
would rise; this photo does not.

### 3.4 Chittagong port area — CONTRADICTED *as a port area*

| Point | Verdict | Reason |
|---|---|---|
| P1 Bengali script | ✅ Match | Bengali is expected in Bangladesh, including Chittagong. Language alone does not eliminate Chittagong. |
| P2 Fruit market / auction | ❌ Mismatch | A port terminal's defining activity is import/export cargo handling, not a retail/wholesale fruit auction with a "Fruit Market" account posting grape auction prices. Fruit *can* pass through a port, but an auction market is not a port terminal. |
| P3 Containers | ⚠️ Partial | Containers are present, but in the wrong form: road covered trucks, not stacked ISO sea containers. No corner castings, no stacking, no terminal layout. |
| P4 High-rise | ⚠️ Partial | Chittagong has high-rises, but the specific Dhaka-style white block + unfinished tower + tangled wires is only compatible, not typical. |
| P5 Shacks | ⚠️ Partial | Informal structures exist near ports, but the tarp stalls here read as market stalls, not port warehousing. |
| P6 Tiled walkway | ❓ Unexplained | No evidence for or against a checkered footpath in a port area from this photo alone. |
| P7 Porters / clothing | ✅ Match | Lungi / head-load work is also common in Chittagong. |
| P8 No water | ❌ Mismatch | **Defining mismatch for a "port area" candidate:** a port area should show sea, port water, cranes, gates or terminal infrastructure. This scene shows none of those, and is an inland truck yard. |
| P9 No vegetation | ✅ Match | Paved yard; no trees expected. |
| P10 Clear tropical sun | ✅ Match | Tropical sun fits Chittagong. |
| **Total** | **7 / 20** | **CONTRADICTED as specified.** |

**Scope note:** this eliminates "Chittagong *port area*" as defined,
not "Chittagong city in general". A Chittagong city market (not the
port terminal) would be possible but weak on P2/P3/P8, and would
still need to explain why a Dhaka-style truck yard with a fruit
auction is in Chittagong rather than Dhaka. No such explanation is
visible, so the port-area candidate as given is out.

### 3.5 Mumbai — CONTRADICTED (hard: Bengali market language)

| Point | Verdict | Reason |
|---|---|---|
| P1 Bengali script | ⛔ Hard contradiction | Mumbai's market language is Marathi / Hindi / English. A Mumbai-local fruit market scene in which *every* vehicle sign and the auction caption are in Bengali, with no Marathi or Hindi sign at all, cannot be explained as a normal Mumbai market. A Bengali diaspora individual could be present in Mumbai, but that does not explain a whole Bengali market scene. Earlier country-level "India is allowed" reasoning was too broad: West Bengal is Bengali-speaking, Mumbai is not. City-level forensic eliminates it. |
| P2 Fruit market / auction | ⚠️ Partial | Mumbai has large fruit markets (e.g. Dadar, Vashi), so the *type* is possible, but not in Bengali as the auction language. |
| P3 Containers | ✅ Match | Trucks / containers in a Mumbai goods yard are typical. |
| P4 High-rise | ✅ Match | Mumbai's apartment blocks + shanties are famously similar in form. This is Mumbai's strongest point, and it is why Mumbai survives on *form* alone — but form does not override language. |
| P5 Shacks | ✅ Match | Shanties / informal stalls are typical of Mumbai. |
| P6 Tiled walkway | ⚠️ Partial | Tiled footpaths exist in Mumbai, but the specific checkered pattern is only compatible. |
| P7 Porters / clothing | ⚠️ Partial | Head-load porters exist in India, and skin tone is compatible, but lungi as the dominant porter clothing is more Bangladeshi / eastern Indian than Mumbai, where trousers / shorts are more typical for porters. Hence partial, not a match. |
| P8 No water | ✅ Match | An inland Mumbai market could show no water. |
| P9 No vegetation | ✅ Match | Paved yard; no trees expected. |
| P10 Clear tropical sun | ✅ Match | Tropical sun fits Mumbai. |
| **Total** | **5 / 20 (with −10 hard)** | **CONTRADICTED by P1, regardless of total. High-rise + shack form alone cannot save it.** |

### 3.6 Hong Kong — CONTRADICTED (hard: Bengali market language)

| Point | Verdict | Reason |
|---|---|---|
| P1 Bengali script | ⛔ Hard contradiction | Hong Kong's market language is Chinese (Cantonese) / English. A Hong Kong market scene with Bengali as the dominant vehicle and auction language, and no Chinese sign at all, cannot be explained. |
| P2 Fruit market / auction | ❌ Mismatch | Hong Kong fruit markets (e.g. Yau Ma Tei) operate in Chinese/English, are regulated, and do not post Bengali grape-auction captions. |
| P3 Containers | ⚠️ Partial | Hong Kong has a huge container port, but the scene shows road covered trucks, not a Hong Kong container terminal with stacked ISO boxes and cranes. |
| P4 High-rise | ⚠️ Partial | Hong Kong towers are far denser, taller and more uniform, with different balcony / window patterns. The Dhaka-style block is only superficially similar. |
| P5 Shacks | ⚠️ Partial | Informal structures exist in Hong Kong's outskirts, but not tarp market shacks with debris along a footpath in a regulated market area. |
| P6 Tiled walkway | ❓ Unexplained | Tiled footpaths exist in Hong Kong, but no specific Hong Kong tile pattern is visible. |
| P7 Porters / clothing | ❌ Mismatch | Lungi + head-load porter in a Hong Kong market, with South Asian work clothing as the dominant labour style, does not fit a Hong Kong market workforce. |
| P8 No water | ✅ Match | An inland Hong Kong market could show no water, but this does not help a port-based hypothesis. |
| P9 No vegetation | ✅ Match | Paved area; no trees expected in the frame. |
| P10 Clear tropical sun | ✅ Match | Subtropical sun fits Hong Kong. |
| **Total** | **−5 / 20 (with −10 hard)** | **CONTRADICTED by P1, with additional mismatches on market, clothing and building style.** |

### 3.7 Singapore — CONTRADICTED (hard: Bengali market language, plus regulation)

| Point | Verdict | Reason |
|---|---|---|
| P1 Bengali script | ⛔ Hard contradiction | Singapore's market languages are English / Malay / Mandarin / Tamil. Bengali is not a Singapore market language, and no English/Malay/Chinese sign is visible at all. |
| P2 Fruit market / auction | ❌ Mismatch | Singapore's fruit trade is in regulated hawker centres / wholesale centres, not in an unregulated Bengali auction yard with debris and tarp stalls. |
| P3 Containers | ⚠️ Partial | Singapore has a world container port, but this scene is not a Singapore port: no terminal, no cranes, no stacked ISO boxes. |
| P4 High-rise | ⚠️ Partial | Singapore HDB blocks are white and tall, superficially similar, but they are uniform, clean and regulated, with no unfinished concrete tower + shack combination beside them. |
| P5 Shacks | ❌ Mismatch | **Defining mismatch:** Singapore does not have makeshift tarp shacks with debris and litter along a market footpath. Strict regulation and cleanliness make this scene atypical to the point of implausibility for Singapore. |
| P6 Tiled walkway | ⚠️ Partial | Tiled footpaths exist in Singapore, but they are clean and maintained, not debris-lined. |
| P7 Porters / clothing | ❌ Mismatch | Lungi + head-load porter + informal debris work does not fit a regulated Singapore market workforce. |
| P8 No water | ✅ Match | An inland Singapore market could show no water. |
| P9 No vegetation | ❌ Mismatch | Singapore is famously green; a Singapore urban scene with *no* trees, plants or greenery at all, combined with debris, is atypical. |
| P10 Clear tropical sun | ✅ Match | Tropical sun fits Singapore. |
| **Total** | **−11 / 20 (with −10 hard)** | **CONTRADICTED by P1, and independently weak on regulation, shacks, clothing and vegetation.** |

Singapore is the weakest foreign candidate in this matrix, even
before the hard rule: it fails on language, market regulation,
shacks, clothing and vegetation together.

### 3.8 Shanghai — CONTRADICTED (hard: Bengali market language)

| Point | Verdict | Reason |
|---|---|---|
| P1 Bengali script | ⛔ Hard contradiction | Shanghai's market language is Mandarin Chinese. A Shanghai market scene with Bengali as the dominant language and no Chinese sign at all cannot be explained. |
| P2 Fruit market / auction | ❌ Mismatch | Shanghai fruit wholesale markets operate in Chinese, with Chinese signage, not Bengali auction captions. |
| P3 Containers | ⚠️ Partial | Shanghai has a huge port and trucks, but the scene shows road covered vans, not a Shanghai port terminal. |
| P4 High-rise | ⚠️ Partial | Shanghai towers are modern, glass / podium style or dense residential, not the Dhaka-style white block + unfinished concrete tower + tangled wires. |
| P5 Shacks | ⚠️ Partial | Informal structures exist on Shanghai's outskirts, but not in this tarp-stall market form in a central market scene. |
| P6 Tiled walkway | ❓ Unexplained | No specific Shanghai tile pattern is visible. |
| P7 Porters / clothing | ❌ Mismatch | Lungi + head-load South Asian porter clothing does not fit a Shanghai market workforce. |
| P8 No water | ✅ Match | An inland Shanghai market could show no water. |
| P9 No vegetation | ✅ Match | Paved yard; no trees expected in the frame. |
| P10 Clear tropical sun | ⚠️ Partial | Shanghai is subtropical, not tropical; clear sun is possible, but the harsh tropical light + South Asian clothing pattern is only compatible, not typical. |
| **Total** | **−6 / 20 (with −10 hard)** | **CONTRADICTED by P1, with additional mismatches on market language and clothing.** |

### 3.9 Lagos — CONTRADICTED (hard: Bengali market language)

| Point | Verdict | Reason |
|---|---|---|
| P1 Bengali script | ⛔ Hard contradiction | Lagos market language is English / Pidgin / Yoruba. A Lagos market scene with Bengali as the dominant vehicle and auction language, and no English/Yoruba sign at all, cannot be explained. |
| P2 Fruit market / auction | ⚠️ Partial | Lagos has large markets, but not Bengali fruit auctions. The *type* (market + porters) is possible, the *language* is not. |
| P3 Containers | ✅ Match | Lagos truck yards and container traffic (Apapa port area) are a genuine parallel in form. |
| P4 High-rise | ⚠️ Partial | Lagos has high-rises, but the specific white apartment + unfinished tower + tangled wires is only compatible, not typical of Lagos Island / mainland market areas. |
| P5 Shacks | ✅ Match | Informal stalls / shacks are very typical of Lagos markets. |
| P6 Tiled walkway | ⚠️ Partial | Tiled footpaths exist, but the checkered pattern is only compatible. |
| P7 Porters / clothing | ❌ Mismatch | Lagos porters do not wear lungi as a dominant work garment; trousers / shorts and different head-carrying styles are typical. Skin tone alone is *not* used here — the mismatch is clothing, not skin. |
| P8 No water | ✅ Match | An inland Lagos market could show no water. |
| P9 No vegetation | ✅ Match | Paved market yard; no trees expected in the frame. |
| P10 Clear tropical sun | ✅ Match | Tropical sun fits Lagos. |
| **Total** | **1 / 20 (with −10 hard)** | **CONTRADICTED by P1. Lagos survives on market-yard form alone, which is not enough.** |

### 3.10 Nairobi — CONTRADICTED (hard: Bengali market language)

| Point | Verdict | Reason |
|---|---|---|
| P1 Bengali script | ⛔ Hard contradiction | Nairobi market language is English / Swahili. A Nairobi market scene with Bengali as the dominant language and no English/Swahili sign at all cannot be explained. |
| P2 Fruit market / auction | ⚠️ Partial | Nairobi has markets (e.g. Wakulima), but not Bengali auctions. Type possible, language not. |
| P3 Containers | ⚠️ Partial | Trucks exist in Nairobi, but the covered-van yard form is only compatible, not typical of a Nairobi market. |
| P4 High-rise | ⚠️ Partial | Nairobi has high-rises, but the Dhaka-style block + unfinished tower is only compatible. |
| P5 Shacks | ✅ Match | Informal stalls / shacks are typical of Nairobi markets. |
| P6 Tiled walkway | ⚠️ Partial | Tiled footpaths exist, but the checkered pattern is only compatible. |
| P7 Porters / clothing | ❌ Mismatch | Lungi is not a Kenyan porter garment; trousers / workwear are typical. Again, the mismatch is clothing, not skin tone alone. |
| P8 No water | ✅ Match | Nairobi is inland; no water is expected. |
| P9 No vegetation | ✅ Match | A dry paved market yard in Nairobi could show no vegetation. |
| P10 Clear tropical sun | ✅ Match | Equatorial sun fits Nairobi. |
| **Total** | **0 / 20 (with −10 hard)** | **CONTRADICTED by P1. Nairobi survives on generic market-yard form alone.** |

---

## 4. Cross-cutting analysis — the points the user specifically asked for

### 4.1 Wearable clothing — what it actually discriminates

- **Lungi / loose trousers + loose shirt + head-load:** This is a
  South Asian, and specifically Bangladeshi / eastern Indian, work
  uniform for porters. It is *not* a Hong Kong, Singapore, Shanghai,
  Lagos or Nairobi work uniform. It *is* also worn in India, so it
  discriminates region (South Asia) better than country (Bangladesh
  vs India). That is why clothing alone puts Mumbai in "partial",
  not "match", and why clothing alone does not eliminate Mumbai —
  language does.
- **Red sports shirt "40":** A generic sports shirt, not a uniform,
  not a location clue. It is noted for completeness and given no
  weight.
- **Barefoot / flat sandals:** Compatible with South Asian manual
  work, not discriminating alone.

### 4.2 Human skin tone — used correctly, and its limits

- Skin tone in this photo is medium-dark brown, with short black hair.
  That is compatible with South Asia, West Africa and East Africa.
- **It is therefore never used as a hard point in this report.**
  Any report that claims "skin tone proves Bangladesh" or "skin tone
  proves Nigeria" from this photo alone would be inventing evidence.
  The hard points are language, market type, vehicle style, building
  style and regulation — not skin.

### 4.3 Vehicle styles — road trucks vs port containers

- **Road covered vans (this photo):** corrugated sides, painted
  advertising, wheels, parked in a yard beside a footpath, guardrail
  beside them. This is the Bangladeshi "covered van" / goods truck
  pattern, used for inter-district fruit and goods transport.
- **Sea containers (port terminals):** ISO boxes, corner castings,
  stacked 3–6 high, cranes, terminal gates, port water. None of that
  is visible.
- **Consequence:** any candidate that *requires* a sea port
  (Chittagong port terminal, Hong Kong port, Singapore port,
  Shanghai port) must explain the absence of port infrastructure.
  None of them does, except by redefining "port area" to mean
  "a city that has a port somewhere else" — which is not the
  candidate as specified.

### 4.4 Building styles — why Dhaka wins on form, not just language

- Dhaka: white/cream concrete apartment block, open balconies with
  laundry, small windows, ground-floor shop, unfinished concrete
  tower next door, tangled overhead wires, street-light pole.
  All of these are in the photo.
- Hong Kong / Singapore: towers are denser, more uniform, cleaner,
  with different balcony and podium patterns, and no unfinished
  tower + tarp shack combination in a regulated market area.
- Shanghai: towers are more modern / glass, with different
  podium and street furniture.
- Lagos / Nairobi: high-rises exist, but the specific combination
  of a white apartment block + unfinished tower + checkered tiles
  + tangled wires is more Dhaka than Lagos/Nairobi.
- Badamtoli: fails here because Old Dhaka is low-rise, not
  tower-based. This is the *only* Dhaka candidate that fails on
  buildings, which is why it drops to POSSIBLE BUT WEAK despite
  matching on language and market type.

### 4.5 Why "it has containers and high-rises" is not an argument

Mumbai, Hong Kong, Singapore, Shanghai, Lagos and Nairobi *all*
have containers and high-rises. If the matrix stopped at those two
points, every candidate would look plausible. That is exactly the
failure mode of the earlier deep runs: they chased the most salient
visual form (containers + towers) and ignored the discriminating
points (language, market type, vehicle style, regulation, building
style). A forensic matrix must weight discriminating points *more*
than generic points, and must let a hard point veto a candidate
even when generic points match. That is what §3 does.

---

## 5. Ranked list — final, with the honest limit stated

1. **Dhaka Komlapur / Kamalapur — SUPPORTED, 20/20**
   — Survives every point. Leading candidate. **Not proven as an
   exact spot:** no Komlapur sign is visible.
2. **Dhaka Karwan Bazar — SUPPORTED, 19/20**
   — Survives every point except a partial on walkway typicality.
   **Indistinguishable from Komlapur on visible evidence alone.**
3. **Dhaka Badamtoli / Badamtali — POSSIBLE BUT WEAK, 11/20**
   — Survives language and market type, fails on high-rise and
   walkway style for Old Dhaka.
4. **Chittagong port area — CONTRADICTED as a port area, 7/20**
   — Language matches, but fruit auction + no port infrastructure
   + road trucks (not sea containers) contradict the port-terminal
   definition. Chittagong city generally is not ruled out by
   language, but it is not supported by this scene either.
5. **Lagos — CONTRADICTED, 1/20**
   — Hard: Bengali market language. Form (market yard, shacks)
   is compatible, language is not.
6. **Nairobi — CONTRADICTED, 0/20**
   — Hard: Bengali market language. Form is generic, language is not.
7. **Mumbai — CONTRADICTED, 5/20**
   — Hard: Bengali market language *in Mumbai specifically*.
   High-rise + shack form is strong, but form does not override
   language. Country-level "India is allowed" is too broad;
   city-level forensic eliminates Mumbai.
8. **Hong Kong — CONTRADICTED, −5/20**
   — Hard: Bengali market language, plus market, clothing and
   building mismatches.
9. **Shanghai — CONTRADICTED, −6/20**
   — Hard: Bengali market language, plus market and clothing mismatches.
10. **Singapore — CONTRADICTED, −11/20**
    — Hard: Bengali market language, plus regulation, shacks,
    clothing and vegetation mismatches. Weakest foreign candidate.

## 6. What would prove or disprove the leading candidates

**Would prove Komlapur over Karwan Bazar (or vice versa):**

- A readable sign, station name, street name, or shop name in the
  original video (not in this screenshot crop).
- A street-view / public-photo match of the same white apartment
  block + unfinished tower + checkered footpath + guardrail, in
  Komlapur or in Karwan Bazar.
- A market candidate in OpenStreetMap near Kamalapur railway
  station whose satellite footprint shows a truck yard beside a
  tiled footpath — not a hotel, not a generic market point.

**Would disprove the Dhaka conclusion:**

- A readable sign in Marathi, Hindi, Chinese, English or Swahili
  as the *dominant* language in the original video.
- A port crane, ship, or sea in the original video.
- A street-view match in another city for the same building.

**Until one of those appears, the correct forensic statement is:**

> The scene is a Dhaka-area fruit-market / truck-yard scene, with
> Komlapur and Karwan Bazar both supported and indistinguishable
> on visible evidence alone. Every non-Bangladeshi candidate in
> this matrix, and Mumbai as a city, is contradicted by the Bengali
> language evidence. No exact pinpoint is claimed.

---

*End of report. Method: visible evidence only, per-point scoring,
hard-contradiction veto, no pinpoint invented, no config or key read,
no person identified.*
