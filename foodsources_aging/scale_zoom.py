#!/usr/bin/env python3
"""Detections of each scale on the t = 60 s frame (frame 1500), one row per group (env `tierpsy`) -> scale_zoom.png."""
import os, h5py, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = "/data/recordings/DT_C_new"
VIDS = [("OP50", "20261031_1614_80_TM_OP50"), ("NA22", "20261031_1614_44_TL_NA22"), ("NA22toOP50", "20261031_1614_83_BM_NA22toOP50"),
        ("HB101toOP50", "20261031_1614_46_TR_HB101toOP50"), ("HB101", "20261031_1624_44_TL_HB101")]
RUNS = [(0.90, "FoodSourcesAging_D01_scaletest_sf090"), (1.00, "FoodSourcesAging_D01_scaletest_sf100"), (1.10, "FoodSourcesAging_D01")]
fig, axs = plt.subplots(5, 3, figsize=(15, 25)); W = 800
for r, (g, stem) in enumerate(VIDS):
    im = Image.open(f"{HERE}/frames/{stem}.jpg").convert("L")
    f = h5py.File(f"{ROOT}/FoodSourcesAging_D01_scaletest_sf100/Results_NN/{stem}/metadata_featuresN.hdf5", "r")
    t = f["trajectories_data"][:]; m = (t["frame_number"] == 1500) & (t["skeleton_id"] >= 0); xy = np.c_[t["coord_x"][m], t["coord_y"][m]]
    best = max(((np.sum((abs(xy[:, 0] - x - W / 2) < W / 2) & (abs(xy[:, 1] - y - W / 2) < W / 2)), x, y) for x in range(200, 2000, 100) for y in range(200, 2000, 100)))
    x0, y0 = best[1], best[2]
    for c, (sf, sess) in enumerate(RUNS):
        f = h5py.File(f"{ROOT}/{sess}/Results_NN/{stem}/metadata_featuresN.hdf5", "r")
        t = f["trajectories_data"][:]; m = np.where((t["frame_number"] == 1500) & (t["skeleton_id"] >= 0))[0]
        sk = f["skeleton"][t["skeleton_id"][m]]
        ax = axs[r, c]; ax.imshow(im.crop((x0, y0, x0 + W, y0 + W)), cmap="gray", extent=(x0, x0 + W, y0 + W, y0)); ax.axis("off")
        for s, k in zip(sk, t["worm_index_joined"][m]):
            ax.plot(s[:, 0], s[:, 1], color=plt.cm.hsv((k * 0.37) % 1), lw=2.2)
        ax.set_xlim(x0, x0 + W); ax.set_ylim(y0 + W, y0)
        ax.set_title(f"{g}: scale {sf:.2f}, {len(m)} detections", fontsize=12)
fig.tight_layout(); fig.savefig(f"{HERE}/scale_zoom.png", dpi=62); print("ok")
