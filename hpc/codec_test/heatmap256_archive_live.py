#!/usr/bin/env python3
"""Tierpsy 256 features: original against the two recommended settings, archive (x264 CRF 23) and live (NVENC cq33).
Five 35 mm panel videos. Colour = percent change from the original (per video 100*(setting-orig)/|orig|, mean of the 5 videos, clipped at +-10%).
Cell text = "percent change (value)", value = mean over the 5 videos of the feature in that setting; first column = original value.
Output: results/figures/fig11_tierpsy256_archive_live.png, results/codec_tierpsy256_archive_live.csv
usage: heatmap256_archive_live.py [sd]   "sd": colour = change in units of the feature's SD across the 5 original videos (default: percent change)   (needs results/tierpsy256_codec/{orig,crf23,cq33} from summary256_codec.py)"""
import glob, os, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.style.use("/home/serhat/projects/tierpsy-tracker-1.5/tools/nature.mplstyle")
import sys
SD = len(sys.argv) > 1 and sys.argv[1] == "sd"; TAG = "_sd" if SD else ""
R = "results/tierpsy256_codec"; SET = [("crf23", "Archive\nx264 CRF 23"), ("cq33", "Live\nNVENC cq33")]


def read(name):
    f = glob.glob(f"{R}/{name}/features_summary_tierpsy_256_*.csv")[0]; fn = glob.glob(f"{R}/{name}/filenames_summary_tierpsy_256_*.csv")[0]
    sk = lambda p: [k for k, x in enumerate(open(p).read().split("\n")) if x.startswith("file_id")][0]
    F = pd.read_csv(f, skiprows=sk(f)); N = pd.read_csv(fn, skiprows=sk(fn))
    F["stem"] = F.file_id.map(dict(zip(N.file_id, N.filename.map(lambda p: os.path.basename(p).replace("_featuresN.hdf5", "")))))
    return F.drop(columns="file_id").set_index("stem").sort_index().astype(float)


O = read("orig"); ch, val = {}, {"orig": O.mean()}
for s, _ in SET:
    V = read(s).reindex(O.index); ch[s] = ((V - O) / O.std(ddof=1).replace(0, np.nan)).mean() if SD else (100 * (V - O) / O.abs().replace(0, np.nan)).mean(); val[s] = V.mean()
C = pd.DataFrame(ch); V = pd.DataFrame(val); keep = C.dropna(how="all").index; C, V = C.loc[keep], V.loc[keep]
FAM = [("Motion mode", "motion_mode"), ("Path curvature", "path_curvature"), ("Relative to body", "relative_to"), ("Curvature", "curvature"),
       ("Angular velocity", "angular_velocity"), ("Speed", "speed"), ("Size and shape", ("length", "width", "area", "quirk", "major", "minor", "head_tail")), ("Posture (eigen)", "eigen")]


def fam(c):
    c = c[2:] if c.startswith("d_") else c
    for g, k in FAM:
        if (c.startswith(k) if isinstance(k, tuple) else k in c): return g
    return "Other"


order = [g for g, _ in FAM] + ["Other"]; g = pd.Series([fam(c) for c in C.index], index=C.index)
base = pd.Series([c[2:] if c.startswith("d_") else c for c in C.index], index=C.index)
idx = pd.DataFrame({"gi": g.map({k: i for i, k in enumerate(order)}), "b": base}).sort_values(["gi", "b"]).index
C, V, g = C.loc[idx], V.loc[idx], g.loc[idx]
out = pd.concat({"pct_change": C, "value": V}, axis=1); out["family"] = g; out.to_csv(f"results/codec_tierpsy256_archive_live{TAG}.csv")
fmt = lambda x: "nan" if not np.isfinite(x) else (f"{x:.3g}" if abs(x) < 1e4 else f"{x:.2e}")
H = len(C); LIM = 1 if SD else 100; cmap = plt.get_cmap("RdBu_r")
fig, ax = plt.subplots(figsize=(5.2, 0.135 * H + 2.2))
X = C[[s for s, _ in SET]].values
ax.imshow(np.vstack([np.full((1, 3), np.nan)])[:0].reshape(0, 3) if False else np.c_[np.full(H, np.nan), np.clip(X, -LIM, LIM)], cmap=cmap, vmin=-LIM, vmax=LIM, aspect="auto")
ax.imshow(np.c_[np.zeros(H), np.zeros(H), np.zeros(H)], cmap="gray_r", vmin=0, vmax=40, aspect="auto", alpha=0)       # keep geometry
for i in range(H):
    ax.add_patch(plt.Rectangle((-.5, i - .5), 1, 1, color="#f2f2f2", lw=0))
    ax.text(0, i, f"({fmt(V['orig'].iloc[i])})", ha="center", va="center", fontsize=4.4, color="#333")
    for j, (s, _) in enumerate(SET, start=1):
        x = X[i, j - 1]
        if np.isfinite(x): ax.text(j, i, (f"{x:+.2f}" if SD else f"{x:+.1f}") + f" ({fmt(V[s].iloc[i])})", ha="center", va="center", fontsize=4.4, color="white" if abs(x) > .65 * LIM else "#333")
ax.set_xticks(range(3)); ax.set_xticklabels(["Original\n(value)"] + [l for _, l in SET], fontsize=6); ax.xaxis.tick_top(); ax.tick_params(length=0)
ax.set_xlim(-.5, 2.5); ax.set_ylim(H - .5, -.5)
ax.set_yticks(range(H)); ax.set_yticklabels(C.index, fontsize=3.8); ax.axvline(.5, color="k", lw=.8)
gv = g.values
for i in range(1, H):
    if gv[i] != gv[i - 1]: ax.axhline(i - .5, color="k", lw=.7)
for gg in dict.fromkeys(gv):
    ix = np.where(gv == gg)[0]; ax.text(2.55, ix.mean(), gg, rotation=-90, va="center", ha="left", fontsize=6, fontweight="bold")
cb = fig.colorbar(plt.cm.ScalarMappable(norm=plt.Normalize(-LIM, LIM), cmap=cmap), ax=ax, orientation="horizontal", fraction=.012, pad=.01, aspect=40)
cb.set_label(("change from the original in SDs of the feature across the 5 original videos; colour clipped at ±1 SD" if SD else "change from the original, % (mean of 5 videos; colour clipped at ±100%)") + "; in brackets: feature value", fontsize=5.5); cb.ax.tick_params(labelsize=6)
ax.set_title(f"Tierpsy 256 features: original, archive and live setting ({H} features with values, five 35 mm videos)", fontsize=6.5, pad=30)
fig.savefig(f"results/figures/fig{12 if SD else 11}_tierpsy256_archive_live{TAG}.png", dpi=200, bbox_inches="tight")
print("wrote", H, "features; median |change|:", C.abs().median().round(2).to_dict(), "; >5%:", (C.abs() > (.5 if SD else 5)).mean().round(3).to_dict())
