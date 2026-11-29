#!/usr/bin/env python3
"""Run GeoCLIP top_k=5 on the Photo Locator test photos.

Photos:
- market: fruit market screenshot, true location Badamtoli, Dhaka
  (reference point 23.709, 90.404). SCORED.
- cliff: coastal cliff photo, true location UNREVEALED. Predictions
  recorded as CLAIMS ONLY, never scored.
- resort: /tmp/photo-stripped.jpg was deleted by the runtime, so it
  is skipped (not recreated).

Writes results_geoclip.json next to this script. Prints timing.
"""
import json
import sys
import time
from pathlib import Path

MARKET = ("/home/hatch/workspace/user/files/0BBFEEE3-F766-4E67-B2E1-"
          "77312F581271-photo-D039C6A7-0929-4FBF-BC7C-68B9F667535F.jpg")
CLIFF = ("/home/hatch/workspace/user/files/24E1372F-B6C4-43F6-88A6-"
         "4236E3D6DF1F-photo-670F94C7-822E-449C-965F-7AAC4AF92B32.jpg")


def main():
    from geoclip import GeoCLIP

    t0 = time.time()
    model = GeoCLIP()
    print(f"model loaded in {time.time() - t0:.1f}s", flush=True)
    out = {}
    for name, path in [("market", MARKET), ("cliff", CLIFF)]:
        t1 = time.time()
        gps, prob = model.predict(path, top_k=5)
        preds = [
            {"rank": i + 1, "lat": float(g[0]), "lon": float(g[1]),
             "probability": float(p)}
            for i, (g, p) in enumerate(zip(gps.tolist(), prob.tolist()))
        ]
        out[name] = {"photo": path, "seconds": round(time.time() - t1, 1),
                     "predictions": preds}
        print(name, json.dumps(preds), flush=True)
    Path(__file__).with_name("results_geoclip.json").write_text(
        json.dumps(out, indent=2))
    print(f"total {time.time() - t0:.1f}s, wrote results_geoclip.json")


if __name__ == "__main__":
    main()
