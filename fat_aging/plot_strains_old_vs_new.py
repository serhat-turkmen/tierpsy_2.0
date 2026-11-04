#!/usr/bin/env python3
"""strain_by_day for every optimised day: original vs optimized on the same axes, and optimized only (env `tierpsy`).
Original  = FATaging_D0x results as in build_features_table.py (D01 0.90, D02 0.85, D03 0.72, D04 0.70, D06+ 0.72; background on).
Optimized = ~/dtc_d0x_nobg_clean (D01 1.10, D02 0.90, D03 0.80, D04+ size rule 970/median length; background off; still junk removed).
Same per-video measure as build_features_table.py: per-worm median over tracks >= 250 frames, then median over worms.
Writes figures/strain_by_day_old_vs_new.{png,pdf}, figures/strain_by_day_optimized.{png,pdf}, strain_by_day_old_vs_new.csv."""
import glob, os, re
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = "/data/recordings/DT_C_new"
MIN_TRACK = 250
NAME = re.compile(r"_(TL|TM|BL|BM|BR)_(N2|FAT-1|FAT-4)_D(\d+)_r(\d)(?:_cropped)?$")
FEATS = ["length", "speed_midbody", "angular_velocity_midbody", "curvature_std_midbody"]
OLD = {1: f"{ROOT}/FATaging_D01_*_cropped/Results_NN/*", 2: f"{ROOT}/FATaging_D02_*_cropped_sf085/Results_NN/*",
       3: f"{ROOT}/FATaging_D03_*_cropped_sf072/Results_NN/*", 4: f"{ROOT}/FATaging_D04_*_cropped_sf070/Results_NN/*",
       6: f"{ROOT}/FATaging_D06_*_sf072/Results_NN/*", 7: f"{ROOT}/FATaging_D07*_sf072/Results_NN/*",
       8: f"{ROOT}/FATaging_D08_*_sf072/Results_NN/*", 9: f"{ROOT}/FATaging_D09_*_sf072/Results_NN/*"}
NEW = {a: os.path.expanduser(f"~/dtc_d{a:02d}_nobg_clean/*/Results_NN/*") for a in (1, 2, 3, 4, 6, 7, 8, 9)}   # optimised days that exist
NEW = {a: p for a, p in NEW.items() if glob.glob(p)}; OLD = {a: p for a, p in OLD.items() if a in NEW}

def per_video(d):   # identical to build_features_table.per_worm + its per-video medians
    t = pd.read_hdf(f"{d}/metadata_featuresN.hdf5", "/timeseries_data", columns=["worm_index"] + FEATS)
    n = t.groupby("worm_index").size(); t = t[t.worm_index.isin(n[n >= MIN_TRACK].index)]
    t = t.assign(speed_abs=t.speed_midbody.abs(), angvel_abs=t.angular_velocity_midbody.abs(), moving=(t.speed_midbody.abs() > 20).astype(float))
    t["speed_bl"] = t.speed_abs / t.groupby("worm_index").length.transform("median")          # body lengths per second
    g = t.groupby("worm_index"); w = g[["length", "speed_abs", "speed_bl", "angvel_abs", "curvature_std_midbody"]].median(); w["moving"] = g["moving"].mean()
    av = w.angvel_abs.median()
    return dict(tracks_kept=len(w), length_um=w.length.median(), speed_um_s=w.speed_abs.median(), speed_bl_s=w.speed_bl.median(),
                angvel_deg_s=np.degrees(av) if av < 20 else av, curv_std=w.curvature_std_midbody.median(), frac_moving=w.moving.median())

rows = []
for stage, pats in (("original", OLD), ("optimized", NEW)):
    for age, pat in pats.items():
        for d in sorted(glob.glob(pat)):
            m = NAME.search(os.path.basename(d))
            if m and os.path.exists(f"{d}/metadata_featuresN.hdf5") and int(m.group(3)) == age:
                rows.append(dict(stage=stage, age=age, cam=m.group(1), strain=m.group(2), round=int(m.group(4)), **per_video(d)))
df = pd.DataFrame(rows); df.to_csv(f"{HERE}/strain_by_day_old_vs_new.csv", index=False)

