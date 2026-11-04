#!/usr/bin/env python3
"""Preliminary-data figure for the NSC Exploratory Fund request (env `tierpsy`):  python prelim_figure.py
a: genotype x PUFA logic (literature; Watts & Browse 2002, Kahn-Kirby et al. 2004). b: forward speed (body lengths/s) and time paused,
D1-D9 (size-normalised plate summaries; mean +- SEM over 3 plates, * q<0.05 vs N2). c: difference from N2 per key behaviour
(z, size-normalised; bar = mean over days, dots = days), grouped by hypothesis. d: tracking validation, video live-adult count vs
hand count at the D2 plate change. Writes prelim_figure.{png,pdf} next to this script."""
import glob, os, re, numpy as np, pandas as pd
from scipy import stats
from scipy.interpolate import PchipInterpolator
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); FA = os.path.join(HERE, "..", "..", "fat_aging")
COL = {"N2": "#000000", "FAT-1": "#0072B2", "FAT-4": "#D55E00"}; MRK = {"N2": "o", "FAT-1": "s", "FAT-4": "^"}
plt.style.use(os.path.expanduser("~/projects/tierpsy-tracker-1.5/tools/nature.mplstyle"))

def read(p):
    t = open(p).read().split("\n"); i = [k for k, x in enumerate(t) if x.startswith("file_id")][0]; return pd.read_csv(p, skiprows=i)
parts = []
for d in sorted(glob.glob(f"{FA}/tierpsy256_d0*_norm/")):
    fs = glob.glob(f"{d}features_summary*.csv"); F, N = read(fs[0]), read(fs[0].replace("features_summary", "filenames_summary"))
    F["name"] = F.file_id.map(dict(zip(N.file_id, N.filename.map(os.path.basename)))); parts.append(F)
F = pd.concat(parts); F = pd.concat([F, F.name.str.extract(r"_(?P<strain>N2|FAT-1|FAT-4)_D(?P<age>\d+)_(?P<plate>r\d)")], axis=1).dropna(subset=["strain"])
F["age"] = F.age.astype(int); ages = sorted(F.age.unique())
DS = {int(re.search(r"d(\d+)_group", p).group(1)): pd.read_csv(p, index_col=0) for p in glob.glob(f"{FA}/d0*_group_stats_norm.csv")}

fig = plt.figure(figsize=(7.2, 4.6), constrained_layout=True)
gs = fig.add_gridspec(2, 3, width_ratios=[0.8, 1, 1], height_ratios=[1, 1.15])

# a: logic matrix
ax = fig.add_subplot(gs[0, 0]); ax.axis("off"); ax.set_xlim(0, 3.2); ax.set_ylim(0, 4.2)
ax.text(1.55, 3.95, "ARA (n-6)     EPA (n-3)", ha="center", fontsize=6.3, fontweight="bold")
for i, (s, ara, epa) in enumerate([("N2", "+", "+"), ("fat-1", "↑↑", "–"), ("fat-4", "–", "–")]):
    y = 3.1 - i * 1.05; c = COL[{"N2": "N2", "fat-1": "FAT-1", "fat-4": "FAT-4"}[s]]
    ax.text(0.05, y, s, color=c, fontsize=7, fontweight="bold", style="italic" if s != "N2" else "normal", va="center")
    for x, v in ((1.25, ara), (2.3, epa)):
        ax.add_patch(plt.Rectangle((x - 0.35, y - 0.32), 0.7, 0.64, fc="#F2F2F2" if v == "–" else "#FBE9DF" if "↑" in v else "white", ec="0.7", lw=0.5))
        ax.text(x, y, v, ha="center", va="center", fontsize=8 if v != "–" else 9, color="0.4" if v == "–" else "k")
ax.text(0.05, 0.1, "fat-1: ω-3 desaturase (no n-3, extra ARA)\nfat-4: Δ5 desaturase (no ARA, no EPA)", fontsize=4.9, color="0.35")
ax.text(-0.05, 4.15, "a", fontweight="bold", fontsize=8)

