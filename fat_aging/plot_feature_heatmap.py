#!/usr/bin/env python3
"""Heatmap of the Tierpsy 256 features for N2 / FAT-1 / FAT-4 across age (D01...).

Panel A: z-score of each feature (across all videos) averaged per strain x day.
Panel B: strain minus N2 within the same day (z units) -> what FAT-1/FAT-4 change relative to wild type.
Rows are grouped by feature family (domains as in tierpsy-tracker-1.5/tools/fig_zscore_domains.py, from tierpsytools
feature_groups.csv) and hierarchically clustered (correlation distance, average linkage) within each family.
Run with the `tierpsy` env. Adults only (see feature_summary_256.py). D07 exp12500 (non-standard exposure) is excluded.
"""
import glob, os, re
import numpy as np, pandas as pd
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from scipy.cluster.hierarchy import linkage, leaves_list
from scipy.spatial.distance import pdist

HERE = os.path.dirname(os.path.abspath(__file__))
plt.style.use(os.path.expanduser("~/projects/tierpsy-tracker-1.5/tools/nature.mplstyle"))
def read(p):
    t = open(p).read().split("\n")
    i = [k for k, x in enumerate(t) if x.startswith("file_id")][0]
    return pd.read_csv(p, skiprows=i)


parts = []
for sub in sorted(glob.glob(f"{HERE}/tierpsy256/*/")):
    fs = glob.glob(f"{sub}features_summary_tierpsy_256_*.csv")[0]
    Fi, Ni = read(fs), read(fs.replace("features_summary", "filenames_summary"))
    Fi["name"] = Fi.file_id.map(dict(zip(Ni.file_id, Ni.filename.map(os.path.basename))))
    parts.append(Fi)
F = pd.concat(parts, ignore_index=True)
m = F.name.str.extract(r"_(?P<cam>TL|TM|BL|BM|BR)_(?P<strain>N2|FAT-1|FAT-4)_D(?P<age>\d+)_(?P<rnd>r\d|exp\d+)")
F = pd.concat([F, m], axis=1).dropna(subset=["strain"])
F["age"] = F.age.astype(int)
F = F[F.rnd != "exp12500"]          # non-standard exposure test excluded; D07 exp9000 kept as a standard-exposure repeat
feat = [c for c in F.columns if c not in ("file_id", "name", "cam", "strain", "age", "rnd")]
X = F[feat].astype(float)
X = X.loc[:, X.isna().mean() < 0.2]                      # drop features missing in >20% videos
X = X.fillna(X.median())
X = X.loc[:, X.std() > 0]
Z = (X - X.mean()) / X.std()
Z[["strain", "age"]] = F[["strain", "age"]]
G = Z.groupby(["age", "strain"]).mean()
order = [(a, s) for a in sorted(F.age.unique()) for s in ("N2", "FAT-1", "FAT-4")]
G = G.loc[[o for o in order if o in G.index]]
D = pd.DataFrame({(a, s): G.loc[(a, s)] - G.loc[(a, "N2")] for a, s in G.index if s != "N2"}).T
D.index = pd.MultiIndex.from_tuples(D.index)

