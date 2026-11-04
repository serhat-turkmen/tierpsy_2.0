#!/usr/bin/env python3
"""Frames from masked videos with the DT_C skeletons overlaid, for the aging report. `tierpsy` env.
Outputs figures/skel_*.png. Window = crop around the most skeleton-dense spot of the chosen frame."""
import os
import numpy as np, pandas as pd, h5py
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt

V = os.path.expanduser("~/Desktop/DTC_viewer")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "figures")
W = 600   # crop half-window in px


def frame(sample, fr, centre=None, half=W, sk_file=None):
    d = f"{V}/{sample}"
    ft = sk_file or f"{d}/metadata_featuresN.hdf5"
    t = pd.read_hdf(ft, "/trajectories_data")
    with h5py.File(ft, "r") as f:
        sk = f["skeleton"]
        rows = t[(t.frame_number == fr) & (t.skeleton_id >= 0) & t.has_skeleton.astype(bool)]
        S = np.stack([sk[i] for i in rows.skeleton_id.values]) if len(rows) else np.zeros((0, 49, 2))
        wid = rows.worm_index_joined.values
    with h5py.File(f"{d}/metadata.hdf5", "r") as m:
        img = m["mask"][fr]
    H, Wd = img.shape
    if centre is None and len(S):
        c = S.mean(1)
        dens = [(np.hypot(*(c - c[i]).T) < half).sum() for i in range(len(c))]
        centre = c[int(np.argmax(dens))]
    if centre is None:
        centre = (Wd / 2, H / 2)
    x0 = int(np.clip(centre[0] - half, 0, max(Wd - 2 * half, 0))); y0 = int(np.clip(centre[1] - half, 0, max(H - 2 * half, 0)))
    return img, S, wid, (x0, y0, min(2 * half, Wd), min(2 * half, H)), centre


def draw(ax, sample, fr, title, centre=None, half=W):
    img, S, wid, (x0, y0, w, h), c = frame(sample, fr, centre, half)
    ax.imshow(img[y0:y0 + h, x0:x0 + w], cmap="gray", vmin=0, vmax=255, extent=(x0, x0 + w, y0 + h, y0))
    for s in S:
        ax.plot(s[:, 0], s[:, 1], color="#ff3b30", lw=1.1)
        ax.plot(s[0, 0], s[0, 1], "o", color="#ffd60a", ms=2.5)
    ax.set_xlim(x0, x0 + w); ax.set_ylim(y0 + h, y0)
    ax.set_xticks([]); ax.set_yticks([]); ax.set_title(f"{title}  ({len(S)} skeletons in frame)", fontsize=8)
    return c


def row(name, items, fr=3000, half=W):
    fig, axs = plt.subplots(1, len(items), figsize=(4.6 * len(items), 4.9))
    axs = np.atleast_1d(axs)
    c0 = None
    for ax, (s, title, share) in zip(axs, items):
        c = draw(ax, s, fr, title, centre=c0 if share else None, half=half)
        if share and c0 is None:
            c0 = c
    fig.tight_layout(); fig.savefig(f"{OUT}/{name}.png", dpi=130); plt.close(fig); print("wrote", name)


# 1. scale factor: the same D03 N2 video at 0.9 vs 0.72, same window
row("skel_scale_D03", [("FATaging_D03_r1_TL_N2", "D03 N2, scale 0.90", True), ("FATaging_D03_r1_TL_N2_sf072", "D03 N2, scale 0.72", True)], half=450)
# 2. crowding: D07 (progeny) vs D08 (clean)
row("skel_D07_vs_D08", [("FATaging_D07_r1_BL_N2", "D07 N2 (progeny-crowded)", False), ("FATaging_D08_r1_BL_N2", "D08 N2 (clean)", False)])
# 3. strains on D08
row("skel_D08_strains", [("FATaging_D08_r1_BL_N2", "D08 N2", False), ("FATaging_D08_r1_BM_FAT-1", "D08 FAT-1", False), ("FATaging_D08_r1_BR_FAT-4", "D08 FAT-4", False)], half=500)
# 4. young worms: D01 / D02, good vs poor tracking
row("skel_D01_D02", [("FATaging_D01_r1_TL_N2", "D01 N2 (good)", False), ("FATaging_D01_r1_BM_FAT-4", "D01 FAT-4 (poor)", False),
                     ("FATaging_D02_r1_TM_N2", "D02 N2 (good)", False), ("FATaging_D02_r1_BM_FAT-4", "D02 FAT-4 (good)", False)], half=450)
