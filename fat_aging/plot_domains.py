#!/usr/bin/env python3
"""Domain-level strain differences over age (env `tierpsy`). Domains = feature families of plot_feature_heatmap.py.
Per day and domain:
  size     = mean |strain - N2| (z) over the domain's features (direction-free: how different is the domain)
  catch-up = mean gap with each feature signed by its direction on the first day (falls to 0 = catching up, < 0 = reversed);
             only features with |gap| >= 0.5 on the first day
  test     = domain score per plate = PC1 of the domain's z-scored features (within day); OLS score ~ strain + camera,
             t-test vs N2; BH-FDR over all domains x days x contrasts
Writes figures/domains_by_age.{png,pdf} and domains_by_age.csv."""
import glob, os, re, numpy as np, pandas as pd
from scipy import stats
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__))
TAG = os.environ.get("TAG", "nobg_clean"); SUF = "" if TAG == "nobg_clean" else f"_{TAG}"   # TAG=norm: size-normalised set
plt.style.use("/home/serhat/projects/tierpsy-tracker-1.5/tools/nature.mplstyle")
groups = pd.read_csv(os.path.expanduser("~/tierpsy-tools-python/tierpsytools/extras/feature_groups.csv"), index_col=0)
src = open(f"{HERE}/plot_feature_heatmap.py").read(); ns = {}; exec(src[src.index("DOMAIN_MAP = {"):src.index("DOMAINS = [")], ns)
fam = lambda f: (lambda b: ns["DOMAIN_MAP"].get(groups.loc[b, "group_label"], "other") if b in groups.index else "other")(f.replace("_norm", ""))
DOMAINS = ['morphology', 'curvature', 'speed', 'angular velocity', 'radial velocity', 'path', 'motion mode / turn']
COL = {"FAT-1": "#0072B2", "FAT-4": "#D55E00"}
days = sorted(int(re.search(r"d(\d+)_group_stats" + SUF + r"\.csv", p).group(1)) for p in glob.glob(f"{HERE}/d0*_group_stats{SUF}.csv"))
def read(p):
    t = open(p).read().split("\n"); i = [k for k, x in enumerate(t) if x.startswith("file_id")][0]; return pd.read_csv(p, skiprows=i)

rows = []
for a in days:
    S = pd.read_csv(f"{HERE}/d{a:02d}_group_stats{SUF}.csv", index_col=0); first = pd.read_csv(f"{HERE}/d{days[0]:02d}_group_stats{SUF}.csv", index_col=0)
    fs = glob.glob(f"{HERE}/tierpsy256_d{a:02d}_{TAG}/features_summary*.csv")[0]; F, N = read(fs), read(fs.replace("features_summary", "filenames_summary"))
    F["name"] = F.file_id.map(dict(zip(N.file_id, N.filename.map(os.path.basename))))
    F = pd.concat([F, F.name.str.extract(r"_(?P<cam>TL|TM|BM|BL|BR)_(?P<strain>N2|FAT-1|FAT-4)_D")], axis=1)
    cams = sorted(F.cam.unique())[1:]
    D = np.column_stack([np.ones(len(F)), F.strain.eq("FAT-1"), F.strain.eq("FAT-4")] + [F.cam.eq(c) for c in cams]).astype(float)
    dfr = len(F) - D.shape[1]; XtXi = np.linalg.inv(D.T @ D)
    for dom in DOMAINS:
        feats = [f for f in S.index if fam(f) == dom and f in F.columns]
        X = F[feats].astype(float); X = X.loc[:, X.notna().all() & (X.std() > 0)]
        Z = ((X - X.mean()) / X.std()).values
        u, s_, vt = np.linalg.svd(Z - Z.mean(0), full_matrices=False); sc = u[:, 0] * s_[0]
        if np.corrcoef(sc, Z.mean(1))[0, 1] < 0: sc = -sc                      # orient PC1 with the domain mean
        b, *_ = np.linalg.lstsq(D, sc, rcond=None); res = sc - D @ b; s2 = res @ res / dfr
        for k, st in ((1, "FAT-1"), (2, "FAT-4")):
            g = S.loc[feats, f"dz_{st}"]; g0 = first.reindex(feats)[f"dz_{st}"]; keep = g0.abs() >= 0.5
            t = b[k] / np.sqrt(s2 * XtXi[k, k])
            rows.append(dict(day=a, domain=dom, strain=st, n_feat=len(feats), size=g.abs().mean(),
                             catchup=(g[keep] * np.sign(g0[keep])).mean() if keep.any() else np.nan, n_aligned=int(keep.sum()),
                             score_diff_sd=b[k] / sc.std(), t=t, p=2 * stats.t.sf(abs(t), dfr), pc1_var=s_[0] ** 2 / (s_ ** 2).sum()))
R = pd.DataFrame(rows); p = R.p.values; o = np.argsort(p); q = p[o] * len(p) / np.arange(1, len(p) + 1); q = np.minimum.accumulate(q[::-1])[::-1]
R["q"] = np.empty_like(q); R.loc[R.index[o], "q"] = np.minimum(q, 1); R.to_csv(f"{HERE}/domains_by_age{SUF}.csv", index=False)

star = lambda q: "***" if q < 0.001 else "**" if q < 0.01 else "*" if q < 0.05 else ""
fig, axs = plt.subplots(2, len(DOMAINS), figsize=(9.5, 3.9), sharex=True, constrained_layout=True)
for j, dom in enumerate(DOMAINS):
    for st in ("FAT-1", "FAT-4"):
        d = R[(R.domain == dom) & (R.strain == st)].sort_values("day")
        axs[0, j].plot(d.day, d["size"], color=COL[st], marker="o", ms=3, lw=1)
        for _, r in d.iterrows():
            if star(r.q): axs[0, j].text(r.day, r["size"] + 0.06, star(r.q), color=COL[st], ha="center", fontsize=6)
        axs[1, j].plot(d.day, d.catchup, color=COL[st], marker="o", ms=3, lw=1, label=st)
    axs[0, j].set_title(f"{dom}\n({int(R[R.domain == dom].n_feat.iloc[0])} features)", fontsize=6.5)
    axs[0, j].set_ylim(0, 2.5); axs[1, j].set_ylim(-1.2, 2.4); axs[1, j].axhline(0, color="0.6", lw=0.5)
    axs[1, j].set_xticks(days); axs[1, j].set_xticklabels([f"D{a}" for a in days])
    if j: axs[0, j].set_yticklabels([]); axs[1, j].set_yticklabels([])
axs[0, 0].set_ylabel("gap size, mean |strain − N2| (z)\n* domain score q<0.05", fontsize=6.5)
axs[1, 0].set_ylabel(f"gap in D{days[0]} direction (z)\n→ 0 = catching up, < 0 = reversed", fontsize=6.5)
axs[1, -1].legend(frameon=False, fontsize=6)
fig.savefig(f"{HERE}/figures/domains_by_age{SUF}.png", dpi=200); fig.savefig(f"{HERE}/figures/domains_by_age{SUF}.pdf")
pd.set_option("display.width", 200)
print(R.pivot_table(index=["strain", "domain"], columns="day", values=["size", "catchup"]).round(2).to_string())
print(R[R.q < 0.05].groupby(["strain", "day"]).domain.apply(list).to_string())