DOMAIN_MAP = {
    'curvature_abs': 'curvature', 'd_curvature_abs': 'curvature', 'path_curvature_abs': 'curvature', 'd_path_curvature_abs': 'curvature',
    'width': 'morphology', 'd_width': 'morphology', 'length': 'morphology', 'd_length': 'morphology', 'minor_axis': 'morphology',
    'd_minor_axis': 'morphology', 'd_major_axis': 'morphology', 'quirkiness': 'morphology', 'd_quirkiness': 'morphology', 'd_area': 'morphology',
    'angular_velocity_abs': 'angular velocity', 'd_angular_velocity_abs': 'angular velocity', 'angular_velocity_head_tip_abs': 'angular velocity',
    'd_angular_velocity_head_tip_abs': 'angular velocity', 'relative_to_angular_velocity_head_tip_abs': 'angular velocity',
    'd_relative_to_angular_velocity_head_tip_abs': 'angular velocity', 'd_relative_to_angular_velocity_abs': 'angular velocity',
    'relative_to_radial_velocity_head_tip': 'radial velocity', 'd_relative_to_radial_velocity': 'radial velocity',
    'relative_to_radial_velocity': 'radial velocity', 'd_relative_to_radial_velocity_head_tip': 'radial velocity',
    'speed': 'speed', 'd_speed': 'speed', 'speed_head_tip': 'speed', 'd_speed_head_tip': 'speed',
    'path_transit_time': 'path', 'path_coverage': 'path',
    'motion_mode_frequency': 'motion mode / turn', 'motion_mode_fraction': 'motion mode / turn',
    'motion_mode_duration': 'motion mode / turn', 'turn_duration': 'motion mode / turn',
}
DOMAINS = ['morphology', 'curvature', 'speed', 'angular velocity', 'radial velocity', 'path', 'motion mode / turn', 'other']
PAL = ["#E69F00", "#56B4E9", "#009E73", "#F0E442", "#0072B2", "#D55E00", "#CC79A7", "#999999"]   # Wong
groups = pd.read_csv(os.path.expanduser("~/tierpsy-tools-python/tierpsytools/extras/feature_groups.csv"), index_col=0)
dom = {f: DOMAIN_MAP.get(groups.loc[f, "group_label"], "other") if f in groups.index else "other" for f in G.columns}


def short(s):
    return (s.replace("relative_to_", "rel.").replace("_abs", "").replace("motion_mode_", "mm.").replace("curvature", "curv")
             .replace("_velocity", ".vel").replace("_norm", "n").replace("angular", "ang").replace("radial", "rad"))


feats, bounds = [], []
for d in DOMAINS:
    fl = [f for f in G.columns if dom[f] == d]
    if not fl:
        continue
    if len(fl) > 2:
        fl = [fl[i] for i in leaves_list(linkage(pdist(G[fl].T.values, "correlation"), "average"))]
    feats += fl
    bounds.append((d, len(feats) - len(fl), len(feats)))
A, B = G[feats].T, D[feats].T
cols = [f"D{a:02d} {s}" for a, s in G.index]
colsB = [f"D{a:02d} {s}" for a, s in D.index]
n = len(feats)

fig = plt.figure(figsize=(9, 0.115 * n + 2))
gs = fig.add_gridspec(1, 3, width_ratios=[0.25, len(cols), len(colsB)], wspace=0.04)
axf, a0, a1 = (fig.add_subplot(g) for g in gs)
for k, (d, i0, i1) in enumerate(bounds):
    axf.add_patch(plt.Rectangle((0, i0), 1, i1 - i0, color=PAL[DOMAINS.index(d)], lw=0))
    axf.text(-0.15, (i0 + i1) / 2, f"{d} ({i1 - i0})", ha="right", va="center", fontsize=6.5, rotation=0)
axf.set_xlim(0, 1); axf.set_ylim(n, 0); axf.axis("off")
for a_, M, c, lab, lim in ((a0, A, cols, "z-score (all videos)", 2.0), (a1, B, colsB, "strain - N2, same day (z)", 1.5)):
    im = a_.imshow(M.values, aspect="auto", cmap="RdBu_r", vmin=-lim, vmax=lim, interpolation="nearest")
    a_.set_xticks(range(len(c))); a_.set_xticklabels(c, rotation=90, fontsize=6)
    a_.set_title(lab, fontsize=8)
    for _, i0, _ in bounds[1:]:
        a_.axhline(i0 - 0.5, color="k", lw=0.5)
    cb = fig.colorbar(im, ax=a_, fraction=0.03, pad=0.02, shrink=0.15, location="top"); cb.ax.tick_params(labelsize=5)
a0.set_yticks(range(n)); a0.set_yticklabels([short(f) for f in feats], fontsize=3.6)
a1.set_yticks([])
fig.savefig(f"{HERE}/figures/feature_heatmap_256.png", dpi=170, bbox_inches="tight")
fig.savefig(f"{HERE}/figures/feature_heatmap_256.pdf", bbox_inches="tight")
pd.concat([G[feats].T, pd.Series({f: dom[f] for f in feats}, name="family")], axis=1).to_csv(f"{HERE}/feature_heatmap_256_zmeans.csv")
print(n, "features,", len(F), "videos;", {d: i1 - i0 for d, i0, i1 in bounds})
