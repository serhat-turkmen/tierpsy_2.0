#!/usr/bin/env python3
"""Dead and live adults per plate and day, and a survival proxy per strain (env `tierpsy`):  python dead_counts.py
Dead adults: dead worms from clean_tracks.py (~/dtc_<day>_nobg_clean/dead_worms.csv) whose skeleton length is adult
(>= 700 um D01-D02, >= 1000 um from D03; the summaries' adult cutoffs). Live adults: per frame, the number of skeletons in
the cleaned data (dead and outside-plate tracks already removed) of adult length; the plate value is the 95th percentile over
frames (how many adults are visible together; robust to brief losses). Survival proxy: live adults per plate relative to the
strain's mean on the first day. Protocol (Serhat): same worms followed, no FUDR, transfers to new plates every ~2 days (dead
worms stay behind), so dead counts reset at transfers and the live count is the survival measure.
Writes dead_live_by_plate.csv and figures/dead_live_by_day.{png,pdf}."""
import glob, os, re, numpy as np, pandas as pd, h5py
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); H = os.path.expanduser("~")
NAME = re.compile(r"_(TL|TM|BL|BM|BR)_(N2|FAT-1|FAT-4)_D(\d+)_(r\d|exp\d+)")
adult = lambda age: 700 if age <= 2 else 1000
rows = []
for day_dir in sorted(glob.glob(f"{H}/dtc_d0*_nobg_clean")):
    dead = pd.read_csv(f"{day_dir}/dead_worms.csv") if os.path.exists(f"{day_dir}/dead_worms.csv") else pd.DataFrame(columns=["video", "len_px"])
    for f in sorted(glob.glob(f"{day_dir}/*/Results_NN/*/metadata_featuresN.hdf5")):
        name = os.path.basename(os.path.dirname(f)).replace("_cropped", ""); m = NAME.search(name)
        if not m or m.group(4) == "exp12500": continue
        age = int(m.group(3)); h = h5py.File(f, "r"); t = h["trajectories_data"]; mpp = float(t.attrs["microns_per_pixel"])
        tt = t[:]; ok = tt["skeleton_id"] >= 0; S = h["skeleton"][:][tt["skeleton_id"][ok]]
        Lum = np.linalg.norm(np.diff(S, axis=1), axis=2).sum(1) * mpp
        fr = tt["frame_number"][ok]; ad = np.isfinite(Lum) & (Lum >= adult(age))
        per_frame = np.bincount(fr[ad], minlength=int(fr.max()) + 1)
        dv = dead[dead.video == name]
        if "worm_like" in dv.columns: dv = dv[dv.worm_like.astype(str) == "True"]                  # appearance check (recount_dead.py)
        nd = int((dv.len_px * mpp >= adult(age)).sum()) if len(dv) else 0
        rows.append(dict(age=age, strain=m.group(2), cam=m.group(1), plate=m.group(4), video=name,
                         live_adults=float(np.percentile(per_frame[per_frame > 0], 95)) if (per_frame > 0).any() else 0.0,
                         dead_adults=nd, dead_all=len(dv)))
P = pd.DataFrame(rows); P["dead_frac"] = P.dead_adults / (P.dead_adults + P.live_adults)
base = P[P.age == P.age.min()].groupby("strain").live_adults.mean(); P["survival_proxy"] = P.live_adults / P.strain.map(base)
P.to_csv(f"{HERE}/dead_live_by_plate.csv", index=False)

plt.style.use("/home/serhat/projects/tierpsy-tracker-1.5/tools/nature.mplstyle")
STR = ["N2", "FAT-1", "FAT-4"]; COL = {"N2": "#000000", "FAT-1": "#0072B2", "FAT-4": "#D55E00"}; MRK = {"N2": "o", "FAT-1": "s", "FAT-4": "^"}
ages = sorted(P.age.unique()); rng = np.random.default_rng(0)
fig, axs = plt.subplots(1, 3, figsize=(7.2, 2.4), constrained_layout=True)
for ax, (col, lab) in zip(axs, [("dead_adults", "Dead adults per plate"), ("live_adults", "Live adults per plate"), ("survival_proxy", "Live adults (rel. to D1)")]):
    for j, s in enumerate(STR):
        d = P[P.strain == s]; mu = d.groupby("age")[col].mean(); off = (j - 1) * 0.15
        ax.plot(mu.index + off, mu.values, color=COL[s], lw=0.9, marker=MRK[s], ms=3.5, label=s)
        ax.scatter(d.age + off + rng.uniform(-0.04, 0.04, len(d)), d[col], s=7, marker=MRK[s], facecolor="white", edgecolor=COL[s], lw=0.6, zorder=3)
    ax.set_xticks(ages); ax.set_xticklabels([f"D{a}" for a in ages]); ax.set_ylabel(lab); ax.spines[["top", "right"]].set_visible(False)
    ax.text(-0.22, 1.04, "abc"[list(axs).index(ax)], transform=ax.transAxes, fontweight="bold", fontsize=8)
axs[0].legend(frameon=False, fontsize=6); axs[2].axhline(1, color="0.7", lw=0.5, ls="--")
fig.savefig(f"{HERE}/figures/dead_live_by_day.png", dpi=300); fig.savefig(f"{HERE}/figures/dead_live_by_day.pdf")
pd.set_option("display.width", 200)
print(P.groupby(["age", "strain"])[["dead_adults", "dead_all", "live_adults", "survival_proxy"]].agg(["mean", "sum"]).round(2).to_string())
