#!/usr/bin/env python3
"""Heatmap of the paired / equivalence tests of the Tierpsy 256 features (five 35 mm videos), from results/codec_tierpsy256_paired_tests.csv.
Left : change from the original in SDs of the feature across the 5 original videos (colour -1..+1 SD; * = paired t-test p < 0.05, uncorrected).
Right: narrowest margin at which the change is shown equivalent to zero (two one-sided paired t-tests, p < 0.05): within 0.1, 0.25 or 0.5 SD, or not shown.
Output: results/figures/fig13_tierpsy256_paired_equivalence.png"""
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
plt.style.use("/home/serhat/projects/tierpsy-tracker-1.5/tools/nature.mplstyle")
T = pd.read_csv("results/codec_tierpsy256_paired_tests.csv")
SET = [("rerun", "same video\nrerun"), ("cq19", "NVENC\ncq19"), ("cq28", "NVENC\ncq28"), ("cq29", "NVENC\ncq29"), ("cq30", "NVENC\ncq30"), ("cq31", "NVENC\ncq31"),
       ("cq32", "NVENC\ncq32"), ("cq33", "Live\ncq33"), ("crf23", "Archive\nCRF 23")]
Z = T.pivot(index="feature", columns="setting", values="diff_in_between_video_sd")[[s for s, _ in SET]]
P = T.pivot(index="feature", columns="setting", values="p")[[s for s, _ in SET]]
def cat(r):
    for k, m in enumerate([0.1, 0.25, 0.5], start=1):
        if r[f"p_equiv_{m}"] < .05: return k
    return 0
T["cat"] = T.apply(cat, axis=1); E = T.pivot(index="feature", columns="setting", values="cat")[[s for s, _ in SET]]
FAM = [("Motion mode", "motion_mode"), ("Path curvature", "path_curvature"), ("Relative to body", "relative_to"), ("Curvature", "curvature"),
       ("Angular velocity", "angular_velocity"), ("Speed", "speed"), ("Size and shape", ("length", "width", "area", "quirk", "major", "minor", "head_tail")), ("Posture (eigen)", "eigen")]
def fam(c):
    c = c[2:] if c.startswith("d_") else c
    for g, k in FAM:
        if (c.startswith(k) if isinstance(k, tuple) else k in c): return g
    return "Other"
order = [g for g, _ in FAM] + ["Other"]; g = pd.Series([fam(c) for c in Z.index], index=Z.index)
b = pd.Series([c[2:] if c.startswith("d_") else c for c in Z.index], index=Z.index)
idx = pd.DataFrame({"gi": g.map({k: i for i, k in enumerate(order)}), "b": b}).sort_values(["gi", "b"]).index
Z, P, E, g = Z.loc[idx], P.loc[idx], E.loc[idx], g.loc[idx]; H, W = Z.shape
fig, axs = plt.subplots(1, 2, figsize=(8.4, 0.135 * H + 2.4), sharey=True, gridspec_kw={"width_ratios": [1, 1]})
cm = plt.get_cmap("RdBu_r"); a = axs[0]
a.imshow(np.clip(Z.values, -1, 1), cmap=cm, vmin=-1, vmax=1, aspect="auto")
for i in range(H):
    for j in range(W):
        z = Z.values[i, j]
        if np.isfinite(z): a.text(j, i, f"{z:+.2f}" + ("*" if P.values[i, j] < .05 else ""), ha="center", va="center", fontsize=3.6, color="white" if abs(z) > .65 else "#333")
a.set_title("Change from the original, in SDs\n(* = paired t-test p < 0.05)", fontsize=6.5, pad=30)
cols = ["#d9d9d9", "#1b7837", "#7fbf7b", "#d9f0d3"]; ec = ListedColormap(cols); n = BoundaryNorm([-.5, .5, 1.5, 2.5, 3.5], 4)
r = axs[1]; r.imshow(E.values, cmap=ec, norm=n, aspect="auto")
r.set_title("Shown equivalent to zero within\n(equivalence test, p < 0.05)", fontsize=6.5, pad=30)
for ax in axs:
    ax.set_xticks(range(W)); ax.set_xticklabels([l for _, l in SET], fontsize=5.2); ax.xaxis.tick_top(); ax.tick_params(length=0); ax.axvline(.5, color="k", lw=.8)
axs[0].set_yticks(range(H)); axs[0].set_yticklabels(Z.index, fontsize=3.6)
gv = g.values
for i in range(1, H):
    if gv[i] != gv[i - 1]:
        for ax in axs: ax.axhline(i - .5, color="k", lw=.6)
for gg in dict.fromkeys(gv):
    ix = np.where(gv == gg)[0]; r.text(W - .4, ix.mean(), gg, rotation=-90, va="center", ha="left", fontsize=5.5, fontweight="bold")
from matplotlib.patches import Patch
fig.legend(handles=[Patch(color=cols[1], label="±0.1 SD"), Patch(color=cols[2], label="±0.25 SD"), Patch(color=cols[3], label="±0.5 SD"), Patch(color=cols[0], label="not shown equivalent")],
           loc="lower center", ncol=4, fontsize=6, frameon=False, bbox_to_anchor=(.5, -.004))
fig.suptitle(f"Paired and equivalence tests, Tierpsy 256 features ({H} features present in all 5 videos, 35 mm)", fontsize=7, y=1.018)
fig.savefig("results/figures/fig13_tierpsy256_paired_equivalence.png", dpi=200, bbox_inches="tight"); print("wrote", H, "features")
