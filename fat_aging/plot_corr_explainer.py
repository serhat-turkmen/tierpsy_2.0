#!/usr/bin/env python3
"""Explainer for panel B of plot_cluster_slide_log2fc.py: how to read the correlation matrix of log2FC profiles (env `tierpsy`).
Left: the 16 x 16 matrix with day labels and r printed in each square. Right: three squares opened up as the scatter plots they summarise
(one dot = one feature). Input: cluster_log2fc_vs_N2.csv. Writes figures/corr_explainer_log2fc.{svg,png,pdf}. 16:9."""
import os, numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__))
plt.style.use("nature"); plt.rcParams.update({"svg.fonttype": "none", "font.size": 11})
M = pd.read_csv(f"{HERE}/cluster_log2fc_vs_N2.csv", index_col=0).drop(columns=["cluster", "family"]).clip(-2, 2)
R = M.corr().values; cols = list(M.columns); DAYS = [1, 2, 3, 4, 6, 7, 8, 9]; nd = 8
SC = {"FAT-1": "#0072B2", "FAT-4": "#D55E00"}; LAB = {"FAT-1": "fat-1", "FAT-4": "fat-4"}
EX = [("FAT-4_D2", "FAT-4_D3", "Same mutant, neighbouring days:\nthe same features shift\nthe same way"),
      ("FAT-1_D6", "FAT-4_D6", "Different mutants:\ntheir shifts are unrelated"),
      ("FAT-1_D7", "FAT-4_D7", "Different mutants, same day:\npartly shared. Both are divided\nby the same N2 mean")]
fig = plt.figure(figsize=(16, 9))
fig.text(0.02, 0.955, "How to read the correlation panel", fontsize=24, fontweight="bold", va="center")
fig.text(0.02, 0.915, "Each square compares two strain-days: do the same features go up and down, relative to same-day N2?  Yellow = yes (r near 1), dark = no (r near 0)", fontsize=13, color="0.35", va="center")
ax = fig.add_axes([0.065, 0.085, 0.42, 0.42 * 16 / 9])
im = ax.imshow(R, cmap="viridis", vmin=-0.2, vmax=1, interpolation="nearest")
for i in range(16):
    for j in range(16):
        ax.text(j, i, f"{R[i, j]:.2f}".replace("0.", ".").replace("1.00", "1"), ha="center", va="center", fontsize=8, color="k" if R[i, j] > 0.55 else "w")
ax.axvline(nd - 0.5, color="white", lw=3); ax.axhline(nd - 0.5, color="white", lw=3)
ax.set_xticks(range(16)); ax.set_xticklabels(DAYS * 2, fontsize=10.5); ax.set_yticks(range(16)); ax.set_yticklabels(DAYS * 2, fontsize=10.5); ax.tick_params(length=0)
for k, s in enumerate(("FAT-1", "FAT-4")):
    ax.text(k * nd + 3.5, 16.6, f"{LAB[s]} / N2, adult day", ha="center", va="top", fontsize=13, fontweight="bold", style="italic", color=SC[s])
    ax.text(-1.7, k * nd + 3.5, f"{LAB[s]} / N2, adult day", ha="right", va="center", rotation=90, fontsize=13, fontweight="bold", style="italic", color=SC[s])
cax = fig.add_axes([0.495, 0.085, 0.008, 0.25]); cb = fig.colorbar(im, cax=cax); cb.ax.set_title("r", fontsize=12)
for k, (a, b, _) in enumerate(EX, 1):
    j, i = cols.index(a), cols.index(b)
    ax.add_patch(plt.Rectangle((j - 0.5, i - 0.5), 1, 1, fill=False, ec="#E3120B", lw=3, zorder=5))
    ax.text(j - 0.5, i - 0.5, str(k), ha="center", va="center", fontsize=11, fontweight="bold", color="w", zorder=6, bbox=dict(boxstyle="circle,pad=0.15", fc="#E3120B", ec="none"))
# block captions
fig.text(0.535, 0.845, "The three blocks", fontsize=14, fontweight="bold")
for y, h, t in zip((0.800, 0.740, 0.680), ("Top left: fat-1 day vs fat-1 day, mean r = 0.44", "Bottom right: fat-4 day vs fat-4 day, mean r = 0.72", "Other two (mirror images): fat-1 day vs fat-4 day, mean r = 0.23"),
                      ("The fat-1 shift varies from day to day", "fat-4 differs from N2 the same way at every age", "The two mutants mostly change different features")):
    fig.text(0.535, y, h, fontsize=12, fontweight="bold", color="0.2"); fig.text(0.535, y - 0.027, t, fontsize=12)
fig.text(0.535, 0.585, "Three squares opened up: one dot = one feature", fontsize=14, fontweight="bold")
for k, (a, b, cap) in enumerate(EX):
    axs = fig.add_axes([0.555 + k * 0.15, 0.265, 0.125, 0.125 * 16 / 9])
    x, y = M[a].values, M[b].values; r = np.corrcoef(x, y)[0, 1]
    axs.scatter(x, y, s=3, color="0.25", alpha=0.25, lw=0, rasterized=True)
    axs.axhline(0, color="0.7", lw=0.8); axs.axvline(0, color="0.7", lw=0.8); axs.plot([-2, 2], [-2, 2], color="#E3120B", lw=1, ls="--")
    axs.set_xlim(-2.1, 2.1); axs.set_ylim(-2.1, 2.1); axs.set_xticks([-2, 0, 2]); axs.set_yticks([-2, 0, 2]); axs.set_aspect("equal")
    sa, da = a.split("_D"); sb, db = b.split("_D")
    axs.set_xlabel(f"{LAB[sa]} day {da}", color=SC[sa], fontsize=12, fontweight="bold", style="italic"); axs.set_ylabel(f"{LAB[sb]} day {db}", color=SC[sb], fontsize=12, fontweight="bold", style="italic", labelpad=1)
    axs.set_title(f"r = {r:.2f}", fontsize=15, fontweight="bold", loc="left", pad=6)
    axs.text(-0.16, 1.07, str(k + 1), transform=axs.transAxes, ha="center", va="center", fontsize=12, fontweight="bold", color="w", bbox=dict(boxstyle="circle,pad=0.2", fc="#E3120B", ec="none"))
    fig.text(0.555 + k * 0.15, 0.185, cap, fontsize=10.5, va="top", linespacing=1.25)
fig.text(0.555, 0.085, "Axes: log$_2$ fold change vs same-day N2. Dashed line: identical shifts.", fontsize=10.5, color="0.35")
base = f"{HERE}/figures/corr_explainer_log2fc"
fig.savefig(base + ".svg", dpi=240); fig.savefig(base + ".png", dpi=240); fig.savefig(base + ".pdf", dpi=240); print("saved", base)
