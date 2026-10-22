#!/usr/bin/env python3
"""Where do detections differ between the production run and compressed variants? (96-well D3 well04: the panel's worst video)
Plots every detection position (coord_x, coord_y in video px) per run; border margin shaded. usage: python make_well_diff_figure.py"""
import pandas as pd, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.style.use("/home/serhat/projects/tierpsy-tracker-1.5/tools/nature.mplstyle")
s = "P2-96wD3-02_20260630_0828_83_BM_well04"; R = "/data/recordings/DT_C_codec_test/"; W, H, M = 808, 816, 60
L = lambda f: pd.read_hdf(f, "/trajectories_data").dropna(subset=["coord_x", "coord_y"])
runs = [("production (original video)", R + f"ref_panel/{s}/orig_featuresN.hdf5"),
        ("x264 CRF 23", R + f"panel_res/{s}/Results_NN/v02_h264_s100_crf23/metadata_featuresN.hdf5"),
        ("NVENC cq33", R + f"panel_res/{s}/Results_NN/v46_h264nvenc_s100_cq33/metadata_featuresN.hdf5")]
fig, ax = plt.subplots(1, 3, figsize=(10.5, 3.9), sharex=True, sharey=True)
for a, (n, f) in zip(ax, runs):
    t = L(f); e = (t.coord_x < M) | (t.coord_x > W - M) | (t.coord_y < M) | (t.coord_y > H - M)
    a.scatter(t.coord_x[~e], t.coord_y[~e], s=1, c="#2a78d6", alpha=.25, lw=0, rasterized=True)
    a.scatter(t.coord_x[e], t.coord_y[e], s=1, c="#eb6834", alpha=.25, lw=0, rasterized=True)
    a.add_patch(plt.Rectangle((M, M), W - 2 * M, H - 2 * M, fill=False, ec="#8a8a86", ls="--", lw=.8))
    a.set_title(f"{n}\n{len(t)} skeletons, {t.worm_index_joined.nunique()} tracks ({t[~e].worm_index_joined.nunique()} interior)", fontsize=9)
    a.set_xlim(0, W); a.set_ylim(H, 0); a.set_aspect("equal"); a.set_xlabel("x (px)")
ax[0].set_ylabel("y (px)")
fig.suptitle("96-well D3 (well04): blue = interior detections, orange = within 60 px of the frame border", fontsize=9)
fig.tight_layout(); fig.savefig("results/figures/fig5_well_border_detections.png", dpi=150, bbox_inches="tight"); print("ok")
