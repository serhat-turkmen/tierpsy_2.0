#!/usr/bin/env python3
"""All Tierpsy-256 features (size-normalised plate summaries), every day (env `tierpsy`):  python plot_all_features.py
1. figures/all_features_lines.pdf - one panel per feature, grouped by family: smooth (PCHIP) strain means +- SEM over 3 plates,
   * per day where the strain differs from N2 (q < 0.05, d0x_group_stats_norm.csv); panel subtitle = decline slope per strain over
   D3-D9 (pooled-SD units per day) and the strain x age interaction q vs N2 (BH over all features).
2. figures/fc_heatmap_by_day.png - rows = features (family, clustered), columns = day for FAT-1 then FAT-4: log2(strain mean / N2 mean)
   for features positive on all plates; signed features (can be <= 0) show the z difference instead (marked 'z' in the row label).
   Stars = daily q. Right block: decline slope per strain (SD/day, D3-D9) with interaction stars.
Writes all_features_decline.csv (slopes, interaction p/q) and fc_by_day.csv."""
import glob, os, re, numpy as np, pandas as pd
from scipy import stats
from scipy.interpolate import PchipInterpolator
from scipy.cluster.hierarchy import linkage, leaves_list
from scipy.spatial.distance import pdist
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
HERE = os.path.dirname(os.path.abspath(__file__))

def read(p):
    t = open(p).read().split("\n"); i = [k for k, x in enumerate(t) if x.startswith("file_id")][0]; return pd.read_csv(p, skiprows=i)
parts = []
for d in sorted(glob.glob(f"{HERE}/tierpsy256_d0*_norm/")):
    fs = glob.glob(f"{d}features_summary*.csv")
    if not fs: continue
    F, N = read(fs[0]), read(fs[0].replace("features_summary", "filenames_summary"))
    F["name"] = F.file_id.map(dict(zip(N.file_id, N.filename.map(os.path.basename)))); parts.append(F)
F = pd.concat(parts, ignore_index=True)
F = pd.concat([F, F.name.str.extract(r"_(?P<cam>TL|TM|BL|BM|BR)_(?P<strain>N2|FAT-1|FAT-4)_D(?P<age>\d+)_(?P<plate>r\d|exp\d+)")], axis=1)
F = F.dropna(subset=["strain"]); F = F[F.plate != "exp12500"].copy(); F["age"] = F.age.astype(int)
st = {int(re.search(r"d(\d+)_group", p).group(1)): pd.read_csv(p, index_col=0) for p in glob.glob(f"{HERE}/d0*_group_stats_norm.csv")}
feats = [c for c in st[min(st)].index if c in F.columns and F[c].notna().mean() > 0.9 and F[c].std() > 0]
ages = sorted(F.age.unique()); STR = ["N2", "FAT-1", "FAT-4"]

groups = pd.read_csv(os.path.expanduser("~/tierpsy-tools-python/tierpsytools/extras/feature_groups.csv"), index_col=0)
src = open(f"{HERE}/plot_feature_heatmap.py").read(); ns = {}; exec(src[src.index("DOMAIN_MAP = {"):src.index("DOMAINS = [")], ns)
fam = lambda f: (lambda b: ns["DOMAIN_MAP"].get(groups.loc[b, "group_label"], "other") if b in groups.index else "other")(f.replace("_norm", ""))
DOMAINS = ['morphology', 'curvature', 'speed', 'angular velocity', 'radial velocity', 'path', 'motion mode / turn', 'other']
PAL = dict(zip(DOMAINS, ["#E69F00", "#56B4E9", "#009E73", "#F0E442", "#0072B2", "#D55E00", "#CC79A7", "#999999"]))
nice = lambda s: (s.replace("relative_to_", "rel. ").replace("_abs", "").replace("motion_mode_", "").replace("curvature", "curv").replace("_norm", "")
                  .replace("_velocity", " vel.").replace("angular", "ang.").replace("radial", "rad.").replace("_w_forward", " fwd").replace("_w_backward", " bwd")
                  .replace("d_", "Δ ", 1 if s.startswith("d_") else 0).replace("_", " "))

