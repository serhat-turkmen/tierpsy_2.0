#!/usr/bin/env python3
"""Key behaviours over age, smooth line graphs (env `tierpsy`):  python plot_key_lines.py
12 curated features with plain names [Tierpsy parameter]. Size-normalised plate summaries (tierpsy256_<day>_norm: speeds in body
lengths/s, curvature x body length); body length from worms_by_day.csv (plate median of worm lengths). Curve = shape-preserving
(PCHIP) interpolation through the daily strain means, band = mean +- SEM over the 3 plates, points = daily means. Asterisk above a
day = that strain differs from N2 that day (q < 0.05, d0x_group_stats_norm.csv), in the strain's colour.
Writes figures/key_lines.{png,pdf} and key_lines_values.csv."""
import glob, os, re, numpy as np, pandas as pd
from scipy.interpolate import PchipInterpolator
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__))
FEATS = [("length", "Body length (µm)", "plate median worm length"),
         ("speed_w_forward_90th", "Forward speed (body lengths s$^{-1}$)", "speed_w_forward_90th"),
         ("speed_head_tip_w_forward_50th", "Head speed, forward (body lengths s$^{-1}$)", "speed_head_tip_w_forward_50th"),
         ("motion_mode_forward_fraction", "Time moving forward (fraction)", "motion_mode_forward_fraction"),
         ("motion_mode_paused_fraction", "Time paused (fraction)", "motion_mode_paused_fraction"),
         ("motion_mode_paused_frequency", "Pause frequency (s$^{-1}$)", "motion_mode_paused_frequency"),
         ("motion_mode_backward_frequency", "Reversal frequency (s$^{-1}$)", "motion_mode_backward_frequency"),
         ("angular_velocity_head_tip_abs_50th", "Head turning speed (rad s$^{-1}$)", "angular_velocity_head_tip_abs_50th"),
         ("curvature_head_w_forward_abs_50th", "Head bend (curvature × L)", "curvature_head_w_forward_abs_50th"),
         ("curvature_midbody_w_forward_abs_50th", "Body bend (curvature × L)", "curvature_midbody_w_forward_abs_50th"),
         ("curvature_std_midbody_abs_50th", "Bend variability (s.d. × L)", "curvature_std_midbody_abs_50th"),
         ("path_transit_time_body_norm_95th", "Dwelling time (s, body-length grid)", "path_transit_time_body_norm_95th")]

def read(p):
    t = open(p).read().split("\n"); i = [k for k, x in enumerate(t) if x.startswith("file_id")][0]; return pd.read_csv(p, skiprows=i)
parts = []
for d in sorted(glob.glob(f"{HERE}/tierpsy256_d0*_norm/")):
    fs = glob.glob(f"{d}features_summary*.csv")
    if not fs: continue
    F, N = read(fs[0]), read(fs[0].replace("features_summary", "filenames_summary"))
    F["name"] = F.file_id.map(dict(zip(N.file_id, N.filename.map(os.path.basename)))); parts.append(F)
F = pd.concat(parts, ignore_index=True)
F = pd.concat([F, F.name.str.extract(r"_(?P<strain>N2|FAT-1|FAT-4)_D(?P<age>\d+)_(?P<plate>r\d|exp\d+)")], axis=1).dropna(subset=["strain"])
F = F[F.plate != "exp12500"]; F["age"] = F.age.astype(int)
W = pd.read_csv(f"{HERE}/worms_by_day.csv")
L = W.groupby(["age", "strain", "plate"]).length_um.median().rename("length").reset_index()
F = F.merge(L, on=["age", "strain", "plate"], how="left")
stats = {int(re.search(r"d(\d+)_", p).group(1)): pd.read_csv(p, index_col=0) for p in glob.glob(f"{HERE}/d0*_group_stats_norm.csv")}

plt.style.use("/home/serhat/projects/tierpsy-tracker-1.5/tools/nature.mplstyle")
STR = ["N2", "FAT-1", "FAT-4"]; COL = {"N2": "#000000", "FAT-1": "#0072B2", "FAT-4": "#D55E00"}; MRK = {"N2": "o", "FAT-1": "s", "FAT-4": "^"}
ages = sorted(F.age.unique()); xs = np.linspace(min(ages), max(ages), 200)
fig, axs = plt.subplots(4, 3, figsize=(7.2, 8.4), constrained_layout=True); out = []
for n, (ax, (col, lab, par)) in enumerate(zip(axs.flat, FEATS)):
    top = -np.inf
    for s in STR:
        g = F[F.strain == s].groupby("age")[col]; mu, se = g.mean(), g.sem()
        a = np.array(mu.index); ok = np.isfinite(mu.values)
        if ok.sum() >= 2:
            f = PchipInterpolator(a[ok], mu.values[ok]); fl = PchipInterpolator(a[ok], (mu - se.fillna(0)).values[ok]); fh = PchipInterpolator(a[ok], (mu + se.fillna(0)).values[ok])
            xx = xs[(xs >= a[ok].min()) & (xs <= a[ok].max())]
            ax.fill_between(xx, fl(xx), fh(xx), color=COL[s], alpha=0.15, lw=0); ax.plot(xx, f(xx), color=COL[s], lw=1.0)
        ax.scatter(a, mu.values, s=10, marker=MRK[s], color=COL[s], zorder=3, edgecolor="white", linewidth=0.4)
        top = max(top, np.nanmax((mu + se.fillna(0)).values))
        out += [dict(feature=lab, parameter=par, strain=s, age=int(k), mean=v, sem=se.get(k)) for k, v in mu.items()]
    lo, hi = ax.get_ylim(); rngy = hi - lo
    for a in ages:                                                   # significance vs N2 that day (normalised stats)
        for j, s in enumerate(("FAT-1", "FAT-4")):
            S_ = stats.get(a)
            if S_ is not None and col in S_.index and S_.loc[col, f"q_{s}"] < 0.05:
                ax.text(a, hi + (0.02 + 0.07 * j) * rngy, "*", color=COL[s], ha="center", va="bottom", fontsize=8, fontweight="bold")
    ax.set_ylim(lo, hi + 0.16 * rngy)
    ax.set_xticks(ages); ax.set_xticklabels([f"D{a}" for a in ages]); ax.spines[["top", "right"]].set_visible(False)
    ax.set_ylabel(lab, fontsize=6.5); ax.set_title(f"[{par}]", fontsize=5, color="0.35", loc="left")
    ax.text(-0.27, 1.06, "abcdefghijkl"[n], transform=ax.transAxes, fontweight="bold", fontsize=8)
h = [plt.Line2D([], [], color=COL[s], marker=MRK[s], lw=1, ms=3.5, label=s) for s in STR]
fig.legend(handles=h + [plt.Line2D([], [], ls="", marker="$*$", color="0.3", ms=6, label="differs from N2 that day (q<0.05), strain colour")],
           loc="outside lower center", ncol=4, frameon=False, fontsize=6.5)
fig.savefig(f"{HERE}/figures/key_lines.png", dpi=300); fig.savefig(f"{HERE}/figures/key_lines.pdf")
pd.DataFrame(out).to_csv(f"{HERE}/key_lines_values.csv", index=False); print("days", ages)
