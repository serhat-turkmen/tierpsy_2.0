#!/usr/bin/env python3
"""Which Tierpsy features change most under compression? Heatmap of every feature, per setting, as % of the original run (original = 100).
Five 35 mm panel videos. Statistic = median of |feature| (absolute value: head/tail flips change signs).
 Left  : all detections of each run (what a user would see; includes any false or missed detections in either run)
 Right : matched detections only (same worm, same frame, centroid < 50 px apart in both runs; false/missed detections cannot contribute)
Extra column "rerun": original video run through the pipeline again, on the 4 well-plate videos that have one (noise floor, not the same videos).
usage: feature_heatmap.py   -> results/figures/fig8_feature_changes.png, results/codec_feature_changes.csv"""
import pathlib, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy.spatial import cKDTree
plt.style.use("/home/serhat/projects/tierpsy-tracker-1.5/tools/nature.mplstyle")
plt.rcParams.update({"font.size": 8, "figure.dpi": 150, "savefig.dpi": 150})

D = pathlib.Path("/data/recordings/DT_C_codec_test"); RES = D / "panel_res"; REF = D / "ref_panel"
COLS = [("v02", "x264\nCRF 23"), ("v03", "x264\nCRF 28"), ("v42", "x264\nCRF 30"), ("v55", "NVENC\ncq19"), ("v45", "NVENC\ncq28"), ("v51", "NVENC\ncq29"),
        ("v52", "NVENC\ncq30"), ("v53", "NVENC\ncq31"), ("v54", "NVENC\ncq32"), ("v46", "NVENC\ncq33")]
SKIP = {"worm_index", "timestamp", "well_name", "motion_mode", "food_region", "turn", "orientation_food_edge", "dist_from_food_edge"}
SKIP_PREFIX = ("d_", "coord_")           # derivatives of features and raw coordinates are not features of interest here
GROUPS = [("Speed", ("speed",)), ("Angular velocity", ("angular_velocity",)), ("Relative to body", ("relative_to",)),
          ("Size and shape", ("length", "area", "width", "quirkiness", "major_axis", "minor_axis", "head_tail")),
          ("Curvature", ("curvature",)), ("Path curvature", ("path_curvature",)), ("Posture (eigen projections)", ("eigen",))]


def group(c):
    if c.startswith("path_curvature"): return "Path curvature"
    for g, pre in GROUPS:
        if c.startswith(pre): return g
    return "Other"


def ts(f):
    t = pd.read_hdf(f, "/timeseries_data")
    return t.dropna(subset=["coord_x_body", "coord_y_body"]).reset_index(drop=True)


def feats(t):
    return [c for c in t.columns if c not in SKIP and not c.startswith(SKIP_PREFIX) and pd.api.types.is_numeric_dtype(t[c]) and t[c].notna().any()]


def one(ref, var):
    """per feature: % of original, all detections and matched only."""
    F = feats(ref); P = lambda t: np.c_[t.coord_x_body, t.coord_y_body, t.timestamp * 1e6]
    d, i = cKDTree(P(ref)).query(P(var), distance_upper_bound=50.0); ok = np.isfinite(d)
    mv, mr = var[ok], ref.iloc[i[ok]]
    out = {}
    for c in F:
        a = 100 * var[c].abs().median() / ref[c].abs().median()
        m = 100 * mv[c].abs().median() / mr[c].abs().median()
        out[c] = (a, m)
    return out, int(ok.sum()), len(ref), len(var)


rows = []
stems = sorted(p.name for p in RES.iterdir() if "-35D" in p.name)
for s in stems:
    ref = ts(REF / s / "orig_featuresN.hdf5")
    for v, _ in COLS:
        f = next((RES / s / "Results_NN").glob(v + "_*/metadata_featuresN.hdf5"))
        o, nm, nr, nv = one(ref, ts(f))
        rows += [dict(stem=s, col=v, feature=c, all=a, matched=m, n_match=nm, n_ref=nr, n_var=nv) for c, (a, m) in o.items()]
ctl = []
for sd in sorted(p for p in RES.iterdir() if "-35D" in p.name):
    f = sd / "Results_NN" / "v50_rerun_original" / "metadata_featuresN.hdf5"
    if f.exists():
        o, *_ = one(ts(REF / sd.name / "orig_featuresN.hdf5"), ts(f))
        ctl += [dict(stem=sd.name, col="v50", feature=c, all=a, matched=m) for c, (a, m) in o.items()]
