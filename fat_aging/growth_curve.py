#!/usr/bin/env python3
"""Growth curve and specific growth rate (SGR) of adult body length, N2 / FAT-1 / FAT-4, D01...D09. `tierpsy` env.
Per video: median length of adult worms (tracks >= 250 frames, mean length >= 700 um D01-D02 / 1000 um from D03, as in feature_summary_256.py).
SGR between consecutive recorded days = ln(L_t2 / L_t1) / (t2 - t1), in % per day. Writes figures/growth_curve.png, growth_sgr.csv."""
import glob, os, re
import numpy as np, pandas as pd
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
plt.style.use(os.path.expanduser("~/projects/tierpsy-tracker-1.5/tools/nature.mplstyle"))
COL = {"N2": "#000000", "FAT-1": "#0072B2", "FAT-4": "#D55E00"}
MRK = {"N2": "o", "FAT-1": "s", "FAT-4": "^"}
LMIN = {"d01_d02": 700, "d03_plus": 1000}
rows = []
for grp, lmin in LMIN.items():
    for p in sorted(glob.glob(f"{HERE}/tierpsy256/{grp}/links/*_featuresN.hdf5")):
        nm = os.path.basename(p)
        m = re.search(r"_(TL|TM|BL|BM|BR)_(N2|FAT-1|FAT-4)_D(\d+)_(r\d|exp\d+)", nm)
        if not m or m.group(4) == "exp12500":
            continue
        ts = pd.read_hdf(p, "/timeseries_data", columns=["worm_index", "length"])
        g = ts.groupby("worm_index")
        keep = g.size()[lambda x: x >= 250].index
        L = g.length.mean().loc[keep]
        ad = L[L >= lmin]
        rows.append({"cam": m.group(1), "strain": m.group(2), "age": int(m.group(3)), "rnd": m.group(4), "n_adults": len(ad),
                     "length_um": ad.median(), "length_mean_um": ad.mean()})
R = pd.DataFrame(rows).sort_values(["strain", "age"])
R.to_csv(f"{HERE}/growth_length_per_video.csv", index=False)
M = R.groupby(["strain", "age"]).length_um.agg(["mean", "std", "count"]).reset_index()
sgr = []
for s, d in M.groupby("strain"):
    d = d.sort_values("age")
    for (_, a), (_, b) in zip(d.iloc[:-1].iterrows(), d.iloc[1:].iterrows()):
        dt = b.age - a.age
        # per-video-pair SGR is not defined (different plates per round), so use the day means; spread from the 3 videos propagated
        v = 100 * np.log(b["mean"] / a["mean"]) / dt
        se = 100 * np.sqrt((a["std"] / a["mean"]) ** 2 / a["count"] + (b["std"] / b["mean"]) ** 2 / b["count"]) / dt
        sgr.append({"strain": s, "from": int(a.age), "to": int(b.age), "days": int(dt), "sgr_pct_per_day": v, "se": se})
S = pd.DataFrame(sgr)
S.to_csv(f"{HERE}/growth_sgr.csv", index=False)
print(S.round(2).to_string())

fig, axs = plt.subplots(1, 2, figsize=(10.5, 4))
ax = axs[0]
for s in COL:
    d = R[R.strain == s]; mm = M[M.strain == s]
    ax.scatter(d.age + {"N2": -.1, "FAT-1": 0, "FAT-4": .1}[s], d.length_um, s=14, color=COL[s], marker=MRK[s], alpha=.6, lw=0)
    ax.errorbar(mm.age, mm["mean"], yerr=mm["std"], color=COL[s], lw=1.5, capsize=2, label=s)
ax.set_xlabel("Age (day)"); ax.set_ylabel("Adult body length, median (µm)"); ax.legend(frameon=False); ax.set_title("Growth curve", fontsize=9)
ax = axs[1]
w = 0.26
for k, s in enumerate(COL):
    d = S[S.strain == s]
    ax.bar(np.arange(len(d)) + (k - 1) * w, d.sgr_pct_per_day, w, yerr=d.se, color=COL[s], error_kw=dict(lw=.8), label=s)
lab = [f"D{a}→D{b}" for a, b in zip(S[S.strain == "N2"]["from"], S[S.strain == "N2"]["to"])]
ax.set_xticks(range(len(lab))); ax.set_xticklabels(lab, rotation=45, ha="right", fontsize=7)
ax.axhline(0, color="k", lw=.6); ax.set_ylabel("Specific growth rate (% per day)"); ax.set_title("SGR = ln(L2/L1) / Δt", fontsize=9)
fig.tight_layout(); fig.savefig(f"{HERE}/figures/growth_curve.png", dpi=170); fig.savefig(f"{HERE}/figures/growth_curve.pdf")
