#!/usr/bin/env python3
"""Volcano plots (per day, FAT-1 / FAT-4 vs N2) and a PCA of all plates with strain trajectories over age (env `tierpsy`).
Inputs: d0x_group_stats.csv (d01_group_stats.py) and tierpsy256_d0x_nobg_clean summaries. Days = whatever exists.
Writes figures/volcano_by_day.{png,pdf}, figures/pca_strain_age.{png,pdf}, top_features_by_day.csv."""
import glob, os, re, numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
TAG = os.environ.get("TAG", "nobg_clean"); SUF = "" if TAG == "nobg_clean" else f"_{TAG}"   # TAG=norm: size-normalised set
plt.style.use("/home/serhat/projects/tierpsy-tracker-1.5/tools/nature.mplstyle")
COL = {"N2": "#000000", "FAT-1": "#0072B2", "FAT-4": "#D55E00"}; MRK = {"N2": "o", "FAT-1": "s", "FAT-4": "^"}
groups = pd.read_csv(os.path.expanduser("~/tierpsy-tools-python/tierpsytools/extras/feature_groups.csv"), index_col=0)
src = open(f"{HERE}/plot_feature_heatmap.py").read(); ns = {}; exec(src[src.index("DOMAIN_MAP = {"):src.index("DOMAINS = [")], ns)
DOMAINS = ['morphology', 'curvature', 'speed', 'angular velocity', 'radial velocity', 'path', 'motion mode / turn', 'other']
PAL = dict(zip(DOMAINS, ["#E69F00", "#56B4E9", "#009E73", "#F0E442", "#0072B2", "#D55E00", "#CC79A7", "#999999"]))
fam = lambda f: (lambda b: ns["DOMAIN_MAP"].get(groups.loc[b, "group_label"], "other") if b in groups.index else "other")(f.replace("_norm", ""))
days = sorted(int(re.search(r"d(\d+)_group_stats" + SUF + r"\.csv", p).group(1)) for p in glob.glob(f"{HERE}/d0*_group_stats{SUF}.csv"))

# ---------- volcano: rows = contrast, cols = day
fig, axs = plt.subplots(2, len(days), figsize=(2.3 * len(days), 4.4), sharex=True, sharey=True, constrained_layout=True)
axs = np.atleast_2d(axs).reshape(2, len(days)); top = []
for j, a in enumerate(days):
    S = pd.read_csv(f"{HERE}/d{a:02d}_group_stats{SUF}.csv", index_col=0)
    for i, s in enumerate(("FAT-1", "FAT-4")):
        ax = axs[i, j]; x = S[f"dz_{s}"]; y = -np.log10(S[f"q_{s}"].clip(lower=1e-6)); sig = S[f"q_{s}"] < 0.05
        ax.scatter(x[~sig], y[~sig], s=4, color="0.8", lw=0, zorder=1)
        for d in DOMAINS:
            m = sig & (S.index.map(fam) == d)
            if m.any(): ax.scatter(x[m], y[m], s=6, color=PAL[d], lw=0, zorder=2, label=d)
        ax.axhline(-np.log10(0.05), color="0.5", lw=0.5, ls="--"); ax.axvline(0, color="0.5", lw=0.4)
        ax.set_title(f"D{a:02d}  {s} vs N2  ({int(sig.sum())} sig.)", fontsize=7)
        if j == 0: ax.set_ylabel("−log10 q")
        if i == 1: ax.set_xlabel(f"effect ({s} − N2, z)")
        for f in S[sig].assign(r=-np.log10(S[f"q_{s}"]) * x.abs()).sort_values("r", ascending=False).head(5).index:
            top.append(dict(day=a, contrast=f"{s} vs N2", feature=f, family=fam(f), effect_z=round(S.loc[f, f"dz_{s}"], 2), q=S.loc[f, f"q_{s}"]))
