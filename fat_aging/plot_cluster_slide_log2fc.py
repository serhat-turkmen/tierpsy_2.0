#!/usr/bin/env python3
"""Full-slide figure: behaviour clusters as log2 fold change vs same-day N2 (env `tierpsy`).
Companion of plot_cluster_slide.py (z-score version); same inputs, same feature set, same layout.
A  clustered heatmap, features x 16 strain-days (fat-1 D1..D9, fat-4 D1..D9); cell = log2(strain mean / N2 mean of the SAME day),
   means over the 3 plates of a strain-day. Rows Ward-clustered into K clusters; strips = cluster + feature family
B  correlation (Pearson over features) between the 16 log2FC profiles
C  mean log2FC of each cluster over age, per strain (0 = N2 of that day)
A ratio needs one sign: features whose plate values are not all >0 or all <0 across the 72 plates are dropped
(mostly medians of signed features that sit near zero). For all-negative features the ratio compares magnitudes.
Writes figures/cluster_heatmap_all_log2fc_slide.{svg,png,pdf}. 16:9 (16 x 9 in)."""
import glob, os, re
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy.cluster.hierarchy import linkage, leaves_list, fcluster
HERE = os.path.dirname(os.path.abspath(__file__)); K = int(os.environ.get('K', 6))
VMAX = float(os.environ.get("VMAX", 1.0))        # colour limit, log2 units (1 = 2-fold)
REF = os.environ.get("REF", "sameday")           # sameday = N2 mean of the same day (N2 is 0, 2 groups); n2mean = N2 mean over all days (3 groups, N2 block shows N2 ageing)
CLIP = 2.0                                       # log2FC clipped to +/-CLIP before clustering / correlation / cluster means (limits single-feature outliers)
plt.style.use("nature")
plt.rcParams.update({"svg.fonttype": "none", "font.size": 11, "axes.labelsize": 12, "xtick.labelsize": 11, "ytick.labelsize": 11, "axes.titlesize": 12.5, "legend.fontsize": 11})
def read(p):
    t = open(p).read().split("\n"); i = [k for k, x in enumerate(t) if x.startswith("file_id")][0]; return pd.read_csv(p, skiprows=i)
parts = []
FEATSET = os.environ.get("FEATSET", "all")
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
X = X.loc[:, X.isna().mean() < 0.2]; X = X.fillna(X.median()); X = X.loc[:, X.std() > 0]; n_all = X.shape[1]
one_sign = (X > 0).all() | (X < 0).all(); X = X.loc[:, one_sign]; n_drop = n_all - X.shape[1]
G = X.groupby([F.strain.values, F.age.values]).mean()        # raw means, strain x day
MUT = ["FAT-1", "FAT-4"] if REF == "sameday" else ["N2", "FAT-1", "FAT-4"]; DAYS = sorted(F.age.unique()); nd = len(DAYS)
ref = G.loc["N2"] if REF == "sameday" else X[(F.strain == "N2").values].mean()   # per-day frame, or one row over all N2 plates
L = pd.concat({s: np.log2(G.loc[s] / ref) for s in MUT})   # (strain, day) x features
L = L.loc[[(s, a) for s in MUT for a in DAYS]]
M = L.T; Mc = M.clip(-CLIP, CLIP)                              # features x 16 strain-days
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
# clusters (on clipped log2FC)
lk = linkage(Mc.values, "ward"); cl = fcluster(lk, K, "maxclust"); leaf = leaves_list(lk)
cl_s = pd.Series(cl, index=M.index)
eff = {c: Mc.loc[cl_s == c, [x for x in M.columns if x[0] == "FAT-4"]].values.mean() - (Mc.loc[cl_s == c, [x for x in M.columns if x[0] == "N2"]].values.mean() if REF != "sameday" else 0) for c in set(cl)}
corder = sorted(eff, key=lambda c: -eff[c]); rank = {c: i + 1 for i, c in enumerate(corder)}
rows = [f for c in corder for f in M.index[[i for i in leaf if cl[i] == c]]]
M = M.loc[rows]; Mc = Mc.loc[rows]; cln = cl_s.loc[rows].map(rank).values; doms = dom.loc[rows].values; n = len(rows)
bounds = [(c, int(np.where(cln == c)[0][0]), int(np.where(cln == c)[0][-1]) + 1) for c in range(1, K + 1)]
SC = {"N2": "#000000", "FAT-1": "#0072B2", "FAT-4": "#D55E00"}; LAB = {"N2": "N2", "FAT-1": "fat-1", "FAT-4": "fat-4"}
out = M.copy(); out.columns = [f"{s}_D{a}" for s, a in M.columns]; out.insert(0, "family", doms); out.insert(0, "cluster", cln)
out.to_csv(f"{HERE}/cluster_log2fc_vs_N2" + ("" if REF == "sameday" else "mean") + ".csv")

