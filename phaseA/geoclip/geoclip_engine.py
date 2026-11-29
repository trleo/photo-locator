"""GeoCLIP candidate generator for Photo Locator.

GeoCLIP (Vicente Vivanco et al., NeurIPS 2023, MIT) is a CLIP-inspired
image-to-GPS model trained on MP-16 (4.7M images). Given a photo it
returns ranked GPS points with probabilities.

This module is a thin wrapper. It does NOT import torch or geoclip
at module level, so the pure functions and tests run without the
1.3 GB venv. The model is loaded lazily by GeoCLIPPredictor, once,
and must live in a long-lived worker process: cold load took 349 s
on this VM, inference about 130 s per photo on CPU.

HARD RULE: GeoCLIP is a CANDIDATE GENERATOR ONLY. A probability is
not proof. Its output must never set a coordinate, never pass the
pinpoint gate on its own, and never be called verification. A pin
still needs >= 2 independent evidence types (for example a GeoCLIP
candidate confirmed by a Mapillary composition match, or by an
atlas marker plus OSM geometry). GeoCLIP does NOT replace OpenCV
SIFT/ORB geometric verification; it replaces the model-guess step
in candidate generation, and only that.
"""

import math

# Reference points used for scoring (documented, not hidden).
BADAMTOLI_REF = (23.709, 90.404)  # Badamtoli corridor centre, Dhaka

# A GeoCLIP probability is a softmax over a worldwide GPS gallery, so
# even the top prediction is usually small. These bands are for
# triage only, never for a decision.
PROB_STRONG = 0.10
PROB_WEAK = 0.03


def haversine_km(lat1, lon1, lat2, lon2):
    """Great-circle distance in km between two lat/lon points."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = (math.sin(dphi / 2) ** 2
         + math.cos(p1) * math.cos(p2) * math.sin(dlambda / 2) ** 2)
    return 2 * r * math.asin(math.sqrt(a))


def rank_candidates(predictions):
    """Normalise raw GeoCLIP (lat, lon, probability) rows.

    predictions: list of dicts with lat, lon, probability.
    Returns ranked candidates with a triage band and a fixed note
    that they are candidates only, never a pinpoint.
    """
    out = []
    for i, p in enumerate(sorted(predictions,
                                key=lambda x: -x["probability"])):
        prob = float(p["probability"])
        if prob >= PROB_STRONG:
            band = "strong"
        elif prob >= PROB_WEAK:
            band = "weak"
        else:
            band = "very_weak"
        out.append({
            "rank": i + 1,
            "lat": float(p["lat"]),
            "lon": float(p["lon"]),
            "probability": prob,
            "band": band,
            "source": "geoclip",
            "role": "candidate_generator_only",
            "note": ("GeoCLIP candidate only. A probability is not "
                     "proof. Needs a second independent evidence type "
                     "before any pinpoint."),
        })
    return out


def score_against_reference(candidates, ref_lat, ref_lon):
    """Distance of each candidate from a known reference point.

    Returns the same candidates with distance_km added, plus the
    closest distance. Used only on photos whose ground truth is
    known and sealed; never on the unrevealed cliff photo.
    """
    scored = []
    for c in candidates:
        d = dict(c)
        d["distance_km"] = round(
            haversine_km(ref_lat, ref_lon, c["lat"], c["lon"]), 1)
        scored.append(d)
    closest = min((c["distance_km"] for c in scored), default=None)
    return scored, closest


class GeoCLIPPredictor:
    """Lazy GeoCLIP wrapper. Import torch/geoclip only on first use.

    Use one instance per worker process and reuse it: cold load is
    minutes, inference is about 130 s per photo on this CPU.
    Set NO_PROXY=localhost,127.0.0.1 in the worker environment:
    the default no_proxy entries (IPv6 bracket forms) break httpx
    inside huggingface-hub with "Invalid port: ':1]'".
    """

    def __init__(self, top_k=5):
        self.top_k = top_k
        self._model = None

    def load(self):
        if self._model is None:
            from geoclip import GeoCLIP
            self._model = GeoCLIP()
        return self._model

    def predict(self, image_path):
        """Return ranked candidates for one photo, or raise."""
        model = self.load()
        gps, prob = model.predict(image_path, top_k=self.top_k)
        raw = [{"lat": float(g[0]), "lon": float(g[1]),
                "probability": float(p)}
               for g, p in zip(gps.tolist(), prob.tolist())]
        return rank_candidates(raw)