h, l = axs[1, -1].get_legend_handles_labels(); uniq = dict(zip(l, h))
fig.legend(uniq.values(), uniq.keys(), loc="outside right center", frameon=False, fontsize=6, markerscale=2)
fig.savefig(f"{HERE}/figures/volcano_by_day{SUF}.png", dpi=200); fig.savefig(f"{HERE}/figures/volcano_by_day{SUF}.pdf")
pd.DataFrame(top).to_csv(f"{HERE}/top_features_by_day{SUF}.csv", index=False)

# ---------- PCA of all plates (all days), z-scored across plates
def read(p):
    t = open(p).read().split("\n"); i = [k for k, x in enumerate(t) if x.startswith("file_id")][0]; return pd.read_csv(p, skiprows=i)
parts = []
for a in days:
    fs = glob.glob(f"{HERE}/tierpsy256_d{a:02d}_{TAG}/features_summary*.csv")[0]; F, N = read(fs), read(fs.replace("features_summary", "filenames_summary"))
    F["name"] = F.file_id.map(dict(zip(N.file_id, N.filename.map(os.path.basename)))); F["age"] = a; parts.append(F)
F = pd.concat(parts, ignore_index=True); F["strain"] = F.name.str.extract(r"_(N2|FAT-1|FAT-4)_D")[0]
X = F.drop(columns=["file_id", "name", "age", "strain"]).astype(float); X = X.loc[:, X.notna().mean() > 0.9]; X = X.fillna(X.median()); X = X.loc[:, X.std() > 0]
Z = ((X - X.mean()) / X.std()).values; U, s_, Vt = np.linalg.svd(Z - Z.mean(0), full_matrices=False)
pc = U[:, :2] * s_[:2]; ev = s_ ** 2 / (s_ ** 2).sum()
fig, ax = plt.subplots(1, 2, figsize=(7.2, 3.2), constrained_layout=True)
for s in ("N2", "FAT-1", "FAT-4"):
    m = F.strain.eq(s).values
    ax[0].scatter(pc[m, 0], pc[m, 1], s=10, marker=MRK[s], color=COL[s], alpha=0.35, lw=0)
    c = pd.DataFrame(pc[m], columns=["a", "b"]).assign(age=F.age[m].values).groupby("age").mean()
    ax[0].plot(c.a, c.b, color=COL[s], lw=1.1, marker=MRK[s], ms=4, label=s)
    for a, r in c.iterrows(): ax[0].annotate(f"D{a}", (r.a, r.b), fontsize=5.5, xytext=(3, 3), textcoords="offset points", color=COL[s])
ax[0].set_xlabel(f"PC1 ({ev[0]:.0%})"); ax[0].set_ylabel(f"PC2 ({ev[1]:.0%})"); ax[0].legend(frameon=False, fontsize=6)
ax[0].set_title("all plates; line = strain mean per day", fontsize=7)
load = pd.DataFrame(Vt[:2].T, index=X.columns, columns=["PC1", "PC2"]); load["family"] = load.index.map(fam)
fl = load.groupby("family")[["PC1", "PC2"]].apply(lambda d: d.abs().mean()).reindex([d for d in DOMAINS if d in set(load.family)])
fl.plot.barh(ax=ax[1], color=["#444444", "#AAAAAA"], width=0.75); ax[1].invert_yaxis(); ax[1].set_xlabel("mean |loading|"); ax[1].set_title("what drives each PC", fontsize=7)
ax[1].legend(frameon=False, fontsize=6)
fig.savefig(f"{HERE}/figures/pca_strain_age{SUF}.png", dpi=200); fig.savefig(f"{HERE}/figures/pca_strain_age{SUF}.pdf")
print("days", days, "| PCA plates", len(F), "features", X.shape[1], "| PC1 %.0f%% PC2 %.0f%%" % (100 * ev[0], 100 * ev[1]))
print(pd.DataFrame(top).to_string(index=False))
