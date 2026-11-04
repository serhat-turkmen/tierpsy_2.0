#!/usr/bin/env python3
"""Scale test with the D01-D02 filters of the fat-aging analysis (env `tierpsy`) -> scale_test_filtered.csv.
Cleaned data (fat_aging/clean_tracks.py: outside-plate, still junk, dead removed; ~/dtc_foodsources_clean) then
tracks >= 250 frames and per-worm mean length <= 3000 um, no adult minimum (fat-aging D01-D02 used 700 um; dropped here).
dup_pct = share of detections with another detection within 10 px (same worm detected twice) in the filtered set."""
import os, h5py, numpy as np, pandas as pd
from scipy.spatial import cKDTree
MIN_LEN = 0   # no adult cutoff (Serhat 2026-11-01); fat-aging D01-D02 used 700 um
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.expanduser("~/dtc_foodsources_clean")
VIDS = [("OP50", "20261031_1614_80_TM_OP50"), ("NA22", "20261031_1614_44_TL_NA22"), ("NA22toOP50", "20261031_1614_83_BM_NA22toOP50"),
        ("HB101toOP50", "20261031_1614_46_TR_HB101toOP50"), ("HB101", "20261031_1624_44_TL_HB101")]
RUNS = [(0.90, "FoodSourcesAging_D01_scaletest_sf090"), (1.00, "FoodSourcesAging_D01_scaletest_sf100"), (1.10, "FoodSourcesAging_D01")]
rows = []
for g, stem in VIDS:
    for sf, sess in RUNS:
        f = h5py.File(f"{ROOT}/{sess}/Results_NN/{stem}/metadata_featuresN.hdf5", "r")
        t = f["trajectories_data"][:]; ts = f["timeseries_data"][:]; ok = t["skeleton_id"] >= 0
        w = t["worm_index_joined"][ok]; fr = t["frame_number"][ok]; L = ts["length"][ok]; x = t["coord_x"][ok]; y = t["coord_y"][ok]
        ids = np.unique(w); keep = []
        for i in ids:
            m = w == i; l = np.nanmean(L[m]) if np.isfinite(L[m]).any() else np.nan
            if m.sum() >= 250 and MIN_LEN <= l <= 3000: keep.append(i)
        k = np.isin(w, keep); nfr = len(np.unique(fr)); dup = 0
        fk, xk, yk = fr[k], x[k], y[k]
        for ff in np.unique(fk)[::25]:
            p = np.c_[xk[fk == ff], yk[fk == ff]]
            if len(p) > 1: dup += len({a for a, b in cKDTree(p).query_pairs(10)} | {b for a, b in cKDTree(p).query_pairs(10)})
        n_sampled = len(np.unique(fk)[::25])
        rows.append(dict(group=g, scale=sf, worms_per_frame=round(k.sum() / nfr, 1), individuals=len(keep),
                         dup_pct=round(100 * dup / max(k.sum() / nfr * n_sampled, 1), 1)))
R = pd.DataFrame(rows); R.to_csv(f"{HERE}/scale_test_filtered.csv", index=False)
print(R.pivot(index="group", columns="scale", values=["worms_per_frame", "individuals", "dup_pct"]).to_string())
