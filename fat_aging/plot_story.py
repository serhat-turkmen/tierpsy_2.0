#!/usr/bin/env python3
"""Story figure: PUFA pathway -> composition of N2 / fat-1 / fat-4 -> behaviour (env `tierpsy`):  python plot_story.py
a: C. elegans C18-C20 PUFA pathway (FAT-2 delta-12, FAT-3 delta-6, ELO-1, FAT-4 delta-5, FAT-1 omega-3), blocked steps marked.
b: qualitative composition per strain (literature: Watts & Browse 2002 PNAS; Kahn-Kirby et al. 2004 Cell - approximate, not
measured on these worms). c: behaviour effects (FAT-1 - N2, FAT-4 - N2; size-normalised z, mean over days) for the key behaviours,
grouped by hypothesis, from lipid_logic.csv (plot_lipid_logic.py). Writes figures/story.{png,pdf}."""
import os, numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
HERE = os.path.dirname(os.path.abspath(__file__))
plt.style.use("/home/serhat/projects/tierpsy-tracker-1.5/tools/nature.mplstyle")
C1, C4, CN = "#0072B2", "#D55E00", "#000000"
fig = plt.figure(figsize=(7.2, 4.4), constrained_layout=True); gs = fig.add_gridspec(2, 2, width_ratios=[1.15, 1], height_ratios=[1, 1])

# ---- a: pathway
ax = fig.add_subplot(gs[0, 0]); ax.set_xlim(0, 10); ax.set_ylim(0, 5.2); ax.axis("off")
def box(x, y, t, c="#FFFFFF"):
    ax.add_patch(FancyBboxPatch((x - 0.72, y - 0.3), 1.44, 0.6, boxstyle="round,pad=0.02,rounding_size=0.1", fc=c, ec="0.3", lw=0.7))
    ax.text(x, y, t, ha="center", va="center", fontsize=5.4)
def arrow(x0, y0, x1, y1, c="0.35"):
    ax.annotate("", (x1, y1), (x0, y0), arrowprops=dict(arrowstyle="-|>", lw=0.8, color=c, shrinkA=0, shrinkB=0))
def cross(x, y, c):
    ax.plot([x - 0.13, x + 0.13], [y - 0.13, y + 0.13], color=c, lw=1.6); ax.plot([x - 0.13, x + 0.13], [y + 0.13, y - 0.13], color=c, lw=1.6)
X = [1.0, 3.6, 6.2, 8.8]; yn, y3 = 3.7, 1.25; w = 0.74
for x, t in zip(X, ["LA\n18:2 n-6", "GLA\n18:3 n-6", "DGLA\n20:3 n-6", "ARA\n20:4 n-6"]): box(x, yn, t, "#F4E3D7" if "ARA" in t else "#FFFFFF")
for x, t in zip(X, ["ALA\n18:3 n-3", "SDA\n18:4 n-3", "ETA\n20:4 n-3", "EPA\n20:5 n-3"]): box(x, y3, t, "#E3D7EC" if "EPA" in t else "#FFFFFF")
for k, lab in enumerate(["FAT-3 (Δ6)", "ELO-1", "FAT-4 (Δ5)"]):
    c = C4 if "FAT-4" in lab else "0.35"
    for yy, dy in ((yn, 0.42), (y3, -0.5)):
        arrow(X[k] + w, yy, X[k + 1] - w, yy, c); ax.text((X[k] + X[k + 1]) / 2, yy + dy, lab, ha="center", fontsize=4.8, color=c, fontweight="bold" if c == C4 else "normal")
        if "FAT-4" in lab: cross((X[k] + X[k + 1]) / 2, yy, C4)
for x in X:
    arrow(x, yn - 0.3, x, y3 + 0.3, C1); ax.text(x + 0.12, (yn + y3) / 2 + 0.05, "FAT-1\n(ω-3)", fontsize=4.6, color=C1, va="center"); cross(x, (yn + y3) / 2 - 0.35, C1)
ax.text(5.0, 4.95, "C. elegans PUFA synthesis (LA made from oleic acid by FAT-2, Δ12)", ha="center", fontsize=5.8)
ax.text(5.0, 0.2, "×  step missing in fat-1 (blue) or fat-4 (orange)", ha="center", fontsize=5.2, color="0.25")
ax.text(-0.05, 5.0, "a", fontweight="bold", fontsize=8)

# ---- b: composition
ax = fig.add_subplot(gs[1, 0]); ax.axis("off"); ax.set_xlim(0, 10); ax.set_ylim(0, 5)
FA = ["LA", "ALA", "DGLA", "ARA", "ETA", "EPA"]
comp = {"N2": ["+", "+", "+", "+", "+", "+++"], "fat-1": ["↑", "0", "↑", "↑↑↑", "0", "0"], "fat-4": ["+", "+", "↑↑", "0", "↑↑", "0"]}
for j, fa in enumerate(FA): ax.text(2.6 + j * 1.2, 4.2, fa, ha="center", fontsize=6, fontweight="bold", color="#7B3294" if fa == "EPA" else (C4 if fa == "ARA" else "k"))
for i, (s, vals) in enumerate(comp.items()):
    y = 3.3 - i * 0.95; col = {"N2": CN, "fat-1": C1, "fat-4": C4}[s]
    ax.text(0.9, y, s, fontsize=6.5, color=col, fontweight="bold", va="center", style="italic" if s != "N2" else "normal")
    for j, v in enumerate(vals):
        fc = "#F2F2F2" if v == "0" else ("#FBE9DF" if "↑" in v else "#FFFFFF")
        ax.add_patch(FancyBboxPatch((2.6 + j * 1.2 - 0.5, y - 0.33), 1.0, 0.66, boxstyle="round,pad=0.01,rounding_size=0.08", fc=fc, ec="0.75", lw=0.5))
        ax.text(2.6 + j * 1.2, y, "absent" if v == "0" else v, ha="center", va="center", fontsize=5.6 if v != "0" else 4.8, color="0.45" if v == "0" else "k")
