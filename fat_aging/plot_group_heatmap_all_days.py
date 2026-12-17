#!/usr/bin/env python3
"""ONE combined figure of the per-day group heatmaps (env `tierpsy`):  TAG=norm python plot_group_heatmap_all_days.py   (TAG=nobg_clean -> raw set)
Rows = features in the fixed order of d01_group_stats.py (grouped by family, clustered once on all days). Columns = days.
Left : strain mean z (over that day's plates) for N2 / FAT-1 / FAT-4 on each day.
Right: strain - N2 (z) for FAT-1 / FAT-4 on each day; faded = q >= 0.05, stars = q (BH-FDR within a day). Reads dXX_group_stats[_norm].csv (run d01_group_stats.py per day first).
Writes figures/group_heatmap_all_days[_norm].{png,pdf}."""
import glob, os
import numpy as np, pandas as pd
import matplotlib as mpl; mpl.use("Agg"); import matplotlib.pyplot as plt
from scipy.cluster.hierarchy import linkage, leaves_list
from scipy.spatial.distance import pdist
HERE = os.path.dirname(os.path.abspath(__file__)); TAG = os.environ.get("TAG", "norm"); SUF = "" if TAG == "nobg_clean" else f"_{TAG}"
paths = sorted(glob.glob(f"{HERE}/d0*_group_stats{SUF}.csv")); days = [os.path.basename(p)[:3] for p in paths]
St = {d: pd.read_csv(p, index_col=0) for d, p in zip(days, paths)}; feat = list(St[days[0]].index)
assert all(set(s.index) == set(feat) for s in St.values()), "feature sets differ between days"; St = {d: s.loc[feat] for d, s in St.items()}   # same features every day; files list them in different column orders
groups = pd.read_csv(os.path.expanduser("~/tierpsy-tools-python/tierpsytools/extras/feature_groups.csv"), index_col=0)
src = open(f"{HERE}/plot_feature_heatmap.py").read(); ns = {}; exec(src[src.index("DOMAIN_MAP = {"):src.index("DOMAINS = [")], ns)
DOMAINS = ['morphology', 'curvature', 'speed', 'angular velocity', 'radial velocity', 'path', 'motion mode / turn', 'other']
PAL = ["#E69F00", "#56B4E9", "#009E73", "#F0E442", "#0072B2", "#D55E00", "#CC79A7", "#999999"]
dom = {f: ns["DOMAIN_MAP"].get(groups.loc[f.replace("_norm", ""), "group_label"], "other") if f.replace("_norm", "") in groups.index else "other" for f in feat}
Zref = pd.concat([St[d][["z_N2", "z_FAT-1", "z_FAT-4"]].set_axis([f"{d}_{c}" for c in ("z_N2", "z_FAT-1", "z_FAT-4")], axis=1) for d in days], axis=1).reindex(feat).fillna(0.0)
order, bounds = [], []
for d in DOMAINS:       # same rule as d01_group_stats.py, so rows match the per-day figures
    fl = sorted(f for f in feat if dom[f] == d)   # same rule as d01_group_stats.py
    if not fl: continue
    if len(fl) > 2: fl = [fl[i] for i in leaves_list(linkage(pdist(Zref.loc[fl].values, "euclidean"), "average"))]
    order += fl; bounds.append((d, len(order) - len(fl), len(order)))
n = len(order)
def build(cols):   # cols: list of (day, column); blank column between days
    M, labs, pos, last = [], [], [], None
    for d, c in cols:
        if last is not None and d != last: M.append(np.full(n, np.nan)); labs.append("")
        M.append(St[d].loc[order, c].values); labs.append(c); pos.append((d, len(M) - 1)); last = d
    return np.column_stack(M), labs, pos