plt.style.use("/home/serhat/projects/tierpsy-tracker-1.5/tools/nature.mplstyle")
STRAINS = ["N2", "FAT-1", "FAT-4"]; COL = {"N2": "#000000", "FAT-1": "#0072B2", "FAT-4": "#D55E00"}; MRK = {"N2": "o", "FAT-1": "s", "FAT-4": "^"}
PANELS = [("length_um", "Body length (µm)"), ("speed_um_s", "Speed, midbody (µm/s)"), ("frac_moving", "Fraction of time moving"),
          ("angvel_deg_s", "Angular velocity (°/s)"), ("tracks_kept", "Tracks ≥10 s (n per video)"), ("curv_std", "Midbody curvature s.d.")]
fig, axs = plt.subplots(2, 3, figsize=(7.2, 4.6), constrained_layout=True); rng = np.random.default_rng(0)
for ax, (col, lab) in zip(axs.flat, PANELS):
    for s in STRAINS:
        for stage, ls, off, fill in (("original", "--", -0.12, False), ("optimized", "-", 0.12, True)):
            d = df[(df.strain == s) & (df.stage == stage)]; m = d.groupby("age")[col].mean()
            ax.plot(m.index + off, m.values, color=COL[s], lw=0.9 if fill else 0.7, ls=ls, alpha=1 if fill else 0.6, zorder=2)
            ax.scatter(d.age + off + rng.uniform(-0.04, 0.04, len(d)), d[col], s=9, marker=MRK[s], zorder=3, linewidth=0.6,
                       facecolor=COL[s] if fill else "white", edgecolor=COL[s] if not fill else "white")
    A = sorted(df.age.unique()); ax.set_xticks(A); ax.set_xticklabels([f"D{a}" for a in A]); ax.set_xlim(min(A) - 0.4, max(A) + 0.4); ax.set_ylabel(lab)
    ax.spines[["top", "right"]].set_visible(False)
h = [plt.Line2D([], [], color=COL[s], marker=MRK[s], lw=0.9, ms=3.5, label=s) for s in STRAINS]
h += [plt.Line2D([], [], color="0.4", ls="--", lw=0.7, marker="o", mfc="white", ms=3.5, label="original"),
      plt.Line2D([], [], color="0.4", ls="-", lw=0.9, marker="o", ms=3.5, label="optimized")]
axs.flat[-1].legend(handles=h, frameon=False, loc="upper right", fontsize=6)
fig.savefig(f"{HERE}/figures/strain_by_day_old_vs_new.pdf"); fig.savefig(f"{HERE}/figures/strain_by_day_old_vs_new.png", dpi=200)
# optimized only: the result figure (adds speed per body length)
P2 = [("length_um", "Body length (µm)"), ("speed_um_s", "Speed, midbody (µm/s)"), ("speed_bl_s", "Speed (body lengths/s)"),
      ("frac_moving", "Fraction of time moving"), ("angvel_deg_s", "Angular velocity (°/s)"), ("curv_std", "Midbody curvature s.d.")]
fig, axs = plt.subplots(2, 3, figsize=(7.2, 4.6), constrained_layout=True); A = sorted(df.age.unique())
for ax, (col, lab) in zip(axs.flat, P2):
    for s_ in STRAINS:
        d = df[(df.strain == s_) & (df.stage == "optimized")]; m = d.groupby("age")[col].mean()
        ax.plot(m.index, m.values, color=COL[s_], lw=0.9, zorder=2)
        ax.scatter(d.age + rng.uniform(-0.07, 0.07, len(d)), d[col], s=9, marker=MRK[s_], facecolor=COL[s_], edgecolor="white", linewidth=0.3, zorder=3)
    ax.set_xticks(A); ax.set_xticklabels([f"D{a}" for a in A]); ax.set_xlim(min(A) - 0.4, max(A) + 0.4); ax.set_ylabel(lab); ax.spines[["top", "right"]].set_visible(False)
axs.flat[-1].legend(handles=[plt.Line2D([], [], color=COL[s_], marker=MRK[s_], lw=0.9, ms=3.5, label=s_) for s_ in STRAINS], frameon=False, loc="upper right", fontsize=6)
fig.savefig(f"{HERE}/figures/strain_by_day_optimized.pdf"); fig.savefig(f"{HERE}/figures/strain_by_day_optimized.png", dpi=200)
pd.set_option("display.width", 200)
T = df.groupby(["age", "strain", "stage"])[[c for c, _ in PANELS]].mean().unstack("stage")
for c, _ in PANELS:
    T[(c, "change_%")] = 100 * (T[(c, "optimized")] / T[(c, "original")] - 1)
print(T.round(2).sort_index(axis=1).to_string())
