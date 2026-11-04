#!/usr/bin/env python3
"""Numbered worm candidates on the t = 60 s frames (env `tierpsy`), independent of DT_C, for hand checking
-> handcount/<group>.png + handcount/candidates.csv. Green = worm-sized blob, yellow = small/faint, red = large (touching worms?)."""
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from PIL import Image
from scipy import ndimage as ndi
Image.MAX_IMAGE_PIXELS = None
VIDS = [("OP50", "20261031_1614_80_TM_OP50"), ("NA22", "20261031_1614_44_TL_NA22"), ("NA22toOP50", "20261031_1614_83_BM_NA22toOP50"),
        ("HB101toOP50", "20261031_1614_46_TR_HB101toOP50"), ("HB101", "20261031_1624_44_TL_HB101")]
rows = []
for g, stem in VIDS:
    a = np.asarray(Image.open(f"frames/{stem}.jpg").convert("L").resize((1430, 1431)), float)
    plate = ndi.binary_erosion(ndi.binary_fill_holes(ndi.gaussian_filter(a, 3) > 60), iterations=25)
    bg = ndi.median_filter(a[::2, ::2], size=31); bg = np.kron(bg, np.ones((2, 2)))[:a.shape[0], :a.shape[1]]
    d = ((bg - a) > 35) & plate; lab, n = ndi.label(ndi.binary_closing(d, iterations=2))
    sz = ndi.sum(d, lab, range(1, n + 1)); com = ndi.center_of_mass(d, lab, range(1, n + 1))
    fig, ax = plt.subplots(figsize=(14.3, 14.3)); ax.imshow(a, cmap="gray", vmin=0, vmax=255); ax.axis("off"); k = 0
    for s, (cy, cx) in zip(sz, com):
        if s < 60: continue
        k += 1; col = "lime" if 150 <= s < 1800 else ("yellow" if s < 150 else "red")
        ax.add_patch(plt.Circle((cx, cy), 28, fill=False, ec=col, lw=1.6)); ax.text(cx + 30, cy - 30, str(k), color=col, fontsize=13)
        rows.append(dict(group=g, id=k, x=round(cx), y=round(cy), area=int(s), kind={"lime": "worm", "yellow": "small", "red": "large"}[col]))
    ax.set_title(f"{g}: {k} candidates", fontsize=16); fig.savefig(f"handcount/{g}.png", dpi=70, bbox_inches="tight"); plt.close(fig)
pd.DataFrame(rows).to_csv("handcount/candidates.csv", index=False)
print(pd.DataFrame(rows).groupby(["group", "kind"]).size().unstack(fill_value=0))
