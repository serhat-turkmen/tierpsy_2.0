#!/usr/bin/env python3
"""Tierpsy 256 features: percent change of each setting against the original run, five 35 mm panel videos.
Per video: 100 * (setting - original) / |original| for each of the 256 summary features, then the mean over the five videos.
Colour clipped at +-10%; the number in each cell is the unclipped mean. Output: results/figures/fig10_tierpsy256_changes.png, results/codec_tierpsy256_changes.csv
usage (tierpsy env or DT_C): heatmap256_codec.py"""
import glob, os, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.style.use("/home/serhat/projects/tierpsy-tracker-1.5/tools/nature.mplstyle")
R = "results/tierpsy256_codec"; SET = ["rerun", "cq19", "cq28", "cq29", "cq30", "cq31", "cq32"]


def read(name):
    f = glob.glob(f"{R}/{name}/features_summary_tierpsy_256_*.csv")[0]; fn = glob.glob(f"{R}/{name}/filenames_summary_tierpsy_256_*.csv")[0]
    sk = lambda p: [k for k, x in enumerate(open(p).read().split("\n")) if x.startswith("file_id")][0]
    F = pd.read_csv(f, skiprows=sk(f)); N = pd.read_csv(fn, skiprows=sk(fn))
    F["stem"] = F.file_id.map(dict(zip(N.file_id, N.filename.map(lambda p: os.path.basename(p).replace("_featuresN.hdf5", "")))))
    return F.drop(columns="file_id").set_index("stem").sort_index().astype(float)


O = read("orig"); ch = {}
for s in SET:
    V = read(s).reindex(O.index)
    ch[s] = (100 * (V - O) / O.abs().replace(0, np.nan)).mean()
C = pd.DataFrame(ch)[SET]; C = C.dropna(how="all")
FAM = [("Motion mode", "motion_mode"), ("Path curvature", "path_curvature"), ("Relative to body", "relative_to"), ("Curvature", "curvature"),
       ("Angular velocity", "angular_velocity"), ("Speed", "speed"), ("Size and shape", ("length", "width", "area", "quirk", "major", "minor", "head_tail")),
       ("Posture (eigen)", "eigen")]


def fam(c):
    c = c[2:] if c.startswith("d_") else c            # derivative features sit in the family of their base feature
    for g, k in FAM:
        if (c.startswith(k) if isinstance(k, tuple) else k in c): return g
    return "Other"


C["g"] = [fam(c) for c in C.index]; order = [g for g, _ in FAM] + ["Other"]
C["gi"] = C.g.map({g: i for i, g in enumerate(order)}); C["base"] = [c[2:] if c.startswith("d_") else c for c in C.index]; C = C.sort_values(["gi", "base", "gi"], kind="stable").drop(columns="base")
C.drop(columns="gi").to_csv("results/codec_tierpsy256_changes.csv")
X = C[SET].values; H = len(C); LIM = 10; cmap = plt.get_cmap("RdBu_r")
fig, ax = plt.subplots(figsize=(4.6, 0.135 * H + 2.2))
ax.imshow(np.clip(X, -LIM, LIM), cmap=cmap, vmin=-LIM, vmax=LIM, aspect="auto")
for i in range(H):
    for j in range(len(SET)):
        if np.isfinite(X[i, j]): ax.text(j, i, f"{X[i, j]:+.0f}" if abs(X[i, j]) >= 10 else f"{X[i, j]:+.1f}", ha="center", va="center", fontsize=4.6, color="white" if abs(X[i, j]) > 6.5 else "#333")
ax.set_xticks(range(len(SET))); ax.set_xticklabels(["same video\nrerun*"] + ["NVENC\n" + s for s in SET[1:]], fontsize=6); ax.xaxis.tick_top(); ax.tick_params(length=0)
ax.set_yticks(range(H)); ax.set_yticklabels(C.index, fontsize=3.8)
g = C.g.values
for i in range(1, H):
    if g[i] != g[i - 1]: ax.axhline(i - .5, color="k", lw=.7)
for gg in dict.fromkeys(g):
    idx = np.where(g == gg)[0]; ax.text(len(SET) - .4, idx.mean(), gg, rotation=-90, va="center", ha="left", fontsize=6, fontweight="bold")
cb = fig.colorbar(plt.cm.ScalarMappable(norm=plt.Normalize(-LIM, LIM), cmap=cmap), ax=ax, orientation="horizontal", fraction=.012, pad=.01, aspect=40)
cb.set_label("change from original run, % (mean of 5 videos; colour clipped at ±10%)", fontsize=6); cb.ax.tick_params(labelsize=6)
ax.set_title(f"Tierpsy 256 features, NVENC against original ({H} features with values, 5 videos)", fontsize=7, pad=30)
fig.text(.02, -.004, "* the original videos run through the pipeline a second time (noise floor).", fontsize=5)
fig.savefig("results/figures/fig10_tierpsy256_changes.png", dpi=200, bbox_inches="tight"); print("wrote", H, "features;", "median |change|:", C[SET].abs().median().round(2).to_dict())
print("share of features changed by > 5%:", (C[SET].abs() > 5).mean().round(3).to_dict())
