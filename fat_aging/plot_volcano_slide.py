#!/usr/bin/env python3
"""Slide version of the per-day volcano plots (FAT-1 / FAT-4 vs N2): days D1-D4 (D6-D9, new rig, left out), big fonts, SVG + PNG + PDF (env `tierpsy`).
Same inputs and domain colours as plot_volcano_pca.py (d0x_group_stats_norm.csv). D05 was not recorded; D6-D9 (new rig) are left out of the slide.
  python plot_volcano_slide.py            -> figures/volcano_d1_d4_norm.{svg,png,pdf}"""
import os, numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); SUF = "_norm"; DAYS = [1, 2, 3, 4]
plt.style.use("nature")
plt.rcParams.update({"svg.fonttype": "none", "font.size": 11, "axes.labelsize": 12, "xtick.labelsize": 10.5, "ytick.labelsize": 10.5,
                     "axes.titlesize": 12, "legend.fontsize": 11, "axes.linewidth": 0.9})
groups = pd.read_csv(os.path.expanduser("~/tierpsy-tools-python/tierpsytools/extras/feature_groups.csv"), index_col=0)
src = open(f"{HERE}/plot_feature_heatmap.py").read(); ns = {}; exec(src[src.index("DOMAIN_MAP = {"):src.index("DOMAINS = [")], ns)
DOMAINS = ['morphology', 'curvature', 'speed', 'angular velocity', 'radial velocity', 'path', 'motion mode / turn', 'other']
PAL = dict(zip(DOMAINS, ["#E69F00", "#56B4E9", "#009E73", "#F0E442", "#0072B2", "#D55E00", "#CC79A7", "#999999"]))
fam = lambda f: (lambda b: ns["DOMAIN_MAP"].get(groups.loc[b, "group_label"], "other") if b in groups.index else "other")(f.replace("_norm", ""))
STRAIN_COL = {"FAT-1": "#0072B2", "FAT-4": "#D55E00"}; LAB = {"FAT-1": "fat-1", "FAT-4": "fat-4"}

fig, axs = plt.subplots(2, len(DAYS), figsize=(13, 4.4), sharex=True, sharey=True, constrained_layout=True)
for j, a in enumerate(DAYS):
    S = pd.read_csv(f"{HERE}/d{a:02d}_group_stats{SUF}.csv", index_col=0)
    for i, s in enumerate(("FAT-1", "FAT-4")):
        ax = axs[i, j]; x = S[f"dz_{s}"]; y = -np.log10(S[f"q_{s}"].clip(lower=1e-6)); sig = S[f"q_{s}"] < 0.05
        ax.scatter(x[~sig], y[~sig], s=12, color="0.82", lw=0, zorder=1)
        for d in DOMAINS:
            m = sig & (S.index.map(fam) == d)
            if m.any(): ax.scatter(x[m], y[m], s=22, color=PAL[d], lw=0, zorder=2, label=d)
        ax.axhline(-np.log10(0.05), color="0.5", lw=0.8, ls="--"); ax.axvline(0, color="0.5", lw=0.6)
        ax.text(0.97, 0.96, f"{int(sig.sum())} sig.", transform=ax.transAxes, ha="right", va="top", fontsize=11, fontweight="bold", color=STRAIN_COL[s])
        if i == 0: ax.set_title(f"D{a}", fontsize=12.5, fontweight="bold")
        if j == 0: ax.set_ylabel(f"{LAB[s]} vs N2\n−log10 q", color=STRAIN_COL[s], fontsize=12, style="italic")
        if i == 1: ax.set_xlabel("effect (z)")
h, l = axs[1, 1].get_legend_handles_labels(); uniq = dict(zip(l, h))
for hh, ll in zip(*axs[1, 0].get_legend_handles_labels()): uniq.setdefault(ll, hh)
order = [d for d in DOMAINS if d in uniq]
fig.legend([uniq[d] for d in order], order, loc="outside lower center", ncol=len(order), frameon=False, markerscale=1.6, handletextpad=0.2, columnspacing=1.2)
base = f"{HERE}/figures/volcano_d1_d4{SUF}"
fig.savefig(base + ".svg"); fig.savefig(base + ".png", dpi=300); fig.savefig(base + ".pdf"); print("saved", base)