R = pd.DataFrame(rows + ctl); R.to_csv("results/codec_feature_changes_long.csv", index=False)
M = {k: R.groupby(["feature", "col"])[k].mean().unstack() for k in ("all", "matched")}
order = [v for v, _ in COLS] + ["v50"]
feat_all = sorted(set(R.feature))
# keep features present in every compressed column
for k in M: M[k] = M[k].reindex(columns=order)
dev = (M["all"][[v for v, _ in COLS]] - 100).abs().max(axis=1)
gdict = {c: group(c) for c in feat_all}
rank = pd.DataFrame({"g": pd.Series(gdict), "dev": dev, "dev_all": (M["all"][[v for v, _ in COLS]] - 100).abs().max(axis=1)})
gorder = [g for g, _ in GROUPS] + ["Other"]
rank["gi"] = rank.g.map({g: i for i, g in enumerate(gorder)})
rank = rank.sort_values(["gi", "dev"], ascending=[True, False]); feat_sorted = rank.index.tolist()
out = pd.concat({k: M[k].loc[feat_sorted] for k in M}, axis=1); out.to_csv("results/codec_feature_changes.csv")

H = len(feat_sorted); fig, axs = plt.subplots(1, 1, figsize=(6.4, 0.2 * H + 3.2)); axs = [axs]
cmap = plt.get_cmap("RdBu_r"); LIM = 10
for ax, k, ttl in zip(axs, ("all",), ("All detections of each run",)):
    X = M[k].loc[feat_sorted, order].values - 100
    ax.imshow(np.clip(X, -LIM, LIM), cmap=cmap, vmin=-LIM, vmax=LIM, aspect="auto")
    for i in range(X.shape[0]):
        for j in range(X.shape[1]):
            if np.isfinite(X[i, j]): ax.text(j, i, f"{X[i, j]:+.0f}" if abs(X[i, j]) >= 10 else f"{X[i, j]:+.1f}", ha="center", va="center", fontsize=5.5,
                                             color="white" if abs(X[i, j]) > 6.5 else "#333")
    ax.set_xticks(range(len(order))); ax.set_xticklabels([l for _, l in COLS] + ["same video\nrerun*"], fontsize=7)
    ax.axvline(len(COLS) - .5, color="k", lw=1); ax.xaxis.tick_top(); ax.set_title(ttl, fontsize=9, pad=30); ax.tick_params(length=0)
axs[0].set_yticks(range(H)); axs[0].set_yticklabels(feat_sorted, fontsize=6)
# group separators and labels
g = rank.loc[feat_sorted, "g"].values
for i in range(1, H):
    if g[i] != g[i - 1]:
        for ax in axs: ax.axhline(i - .5, color="k", lw=.8)
for gg in dict.fromkeys(g):
    idx = np.where(g == gg)[0]; axs[0].text(len(order) - .35, idx.mean(), gg, rotation=-90, va="center", ha="left", fontsize=7, fontweight="bold")
cb = fig.colorbar(plt.cm.ScalarMappable(norm=plt.Normalize(-LIM, LIM), cmap=cmap), ax=axs, orientation="horizontal", fraction=.02, pad=.02, aspect=60)
cb.set_label("change from original run (original = 100%), % — colour clipped at ±10%")
fig.suptitle("Which features change most under compression? Five 35 mm videos, median of |feature|", fontsize=9, y=1.012)
fig.text(.01, -.012, "* the same five original videos run through the pipeline a second time (noise floor of the tracker itself).", fontsize=6.5)
fig.savefig("results/figures/fig8_feature_changes.png", bbox_inches="tight"); print("wrote fig8", H, "features")
tab = out["matched"][[v for v, _ in COLS]] - 100
print("top 12 changed (matched), max |change| over settings:"); print(tab.abs().max(axis=1).sort_values(ascending=False).head(12).round(1).to_string())
print("\nper-setting median |change| over features, all / matched:")
print(pd.DataFrame({"all": (M["all"][[v for v, _ in COLS]] - 100).abs().median(), "matched": (M["matched"][[v for v, _ in COLS]] - 100).abs().median()}).round(2).to_string())
print("rerun noise floor median |change| all/matched:", (M["all"].v50 - 100).abs().median().round(2), (M["matched"].v50 - 100).abs().median().round(2))
