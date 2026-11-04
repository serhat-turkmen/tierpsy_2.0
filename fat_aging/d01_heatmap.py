#!/usr/bin/env python3
"""One age day (env DAY, default D01; D01 = scale 1.10, D02 = 0.90, both background off; ~/dtc_<day>_<TAG>): Tierpsy 256 summary + heatmap of N2 / FAT-1 / FAT-4.
Same filters as feature_summary_256.py for D01 (tracks >= 250 frames, per-worm mean length >= 700 um); the track-cleanup step
(>=50% individuals, still junk) is NOT applied yet. Run with the `tierpsy` env."""
import glob, os, re, shutil
import numpy as np, pandas as pd
import matplotlib as mpl; mpl.use("Agg")
import matplotlib.pyplot as plt
from scipy.cluster.hierarchy import linkage, leaves_list
from scipy.spatial.distance import pdist
from tierpsy.summary.collect import calculate_summaries

HERE = os.path.dirname(os.path.abspath(__file__))
TAG = os.environ.get("TAG", "nobg")   # "nobg" = raw DT_C output, "nobg_clean" = after clean_tracks.py
DAY = os.environ.get("DAY", "D01"); day = DAY.lower()   # any age day: DAY=D02 TAG=nobg_clean python d01_heatmap.py
SRC = os.path.expanduser(f"~/dtc_{day}_{TAG}"); OUT = f"{HERE}/tierpsy256_{day}_{TAG}"
if not glob.glob(f"{OUT}/features_summary*.csv"):
    shutil.rmtree(OUT, ignore_errors=True); links = f"{OUT}/links"; os.makedirs(links)
    for f in glob.glob(f"{SRC}/*/Results_NN/*/metadata_featuresN.hdf5"):
        os.symlink(f, f"{links}/{os.path.basename(os.path.dirname(f)).replace('_cropped', '')}_featuresN.hdf5")
    calculate_summaries(root_dir=links, feature_type="tierpsy", summary_type="plate", is_manual_index=False, abbreviate_features=False,
                        dorsal_side_known=False, select_feat="tierpsy_256", n_parallel=2, filter_time_min="250", filter_travel_min="",
                        filter_time_units="frame_numbers", filter_distance_units="microns", filter_length_min=("700" if int(DAY[1:]) <= 2 else "1000"), filter_length_max="3000",
                        filter_width_min="", filter_width_max="")
    for f in glob.glob(f"{links}/*summary*.csv"): os.replace(f, f"{OUT}/{os.path.basename(f)}")

def read(p):
    t = open(p).read().split("\n"); i = [k for k, x in enumerate(t) if x.startswith("file_id")][0]; return pd.read_csv(p, skiprows=i)
fs = glob.glob(f"{OUT}/features_summary*.csv")[0]; Fi, Ni = read(fs), read(fs.replace("features_summary", "filenames_summary"))
Fi["name"] = Fi.file_id.map(dict(zip(Ni.file_id, Ni.filename.map(os.path.basename))))
m = Fi.name.str.extract(r"_(?P<cam>TL|TM|BM|BL|BR)_(?P<strain>N2|FAT-1|FAT-4)_" + DAY + r"_(?P<rnd>r\d)"); F = pd.concat([Fi, m], axis=1).dropna(subset=["strain"])
feat = [c for c in F.columns if c not in ("file_id", "name", "cam", "strain", "rnd")]
X = F[feat].astype(float); X = X.loc[:, X.isna().mean() < 0.2]; X = X.fillna(X.median()); X = X.loc[:, X.std() > 0]
Z = (X - X.mean()) / X.std()
order = [(s, c) for s in ("N2", "FAT-1", "FAT-4") for c in sorted(F.cam.unique())]
idx = {(r.strain, r.cam): i for i, r in F.reset_index(drop=True).iterrows()}
Zv = Z.reset_index(drop=True).loc[[idx[o] for o in order if o in idx]]; Zv.index = [f"{s} {c}" for s, c in order if (s, c) in idx]
Zs = Z.assign(strain=F.strain.values).groupby("strain").mean().loc[["N2", "FAT-1", "FAT-4"]]
D = pd.DataFrame({"FAT-1 - N2": Zs.loc["FAT-1"] - Zs.loc["N2"], "FAT-4 - N2": Zs.loc["FAT-4"] - Zs.loc["N2"]}).T