# ---- decline: value (pooled-SD units) ~ strain*age + camera on D3-D9
D = F[F.age >= 3].copy(); a = D.age.values - 3.0; f1 = D.strain.eq("FAT-1").values * 1.0; f4 = D.strain.eq("FAT-4").values * 1.0
cams = sorted(D.cam.unique())[1:]
X = np.column_stack([np.ones(len(D)), f1, f4, a, a * f1, a * f4] + [D.cam.eq(c).values * 1.0 for c in cams])
rows = []
for f in feats:
    y = ((D[f] - D[f].mean()) / D[f].std()).values; ok = np.isfinite(y); Xo, yo = X[ok], y[ok]
    b, *_ = np.linalg.lstsq(Xo, yo, rcond=None); r = yo - Xo @ b; dof = len(yo) - Xo.shape[1]; V = (r @ r / dof) * np.linalg.pinv(Xo.T @ Xo)
    row = dict(feature=f, family=fam(f), slope_N2=b[3])
    for s, k in (("FAT-1", 4), ("FAT-4", 5)):
        row[f"slope_{s}"] = b[3] + b[k]; row[f"p_{s}"] = 2 * stats.t.sf(abs(b[k] / np.sqrt(V[k, k])), dof)
    rows.append(row)
R = pd.DataFrame(rows).set_index("feature")
def bh(p):
    p = np.asarray(p); o = np.argsort(p); q = p[o] * len(p) / np.arange(1, len(p) + 1); q = np.minimum.accumulate(q[::-1])[::-1]; out = np.empty_like(q); out[o] = np.minimum(q, 1); return out
for s in ("FAT-1", "FAT-4"): R[f"q_{s}"] = bh(R[f"p_{s}"])
R.to_csv(f"{HERE}/all_features_decline.csv")

# ---- fold change / z per day
signed = {f: bool((F[f] <= 0).any()) for f in feats}
FC = {}
for s in ("FAT-1", "FAT-4"):
    for a_ in ages:
        m = F[F.age == a_].groupby("strain")[feats].mean()
        if s not in m.index or "N2" not in m.index: continue
        FC[(s, a_)] = pd.Series({f: (st[a_].loc[f, f"dz_{s}"] if signed[f] else np.log2(m.loc[s, f] / m.loc["N2", f])) for f in feats})
FCd = pd.DataFrame(FC); FCd.to_csv(f"{HERE}/fc_by_day.csv")
order = []
for dm in DOMAINS:
    fl = [f for f in feats if fam(f) == dm]
    if len(fl) > 2: fl = [fl[i] for i in leaves_list(linkage(pdist(FCd.loc[fl].fillna(0).values, "euclidean"), "average"))]
    order += fl
plt.style.use("/home/serhat/projects/tierpsy-tracker-1.5/tools/nature.mplstyle")
star = lambda q: "***" if q < 0.001 else "**" if q < 0.01 else "*" if q < 0.05 else ""

# ---- heatmap
n = len(order); fig = plt.figure(figsize=(7.2, 0.105 * n + 1.8)); gs = fig.add_gridspec(1, 4, width_ratios=[0.25, len(ages), len(ages), 3.4], wspace=0.06)
axf, a1, a4, ad = (fig.add_subplot(g) for g in gs)
y0 = 0
for dm in DOMAINS:
    k = sum(1 for f in order if fam(f) == dm)
    if k: axf.add_patch(plt.Rectangle((0, y0), 1, k, color=PAL[dm], lw=0)); axf.text(-0.2, y0 + k / 2, f"{dm} ({k})", ha="right", va="center", fontsize=6); y0 += k
axf.set_xlim(0, 1); axf.set_ylim(n, 0); axf.axis("off")
for ax_, s in ((a1, "FAT-1"), (a4, "FAT-4")):
    M = np.array([[FCd.get((s, a_), pd.Series(dtype=float)).get(f, np.nan) for a_ in ages] for f in order])
    im = ax_.imshow(M, aspect="auto", cmap="RdBu_r", vmin=-1, vmax=1, interpolation="nearest")
    for i, f in enumerate(order):
        for j, a_ in enumerate(ages):
            q = st[a_].loc[f, f"q_{s}"] if f in st[a_].index else 1
            if star(q): ax_.text(j, i, star(q), ha="center", va="center", fontsize=3.4)
    ax_.set_xticks(range(len(ages))); ax_.set_xticklabels([f"D{a_}" for a_ in ages], fontsize=6, rotation=90); ax_.set_yticks([])
    ax_.set_title(f"{s} vs N2\nlog2 fold change (z for signed)", fontsize=6.5)
