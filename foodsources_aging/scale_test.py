#!/usr/bin/env python3
"""Food-sources aging D01 scale test -> scale_test.csv (env `tierpsy`). Same metrics as fat_aging/d04_scale_test.py.
Scales 0.90 / 1.00 (scaletest sessions) vs 1.10 (main run), background off, one full video per group."""
import sys, os, h5py, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "fat_aging"))
import clean_tracks as ct
ROOT = "/data/recordings/DT_C_new"
VIDS = [("OP50", "20261031_1614_80_TM_OP50"), ("NA22", "20261031_1614_44_TL_NA22"), ("NA22toOP50", "20261031_1614_83_BM_NA22toOP50"),
        ("HB101toOP50", "20261031_1614_46_TR_HB101toOP50"), ("HB101", "20261031_1624_44_TL_HB101")]
RUNS = [(0.90, "FoodSourcesAging_D01_scaletest_sf090"), (1.00, "FoodSourcesAging_D01_scaletest_sf100"), (1.10, "FoodSourcesAging_D01")]
def stats(p):
    nf, info, good, still = ct.keep_ids(p, 0.0, 20); ids = {i for d in good for i in d["ids"]}
    t = h5py.File(p, "r")["trajectories_data"][:]; ok = t["skeleton_id"] >= 0; fr = t["frame_number"][ok]; w = t["worm_index_joined"][ok]
    keep = np.isin(w, list(ids)); tl = {i: (w == i).sum() for i in np.unique(w[keep])}
    long = np.isin(w, [i for i, n in tl.items() if n >= 250]) & keep; C = np.array([d["cov"] for d in info])
    return dict(track_pieces=len(np.unique(w)), individuals=len(info), worms_per_frame=round(long.sum() / len(np.unique(fr)), 1), individuals_ge50=int((C >= 0.5).sum()))
rows = []
for g, stem in VIDS:
    for sf, sess in RUNS:
        p = f"{ROOT}/{sess}/Results_NN/{stem}/metadata_featuresN.hdf5"
        rows.append(dict(group=g, scale=sf, **stats(p)))
R = pd.DataFrame(rows); R.to_csv(f"{HERE}/scale_test.csv", index=False)
pd.set_option("display.width", 160); print(R.to_string(index=False))
