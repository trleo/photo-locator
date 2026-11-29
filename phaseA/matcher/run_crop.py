import json, sys, time
sys.path.insert(0, '.')
from run_match import build, match_pair, verify
extractor, matcher, t_load = build()
r = match_pair(extractor, matcher,
    "/home/hatch/workspace/user/files/0BBFEEE3-F766-4E67-B2E1-77312F581271-photo-D039C6A7-0929-4FBF-BC7C-68B9F667535F.jpg",
    "/tmp/market-crop.jpg")
r["verification"] = verify(r)
print(json.dumps({k: v for k, v in r.items() if k not in ("points0","points1")}, indent=1))
json.dump({"control_crop": r}, open("results_crop.json","w"), indent=1)