# b: two key behaviours
xs = np.linspace(min(ages), max(ages), 150)
for k, (f, lab) in enumerate((("speed_w_forward_90th", "Forward speed (body lengths s$^{-1}$)"), ("motion_mode_paused_fraction", "Time paused (fraction)"))):
    ax = fig.add_subplot(gs[0, 1 + k])
    for s in COL:
        g = F[F.strain == s].groupby("age")[f]; mu, se = g.mean(), g.sem(); x_ = mu.index.values
        P, L, H = (PchipInterpolator(x_, v) for v in (mu.values, (mu - se).values, (mu + se).values))
        ax.fill_between(xs, L(xs), H(xs), color=COL[s], alpha=0.15, lw=0); ax.plot(xs, P(xs), color=COL[s], lw=1); ax.scatter(x_, mu, s=8, marker=MRK[s], color=COL[s], zorder=3)
    lo, hi = ax.get_ylim(); r = hi - lo
    for j, s in enumerate(("FAT-1", "FAT-4")):
        for a in ages:
            if DS[a].loc[f, f"q_{s}"] < 0.05: ax.text(a, hi + (0.02 + 0.08 * j) * r, "*", color=COL[s], ha="center", fontsize=7)
    ax.set_ylim(lo, hi + 0.18 * r); ax.set_xticks(ages); ax.set_xticklabels([f"D{a}" for a in ages], fontsize=5.5); ax.set_ylabel(lab, fontsize=6.3)
    ax.spines[["top", "right"]].set_visible(False)
    if k == 0:
        ax.text(-0.25, 1.04, "b", transform=ax.transAxes, fontweight="bold", fontsize=8)
        ax.legend(handles=[plt.Line2D([], [], color=COL[s], marker=MRK[s], ms=3, lw=1, label=s) for s in COL], frameon=False, fontsize=5.5, loc="lower left")

# c: hypotheses, bars + daily dots
ax = fig.add_subplot(gs[1, 0:2])
G = [("both lack EPA", "#7B3294", [("motion_mode_forward_fraction", "Time forward"), ("motion_mode_paused_fraction", "Time paused"), ("curvature_midbody_w_forward_abs_50th", "Body bend")]),
     ("ARA dose", "#009E73", [("speed_w_forward_90th", "Forward speed")]),
     ("fat-4 only (ARA)", COL["FAT-4"], [("angular_velocity_head_tip_abs_50th", "Head turning"), ("motion_mode_paused_frequency", "Pause frequency"), ("path_transit_time_body_norm_95th", "Dwelling")])]
x = 0; ticks, labs = [], []
for title, gc, feats in G:
    x0 = x
    for f, lab in feats:
        for off, s in ((-0.18, "FAT-1"), (0.18, "FAT-4")):
            v = np.array([DS[a].loc[f, f"dz_{s}"] for a in ages]); q = np.array([DS[a].loc[f, f"q_{s}"] for a in ages])
            ax.bar(x + off, v.mean(), width=0.34, color=COL[s], alpha=0.35)
            ax.scatter(x + off + np.linspace(-0.1, 0.1, len(v)), v, s=5, color=COL[s], edgecolor=["k" if qq < 0.05 else "none" for qq in q], lw=0.3, zorder=3)
        ticks.append(x); labs.append(lab); x += 1
    ax.text((x0 + x - 1) / 2, 2.55, title, ha="center", fontsize=6, color=gc, fontweight="bold"); ax.axvspan(x0 - 0.5, x - 0.5, color=gc, alpha=0.05, lw=0)
    x += 0.4
ax.axhline(0, color="0.4", lw=0.6); ax.set_xticks(ticks); ax.set_xticklabels(labs, fontsize=5.8, rotation=25, ha="right"); ax.set_ylim(-3.2, 2.9)
ax.set_ylabel("difference from N2 (z)", fontsize=6.3); ax.spines[["top", "right"]].set_visible(False)
ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=COL["FAT-1"], alpha=0.35, label="fat-1 − N2"), plt.Rectangle((0, 0), 1, 1, color=COL["FAT-4"], alpha=0.35, label="fat-4 − N2"),
                   plt.Line2D([], [], ls="", marker="o", color="0.6", ms=2.5, label="dots: D1–D9 (outlined q<0.05)")], frameon=False, fontsize=5.3, loc="lower left", ncol=3)
ax.text(-0.07, 1.02, "c", transform=ax.transAxes, fontweight="bold", fontsize=8)

# d: validation
ax = fig.add_subplot(gs[1, 2]); mc = pd.read_csv(f"{FA}/manual_vs_video_counts.csv")
h, v = mc["hand 11 Oct (D2)"], mc["video D2 live_p95"]; r = stats.pearsonr(h, v)[0]
for s in COL:
    m = mc.strain == s; ax.scatter(h[m], v[m], s=14, marker=MRK[s], color=COL[s], zorder=3)
lo, hi = min(h.min(), v.min()) - 2, max(h.max(), v.max()) + 2; ax.plot([lo, hi], [lo, hi], color="0.6", lw=0.6, ls="--")
ax.set_xlim(lo, hi); ax.set_ylim(lo, hi); ax.set_aspect("equal"); ax.set_xlabel("hand count (worms/plate)", fontsize=6.3); ax.set_ylabel("video count (Tierpsy 2.0)", fontsize=6.3)
ax.text(0.05, 0.92, f"r = {r:.2f}, mean diff {np.mean(v - h):+.1f}", transform=ax.transAxes, fontsize=5.8); ax.spines[["top", "right"]].set_visible(False)
ax.text(-0.3, 1.02, "d", transform=ax.transAxes, fontweight="bold", fontsize=8)
fig.savefig(f"{HERE}/prelim_figure.png", dpi=300); fig.savefig(f"{HERE}/prelim_figure.pdf"); print("ok r", round(r, 2))
