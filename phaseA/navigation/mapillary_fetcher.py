"""Mapillary fetcher for Photo Locator (Phase A/B).

Mapillary is now the PRIMARY street-level source. Google Street View
is demoted to fallback only, per user decision 2026-11-29.

This module is pure logic around the Mapillary Graph API v4. It does
NOT hold a credential and does NOT call the network itself. The live
calls go through ~/workspace/custom-connectors/custom.mapillary/bin/client.py,
which gets the token from the registered connection custom.mapillary.

Rules (from the API docs, verified 2026-11-29):
- /images radius search: lat, lng, radius max 50 m, limit max 100.
- /images bbox search: bbox must be smaller than 0.01 degrees square.
- Auth: access_token query param.
- Fields used: id, geometry, captured_at, compass_angle,
  computed_compass_angle, is_pano, thumb_1024_url, thumb_2048_url,
  sequence, creator.

Coverage found live 2026-11-29 (do not treat as permanent):
- Badamtoli (23.709, 90.404): images exist, captured 2017-06,
  creator mapdhaka. Thumb verified: 1024x768 JPEG.
- Karwan Bazar (23.7525, 90.3925): images exist, captured 2024-12.
- Royal National Park cliff (-34.213, 151.029): ZERO images in 50 m.
  Mapillary does not cover that coastal track point, so it cannot
  verify the cliff photo. That is a coverage gap, not a model failure.
"""

ATLAS_SEGMENTS = {
    # segment name -> (lat, lng) centre for radius search
    "badamtoli_core": (23.709, 90.404),
    "karwan_bazar": (23.7525, 90.3925),
    "babubazar": (23.717, 90.407),
    "shyambazar": (23.715, 90.405),
    "jatrabari": (23.705, 90.435),
    "kamalapur_icd": (23.732, 90.426),
}

MAX_RADIUS_M = 50
MAX_LIMIT = 100
BBOX_MAX_DEG = 0.01


def radius_params(lat, lng, radius=50, limit=10):
    """Params for the Mapillary radius search, clamped to API limits."""
    return {
        "lat": lat, "lng": lng,
        "radius": min(radius, MAX_RADIUS_M),
        "limit": min(limit, MAX_LIMIT),
    }


def bbox_for_point(lat, lng, half_deg=0.004):
    """Small bbox around a point, inside the 0.01 degree square rule."""
    half = min(half_deg, BBOX_MAX_DEG / 2)
    return (lng - half, lat - half, lng + half, lat + half)


def bbox_is_valid(bbox):
    """bbox = (minLon, minLat, maxLon, maxLat)."""
    min_lon, min_lat, max_lon, max_lat = bbox
    return (max_lon - min_lon) < BBOX_MAX_DEG and (max_lat - min_lat) < BBOX_MAX_DEG


def summarise_images(data):
    """Compact summary of a /images response for the deep report."""
    out = []
    for img in (data or {}).get("data", []):
        geom = img.get("geometry") or {}
        coords = geom.get("coordinates") or [None, None]
        out.append({
            "id": img.get("id"),
            "lng": coords[0], "lat": coords[1],
            "captured_at_ms": img.get("captured_at"),
            "compass_angle": img.get("compass_angle"),
            "is_pano": img.get("is_pano"),
            "thumb_1024_url": img.get("thumb_1024_url"),
            "sequence": img.get("sequence"),
        })
    return out


def stale_years(captured_at_ms, now_ms):
    """Age in years of a Mapillary capture, for the stale-pano flag."""
    if not captured_at_ms:
        return None
    return (now_ms - captured_at_ms) / (1000 * 60 * 60 * 24 * 365.25)
