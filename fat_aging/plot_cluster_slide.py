#!/usr/bin/env python3
"""Full-slide figure: behaviour clusters across N2 / fat-1 / fat-4 and age (env `tierpsy`).
A  clustered heatmap, 256 size-normalised Tierpsy features x 24 strain-days (z-score across all 72 videos, mean per strain x day)
   rows hierarchically clustered (correlation distance, average linkage) into K behaviour clusters; strips = cluster + feature family
B  correlation (Pearson over features) between the 24 strain-day profiles
C  mean z of each cluster over age, per strain
Inputs: tierpsy256_d0x_norm summaries. Writes figures/cluster_heatmap_slide.{svg,png,pdf}. 16:9 (16 x 9 in)."""
import glob, os, re
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy.cluster.hierarchy import linkage, leaves_list, fcluster
from scipy.spatial.distance import pdist
HERE = os.path.dirname(os.path.abspath(__file__)); K = int(os.environ.get('K', 6))
plt.style.use("nature")
plt.rcParams.update({"svg.fonttype": "none", "font.size": 11, "axes.labelsize": 12, "xtick.labelsize": 11, "ytick.labelsize": 11, "axes.titlesize": 12.5, "legend.fontsize": 11})
def read(p):
    t = open(p).read().split("\n"); i = [k for k, x in enumerate(t) if x.startswith("file_id")][0]; return pd.read_csv(p, skiprows=i)
parts = []
FEATSET = os.environ.get("FEATSET", "all")      # all = full Tierpsy plate summary (size-dependent features use their per-worm length-normalised twin); 256 = tierpsy_256 norm set
pat = "tierpsy_all_d0*_nobg_clean" if FEATSET == "all" else "tierpsy256_d0*_norm"
for d in sorted(glob.glob(f"{HERE}/{pat}")):
    a = int(re.search(r"_d(\d+)_", d).group(1)); fs = glob.glob(f"{d}/features_summary*.csv")[0]
    F, N = read(fs), read(fs.replace("features_summary", "filenames_summary"))
    F["name"] = F.file_id.map(dict(zip(N.file_id, N.filename.map(os.path.basename)))); F["age"] = a; parts.append(F)
F = pd.concat(parts, ignore_index=True).copy(); F["strain"] = F.name.str.extract(r"_(N2|FAT-1|FAT-4)_D")[0]
F = F[~F.name.str.contains("exp12500")]
X = F.drop(columns=["file_id", "name", "age", "strain"]).astype(float)
if FEATSET == "all":      # prefer the length-normalised twin, keep the plain column when none exists
    cs = list(X.columns); keep = {}
    for c in cs:
        if c.endswith("_norm"): keep[c] = c[:-5]
        elif c + "_norm" not in cs: keep[c] = c
    X = X[list(keep)].rename(columns=keep)
X = X.loc[:, X.isna().mean() < 0.2]; X = X.fillna(X.median()); X = X.loc[:, X.std() > 0]
Z = (X - X.mean()) / X.std(); Z["strain"] = F.strain.values; Z["age"] = F.age.values
G = Z.groupby(["strain", "age"]).mean()
STR = ["N2", "FAT-1", "FAT-4"]; DAYS = sorted(F.age.unique()); order = [(s, a) for s in STR for a in DAYS]; G = G.loc[order]
M = G.T                                                      # features x 24 strain-days
groups = pd.read_csv(os.path.expanduser("~/tierpsy-tools-python/tierpsytools/extras/feature_groups.csv"), index_col=0)
src = open(f"{HERE}/plot_feature_heatmap.py").read(); ns = {}; exec(src[src.index("DOMAIN_MAP = {"):src.index("DOMAINS = [")], ns)
DOMAINS = ['morphology', 'curvature', 'speed', 'angular velocity', 'radial velocity', 'path', 'motion mode / turn', 'other']
PAL = dict(zip(DOMAINS, ["#E69F00", "#56B4E9", "#009E73", "#F0E442", "#0072B2", "#D55E00", "#CC79A7", "#999999"]))
def fam(f):
    t = f.replace("_norm", "")
    if t in groups.index and ns["DOMAIN_MAP"].get(groups.loc[t, "group_label"]): return ns["DOMAIN_MAP"][groups.loc[t, "group_label"]]
    if "radial_velocity" in t: return "radial velocity"
    if "angular_velocity" in t: return "angular velocity"
    if "speed" in t: return "speed"
    if "curvature" in t: return "curvature"
    if t.startswith(("path_", "d_path_")) or "path_coverage" in t or "path_transit" in t: return "path"
    if any(k in t for k in ("motion_mode", "turn", "food")): return "motion mode / turn"
    if any(k in t for k in ("length", "width", "area", "axis", "quirkiness", "eigen")): return "morphology"
    return "other"
