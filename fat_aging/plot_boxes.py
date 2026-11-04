#!/usr/bin/env python3
"""Worm-level box plots per strain and day (optimised, cleaned DT_C data; env `tierpsy`).
Box = all worms of a strain on that day pooled over its 3 plates (per-worm values; tracks >= 250 frames, worm length
700 um D01-D02 / 1000 um from D03 (progeny, no FUDR) to 3000 um, as in the plate summaries). Dots = the 3 plate medians (plates are the statistical unit). Size-dependent
measures are per body length (L = the worm's median length). Writes figures/boxes_by_day.{png,pdf} and worms_by_day.csv."""
import glob, os, re, numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); FPS = 25
NAME = re.compile(r"_(TL|TM|BL|BM|BR)_(N2|FAT-1|FAT-4)_D(\d+)_(r\d|exp\d+)")
COLS = ["worm_index", "timestamp", "length", "speed", "motion_mode", "angular_velocity_head_tip", "curvature_head", "curvature_midbody",
        "relative_to_head_base_radial_velocity_head_tip", "path_curvature_midbody"]

def worms(f, LMIN=700):
    t = pd.read_hdf(f, "/timeseries_data", columns=COLS)
    n = t.groupby("worm_index").size(); t = t[t.worm_index.isin(n[n >= 250].index)]
    L = t.groupby("worm_index").length.transform("median"); t = t[(L >= LMIN) & (L <= 3000)]; L = L.loc[t.index]
    t = t.assign(speed_bl=t.speed.abs() / L, curv_head=t.curvature_head.abs() * L, curv_mid=t.curvature_midbody.abs() * L,
                 head_sweep=t.relative_to_head_base_radial_velocity_head_tip.abs() / L, path_curv=t.path_curvature_midbody.abs() * L,
                 angv=np.degrees(t.angular_velocity_head_tip.abs()) if t.angular_velocity_head_tip.abs().median() < 20 else t.angular_velocity_head_tip.abs())
    out = []
    for w, g in t.groupby("worm_index"):
        mm = g.motion_mode.values; valid = ~np.isnan(mm); dur_min = valid.sum() / FPS / 60
        paused = mm == 0; starts = np.sum(paused[1:] & ~paused[:-1]) if len(mm) > 1 else 0
        rev = np.sum((mm[1:] == -1) & (mm[:-1] != -1)) if len(mm) > 1 else 0
        out.append(dict(length_um=g.length.median(), speed_bl=g.speed_bl.median(), frac_paused=np.nanmean(paused[valid]) if valid.any() else np.nan,
                        pause_rate=starts / dur_min if dur_min > 0 else np.nan, frac_backward=np.nanmean(mm[valid] == -1) if valid.any() else np.nan,
                        reversal_rate=rev / dur_min if dur_min > 0 else np.nan, angv_head=g.angv.median(), curv_head=g.curv_head.median(),
                        curv_mid=g.curv_mid.median(), head_sweep=g.head_sweep.median(), path_curv=g.path_curv.median(), frames=len(g)))
    return pd.DataFrame(out)

rows = []
for f in sorted(glob.glob(os.path.expanduser("~/dtc_d0*_nobg_clean/*/Results_NN/*/metadata_featuresN.hdf5"))):
    m = NAME.search(os.path.basename(os.path.dirname(f)))
    if not m or m.group(4).startswith("exp12500"): continue
    w = worms(f, 700 if int(m.group(3)) <= 2 else 1000).assign(cam=m.group(1), strain=m.group(2), age=int(m.group(3)), plate=m.group(4))
    rows.append(w)
W = pd.concat(rows, ignore_index=True); W.to_csv(f"{HERE}/worms_by_day.csv", index=False)

