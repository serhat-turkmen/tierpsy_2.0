#!/usr/bin/env python3
"""Plate-level Tierpsy 256 values for D01 before vs after clean_tracks.py (env `tierpsy`).
Writes d01_cleanup_compare.csv (every feature, every video, before/after) and figures/d01_cleanup_compare.png
(key features per video, before vs after, by strain) and prints the strain means + how the strain differences change."""
import glob, os, numpy as np, pandas as pd
import matplotlib as mpl; mpl.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__))
def read(tag):
    fs = glob.glob(f"{HERE}/tierpsy256_d01_{tag}/features_summary*.csv")[0]
    def r(p):
        t = open(p).read().split("\n"); i = [k for k, x in enumerate(t) if x.startswith("file_id")][0]; return pd.read_csv(p, skiprows=i)
    F, N = r(fs), r(fs.replace("features_summary", "filenames_summary"))
    F["video"] = F.file_id.map(dict(zip(N.file_id, N.filename.map(os.path.basename)))).str.replace("_featuresN.hdf5", "", regex=False)
    m = F.video.str.extract(r"_(?P<cam>TL|TM|BM)_(?P<strain>N2|FAT-1|FAT-4)_D01_(?P<rnd>r\d)")
    return pd.concat([F, m], axis=1).set_index("video").drop(columns="file_id")
B, A = read("nobg"), read("nobg_clean")
feat = [c for c in B.columns if c not in ("cam", "strain", "rnd") and c in A.columns]
long = pd.concat([B[feat].assign(stage="before"), A[feat].assign(stage="after")]).reset_index()
long.to_csv(f"{HERE}/d01_cleanup_compare.csv", index=False)
KEY = [k for k in ["length_w_backward_10th", "speed_w_forward_90th", "speed_head_tip_w_forward_50th", "curvature_midbody_w_forward_abs_50th",
                   "angular_velocity_head_tip_abs_50th", "path_coverage_head", "motion_mode_forward_fraction", "motion_mode_backward_fraction",
                   "motion_mode_paused_fraction"] if k in feat]   # tierpsy_256 has no plain length/speed 50th; DT_C has no width
order = ["N2", "FAT-1", "FAT-4"]
pd.set_option("display.width", 200)
tab = pd.concat({s: pd.DataFrame({"before": B[B.strain == s][KEY].mean(), "after": A[A.strain == s][KEY].mean()}) for s in order}, axis=1)
print("strain means (3 videos each):"); print(tab.round(3).to_string())
# how the strain difference changes, in units of the pooled per-video SD
def eff(F, s):
    a, b = F[F.strain == s][feat].astype(float), F[F.strain == "N2"][feat].astype(float)
    sd = np.sqrt((a.var() + b.var()) / 2).replace(0, np.nan); return (a.mean() - b.mean()) / sd
for s in ("FAT-1", "FAT-4"):
    eb, ea = eff(B, s), eff(A, s); ok = eb.notna() & ea.notna()
    print(f"{s} vs N2 (all {ok.sum()} features): |effect|>2 before {int((eb[ok].abs()>2).sum())}, after {int((ea[ok].abs()>2).sum())}; "
          f"same sign {np.mean(np.sign(eb[ok])==np.sign(ea[ok])):.0%}; corr before/after {np.corrcoef(eb[ok], ea[ok])[0,1]:.2f}")
plt.style.use(os.path.expanduser("~/projects/tierpsy-tracker-1.5/tools/nature.mplstyle"))
fig, axs = plt.subplots(1, len(KEY), figsize=(2.0 * len(KEY), 2.6))
COL = {"N2": "#555555", "FAT-1": "#0072B2", "FAT-4": "#D55E00"}
for ax, k in zip(axs, KEY):
    for j, s in enumerate(order):
        vb, va = B[B.strain == s][k], A[A.strain == s].reindex(B[B.strain == s].index)[k]
        for x0, y0, y1 in zip([j] * len(vb), vb.values, va.values):
            ax.plot([j - 0.15, j + 0.15], [y0, y1], color=COL[s], lw=0.8, alpha=0.8)
        ax.scatter([j - 0.15] * len(vb), vb, s=10, facecolor="white", edgecolor=COL[s], lw=0.8, zorder=3)
        ax.scatter([j + 0.15] * len(va), va, s=10, color=COL[s], zorder=3)
    ax.set_xticks(range(3)); ax.set_xticklabels(order, rotation=45); ax.set_title(k.replace("motion_mode_", "").replace("_", " "), fontsize=7)
axs[0].text(0.02, 0.98, "open = before\nfilled = after", transform=axs[0].transAxes, va="top", fontsize=6)
fig.tight_layout(); fig.savefig(f"{HERE}/figures/d01_cleanup_compare.png", dpi=200); fig.savefig(f"{HERE}/figures/d01_cleanup_compare.pdf")
print("key:", KEY)