dom = pd.Series({f: fam(f) for f in M.index})
# clusters
lk = linkage(M.values, "ward"); cl = fcluster(lk, K, "maxclust"); leaf = leaves_list(lk)
cl_s = pd.Series(cl, index=M.index)
eff = {c: (M.loc[cl_s == c, [x for x in M.columns if x[0] == "FAT-4"]].values.mean() - M.loc[cl_s == c, [x for x in M.columns if x[0] == "N2"]].values.mean()) for c in set(cl)}
corder = sorted(eff, key=lambda c: -eff[c]); rank = {c: i + 1 for i, c in enumerate(corder)}
rows = [f for c in corder for f in M.index[[i for i in leaf if cl[i] == c]]]
M = M.loc[rows]; cln = cl_s.loc[rows].map(rank).values; doms = dom.loc[rows].values; n = len(rows)
bounds = [(c, int(np.where(cln == c)[0][0]), int(np.where(cln == c)[0][-1]) + 1) for c in range(1, K + 1)]
SC = {"N2": "#000000", "FAT-1": "#0072B2", "FAT-4": "#D55E00"}; LAB = {"N2": "N2", "FAT-1": "fat-1", "FAT-4": "fat-4"}

fig = plt.figure(figsize=(16, 9))
fig.text(0.02, 0.955, "Behavior clusters across strains and age", fontsize=24, fontweight="bold", va="center")
fig.text(0.02, 0.915, f"All {n:,} size-normalised Tierpsy features (features missing in >20% of plates dropped), {len(F)} plates, 8 recorded days", fontsize=13, color="0.35", va="center")
# --- A heatmap
axA = fig.add_axes([0.105, 0.115, 0.46, 0.76]); axS = fig.add_axes([0.075, 0.115, 0.012, 0.76]); axD = fig.add_axes([0.090, 0.115, 0.012, 0.76])
im = axA.imshow(M.values, aspect="auto", cmap="RdBu_r", vmin=-2, vmax=2, interpolation="antialiased")
for _, i0, i1 in bounds[1:]: axA.axhline(i0 - 0.5, color="k", lw=0.9)
for k_ in (8, 16): axA.axvline(k_ - 0.5, color="white", lw=3)
axA.set_yticks([]); nd = len(DAYS); axA.set_xticks(range(len(M.columns))); axA.set_xticklabels([str(a) for _, a in M.columns], fontsize=10.5)
axA.set_xlabel("adult day", labelpad=2)
for j, s in enumerate(STR): axA.text(j * nd + (nd - 1) / 2, -0.012 * n, LAB[s], ha="center", va="bottom", fontsize=15, fontweight="bold", color=SC[s], style="italic" if s != "N2" else "normal")
axS.imshow(cln.reshape(-1, 1), aspect="auto", cmap=matplotlib.colors.ListedColormap(["#222222", "#777777"] * K), vmin=0, vmax=2 * K - 1) if False else None
for c, i0, i1 in bounds:
    axS.add_patch(plt.Rectangle((0, i0), 1, i1 - i0, color="#222222" if c % 2 else "#8a8a8a", lw=0)); axS.text(-0.9, (i0 + i1) / 2, f"{c}", ha="right", va="center", fontsize=15, fontweight="bold")
