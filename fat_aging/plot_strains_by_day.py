#!/usr/bin/env python3
"""Strain x age comparison from features_per_video.csv (run build_features_table.py first).
Each dot = one video (round); line = mean of the rounds. Rounds r1-r3 are independent plates with
independent worms (Serhat, 2026-10-29), filmed under rotating cameras, so n=3 independent plates per strain/day."""
import os
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
df = pd.read_csv(f"{HERE}/features_per_video.csv")
plt.style.use("/home/serhat/projects/tierpsy-tracker-1.5/tools/nature.mplstyle")

STRAINS = ["N2", "FAT-1", "FAT-4"]
COL = {"N2": "#000000", "FAT-1": "#0072B2", "FAT-4": "#D55E00"}      # Wong 2011
MRK = {"N2": "o", "FAT-1": "s", "FAT-4": "^"}
PANELS = [("length_um", "Body length (µm)"), ("speed_um_s", "Speed, midbody (µm/s)"),
          ("frac_moving", "Fraction of time moving"), ("angvel_deg_s", "Angular velocity (°/s)"),
          ("tracks_kept", "Tracks ≥10 s (n per video)"), ("curv_std", "Midbody curvature s.d.")]
ages = sorted(df.age.unique())

# summary table
summ = (df.groupby(["age", "strain"])[[p for p, _ in PANELS]].agg(["mean", "std"]).round(3))
summ.columns = [f"{a}_{b}" for a, b in summ.columns]
summ["n_videos"] = df.groupby(["age", "strain"]).size()
summ.to_csv(f"{HERE}/strain_by_day_summary.csv")

fig, axs = plt.subplots(2, 3, figsize=(7.2, 4.4), constrained_layout=True)
rng = np.random.default_rng(0)
for ax, (col, lab) in zip(axs.flat, PANELS):
    for s in STRAINS:
        d = df[df.strain == s]
        m = d.groupby("age")[col].mean()
        ax.plot(m.index, m.values, color=COL[s], lw=0.9, zorder=2)
        ax.scatter(d.age + rng.uniform(-0.07, 0.07, len(d)), d[col], s=9, marker=MRK[s],
                   facecolor=COL[s], edgecolor="white", linewidth=0.3, zorder=3)
    ax.set_xticks(ages); ax.set_xticklabels([f"D{a}" for a in ages])
    ax.set_xlim(min(ages) - 0.35, max(ages) + 0.35)
    ax.set_ylabel(lab)
    ax.spines[["top", "right"]].set_visible(False)
h = [plt.Line2D([], [], color=COL[s], marker=MRK[s], lw=0.9, ms=3.5, label=s) for s in STRAINS]
axs.flat[-1].legend(handles=h, frameon=False, loc="upper right", fontsize=6)
fig.savefig(f"{HERE}/figures/strain_by_day.pdf")
fig.savefig(f"{HERE}/figures/strain_by_day.png", dpi=200)
print(summ[["length_um_mean", "speed_um_s_mean", "frac_moving_mean", "tracks_kept_mean", "n_videos"]].to_string())
