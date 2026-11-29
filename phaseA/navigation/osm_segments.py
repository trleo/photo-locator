"""OSM segment retrieval for Photo Locator, navigation stream.

Pure functions only: no network calls, no model calls, no file writes.
A caller that wants live results feeds the Overpass QL strings built
here to the Overpass API (or to geo-sleuth osm.py) and passes the
returned candidates to round_robin().

Rules enforced here (from the Head Programmer plan, section 4 step 4,
and the level-10 roadmap):
  * Candidates are retrieved per road SEGMENT, never from a city-centre
    bbox. A candidate that no retrieval path produced does not enter
    the list.
  * Place-name spelling aliases are canonicalised before any query,
    so Badamtoli / Badamtali / Kamalapur / Komlapur / Karwan / Kawran
    / Babubazar / Babu Bazar / Shyambazar / Shambazar / Wiseghat /
    Waizghat all resolve to one canonical segment.
  * Nominatim is rate limited: public Nominatim allows 1 request per
    second. See RateLimiter and nominatim_url().
  * Overpass queries carry an explicit timeout and [out:json]; a
    caller must honour the timeout and must not hammer the public
    endpoint in a loop.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

# ---------------------------------------------------------------- aliases

# Canonical name -> accepted spellings (lowercase, normalised).
ALIASES: Dict[str, Tuple[str, ...]] = {
    "Badamtoli": ("badamtoli", "badamtali", "badamtoli fruit market",
                  "badamtali fruit market"),
    "Babubazar": ("babubazar", "babu bazar", "babubazaar", "babu bazaar"),
    "Karwan Bazar": ("karwan bazar", "kawran bazar", "kawran", "karwan"),
    "Shyambazar": ("shyambazar", "shambazar", "farashganj"),
    "Jatrabari": ("jatrabari",),
    "Kamalapur ICD": ("kamalapur icd", "komlapur", "komlapur icd",
                      "kamlapur", "kamalapur", "kamalapur station"),
    "Sadarghat": ("sadarghat", "sadarghat launch terminal"),
    "Wiseghat": ("wiseghat", "waizghat", "waiz ghat"),
}

# Canonical market name -> atlas segment id in dhaka_market_atlas_v2.json.
MARKET_TO_SEGMENT: Dict[str, str] = {
    "Badamtoli": "seg-badamtoli-core",
    "Babubazar": "seg-babubazar-bridge",
    "Karwan Bazar": "cmp-karwan-bazar",
    "Shyambazar": "cmp-shyambazar",
    "Jatrabari": "cmp-jatrabari",
    "Kamalapur ICD": "cmp-kamalapur-icd",
    "Sadarghat": "seg-sadarghat-wiseghat",
    "Wiseghat": "seg-sadarghat-wiseghat",
}

# Default OSM tag filters per evidence type. The marketplace filter is
# the market filter; hotels/resorts are NOT used for market photos.
FILTERS: Dict[str, str] = {
    "marketplace": '["amenity"="marketplace"]',
    "fruit_shop": '["shop"="fruit"]',
    "warehouse": '["building"="warehouse"]',
    "ferry_terminal": '["amenity"="ferry_terminal"]',
    "hotel_resort": '["tourism"~"hotel|resort"]',
}


def _normalise(text: str) -> str:
    """Lowercase, strip, collapse internal whitespace."""
    return " ".join((text or "").strip().lower().split())


def canonical_name(text: str) -> Optional[str]:
    """Return the canonical market name for a spelling, else None.

    >>> canonical_name("Badamtali")
    'Badamtoli'
    >>> canonical_name("Komlapur")
    'Kamalapur ICD'
    >>> canonical_name("Kawran Bazar")
    'Karwan Bazar'
    >>> canonical_name("Nowhere Market") is None
    True
    """
    low = _normalise(text)
    for canonical, spellings in ALIASES.items():
        if low == canonical.lower() or low in spellings:
            return canonical
    return None


def segment_for_name(text: str) -> Optional[str]:
    """Atlas segment id for a market name or alias, else None."""
    canon = canonical_name(text)
    if canon is None:
        return None
    return MARKET_TO_SEGMENT.get(canon)


# ------------------------------------------------------------------ atlas

def load_atlas(path: Optional[str] = None) -> dict:
    """Load dhaka_market_atlas_v2.json (sibling file by default)."""
    if path is None:
        path = str(Path(__file__).with_name("dhaka_market_atlas_v2.json"))
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def segment_by_id(atlas: dict, segment_id: str) -> Optional[dict]:
    for seg in atlas.get("segments", []):
        if seg.get("id") == segment_id:
            return seg
    return None


def validate_bbox(bbox: Sequence[float]) -> Tuple[float, float, float, float]:
    """Validate [south, west, north, east]; raise ValueError if bad.

    A bbox wider than 1 degree in either axis is rejected: the v2 fix
    in deep.py showed a 1-degree bbox makes Overpass time out, and a
    segment bbox must be a corridor, not a city.
    """
    if len(bbox) != 4:
        raise ValueError("bbox must be [south, west, north, east]")
    south, west, north, east = (float(v) for v in bbox)
    if not (-90 <= south < north <= 90):
        raise ValueError("bbox latitude must satisfy -90 <= south < north <= 90")
    if not (-180 <= west < east <= 180):
        raise ValueError("bbox longitude must satisfy -180 <= west < east <= 180")
    if north - south > 1.0 or east - west > 1.0:
        raise ValueError("bbox wider than 1 degree: use a segment bbox, not a city bbox")
    return south, west, north, east


# ------------------------------------------------------- Overpass queries

OVERPASS_ENDPOINT = "https://overpass-api.de/api/interpreter"
NOMINATIM_ENDPOINT = "https://nominatim.openstreetmap.org/search"
NOMINATIM_MIN_INTERVAL_S = 1.0  # public Nominatim: max 1 request/second


def overpass_query(bbox: Sequence[float], tag_filter: str,
                   timeout_s: int = 60) -> str:
    """Build an Overpass QL query for one bbox + one tag filter.

    Returns QL text only; this module never sends it. The caller is
    responsible for the request, the timeout, and the rate limit.
    """
    south, west, north, east = validate_bbox(bbox)
    bbox_str = f"{south},{west},{north},{east}"
    return (
        f"[out:json][timeout:{int(timeout_s)}];\n"
        f"(\n"
        f"  node{tag_filter}({bbox_str});\n"
        f"  way{tag_filter}({bbox_str});\n"
        f"  relation{tag_filter}({bbox_str});\n"
        f");\n"
        f"out center 100;"
    )


def build_segment_queries(segment: dict, evidence: str = "market") -> List[dict]:
    """Overpass queries for one atlas segment.

    evidence "market" -> marketplace + fruit-shop + warehouse filters.
    evidence "ghat"    -> ferry terminal + marketplace.
    evidence "rail"    -> railway landuse (Kamalapur ICD fingerprint).
    Each returned dict carries segment_id, tag_filter and ql, so the
    caller can tag every returned candidate with its segment.
    """
    bbox = segment["bbox"]
    if evidence == "ghat":
        filters = ["ferry_terminal", "marketplace"]
    elif evidence == "rail":
        return [{"segment_id": segment["id"],
                 "tag_filter": '["landuse"="railway"]',
                 "ql": overpass_query(bbox, '["landuse"="railway"]')}]
    else:
        filters = ["marketplace", "fruit_shop", "warehouse"]
    out = []
    for name in filters:
        tag = FILTERS[name]
        out.append({"segment_id": segment["id"], "tag_filter": tag,
                    "ql": overpass_query(bbox, tag)})
    return out


def queries_for_names(atlas: dict, names: Sequence[str],
                      evidence: str = "market") -> List[dict]:
    """Build segment queries for market names/aliases, skipping unknowns.

    Unknown names are skipped, not guessed: a name that does not
    resolve to a segment produces no query.
    """
    out: List[dict] = []
    seen = set()
    for name in names:
        seg_id = segment_for_name(name)
        if seg_id is None or seg_id in seen:
            continue
        seen.add(seg_id)
        seg = segment_by_id(atlas, seg_id)
        if seg is None:
            continue
        out.extend(build_segment_queries(seg, evidence=evidence))
    return out


# ------------------------------------------------------------ round-robin

def round_robin(candidates_by_segment: Dict[str, List[dict]],
                cap: int = 20) -> List[dict]:
    """Interleave candidates per segment until `cap` is reached.

    This is the fix for the v4 cap flaw: capping a flat list at 20
    dropped every candidate from segments queried later (Dhaka's 197
    marketplace candidates were lost behind Mumbai's 20). Round-robin
    guarantees every segment is represented.
    """
    queues = {seg: list(items) for seg, items in candidates_by_segment.items()
              if items}
    out: List[dict] = []
    while queues and len(out) < cap:
        for seg in list(queues):
            if len(out) >= cap:
                break
            items = queues[seg]
            if not items:
                del queues[seg]
                continue
            out.append(items.pop(0))
            if not items:
                del queues[seg]
    return out


# -------------------------------------------------------------- rate limit

def nominatim_url(query: str, limit: int = 5) -> str:
    """Build a Nominatim search URL. This module never fetches it."""
    from urllib.parse import quote_plus, urlencode
    params = urlencode({"q": query, "format": "json", "limit": int(limit),
                        "addressdetails": "1"})
    return f"{NOMINATIM_ENDPOINT}?{params}"


class RateLimiter:
    """Minimum-interval gate. Pure time math; the caller sleeps.

    Public Nominatim allows 1 request per second; Overpass public
    instances also throttle. wait_seconds() tells the caller how long
    to wait before the next request; record() marks a request made.
    """

    def __init__(self, min_interval_s: float = NOMINATIM_MIN_INTERVAL_S):
        self.min_interval_s = float(min_interval_s)
        self._last: Optional[float] = None

    def wait_seconds(self, now: Optional[float] = None) -> float:
        now = time.monotonic() if now is None else now
        if self._last is None:
            return 0.0
        return max(0.0, self.min_interval_s - (now - self._last))

    def record(self, now: Optional[float] = None) -> None:
        self._last = time.monotonic() if now is None else now


def geometry_fingerprint(segment: dict) -> List[str]:
    """Human-readable OSM geometry constraints for a segment.

    Used as a FILTER, not a match: a candidate must satisfy all of
    these, but satisfying them does not confirm it.
    """
    fp = segment.get("osm_fingerprint", {})
    out: List[str] = []
    for item in fp.get("must_have_nearby", []):
        out.append(f"must have nearby: {item}")
    for item in fp.get("must_not_have", []):
        out.append(f"must NOT have: {item}")
    return out