fig = plt.figure(figsize=(16, 9))
fig.text(0.02, 0.955, "Behavior clusters: fold change vs same-day N2" if REF == "sameday" else "Behavior clusters: fold change vs N2 average", fontsize=24, fontweight="bold", va="center")
fig.text(0.02, 0.915, f"{n:,} size-normalised Tierpsy features ({n_drop} of {n_all:,} dropped: values cross zero, ratio undefined), {len(F)} plates, 8 recorded days" + ("" if REF == "sameday" else "; reference = mean of all 24 N2 plates"), fontsize=12.5, color="0.35", va="center")
# --- A heatmap
axA = fig.add_axes([0.105, 0.115, 0.46, 0.76]); axS = fig.add_axes([0.075, 0.115, 0.012, 0.76]); axD = fig.add_axes([0.090, 0.115, 0.012, 0.76])
im = axA.imshow(M.values, aspect="auto", cmap="RdBu_r", vmin=-VMAX, vmax=VMAX, interpolation="antialiased")
for _, i0, i1 in bounds[1:]: axA.axhline(i0 - 0.5, color="k", lw=0.9)
[axA.axvline(k_ * nd - 0.5, color="white", lw=3) for k_ in range(1, len(MUT))]
axA.set_yticks([]); axA.set_xticks(range(len(M.columns))); axA.set_xticklabels([str(a) for _, a in M.columns], fontsize=10.5)
axA.set_xlabel("adult day", labelpad=2)
for j, s in enumerate(MUT): axA.text(j * nd + (nd - 1) / 2, -0.012 * n, (f"{LAB[s]} / N2" if REF == "sameday" else LAB[s]), ha="center", va="bottom", fontsize=15, fontweight="bold", color=SC[s], style="italic" if s != "N2" else "normal")
for c, i0, i1 in bounds:
    axS.add_patch(plt.Rectangle((0, i0), 1, i1 - i0, color="#222222" if c % 2 else "#8a8a8a", lw=0)); axS.text(-0.9, (i0 + i1) / 2, f"{c}", ha="right", va="center", fontsize=15, fontweight="bold")
