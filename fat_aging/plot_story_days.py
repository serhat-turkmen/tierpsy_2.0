#!/usr/bin/env python3
"""Panel c of the story figure, day by day (env `tierpsy`):  python plot_story_days.py
One small panel per key behaviour, grouped by hypothesis: daily difference from N2 (z, size-normalised; d0x_group_stats_norm.csv)
for fat-1 (blue) and fat-4 (orange) over D1-D9; filled marker = q < 0.05 that day; dashed line = mean over days.
Writes figures/story_c_by_day.{png,pdf}."""
import glob, os, re, numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__))
DS = {int(re.search(r"d(\d+)_group", p).group(1)): pd.read_csv(p, index_col=0) for p in glob.glob(f"{HERE}/d0*_group_stats_norm.csv")}
days = sorted(DS); C1, C4 = "#0072B2", "#D55E00"
G = [("Shared: both lack EPA (n-3)", "#7B3294", [("motion_mode_forward_fraction", "Time forward"), ("motion_mode_paused_fraction", "Time paused"), ("curvature_midbody_w_forward_abs_50th", "Body bend")]),
     ("Opposite: follows ARA (fat-4 none < N2 < fat-1 more)", "#009E73", [("speed_w_forward_90th", "Forward speed"), ("speed_head_tip_w_forward_50th", "Head speed")]),
     ("fat-4 only: ARA / Δ5-product loss", C4, [("angular_velocity_head_tip_abs_50th", "Head turning"), ("motion_mode_paused_frequency", "Pause frequency"),
                                                 ("curvature_std_midbody_abs_50th", "Bend variability"), ("path_transit_time_body_norm_95th", "Dwelling time")])]
plt.style.use("/home/serhat/projects/tierpsy-tracker-1.5/tools/nature.mplstyle")
fig = plt.figure(figsize=(7.2, 5.6), constrained_layout=True); sub = fig.subfigures(3, 1, height_ratios=[1, 1, 1])
for sf, (title, col, feats) in zip(sub, G):
    sf.suptitle(title, fontsize=7, color=col, fontweight="bold", x=0.02, ha="left")
    axs = sf.subplots(1, 4, sharey=True)
    for ax, (f, lab) in zip(axs, feats):
        for s, c in (("FAT-1", C1), ("FAT-4", C4)):
            v = np.array([DS[d].loc[f, f"dz_{s}"] if f in DS[d].index else np.nan for d in days]); q = np.array([DS[d].loc[f, f"q_{s}"] if f in DS[d].index else 1 for d in days])
            ax.plot(days, v, color=c, lw=0.9); ax.axhline(np.nanmean(v), color=c, lw=0.6, ls="--")
            ax.scatter(days, v, s=12, color=[c if qq < 0.05 else "white" for qq in q], edgecolor=c, lw=0.7, zorder=3)
        ax.axhline(0, color="0.5", lw=0.6); ax.set_xticks(days); ax.set_xticklabels([f"D{d}" for d in days], fontsize=5)
        ax.set_title(f"{lab}\n[{f}]", fontsize=5.5); ax.spines[["top", "right"]].set_visible(False); ax.tick_params(labelsize=5)
    axs[0].set_ylabel("difference from N2 (z)", fontsize=6)
    for ax in axs[len(feats):]: ax.axis("off")
fig.legend(handles=[plt.Line2D([], [], color=C1, marker="o", ms=4, label="fat-1 − N2"), plt.Line2D([], [], color=C4, marker="o", ms=4, label="fat-4 − N2"),
                    plt.Line2D([], [], ls="", marker="o", mfc="white", mec="0.4", ms=4, label="open: n.s. that day; filled: q<0.05"),
                    plt.Line2D([], [], ls="--", color="0.4", lw=0.6, label="mean over days (= story panel c bar)")], loc="outside lower center", ncol=4, frameon=False, fontsize=5.5)
fig.savefig(f"{HERE}/figures/story_c_by_day.png", dpi=300); fig.savefig(f"{HERE}/figures/story_c_by_day.pdf"); print("ok", days)