plt.style.use("/home/serhat/projects/tierpsy-tracker-1.5/tools/nature.mplstyle")
STR = ["N2", "FAT-1", "FAT-4"]; COL = {"N2": "#000000", "FAT-1": "#0072B2", "FAT-4": "#D55E00"}; MRK = {"N2": "o", "FAT-1": "s", "FAT-4": "^"}
PANELS = [("length_um", "Body length (µm)"), ("speed_bl", "Speed (body lengths s$^{-1}$)"), ("frac_paused", "Fraction of time paused"),
          ("pause_rate", "Pauses per min"), ("reversal_rate", "Reversals per min"), ("frac_backward", "Fraction of time backward"),
          ("angv_head", "Head angular velocity (° s$^{-1}$)"), ("head_sweep", "Head sweep (body lengths s$^{-1}$)"), ("curv_head", "Head curvature (×L)"),
          ("curv_mid", "Midbody curvature (×L)"), ("path_curv", "Path curvature (×L, log)")]
ages = sorted(W.age.unique()); rng = np.random.default_rng(1)
fig, axs = plt.subplots(3, 4, figsize=(7.2, 5.6), constrained_layout=True)        # 183 mm, Nature double column
for n_, (ax, (col, lab)) in enumerate(zip(axs.flat, PANELS)):
    for j, s in enumerate(STR):
        pos = [k + (j - 1) * 0.27 for k in range(len(ages))]
        data = [W[(W.strain == s) & (W.age == a)][col].dropna().values for a in ages]
        for k, v in enumerate(data):                                                  # every worm = one dot
            ax.scatter(pos[k] + rng.uniform(-0.09, 0.09, len(v)), v, s=0.8, color=COL[s], alpha=0.35, lw=0, zorder=1, rasterized=True)
        b = ax.boxplot(data, positions=pos, widths=0.22, patch_artist=True, showfliers=False, whis=(5, 95),
                       boxprops=dict(facecolor="none", edgecolor=COL[s], lw=0.6), medianprops=dict(color=COL[s], lw=1.0),
                       whiskerprops=dict(color=COL[s], lw=0.5), capprops=dict(color=COL[s], lw=0.5))
        pm = W[W.strain == s].groupby(["age", "plate"])[col].median().reset_index()
        for k, a in enumerate(ages):
            v = pm[pm.age == a][col]; ax.scatter([pos[k]] * len(v), v, s=9, marker=MRK[s], facecolor="white", edgecolor=COL[s], lw=0.7, zorder=3)
    lo, hi = np.nanpercentile(W[col], [1, 99])
    if col == "path_curv":                       # spans >2 decades (near-stationary worms have very curved paths): log axis
        ax.set_yscale("log"); ax.set_ylim(max(lo, 1e-2) / 1.3, hi * 1.3)
    else:
        ax.set_ylim(max(lo - 0.05 * (hi - lo), 0 if W[col].min() >= 0 else -np.inf), hi + 0.05 * (hi - lo))   # 1-99th pct of worms
    ax.set_xticks(range(len(ages))); ax.set_xticklabels([f"D{a}" for a in ages]); ax.set_ylabel(lab); ax.spines[["top", "right"]].set_visible(False)
    ax.text(-0.3, 1.04, "abcdefghijk"[n_], transform=ax.transAxes, fontweight="bold", fontsize=8, va="bottom")
ax = axs.flat[-1]; ax.axis("off")
ax.legend(handles=[plt.Line2D([], [], ls="", marker=MRK[s], mfc="white", mec=COL[s], ms=4, label=s) for s in STR], frameon=False, loc="upper left", fontsize=6.5,
          title="large marker = plate median\nsmall dots = individual worms\nbox = IQR, whiskers 5–95%\naxes: 1–99th percentile of worms", title_fontsize=5.5)
fig.savefig(f"{HERE}/figures/boxes_by_day.png", dpi=300); fig.savefig(f"{HERE}/figures/boxes_by_day.pdf", dpi=300)
print(W.groupby(["age", "strain"]).size().unstack().to_string())