axS.set_xlim(0, 1); axS.set_ylim(n, 0); axS.axis("off")
for i, d in enumerate(doms): axD.add_patch(plt.Rectangle((0, i), 1, 1.02, color=PAL[d], lw=0))
axD.set_xlim(0, 1); axD.set_ylim(n, 0); axD.axis("off")
cax = fig.add_axes([0.105, 0.045, 0.14, 0.012]); cb = fig.colorbar(im, cax=cax, orientation="horizontal"); cb.set_label("z-score (all plates)", fontsize=11, labelpad=2); cb.ax.tick_params(labelsize=10)
h = [plt.Line2D([], [], marker="s", ls="", color=PAL[d], ms=9) for d in DOMAINS if d in set(doms)]; l = [d for d in DOMAINS if d in set(doms)]
fig.legend(h, l, loc="lower left", bbox_to_anchor=(0.26, 0.0), ncol=4, frameon=False, fontsize=10.5, handletextpad=0.1, columnspacing=1.0, title="feature family (strip)", title_fontsize=10.5, alignment="left")
# --- B correlation
R = np.corrcoef(M.values.T)
axB = fig.add_axes([0.655, 0.545, 0.215, 0.33]); imB = axB.imshow(R, cmap="viridis", vmin=np.floor(R.min() * 10) / 10, vmax=1, interpolation="nearest")
for k_ in (8, 16): axB.axvline(k_ - 0.5, color="white", lw=2.5); axB.axhline(k_ - 0.5, color="white", lw=2.5)
axB.set_xticks([nd / 2 - 0.5 + j * nd for j in range(3)]); axB.set_xticklabels([LAB[s] for s in STR], fontsize=12, fontweight="bold"); axB.set_yticks([nd / 2 - 0.5 + j * nd for j in range(3)]); axB.set_yticklabels([LAB[s] for s in STR], fontsize=12, fontweight="bold")
for t, s in zip(axB.get_xticklabels(), STR): t.set_color(SC[s])
for t, s in zip(axB.get_yticklabels(), STR): t.set_color(SC[s])
axB.tick_params(length=0); axB.set_title("Profile correlation, strain-days", fontsize=13, loc="left")
cbB = fig.colorbar(imB, ax=axB, fraction=0.05, pad=0.03); cbB.set_label("r", fontsize=12); cbB.ax.tick_params(labelsize=10)
# --- C cluster time courses
cols = 3; rowsC = 2; left, bottom, W, H = 0.60, 0.07, 0.385, 0.385
YL = max(1.2, float(np.ceil(max(abs(M.loc[cln == c, [x for x in M.columns if x[0] == s_]].mean(0).values).max() for c in range(1, K + 1) for s_ in STR) * 2) / 2))
for c in range(1, K + 1):
    r_, c_ = divmod(c - 1, cols)
    ax = fig.add_axes([left + c_ * W / cols + 0.012, bottom + (rowsC - 1 - r_) * H / rowsC + 0.012, W / cols - 0.02, H / rowsC - 0.075])
    sel = cln == c
    for s in STR:
        v = M.loc[sel, [x for x in M.columns if x[0] == s]].mean(0).values; ax.plot(range(nd), v, color=SC[s], lw=2, marker="o", ms=3.5)
    ax.axhline(0, color="0.7", lw=0.8); ax.set_xticks(range(nd)); ax.set_xticklabels([str(a) for a in DAYS], fontsize=9.5); ax.tick_params(labelsize=10)
    ax.set_ylim(-YL - 0.1, YL + 0.1); ax.set_yticks([-int(YL), 0, int(YL)])
    top2 = pd.Series(doms[sel]).value_counts().index[:2].tolist()
    ax.set_title(f"{c}  ·  {sel.sum()} features\n{' / '.join(top2)}", fontsize=10.5, loc="left", pad=3, linespacing=1.05)
    if c_ > 0: ax.set_yticklabels([])
fig.text(0.60, 0.468, "Cluster mean z over age", fontsize=13, fontweight="bold", va="center")
for s_, x_ in zip(STR, (0.80, 0.865, 0.935)): fig.text(x_, 0.468, LAB[s_], fontsize=13, fontweight="bold", color=SC[s_], style="italic" if s_ != "N2" else "normal", va="center")
base = f"{HERE}/figures/cluster_heatmap_" + ("all_" if FEATSET == "all" else "") + "slide"
fig.savefig(base + ".svg"); fig.savefig(base + ".png", dpi=240); fig.savefig(base + ".pdf")
print("saved", base, "| clusters", {c: int((cln == c).sum()) for c in range(1, K + 1)}, "| corr range", R.min().round(2))