lab = {"z_N2": "N2", "z_FAT-1": "FAT-1", "z_FAT-4": "FAT-4", "dz_FAT-1": "FAT-1", "dz_FAT-4": "FAT-4"}
A, la, pa = build([(d, c) for d in days for c in ("z_N2", "z_FAT-1", "z_FAT-4")])
B, lb, pb = build([(d, c) for d in days for c in ("dz_FAT-1", "dz_FAT-4")])
Q = np.full(B.shape, np.nan); j = 0; last = None
for d in days:
    if last is not None: j += 1
    for s in ("FAT-1", "FAT-4"): Q[:, j] = St[d].loc[order, f"q_{s}"].values; j += 1
    last = d
cm = mpl.colormaps["RdBu_r"].copy(); cm.set_bad("white")
plt.style.use(os.path.expanduser("~/projects/tierpsy-tracker-1.5/tools/nature.mplstyle"))
fig = plt.figure(figsize=(15, 0.115 * n + 2.6)); gs = fig.add_gridspec(1, 3, width_ratios=[0.18, 3.0, 2.0], wspace=0.04)
axf, a0, a1 = (fig.add_subplot(g) for g in gs)
for d, i0, i1 in bounds:
    axf.add_patch(plt.Rectangle((0, i0), 1, i1 - i0, color=PAL[DOMAINS.index(d)], lw=0)); axf.text(-0.15, (i0 + i1) / 2, f"{d}\n({i1 - i0})", ha="right", va="center", fontsize=7)
axf.set_xlim(0, 1); axf.set_ylim(n, 0); axf.axis("off")
short = lambda s: (s.replace("relative_to_", "rel.").replace("_abs", "").replace("motion_mode_", "mm.").replace("curvature", "curv").replace("_velocity", ".vel").replace("_norm", "n").replace("angular", "ang").replace("radial", "rad"))
for ax, M, labs, pos, lim, title in ((a0, A, la, pa, 1.5, "Strain mean (z over that day's plates)"), (a1, B, lb, pb, 3.0, "Strain - N2 (z); faded = q >= 0.05, * q<0.05  ** q<0.01  *** q<0.001")):
    im = ax.imshow(M, aspect="auto", cmap=cm, vmin=-lim, vmax=lim, interpolation="nearest")
    ax.set_xticks([k for k, l in enumerate(labs) if l]); ax.set_xticklabels([lab[l] for l in labs if l], rotation=90, fontsize=6)
    for _, i0, _ in bounds[1:]: ax.axhline(i0 - 0.5, color="k", lw=0.5)
    for d in days:
        ks = [k for dd, k in pos if dd == d]; ax.text(np.mean(ks), -3, d.upper(), ha="center", va="bottom", fontsize=8, fontweight="bold")
    ax.set_title(title, fontsize=8, pad=46); fig.colorbar(im, ax=ax, fraction=0.015, pad=0.05, shrink=0.3, location="bottom").ax.tick_params(labelsize=6)
star = lambda q: "***" if q < 0.001 else "**" if q < 0.01 else "*" if q < 0.05 else ""
for jx in range(B.shape[1]):
    for i in range(n):
        q = Q[i, jx]
        if np.isnan(q): continue
        st = star(q)
        if st: a1.text(jx, i, st, ha="center", va="center", fontsize=4, color="k", fontweight="bold")
        else: a1.add_patch(plt.Rectangle((jx - 0.5, i - 0.5), 1, 1, color="white", alpha=0.7, lw=0))
a0.set_yticks(range(n)); a0.set_yticklabels([short(f) for f in order], fontsize=3.6); a1.set_yticks([])
fig.suptitle(f"Fat-aging, all days ({TAG} features, {n}); 3 plates/strain/day, model strain + camera, BH-FDR within day; rows in one fixed order", fontsize=9, y=1.03)
out = f"{HERE}/figures/group_heatmap_all_days{SUF}"; fig.savefig(out + ".png", dpi=170, bbox_inches="tight"); fig.savefig(out + ".pdf", bbox_inches="tight"); print("saved", out, n, "features,", len(days), "days")
