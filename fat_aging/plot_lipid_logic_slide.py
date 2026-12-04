#!/usr/bin/env python3
"""Slide version of the lipid-logic scatter (env `tierpsy`): one dot per feature, x = fat-1 - N2, y = fat-4 - N2 (size-normalised z, mean over
recorded days; from lipid_logic.csv written by plot_lipid_logic.py). Zones tiled with the same |z| >= 0.7 rule: same direction (EPA / n-3 loss?),
opposite (ARA dose?), fat-4 only (ARA / delta-5 loss?), fat-1 only, no clear change. 11 key behaviours labelled. Big fonts, no inset.
Writes figures/lipid_logic_slide.{svg,png,pdf}."""
import os, numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
HERE = os.path.dirname(os.path.abspath(__file__)); T = 0.7; L = 2.5; YB, YT = -2.65, 2.8
plt.style.use("nature")
plt.rcParams.update({"svg.fonttype": "none", "font.size": 14, "axes.labelsize": 16, "xtick.labelsize": 14, "ytick.labelsize": 14, "axes.linewidth": 1.0})
Z = pd.read_csv(f"{HERE}/lipid_logic.csv", index_col=0)
ZC = {"both, same direction (EPA / n-3 loss?)": "#7B3294", "FAT-4 only (ARA loss?)": "#D55E00", "FAT-1 only (n-6/n-3 balance?)": "#0072B2",
      "opposite directions (ARA dose? FAT-4 none < N2 < FAT-1 more)": "#009E73", "no clear change": "#9a9a9a"}
fig, ax = plt.subplots(figsize=(9.4, 7.6), constrained_layout=True)
tint = lambda c, a=0.10: dict(color=c, alpha=a, lw=0, zorder=0)
for x0, x1, y0, y1, c in [(T, L, T, YT, "#7B3294"), (-L, -T, YB, -T, "#7B3294"), (T, L, YB, -T, "#009E73"), (-L, -T, T, YT, "#009E73"),
                          (-T, T, T, YT, "#D55E00"), (-T, T, YB, -T, "#D55E00"), (T, L, -T, T, "#0072B2"), (-L, -T, -T, T, "#0072B2")]:
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, **tint(c)))
ax.add_patch(Rectangle((-T, -T), 2 * T, 2 * T, **tint("#9a9a9a", 0.12)))
for zname, c in ZC.items():
    m = Z.zone == zname; ax.scatter(Z.fat1_minus_N2[m], Z.fat4_minus_N2[m], s=26, color=c, alpha=0.55, lw=0, zorder=2)
ax.axhline(0, color="0.55", lw=0.8, zorder=1); ax.axvline(0, color="0.55", lw=0.8, zorder=1)
KEY = {"speed_w_forward_90th": ("Forward speed", (1.25, -1.78)), "speed_head_tip_w_forward_50th": ("Head speed", (1.35, -2.08)),
       "motion_mode_forward_fraction": ("Time forward", (-2.35, -1.25)), "motion_mode_paused_fraction": ("Time paused", (1.2, 2.3)),
       "motion_mode_paused_frequency": ("Pause frequency", (0.85, 1.22)), "motion_mode_backward_frequency": ("Reversal frequency", (0.95, -0.2)),
       "angular_velocity_head_tip_abs_50th": ("Head turning", (0.15, -2.15)), "curvature_head_w_forward_abs_50th": ("Head bend", (-2.35, 1.35)),
       "curvature_midbody_w_forward_abs_50th": ("Body bend", (-2.35, -2.0)), "curvature_std_midbody_abs_50th": ("Bend variability", (-1.55, -2.3)),
       "path_transit_time_body_norm_95th": ("Dwelling time", (-0.6, 2.38))}
for f, (lab, (tx, ty)) in KEY.items():
    a, b = Z.loc[f, "fat1_minus_N2"], Z.loc[f, "fat4_minus_N2"]; c = ZC[Z.loc[f, "zone"]]
    ax.annotate(lab, (a, b), xytext=(tx, ty), fontsize=14, fontweight="bold", zorder=6, va="center",
                arrowprops=dict(arrowstyle="-", color="0.3", lw=0.9, shrinkA=2, shrinkB=5), bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.85))
    ax.scatter([a], [b], s=120, color=c, edgecolor="k", linewidth=1.1, zorder=5)
tag = lambda x, y, t, c, ha: ax.text(x, y, t, ha=ha, va="center", fontsize=13.5, color=c, fontweight="bold", zorder=7)
tag(L - 0.05, 2.7, "same direction", "#7B3294", "right"); tag(-L + 0.05, -2.55, "same direction", "#7B3294", "left")
tag(L - 0.05, -2.55, "opposite", "#009E73", "right"); tag(-L + 0.05, 2.7, "opposite", "#009E73", "left")
tag(0, 2.7, "fat-4 only", "#D55E00", "center"); tag(L - 0.05, 0.38, "fat-1 only", "#0072B2", "right")
ax.set_xlim(-L, L); ax.set_ylim(-2.65, 2.8); ax.set_aspect("equal"); ax.set_xticks([-2, -1, 0, 1, 2]); ax.set_yticks([-2, -1, 0, 1, 2])
ax.set_xlabel("fat-1 − N2  (z, size-normalised)"); ax.set_ylabel("fat-4 − N2  (z, size-normalised)")
base = f"{HERE}/figures/lipid_logic_slide"
fig.savefig(base + ".svg"); fig.savefig(base + ".png", dpi=300); fig.savefig(base + ".pdf"); print("saved", base, Z.zone.value_counts().to_dict())