fig.colorbar(im, ax=[a1, a4], location="top", fraction=0.012, pad=0.03, shrink=0.4).ax.tick_params(labelsize=5)
S = R.loc[order, ["slope_N2", "slope_FAT-1", "slope_FAT-4"]].values
im2 = ad.imshow(S, aspect="auto", cmap="PuOr_r", vmin=-0.4, vmax=0.4, interpolation="nearest")
for i, f in enumerate(order):
    for j, s in ((1, "FAT-1"), (2, "FAT-4")):
        if star(R.loc[f, f"q_{s}"]): ad.text(j, i, star(R.loc[f, f"q_{s}"]), ha="center", va="center", fontsize=3.4)
ad.set_xticks(range(3)); ad.set_xticklabels(["N2", "FAT-1", "FAT-4"], fontsize=6, rotation=90); ad.set_yticks(range(n))
ad.set_yticklabels([nice(f) + ("  (z)" if signed[f] else "") for f in order], fontsize=3.3); ad.yaxis.tick_right()
ad.set_title("decline slope D3–D9\n(SD/day; * slope ≠ N2)", fontsize=6.5)
fig.colorbar(im2, ax=ad, location="top", fraction=0.012, pad=0.03, shrink=0.6).ax.tick_params(labelsize=5)
fig.savefig(f"{HERE}/figures/fc_heatmap_by_day.png", dpi=200, bbox_inches="tight"); fig.savefig(f"{HERE}/figures/fc_heatmap_by_day.pdf", bbox_inches="tight")
plt.close(fig)

# ---- smooth lines for every feature, multi-page PDF (+ first page as PNG preview)
COL = {"N2": "#000000", "FAT-1": "#0072B2", "FAT-4": "#D55E00"}; xs = np.linspace(min(ages), max(ages), 120)
PER = 20
with PdfPages(f"{HERE}/figures/all_features_lines.pdf") as pdf:
    for pg in range(0, n, PER):
        fig, axs = plt.subplots(5, 4, figsize=(7.2, 9.6), constrained_layout=True)
        for ax_, f in zip(axs.flat, order[pg:pg + PER]):
            for s in STR:
                g = F[F.strain == s].groupby("age")[f]; mu, se = g.mean(), g.sem().fillna(0); x_ = mu.index.values
                ok = np.isfinite(mu.values)
                if ok.sum() >= 2:
                    P, L, H = (PchipInterpolator(x_[ok], v[ok]) for v in (mu.values, (mu - se).values, (mu + se).values))
                    ax_.fill_between(xs, L(xs), H(xs), color=COL[s], alpha=0.15, lw=0); ax_.plot(xs, P(xs), color=COL[s], lw=0.8)
                ax_.scatter(x_, mu.values, s=4, color=COL[s], zorder=3)
            lo, hi = ax_.get_ylim(); rg = hi - lo
            for j, s in enumerate(("FAT-1", "FAT-4")):
                for a_ in ages:
                    if f in st[a_].index and st[a_].loc[f, f"q_{s}"] < 0.05: ax_.text(a_, hi + (0.02 + 0.08 * j) * rg, "*", color=COL[s], ha="center", fontsize=6)
            ax_.set_ylim(lo, hi + 0.2 * rg)
            r = R.loc[f]; ax_.set_title(f"{nice(f)}\nslope/day N2 {r.slope_N2:+.2f}, F1 {r['slope_FAT-1']:+.2f}{star(r['q_FAT-1'])}, F4 {r['slope_FAT-4']:+.2f}{star(r['q_FAT-4'])}",
                                         fontsize=4.6, color=PAL[fam(f)] if fam(f) not in ("other",) else "k")
            ax_.set_xticks(ages); ax_.set_xticklabels([str(a_) for a_ in ages], fontsize=4.5); ax_.tick_params(labelsize=4.5); ax_.spines[["top", "right"]].set_visible(False)
        for ax_ in list(axs.flat)[len(order[pg:pg + PER]):]: ax_.axis("off")
        fig.suptitle(f"All features, size-normalised (page {pg // PER + 1}/{-(-n // PER)}): N2 black, FAT-1 blue, FAT-4 orange; * daily q<0.05 vs N2; "
                     "slope = D3–D9 change in pooled SD per day, * on slope = differs from N2", fontsize=5.5)
        pdf.savefig(fig)
        if pg == 0: fig.savefig(f"{HERE}/figures/all_features_lines_p1.png", dpi=200)
        plt.close(fig)
print(n, "features;", "signed (z):", sum(signed.values()), "| slopes differing from N2 (q<0.05): FAT-1", int((R["q_FAT-1"] < 0.05).sum()), "FAT-4", int((R["q_FAT-4"] < 0.05).sum()))
print("min q FAT-1 %.3f FAT-4 %.3f" % (R["q_FAT-1"].min(), R["q_FAT-4"].min()))
