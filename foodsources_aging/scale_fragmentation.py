#!/usr/bin/env python3
"""Fragmentation at each scale (env `tierpsy`) -> scale_fragmentation.csv + scale_fragmentation.png.
Cleaned data, filters: tracks >= 250 frames, length <= 3000 um, NO adult cutoff. Per video: track pieces, pieces per worm (hand-count midpoint),
median track duration, share of detections in tracks lasting >= 50% of the video."""
import os, h5py, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
MIN_LEN = 0   # no adult cutoff (Serhat 2026-11-01); fat-aging D01-D02 used 700 um
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.expanduser("~/dtc_foodsources_clean")
STYLE = os.path.expanduser("~/projects/tierpsy-tracker-1.5/tools/nature.mplstyle")
if os.path.exists(STYLE): plt.style.use(STYLE)
VIDS = [("OP50", "20261031_1614_80_TM_OP50", 26.5), ("NA22", "20261031_1614_44_TL_NA22", 15.5), ("NA22toOP50", "20261031_1614_83_BM_NA22toOP50", 22.5),
        ("HB101toOP50", "20261031_1614_46_TR_HB101toOP50", 27), ("HB101", "20261031_1624_44_TL_HB101", 18)]   # hand-count low-end midpoints
RUNS = [(0.90, "FoodSourcesAging_D01_scaletest_sf090"), (1.00, "FoodSourcesAging_D01_scaletest_sf100"), (1.10, "FoodSourcesAging_D01")]
rows = []
for g, stem, hand in VIDS:
    for sf, sess in RUNS:
        f = h5py.File(f"{ROOT}/{sess}/Results_NN/{stem}/metadata_featuresN.hdf5", "r")
        t = f["trajectories_data"][:]; L = f["timeseries_data"][:]["length"]; ok = t["skeleton_id"] >= 0
        w = t["worm_index_joined"][ok]; fr = t["frame_number"][ok]; l = L[ok]; nfr = fr.max() - fr.min() + 1
        dur = {}; 
        for i in np.unique(w):
            m = w == i; ll = np.nanmean(l[m]) if np.isfinite(l[m]).any() else np.nan
            if m.sum() >= 250 and MIN_LEN <= ll <= 3000: dur[i] = fr[m].max() - fr[m].min() + 1
        d = np.array(list(dur.values())); inlong = sum(1 for i, x in dur.items() if x >= 0.5 * nfr)
        n_det = {i: (w == i).sum() for i in dur}; tot = sum(n_det.values())
        rows.append(dict(group=g, scale=sf, hand_worms=hand, tracks=len(d), tracks_per_worm=round(len(d) / hand, 1),
                         median_track_s=round(float(np.median(d)) / 25, 0), longest_track_s=round(d.max() / 25, 0),
                         pct_detections_in_long_tracks=round(100 * sum(n for i, n in n_det.items() if dur[i] >= 0.5 * nfr) / tot, 0)))
R = pd.DataFrame(rows); R.to_csv(f"{HERE}/scale_fragmentation.csv", index=False)
print(R.to_string(index=False)); print(R.groupby("scale")[["tracks_per_worm", "median_track_s", "pct_detections_in_long_tracks"]].median().round(1))
fig, axs = plt.subplots(1, 3, figsize=(14, 4.2)); cols = {0.90: "#1f6f8b", 1.00: "#e69f00", 1.10: "#c0392b"}; gs = [v[0] for v in VIDS]
for ax, (col, lab) in zip(axs, [("tracks_per_worm", "Tracks per worm (1 = no fragmentation)"), ("median_track_s", "Median track duration (s) of 300 s"), ("pct_detections_in_long_tracks", "Detections in tracks ≥ 150 s (%)")]):
    for k, sf in enumerate([0.90, 1.00, 1.10]):
        ax.bar(np.arange(5) + (k - 1) * 0.27, [R[(R.group == g) & (R.scale == sf)][col].iloc[0] for g in gs], 0.27, color=cols[sf], label=f"scale {sf:.2f}")
    ax.set_xticks(range(5)); ax.set_xticklabels(gs, rotation=25, ha="right"); ax.set_title(lab, fontsize=10)
axs[0].legend(frameon=False); fig.tight_layout(); fig.savefig(f"{HERE}/scale_fragmentation.png", dpi=110)
