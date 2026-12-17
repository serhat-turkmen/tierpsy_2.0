#!/usr/bin/env python3
"""Group-level heatmap + statistics for one age day (env DAY, default D01; cleaned DT_C data). Env `tierpsy`.
Design: 3 strains x 3 cameras, one video each (randomised block). Per feature: OLS  value ~ strain + camera  (residual df = 4),
contrasts FAT-1 - N2 and FAT-4 - N2 (t-test on the model coefficients) and the overall strain F-test; Benjamini-Hochberg FDR
across the features, separately per test. n = 3 plates per strain, so power is low: q-values flag large, consistent effects only.
Rows are in one fixed order across days (clustered once on all days; see ROWORDER). Outputs: d01_group_stats.csv, figures/d01_group_heatmap.{png,pdf}."""
import glob, os, numpy as np, pandas as pd
from scipy import stats
import matplotlib as mpl; mpl.use("Agg"); import matplotlib.pyplot as plt
from scipy.cluster.hierarchy import linkage, leaves_list
from scipy.spatial.distance import pdist

HERE = os.path.dirname(os.path.abspath(__file__)); TAG = os.environ.get("TAG", "nobg_clean")
DAY = os.environ.get("DAY", "D01"); day = DAY.lower()   # any age day: DAY=D02 python d01_group_stats.py
SUF = "" if TAG == "nobg_clean" else f"_{TAG}"          # TAG=norm -> size-normalised feature set (build_norm256.py)
def r(p):
    t = open(p).read().split("\n"); i = [k for k, x in enumerate(t) if x.startswith("file_id")][0]; return pd.read_csv(p, skiprows=i)
fs = glob.glob(f"{HERE}/tierpsy256_{day}_{TAG}/features_summary*.csv")[0]; F, N = r(fs), r(fs.replace("features_summary", "filenames_summary"))
F["video"] = F.file_id.map(dict(zip(N.file_id, N.filename.map(os.path.basename))))
F = pd.concat([F, F.video.str.extract(r"_(?P<cam>TL|TM|BM|BL|BR)_(?P<strain>N2|FAT-1|FAT-4)_" + DAY + "_")], axis=1)
feat = [c for c in F.columns if c not in ("file_id", "video", "cam", "strain")]
X = F[feat].astype(float); X = X.loc[:, X.notna().all() & (X.std() > 0)]; feat = list(X.columns)

# design matrix: intercept, FAT-1, FAT-4, TM, BM
cams = sorted(F.cam.unique())[1:]                                                          # camera block dummies (first camera = reference)
D = np.column_stack([np.ones(len(F)), F.strain.eq("FAT-1"), F.strain.eq("FAT-4")] + [F.cam.eq(c) for c in cams]).astype(float)
Dr = np.column_stack([np.ones(len(F))] + [F.cam.eq(c) for c in cams]).astype(float)        # reduced model (no strain)
dfr = len(F) - D.shape[1]; XtXi = np.linalg.inv(D.T @ D)
def bh(p):
    p = np.asarray(p); o = np.argsort(p); q = p[o] * len(p) / np.arange(1, len(p) + 1); q = np.minimum.accumulate(q[::-1])[::-1]
    out = np.empty_like(q); out[o] = np.minimum(q, 1); return out
rows = []
for f in feat:
    y = X[f].values; b, *_ = np.linalg.lstsq(D, y, rcond=None); res = y - D @ b; s2 = res @ res / dfr
    br, *_ = np.linalg.lstsq(Dr, y, rcond=None); rss_r = ((y - Dr @ br) ** 2).sum()
    Fst = ((rss_r - res @ res) / 2) / s2 if s2 > 0 else np.inf
    row = dict(feature=f, F_strain=Fst, p_strain=stats.f.sf(Fst, 2, dfr))
    for k, s in ((1, "FAT-1"), (2, "FAT-4")):
        se = np.sqrt(s2 * XtXi[k, k]); t = b[k] / se if se > 0 else np.inf
        row.update({f"diff_{s}": b[k], f"t_{s}": t, f"p_{s}": 2 * stats.t.sf(abs(t), dfr)})
    sd = X[f].std(); row.update({f"z_{s}": (X[f][F.strain == s].mean() - X[f].mean()) / sd for s in ("N2", "FAT-1", "FAT-4")})
    row.update({f"dz_{s}": row[f"diff_{s}"] / sd for s in ("FAT-1", "FAT-4")})
    rows.append(row)
S = pd.DataFrame(rows).set_index("feature")
for c in ("strain", "FAT-1", "FAT-4"): S[f"q_{c}"] = bh(S[f"p_{c}"])
S.to_csv(f"{HERE}/{day}_group_stats{SUF}.csv")

# --- heatmap: strain mean z | strain - N2 (z) with significance stars
groups = pd.read_csv(os.path.expanduser("~/tierpsy-tools-python/tierpsytools/extras/feature_groups.csv"), index_col=0)
src = open(f"{HERE}/plot_feature_heatmap.py").read(); ns = {}; exec(src[src.index("DOMAIN_MAP = {"):src.index("DOMAINS = [")], ns)
DOMAINS = ['morphology', 'curvature', 'speed', 'angular velocity', 'radial velocity', 'path', 'motion mode / turn', 'other']
PAL = ["#E69F00", "#56B4E9", "#009E73", "#F0E442", "#0072B2", "#D55E00", "#CC79A7", "#999999"]
dom = {f: ns["DOMAIN_MAP"].get(groups.loc[f.replace("_norm", ""), "group_label"], "other") if f.replace("_norm", "") in groups.index else "other" for f in feat}
short = lambda s: (s.replace("relative_to_", "rel.").replace("_abs", "").replace("motion_mode_", "mm.").replace("curvature", "curv")
                   .replace("_velocity", ".vel").replace("_norm", "n").replace("angular", "ang").replace("radial", "rad"))