ax.text(0.2, 0.25, "+ present, +++ major C20 PUFA, ↑ increased, absent = not made. Approximate, from Watts & Browse 2002 (PNAS)\nand Kahn-Kirby et al. 2004 (Cell); not measured on these worms (GC-MS would confirm, per day).", fontsize=4.6, color="0.35")
ax.text(-0.05, 4.9, "b", fontweight="bold", fontsize=8)

# ---- c: behaviour evidence (bar = mean over days; dots = each day, light = early, dark = late)
import glob as _g, re as _re
ax = fig.add_subplot(gs[:, 1]); Z = pd.read_csv(f"{HERE}/lipid_logic.csv", index_col=0)
DS = {int(_re.search(r"d(\d+)_group", p_).group(1)): pd.read_csv(p_, index_col=0) for p_ in _g.glob(f"{HERE}/d0*_group_stats_norm.csv")}
DAYS = sorted(DS); shade = lambda k, c: matplotlib.colors.to_rgba(c, 0.25 + 0.75 * k / max(len(DAYS) - 1, 1))
G = [("Shared: both lack EPA (n-3)", "#7B3294", [("motion_mode_forward_fraction", "Time forward"), ("motion_mode_paused_fraction", "Time paused"), ("curvature_midbody_w_forward_abs_50th", "Body bend")]),
     ("Opposite: follows ARA (fat-4 none < N2 < fat-1 more)", "#009E73", [("speed_w_forward_90th", "Forward speed"), ("speed_head_tip_w_forward_50th", "Head speed")]),
     ("fat-4 only: ARA / Δ5-product loss", C4, [("angular_velocity_head_tip_abs_50th", "Head turning"), ("motion_mode_paused_frequency", "Pause frequency"),
                                                 ("motion_mode_backward_frequency", "Reversal frequency"), ("curvature_std_midbody_abs_50th", "Bend variability")])]
y = 0; ticks, labs = [], []
for title, col, feats in G:
    ax.text(-2.55, y + 0.15, title, fontsize=5.8, color=col, fontweight="bold", zorder=5, bbox=dict(fc="white", ec="none", pad=0.6)); y -= 0.55
    for f, lab in feats:
        if f not in Z.index: continue
        a, b = Z.loc[f, "fat1_minus_N2"], Z.loc[f, "fat4_minus_N2"]
        ax.barh(y + 0.17, a, height=0.3, color=C1, alpha=0.35); ax.barh(y - 0.17, b, height=0.3, color=C4, alpha=0.35)
        for k, d_ in enumerate(DAYS):
            for off, st_, c_ in ((0.17, "FAT-1", C1), (-0.17, "FAT-4", C4)):
                if f in DS[d_].index:
                    v_ = DS[d_].loc[f, f"dz_{st_}"]; sig = DS[d_].loc[f, f"q_{st_}"] < 0.05
                    ax.scatter(v_, y + off + (k - (len(DAYS) - 1) / 2) * 0.03, s=7 if sig else 4, color=shade(k, c_), edgecolor="k" if sig else "none", lw=0.3, zorder=3)
        ticks.append(y); labs.append(f"{lab}\n[{f}]"); y -= 0.95
    y -= 0.2
ax.axvline(0, color="0.4", lw=0.6); ax.set_yticks(ticks); ax.set_yticklabels(labs, fontsize=4.8); ax.set_xlim(-2.6, 2.6)
ax.set_xlabel("difference from N2 (z, size-normalised)"); ax.spines[["top", "right", "left"]].set_visible(False); ax.tick_params(axis="y", length=0)
ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=C1, alpha=0.35, label="fat-1 − N2, mean over days"), plt.Rectangle((0, 0), 1, 1, color=C4, alpha=0.35, label="fat-4 − N2, mean over days"),
                   plt.Line2D([], [], ls="", marker="o", color="0.6", ms=3, label=f"one dot per day (D{DAYS[0]} light → D{DAYS[-1]} dark)"),
                   plt.Line2D([], [], ls="", marker="o", color="0.6", mec="k", ms=3.5, label="outlined: q<0.05 that day")], frameon=False, fontsize=5, loc="lower right")
ax.text(-0.02, 1.02, "c", transform=ax.transAxes, fontweight="bold", fontsize=8)
ax.text(0.0, -0.09, "Hypotheses from mutants; test with dietary EPA / ARA rescue.", transform=ax.transAxes, fontsize=5, color="0.35")
fig.savefig(f"{HERE}/figures/story.png", dpi=300); fig.savefig(f"{HERE}/figures/story.pdf"); print("ok")
