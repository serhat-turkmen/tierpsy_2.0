#!/usr/bin/env python3
"""Sample-frame panel for the food-sources aging notebook (env `tierpsy`).
One frame (t = 60 s) per diet group from trial 2 (16:14), except HB101 from trial 3 (16:24); top row = whole plate with a 5 mm bar,
bottom row = 700 px crop with a 1 mm bar. Scale = recorder 11.0 um/px (generic, NOT ruler-calibrated)."""
import os, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
HERE = os.path.dirname(os.path.abspath(__file__)); UM_PX = 11.0
STYLE = os.path.expanduser("~/projects/tierpsy-tracker-1.5/tools/nature.mplstyle")
if os.path.exists(STYLE): plt.style.use(STYLE)
G = [("OP50", "control", "20261031_1614_80_TM_OP50", (1050, 1500)),
     ("NA22", "", "20261031_1614_44_TL_NA22", None),
     ("HB101", "trial 3", "20261031_1624_44_TL_HB101", None),
     ("NA22toOP50", "parents on NA22", "20261031_1614_83_BM_NA22toOP50", None),
     ("HB101toOP50", "parents on HB101", "20261031_1614_46_TR_HB101toOP50", None)]
def densest(a, w=700):  # crop window with most dark (worm) pixels, plate centre region only
    d = (np.asarray(a.convert("L").resize((a.width // 10, a.height // 10))) < 70).astype(float)
    h = w // 10; best = (0, 0, 0)
    for y in range(h, d.shape[0] - 2 * h, 5):
        for x in range(h, d.shape[1] - 2 * h, 5):
            s = d[y:y + h, x:x + h].sum()
            if s > best[0]: best = (s, x * 10, y * 10)
    return best[1], best[2]
def bar(ax, mm, w, h, pad=0.05):
    L = mm * 1000 / UM_PX; x0, y0 = w * pad, h * (1 - pad)
    ax.plot([x0, x0 + L], [y0, y0], color="w", lw=3, solid_capstyle="butt")
    ax.text(x0 + L / 2, y0 - h * 0.015, f"{mm} mm", color="w", ha="center", va="bottom", fontsize=9)
fig, axs = plt.subplots(2, 5, figsize=(17, 7.2))
for i, (g, sub, stem, _) in enumerate(G):
    im = Image.open(f"{HERE}/frames/{stem}.jpg").convert("L"); W, H = im.size
    axs[0, i].imshow(im, cmap="gray", vmin=0, vmax=255); bar(axs[0, i], 5, W, H)
    axs[0, i].set_title(g + (f"\n{sub}" if sub else ""), fontsize=11)
    x, y = densest(im); c = im.crop((x, y, x + 700, y + 700))
    axs[1, i].imshow(c, cmap="gray", vmin=0, vmax=255); bar(axs[1, i], 1, 700, 700, 0.06)
    for a in axs[:, i]: a.axis("off")
fig.suptitle("Food-sources aging: N2, adult day 1, FUDR, trial 2 (16:14), HB101 from trial 3 (16:24), 2026-10-31, t = 60 s, scale 11.0 µm/px (uncalibrated)", fontsize=11)
fig.tight_layout(rect=(0, 0, 1, 0.95)); fig.savefig(f"{HERE}/sample_plates.png", dpi=110); print("ok")
