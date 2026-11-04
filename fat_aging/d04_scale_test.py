#!/usr/bin/env python3
"""D04 N2 / FAT-1 full-video scale test -> d04_scale_test.csv (env `tierpsy`). Settings: original 0.70 background on,
0.70 / 0.75 / 0.80 background off (~/dtc_d04_sf070, ~/dtc_d04_sf075, ~/dtc_d04_nobg). Per video: track pieces, individuals
(track_quality chaining), worms per frame in tracks >= 250 frames after still-junk removal, individuals tracked >= 50%."""
import sys, glob, os, h5py, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import clean_tracks as ct
from viewer_day import day_items
def stats(p):
    nf, info, good, still = ct.keep_ids(p, 0.0, 20); ids = {i for d in good for i in d["ids"]}
    t = h5py.File(p, "r")["trajectories_data"][:]; ok = t["skeleton_id"] >= 0; fr = t["frame_number"][ok]; w = t["worm_index_joined"][ok]
    keep = np.isin(w, list(ids)); tl = {i: (w == i).sum() for i in np.unique(w[keep])}; long = np.isin(w, [i for i, n in tl.items() if n >= 250]) & keep
    C = np.array([d["cov"] for d in info])
    return dict(track_pieces=len(np.unique(w)), individuals=len(info), worms_per_frame=round(long.sum() / len(np.unique(fr)), 1), individuals_ge50=int((C >= 0.5).sum()))
RUNS = [("0.70, background on (original)", None), ("0.70, background off", "~/dtc_d04_sf070"), ("0.75, background off", "~/dtc_d04_sf075"), ("0.80, background off", "~/dtc_d04_nobg")]
rows = []
for i in day_items("D04"):
    if "FAT-4" in i["name"]: continue
    for name, root in RUNS:
        p = i["feat"] if root is None else (glob.glob(f"{os.path.expanduser(root)}/*/Results_NN/{i['stem']}/metadata_featuresN.hdf5") or [None])[0]
        if p: rows.append(dict(video=i["name"][14:].replace("_D04", ""), setting=name, **stats(p)))
R = pd.DataFrame(rows); R.to_csv(f"{HERE}/d04_scale_test.csv", index=False)
pd.set_option("display.width", 160); print(R.to_string(index=False))