Zm = S[["z_N2", "z_FAT-1", "z_FAT-4"]]; Zd = S[["dz_FAT-1", "dz_FAT-4"]]
# Row order: ONE order for every day, so a given row is the same feature in every day's figure (ROWORDER=day restores the old per-day clustering).
# Clustering profile = the strain-mean z of each feature on every recorded day (N2, FAT-1, FAT-4 x days) of this feature set (TAG), within each family.
if os.environ.get("ROWORDER", "all") == "day": Zref = Zm
else:
    allz = []
    for pth in sorted(glob.glob(f"{HERE}/d0*_group_stats{SUF}.csv")):
        dd = os.path.basename(pth)[:3]; z = pd.read_csv(pth, index_col=0)[["z_N2", "z_FAT-1", "z_FAT-4"]]; z.columns = [f"{dd}_{c}" for c in z.columns]; allz.append(z)
    Zref = pd.concat(allz, axis=1).reindex(feat).fillna(0.0)
order, bounds = [], []
for d in DOMAINS:
    fl = sorted(f for f in feat if dom[f] == d)   # sorted: clustering must not depend on the column order of this day's summary file
    if not fl: continue
    if len(fl) > 2: fl = [fl[i] for i in leaves_list(linkage(pdist(Zref.loc[fl].values, "euclidean"), "average"))]
    order += fl; bounds.append((d, len(order) - len(fl), len(order)))
n = len(order); open(f"{HERE}/{day}_row_order{SUF}.txt", "w").write("\n".join(order))
star = lambda q: "***" if q < 0.001 else "**" if q < 0.01 else "*" if q < 0.05 else ""
plt.style.use(os.path.expanduser("~/projects/tierpsy-tracker-1.5/tools/nature.mplstyle"))
fig = plt.figure(figsize=(6.2, 0.115 * n + 2.2)); gs = fig.add_gridspec(1, 3, width_ratios=[0.25, 3, 2], wspace=0.05)
axf, a0, a1 = (fig.add_subplot(g) for g in gs)
for d, i0, i1 in bounds:
    sig = int((S.loc[order[i0:i1], ["q_FAT-1", "q_FAT-4"]] < 0.05).any(axis=1).sum())
    axf.add_patch(plt.Rectangle((0, i0), 1, i1 - i0, color=PAL[DOMAINS.index(d)], lw=0))
    axf.text(-0.15, (i0 + i1) / 2, f"{d}\n({sig}/{i1 - i0} sig.)", ha="right", va="center", fontsize=6.5)
axf.set_xlim(0, 1); axf.set_ylim(n, 0); axf.axis("off")
for a_, M, lab, lim, cols in ((a0, Zm.loc[order], "strain mean (z, all plates)", 1.5, ["N2", "FAT-1", "FAT-4"]),
                              (a1, Zd.loc[order], "strain - N2 (z); faded = n.s.\n* q<0.05  ** q<0.01  *** q<0.001", 3.0, ["FAT-1 - N2", "FAT-4 - N2"])):
    im = a_.imshow(M.values, aspect="auto", cmap="RdBu_r", vmin=-lim, vmax=lim, interpolation="nearest")
    a_.set_xticks(range(len(cols))); a_.set_xticklabels(cols, rotation=90, fontsize=7); a_.set_title(lab, fontsize=7)
    for _, i0, _ in bounds[1:]: a_.axhline(i0 - 0.5, color="k", lw=0.5)
    fig.colorbar(im, ax=a_, fraction=0.03, pad=0.02, shrink=0.35, location="top").ax.tick_params(labelsize=5)
for j, s in enumerate(("FAT-1", "FAT-4")):
    for i, f in enumerate(order):
        st = star(S.loc[f, f"q_{s}"])
        if st: a1.text(j, i, st, ha="center", va="center", fontsize=4.6, color="k", fontweight="bold")
        else: a1.add_patch(plt.Rectangle((j - 0.5, i - 0.5), 1, 1, color="white", alpha=0.7, lw=0))   # fade non-significant
a0.set_yticks(range(n)); a0.set_yticklabels([short(f) for f in order], fontsize=3.6); a1.set_yticks([])
nsig = {s: int((S[f"q_{s}"] < 0.05).sum()) for s in ("FAT-1", "FAT-4")}
fig.suptitle(f"{DAY} ({TAG}) - 3 plates/strain, model strain + camera, BH-FDR\n"
             f"significant (q<0.05): FAT-1 vs N2 {nsig['FAT-1']}/{n}, FAT-4 vs N2 {nsig['FAT-4']}/{n}", fontsize=7.5, y=1.02)
fig.savefig(f"{HERE}/figures/{day}_group_heatmap{SUF}.png", dpi=200, bbox_inches="tight"); fig.savefig(f"{HERE}/figures/{day}_group_heatmap{SUF}.pdf", bbox_inches="tight")
print(n, "features; q<0.05:", nsig, "| strain F-test q<0.05:", int((S.q_strain < 0.05).sum()))
for s in ("FAT-1", "FAT-4"):
    top = S.sort_values(f"p_{s}").head(8)[[f"dz_{s}", f"p_{s}", f"q_{s}"]]
    print(f"\ntop {s} vs N2:"); print(top.round(4).to_string())
print("\nkey:"); print(S.loc[[k for k in ["motion_mode_paused_fraction", "motion_mode_forward_fraction", "speed_w_forward_90th", "speed_head_tip_w_forward_50th",
      "angular_velocity_head_tip_abs_50th", "length_w_backward_10th"] if k in S.index], ["dz_FAT-1", "q_FAT-1", "dz_FAT-4", "q_FAT-4"]].round(4).to_string())
