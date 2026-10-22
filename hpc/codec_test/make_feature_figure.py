#!/usr/bin/env python3
"""Actual feature values (not % change) vs file size for every compression, per video.
Reads results/feature_fidelity.csv (feature_fidelity.py). Dashed line = original run.
usage: python make_feature_figure.py"""
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

plt.style.use("/home/serhat/projects/tierpsy-tracker-1.5/tools/nature.mplstyle")
plt.rcParams.update({"font.size": 9, "axes.labelsize": 9, "axes.titlesize": 10, "xtick.labelsize": 8,
                     "ytick.labelsize": 8, "legend.fontsize": 8, "figure.dpi": 150, "savefig.dpi": 150})
BLUE, ORANGE, AQUA, GREY, RED = "#2a78d6", "#eb6834", "#1baf7a", "#8a8a86", "#c0392b"
FEATS = [("speed_midbody", "Body speed (um/s)", .25), ("speed_head_tip", "Head-tip speed (um/s)", .25),
         ("angular_velocity", "|Angular velocity| (rad/s)", .25), ("length", "Length (um)", .06),
         ("curvature_midbody", "|Curvature, midbody|", .15), ("curvature_tail", "|Curvature, tail|", .15)]   # last = +-span shown around original
VIDEOS = {"A": "A: D30, 35 mm, crowded", "B": "B: D10, 35 mm", "C": "C: sparse 24-well"}
HILITE = {"v42_h264_s100_crf30", "v46_h264nvenc_s100_cq33"}      # current recommendations -> ringed

def family(v):
    n = int(v.split("_")[0][1:]); p = v.split("_")
    if n in range(19, 33): return None                 # reruns / network-scale / crop: not compression
    s = next((int(x[1:]) for x in p if x[0] == "s" and x[1:].isdigit()), 100)
    if s != 100: return "down"
    if "nvenc" in p[1]: return "nvenc"
    return "x264" if p[1] == "h264" else "other"
FAM = {"x264": ("x264, full res", BLUE, "o", True), "nvenc": ("NVENC, full res", ORANGE, "s", True),
       "other": ("HEVC / AV1, full res", AQUA, "^", True), "down": ("downsampled (any codec)", GREY, "D", False)}

d = pd.read_csv("results/feature_fidelity.csv"); d["fam"] = d.variant.map(family)
fig, ax = plt.subplots(len(FEATS), 3, figsize=(10.5, 11), sharex="col")
for j, (vid, title) in enumerate(VIDEOS.items()):
    for i, (ft, lab, span) in enumerate(FEATS):
        a = ax[i, j]; s = d[(d.video == vid) & (d.feature == ft)]
        ref = s.ref_median.iloc[0]; a.axhline(ref, color=RED, ls="--", lw=1, zorder=1)
        for fam, (_, col, mk, filled) in FAM.items():
            x = s[s.fam == fam]
            a.scatter(x.file_MB, x.var_median, s=26, marker=mk, zorder=3, edgecolor=col,
                      facecolor=col if filled else "none", linewidth=1)
        h = s[s.variant.isin(HILITE)]
        a.scatter(h.file_MB, h.var_median, s=120, facecolor="none", edgecolor="black", linewidth=1.2, zorder=4)
        a.set_xscale("log"); lo, hi = ref * (1 - span), ref * (1 + span); a.set_ylim(lo, hi)
        n_lo = int((s[s.fam.notna()].var_median < lo).sum()); n_hi = int((s[s.fam.notna()].var_median > hi).sum())
        if n_lo: a.text(.98, .03, f"{n_lo} off-scale below", transform=a.transAxes, ha="right", fontsize=7, color=GREY)
        if n_hi: a.text(.98, .93, f"{n_hi} off-scale above", transform=a.transAxes, ha="right", fontsize=7, color=GREY)
        if j == 0: a.set_ylabel(lab)
        if i == 0: a.set_title(title)
        if i == len(FEATS) - 1: a.set_xlabel("file size (MB, log)")
h = [Line2D([], [], color=RED, ls="--", label="original run")] + \
    [Line2D([], [], marker=mk, ls="", mfc=col if f else "none", mec=col, label=lbl) for lbl, col, mk, f in FAM.values()] + \
    [Line2D([], [], marker="o", ls="", mfc="none", mec="black", ms=10, label="current picks (x264 CRF30, NVENC cq33)")]
fig.legend(handles=h, loc="lower center", ncol=3, frameon=False, bbox_to_anchor=(0.5, -0.005))
fig.tight_layout(rect=(0, 0.045, 1, 1))
fig.savefig("results/figures/fig3_features_vs_filesize.png", bbox_inches="tight")
print("saved")
