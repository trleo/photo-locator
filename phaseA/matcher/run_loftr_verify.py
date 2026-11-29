"""LoFTR matches on the market pair + PoseLib homography verification."""
import sys, time, json
import numpy as np
import torch
sys.path.insert(0, "/home/hatch/workspace/photo-locator-mvp/phaseA/poselib")
from poselib_wrapper import verify_homography
from kornia.feature import LoFTR
from kornia.color import rgb_to_grayscale
from PIL import Image

def load(p, max_dim=640):
    im = Image.open(p).convert("RGB")
    s = max_dim / max(im.size)
    if s < 1:
        im = im.resize((int(im.width*s), int(im.height*s)))
    t = torch.from_numpy(np.asarray(im).copy()).float().permute(2,0,1) / 255.0
    return rgb_to_grayscale(t)[None]

m = LoFTR(pretrained="outdoor").eval()
a = load("/home/hatch/workspace/user/files/0BBFEEE3-F766-4E67-B2E1-77312F581271-photo-D039C6A7-0929-4FBF-BC7C-68B9F667535F.jpg")
b = load("/home/hatch/workspace/photo-locator-mvp/phaseA/navigation/mapillary-badamtoli-1108418296320245.jpg")
t0 = time.time()
with torch.no_grad():
    out = m({"image0": a, "image1": b})
print(f"match_seconds={time.time()-t0:.1f}")
k0 = out["keypoints0"].numpy(); k1 = out["keypoints1"].numpy()
print(f"matches={len(k0)} conf_mean={float(out['confidence'].mean()):.3f}")
v = verify_homography(k0, k1)
print(json.dumps({k: x for k, x in v.items() if k != "H"}, indent=1))
json.dump({"matches": len(k0), "verification": {k: x for k, x in v.items() if k != "H"}},
          open("results_loftr.json","w"), indent=1)