groups = pd.read_csv(os.path.expanduser("~/tierpsy-tools-python/tierpsytools/extras/feature_groups.csv"), index_col=0)
src = open(f"{HERE}/plot_feature_heatmap.py").read(); ns = {}
exec(src[src.index("DOMAIN_MAP = {"):src.index("DOMAINS = [")], ns); DOMAIN_MAP = ns["DOMAIN_MAP"]
DOMAINS = ['morphology', 'curvature', 'speed', 'angular velocity', 'radial velocity', 'path', 'motion mode / turn', 'other']
PAL = ["#E69F00", "#56B4E9", "#009E73", "#F0E442", "#0072B2", "#D55E00", "#CC79A7", "#999999"]
dom = {f: DOMAIN_MAP.get(groups.loc[f, "group_label"], "other") if f in groups.index else "other" for f in Zv.columns}
short = lambda s: (s.replace("relative_to_", "rel.").replace("_abs", "").replace("motion_mode_", "mm.").replace("curvature", "curv")
                   .replace("_velocity", ".vel").replace("_norm", "n").replace("angular", "ang").replace("radial", "rad"))
feats, bounds = [], []
for d in DOMAINS:
    fl = [f for f in Zv.columns if dom[f] == d]
    if not fl: continue
    if len(fl) > 2: fl = [fl[i] for i in leaves_list(linkage(pdist(Zs[fl].T.values, "correlation"), "average"))]
    feats += fl; bounds.append((d, len(feats) - len(fl), len(feats)))
n = len(feats)
plt.style.use(os.path.expanduser("~/projects/tierpsy-tracker-1.5/tools/nature.mplstyle"))
fig = plt.figure(figsize=(9, 0.115 * n + 2)); gs = fig.add_gridspec(1, 4, width_ratios=[0.25, 9, 3, 2], wspace=0.05)
axf, a0, a1, a2 = (fig.add_subplot(g) for g in gs)
for d, i0, i1 in bounds:
    axf.add_patch(plt.Rectangle((0, i0), 1, i1 - i0, color=PAL[DOMAINS.index(d)], lw=0)); axf.text(-0.15, (i0 + i1) / 2, f"{d} ({i1 - i0})", ha="right", va="center", fontsize=6.5)
axf.set_xlim(0, 1); axf.set_ylim(n, 0); axf.axis("off")
for a_, M, lab, lim in ((a0, Zv[feats].T, "z-score, each D01 video", 2.0), (a1, Zs[feats].T, "z-score, strain mean", 2.0), (a2, D[feats].T, "strain - N2 (z)", 1.5)):
    im = a_.imshow(M.values, aspect="auto", cmap="RdBu_r", vmin=-lim, vmax=lim, interpolation="nearest")
    a_.set_xticks(range(M.shape[1])); a_.set_xticklabels(M.columns, rotation=90, fontsize=6); a_.set_title(lab, fontsize=8)
    for _, i0, _ in bounds[1:]: a_.axhline(i0 - 0.5, color="k", lw=0.5)
    fig.colorbar(im, ax=a_, fraction=0.03, pad=0.02, shrink=0.3, location="top").ax.tick_params(labelsize=5)
for x in (2.5, 5.5): a0.axvline(x, color="k", lw=0.8)
a0.set_yticks(range(n)); a0.set_yticklabels([short(f) for f in feats], fontsize=3.6); a1.set_yticks([]); a2.set_yticks([])
fig.suptitle(f"{DAY} - {TAG}", fontsize=9, y=1.035); fig.savefig(f"{HERE}/figures/{day}_heatmap_{TAG}.png", dpi=170, bbox_inches="tight"); fig.savefig(f"{HERE}/figures/{day}_heatmap_{TAG}.pdf", bbox_inches="tight")
pd.concat([Zs[feats].T, D[feats].T, pd.Series({f: dom[f] for f in feats}, name="family")], axis=1).to_csv(f"{HERE}/{day}_heatmap_{TAG}_zmeans.csv")
print(n, "features,", len(F), "videos;", Fi.name.tolist() if len(F) < 9 else "9 videos ok")
