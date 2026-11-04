#!/usr/bin/env python3
"""Line graphs over all days for the features in each catch-up category (env `tierpsy`):  python plot_category_lines.py [FAT-4|FAT-1]
Categories (first vs last day, plot_catchup.py, size-normalised set): catching up, persistent, emerging, reversed. For each
category the 3 strongest features (catching up: largest gap closed; persistent: largest last-day gap; emerging: largest last-day
gap; reversed: largest sign flip) are drawn as raw strain trajectories: line = strain mean per day, dots = plates. Shows whether a
gap closes because the mutant changes or because N2 does. Writes figures/category_lines_<strain>.{png,pdf}."""
import glob, os, re, sys, numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); S = sys.argv[1] if len(sys.argv) > 1 else "FAT-4"; TAG = os.environ.get("TAG", "norm")
SUF = "" if TAG == "nobg_clean" else f"_{TAG}"
C = pd.read_csv(f"{HERE}/catchup_{S}{SUF}.csv", index_col=0); dz = [c for c in C.columns if c.startswith("dz_D")]; first, last = dz[0], dz[-1]
pick = {"catching up": C[C.category == "catching up"].sort_values("catch_up", ascending=False),
        "persistent": C[C.category == "persistent"].assign(k=lambda d: d[last].abs()).sort_values("k", ascending=False),
        "emerging": C[C.category == "emerging"].assign(k=lambda d: d[last].abs()).sort_values("k", ascending=False),
        "reversed": C[C.category == "reversed"].assign(k=lambda d: (d[first] - d[last]).abs()).sort_values("k", ascending=False)}
pick = {k: v.head(3) for k, v in pick.items() if len(v)}

def read(p):
    t = open(p).read().split("\n"); i = [k for k, x in enumerate(t) if x.startswith("file_id")][0]; return pd.read_csv(p, skiprows=i)
parts = []
for d in sorted(glob.glob(f"{HERE}/tierpsy256_d0*_{TAG}/")):
    fs = glob.glob(f"{d}features_summary*.csv")
    if not fs: continue
    F, N = read(fs[0]), read(fs[0].replace("features_summary", "filenames_summary"))
    F["name"] = F.file_id.map(dict(zip(N.file_id, N.filename.map(os.path.basename)))); parts.append(F)
F = pd.concat(parts, ignore_index=True)
m = F.name.str.extract(r"_(?P<strain>N2|FAT-1|FAT-4)_D(?P<age>\d+)_(?P<rnd>r\d|exp\d+)"); F = pd.concat([F, m], axis=1).dropna(subset=["strain"])
F = F[F.rnd != "exp12500"]; F["age"] = F.age.astype(int); ages = sorted(F.age.unique())

short = lambda s: (s.replace("relative_to_", "rel.").replace("_abs", "").replace("motion_mode_", "").replace("curvature", "curv").replace("_norm", "")
                   .replace("_velocity", " vel.").replace("angular", "ang.").replace("radial", "rad.").replace("_w_forward", " fwd").replace("_w_backward", " bwd").replace("_", " "))
plt.style.use("/home/serhat/projects/tierpsy-tracker-1.5/tools/nature.mplstyle")
COL = {"N2": "#000000", "FAT-1": "#0072B2", "FAT-4": "#D55E00"}; MRK = {"N2": "o", "FAT-1": "s", "FAT-4": "^"}
CC = {"catching up": "#009E73", "persistent": "#D55E00", "emerging": "#CC79A7", "reversed": "#0072B2"}
rows = list(pick); fig, axs = plt.subplots(len(rows), 3, figsize=(7.2, 1.95 * len(rows) + 0.3), constrained_layout=True, squeeze=False)
rng = np.random.default_rng(0)
for r, cat in enumerate(rows):
    for c in range(3):
        ax = axs[r, c]
        if c >= len(pick[cat]): ax.axis("off"); continue
        f = pick[cat].index[c]
        for j, s in enumerate(("N2", "FAT-1", "FAT-4")):
            d = F[F.strain == s]; mu = d.groupby("age")[f].mean(); off = (j - 1) * 0.12
            ax.plot(mu.index + off, mu.values, color=COL[s], lw=0.9 if s in ("N2", S) else 0.5, alpha=1 if s in ("N2", S) else 0.45, zorder=2)
            ax.scatter(d.age + off + rng.uniform(-0.04, 0.04, len(d)), d[f], s=5, marker=MRK[s], facecolor="white", edgecolor=COL[s], lw=0.5,
                       alpha=1 if s in ("N2", S) else 0.45, zorder=3)
        ax.set_xticks(ages); ax.set_xticklabels([f"D{a}" for a in ages], fontsize=5.5); ax.spines[["top", "right"]].set_visible(False)
        g = pick[cat].loc[f]
        ax.set_title(f"{short(f)}\n{S}−N2: {g[first]:+.1f} → {g[last]:+.1f} z", fontsize=5.6)
        if c == 0: ax.set_ylabel(cat, color=CC[cat], fontsize=7, fontweight="bold")
h = [plt.Line2D([], [], color=COL[s], marker=MRK[s], lw=0.9, ms=3, mfc="white", label=s) for s in ("N2", "FAT-1", "FAT-4")]
fig.legend(handles=h, loc="outside upper center", ncol=3, frameon=False, fontsize=6)
fig.suptitle(f"{S} vs N2: features by how the difference changes from D{ages[0]} to D{ages[-1]} (size-normalised; dots = plates)", fontsize=7)
fig.savefig(f"{HERE}/figures/category_lines_{S}.png", dpi=300); fig.savefig(f"{HERE}/figures/category_lines_{S}.pdf")
print(S, {k: list(v.index) for k, v in pick.items()})