axS.set_xlim(0, 1); axS.set_ylim(n, 0); axS.axis("off")
for i, d in enumerate(doms): axD.add_patch(plt.Rectangle((0, i), 1, 1.02, color=PAL[d], lw=0))
axD.set_xlim(0, 1); axD.set_ylim(n, 0); axD.axis("off")
cax = fig.add_axes([0.105, 0.045, 0.14, 0.012]); cb = fig.colorbar(im, cax=cax, orientation="horizontal", extend="both"); cb.set_label("log$_2$ (strain / N2, same day)" if REF == "sameday" else "log$_2$ (strain-day / N2 average)", fontsize=11, labelpad=2); cb.ax.tick_params(labelsize=10)
h = [plt.Line2D([], [], marker="s", ls="", color=PAL[d], ms=9) for d in DOMAINS if d in set(doms)]; l = [d for d in DOMAINS if d in set(doms)]
fig.legend(h, l, loc="lower left", bbox_to_anchor=(0.26, 0.0), ncol=4, frameon=False, fontsize=10.5, handletextpad=0.1, columnspacing=1.0, title="feature family (strip)", title_fontsize=10.5, alignment="left")
# --- B correlation
R = np.corrcoef(Mc.values.T)
axB = fig.add_axes([0.655, 0.545, 0.215, 0.33]); imB = axB.imshow(R, cmap="viridis", vmin=np.floor(R.min() * 10) / 10, vmax=1, interpolation="nearest")
[(axB.axvline(k_ * nd - 0.5, color="white", lw=2.5), axB.axhline(k_ * nd - 0.5, color="white", lw=2.5)) for k_ in range(1, len(MUT))]
tk = [nd / 2 - 0.5 + j * nd for j in range(len(MUT))]
axB.set_xticks(tk); axB.set_xticklabels([LAB[s] for s in MUT], fontsize=12, fontweight="bold"); axB.set_yticks(tk); axB.set_yticklabels([LAB[s] for s in MUT], fontsize=12, fontweight="bold")
for t, s in zip(list(axB.get_xticklabels()) + list(axB.get_yticklabels()), MUT * 2): t.set_color(SC[s]); t.set_style("normal" if s == "N2" else "italic")
axB.tick_params(length=0); axB.set_title("Correlation of log$_2$FC profiles", fontsize=13, loc="left")
cbB = fig.colorbar(imB, ax=axB, fraction=0.05, pad=0.03); cbB.set_label("r", fontsize=12); cbB.ax.tick_params(labelsize=10)
# --- C cluster time courses
cols = 3; rowsC = 2; left, bottom, W, H = 0.60, 0.07, 0.385, 0.385
cm = {(c, s): Mc.loc[cln == c, [x for x in M.columns if x[0] == s]].mean(0).values for c in range(1, K + 1) for s in MUT}
YL = max(0.5, float(np.ceil(max(abs(v).max() for v in cm.values()) * 2) / 2))
for c in range(1, K + 1):
    r_, c_ = divmod(c - 1, cols)
    ax = fig.add_axes([left + c_ * W / cols + 0.012, bottom + (rowsC - 1 - r_) * H / rowsC + 0.012, W / cols - 0.02, H / rowsC - 0.075])
    sel = cln == c
    ax.axhline(0, color=SC["N2"], lw=1.6) if REF == "sameday" else ax.axhline(0, color="0.7", lw=0.8)
    for s in MUT: ax.plot(range(nd), cm[(c, s)], color=SC[s], lw=2, marker="o", ms=3.5)
    ax.set_xticks(range(nd)); ax.set_xticklabels([str(a) for a in DAYS], fontsize=9.5); ax.tick_params(labelsize=10)
    ax.set_ylim(-YL - 0.05, YL + 0.05); ax.set_yticks([-YL, 0, YL]); ax.set_yticklabels([f"{-YL:g}", "0", f"{YL:g}"])
    top2 = pd.Series(doms[sel]).value_counts().index[:2].tolist()
    ax.set_title(f"{c}  ·  {sel.sum()} features\n{' / '.join(top2)}", fontsize=10.5, loc="left", pad=3, linespacing=1.05)
    if c_ > 0: ax.set_yticklabels([])
fig.text(0.60, 0.468, "Cluster mean log$_2$FC over age", fontsize=13, fontweight="bold", va="center")
for s_, x_, t_ in zip(["N2", "FAT-1", "FAT-4"], (0.80, 0.875, 0.935), ("N2 = 0" if REF == "sameday" else "N2", "fat-1", "fat-4")): fig.text(x_, 0.468, t_, fontsize=13, fontweight="bold", color=SC[s_], style="italic" if s_ != "N2" else "normal", va="center")
base = f"{HERE}/figures/cluster_heatmap_" + ("all_" if FEATSET == "all" else "") + ("log2fc_slide" if REF == "sameday" else "log2fc_n2mean_slide")
fig.savefig(base + ".svg"); fig.savefig(base + ".png", dpi=240); fig.savefig(base + ".pdf")
print("saved", base, "| features", n, "dropped", n_drop, "| clusters", {c: int((cln == c).sum()) for c in range(1, K + 1)}, "| corr range", R.min().round(2), "| YL", YL)
for c in range(1, K + 1): print(c, {s: np.round(cm[(c, s)], 2).tolist() for s in MUT}, pd.Series(doms[cln == c]).value_counts().index[:2].tolist())
print("frac |log2FC|>VMAX:", float((M.abs().values > VMAX).mean().round(3)), "| frac clipped at CLIP:", float((M.abs().values > CLIP).mean().round(4)))
