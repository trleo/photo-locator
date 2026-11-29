"""Brief LoFTR check via kornia (second-choice matcher)."""
import time, torch
from kornia.feature import LoFTR
from kornia.color import rgb_to_grayscale
from PIL import Image
import numpy as np

def load(p, max_dim=640):
    im = Image.open(p).convert("RGB")
    s = max_dim / max(im.size)
    if s < 1:
        im = im.resize((int(im.width*s), int(im.height*s)))
    t = torch.from_numpy(np.asarray(im)).float().permute(2,0,1) / 255.0
    return rgb_to_grayscale(t)[None]

t0 = time.time()
m = LoFTR(pretrained="outdoor").eval()
print(f"LoFTR load: {time.time()-t0:.1f}s")
a = load("/home/hatch/workspace/user/files/0BBFEEE3-F766-4E67-B2E1-77312F581271-photo-D039C6A7-0929-4FBF-BC7C-68B9F667535F.jpg")
b = load("/home/hatch/workspace/photo-locator-mvp/phaseA/navigation/mapillary-badamtoli-1108418296320245.jpg")
t0 = time.time()
with torch.no_grad():
    out = m({"image0": a, "image1": b})
print(f"LoFTR match: {time.time()-t0:.1f}s")
k0, k1 = out["keypoints0"], out["keypoints1"]
print(f"keypoints0={len(k0)} keypoints1={len(k1)} conf_mean={float(out['confidence'].mean()):.3f}")
