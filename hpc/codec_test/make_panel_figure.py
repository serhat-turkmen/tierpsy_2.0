#!/usr/bin/env python3
"""Panel figure: pass/fail matrix (11 videos x 5 candidates, failed criteria lettered) + compression ratio per candidate.
Reads results/codec_panel_scores.csv, results/codec_panel_sizes_*.csv. usage: python hpc/codec_test/make_panel_figure.py"""
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.style.use("/home/serhat/projects/tierpsy-tracker-1.5/tools/nature.mplstyle")
plt.rcParams.update({"font.size": 9, "figure.dpi": 150, "savefig.dpi": 150})
BLUE, ORANGE, GREY = "#2a78d6", "#eb6834", "#8a8a86"
import sys
SC = sys.argv[1] if len(sys.argv) > 1 else "results/codec_panel_scores.csv"; OUT = sys.argv[2] if len(sys.argv) > 2 else "results/figures/fig6_panel_matrix.png"
d = pd.read_csv(SC)
CODE = {"c_tracks": "T", "c_conc": "C", "c_dup": "D", "c_rec": "R", "c_len": "L", "c_spd": "S", "c_rho": "ρ", "c_curv": "K"}
ORDER = ["X23", "X28", "X30", "N28", "N33"]
LAB = {"X23": "x264\nCRF 23", "X28": "x264\nCRF 28", "X30": "x264\nCRF 30", "N28": "NVENC\ncq28", "N33": "NVENC\ncq33"}
REG = {"35D1": "35 mm D1", "35D3": "35 mm D3", "35D10": "35 mm D10", "35D30": "35 mm D30", "6wD10": "6-well D10", "6wD30": "6-well D30",
       "24wD1": "24-well D1", "24wD3": "24-well D3", "96wD1": "96-well D1", "96wD3": "96-well D3"}
d["reg"] = d.stem.str.extract(r"-(\d+w?D\d+)-")[0].map(REG)
d["reg"] = d.reg + d.groupby(["reg", "cand"]).cumcount().map(lambda i: "" if i == 0 else f" ({i+1})")
stems = d.drop_duplicates("stem").sort_values("reg").stem.tolist()
# order rows by regime size
key = {r: i for i, r in enumerate(REG.values())}
rows = sorted(d.drop_duplicates("stem").itertuples(), key=lambda r: (key[r.reg.split(" (")[0]], r.stem))
stems = [r.stem for r in rows]; names = [r.reg for r in rows]
fig, (a, b) = plt.subplots(1, 2, figsize=(10.5, 4.8), gridspec_kw={"width_ratios": [1.15, 1]})
for i, s in enumerate(stems):
    for j, c in enumerate(ORDER):
        r = d[(d.stem == s) & (d.cand == c)].iloc[0]; ok = bool(r.all_ok)
        a.add_patch(plt.Rectangle((j, i), .94, .94, fc=BLUE if ok else ORANGE, alpha=.9 if ok else .85, lw=0))
        a.text(j + .47, i + .47, "pass" if ok else "".join(CODE[k] for k in CODE if not r[k]), ha="center", va="center", color="white", fontsize=8.5, fontweight="bold")
a.set_xlim(0, 5); a.set_ylim(len(stems), 0); a.set_xticks(np.arange(5) + .47); a.set_xticklabels([LAB[c] for c in ORDER])
a.set_yticks(np.arange(len(stems)) + .47); a.set_yticklabels(names); a.xaxis.tick_top(); a.tick_params(length=0)
for sp in a.spines.values(): sp.set_visible(False)
tot = d.groupby("cand").all_ok.sum()
a.set_xlabel("passes all: " + "   ".join(f"{LAB[c].replace(chr(10),' ')} {int(tot[c])}/11" for c in ["X23", "N28", "N33"]), fontsize=8)
a.text(0, len(stems) + 1.15, "Failed criteria: T tracks  C max concurrent  D duplicates  R recall  L length  S body speed  ρ speed correlation  K curvature", fontsize=7.5, color=GREY, transform=a.transData)
# compression ratio
o = pd.read_csv("results/codec_panel_sizes_original.csv", header=None, names=["stem", "orig"]).set_index("stem").orig
v = pd.read_csv("results/codec_panel_sizes_variants.csv", header=None, names=["stem", "variant", "b"])
v["cand"] = v.variant.str.split("_").str[0].map({"v02": "X23", "v03": "X28", "v42": "X30", "v45": "N28", "v46": "N33"}); v["ratio"] = v.stem.map(o) / v.b
for j, c in enumerate(ORDER):
    y = v[v.cand == c].ratio.values; x = j + np.linspace(-.18, .18, len(y))
    b.scatter(x, np.sort(y), s=22, color=BLUE, zorder=3); b.hlines(np.median(y), j - .3, j + .3, color="black", lw=1.4, zorder=4)
    b.text(j, np.median(y) * 0.72, f"{np.median(y):.0f}×", ha="center", fontsize=8)
b.set_yscale("log"); b.set_xticks(range(5)); b.set_xticklabels([LAB[c] for c in ORDER]); b.set_ylabel("times smaller than the original video"); b.set_ylim(5, 2500)
b.set_title("Space saved, one dot per video (bar = median)", fontsize=9)
fig.tight_layout(); fig.savefig(OUT, bbox_inches="tight"); print("ok")
