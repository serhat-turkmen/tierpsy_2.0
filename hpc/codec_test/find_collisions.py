#!/usr/bin/env python3
"""Find frames where two worms touch/overlap in the ORIGINAL run (skeleton-to-skeleton distance, px).
usage: find_collisions.py VIDEO(A|B|C) [--thr 4] [--top 8]"""
import sys, argparse, numpy as np, pandas as pd, h5py
from scipy.spatial import cKDTree
ap = argparse.ArgumentParser(); ap.add_argument("vid"); ap.add_argument("--thr", type=float, default=4.0)
ap.add_argument("--top", type=int, default=8); ap.add_argument("--nopersist", action="store_true"); ap.add_argument("--step", type=int, default=5); a = ap.parse_args()
f = f"/data/recordings/DT_C_codec_test/ref/{a.vid}/orig_featuresN.hdf5"
t = pd.read_hdf(f, "/trajectories_data"); t = t[t.coord_x.notna() & (t.skeleton_id >= 0)]
h = h5py.File(f); sk = h["/skeleton"]
ev = []
for fr, g in t[t.frame_number % a.step == 0].groupby("frame_number"):
    if len(g) < 2: continue
    c = g[["coord_x", "coord_y"]].values; ids = g.skeleton_id.values; wi = g.worm_index_joined.values
    for i in range(len(g)):
        for j in range(i + 1, len(g)):
            if np.hypot(*(c[i] - c[j])) > 200: continue
            si, sj = sk[ids[i]], sk[ids[j]]
            d, _ = cKDTree(si).query(sj)
            if np.isfinite(d).any() and np.nanmin(d) <= a.thr:
                ev.append((int(fr), int(wi[i]), int(wi[j]), float(np.nanmin(d)), float(c[i].mean() if False else (c[i][0] + c[j][0]) / 2), float((c[i][1] + c[j][1]) / 2)))
ev = pd.DataFrame(ev, columns=["frame", "w1", "w2", "min_dist_px", "cx", "cy"])
# keep events where both tracks also exist 12 frames before and after (identities persist)
fm = t.groupby("worm_index_joined").frame_number.agg(["min", "max"])
ok = [(fm.loc[r.w1, "min"] <= r.frame - 12) and (fm.loc[r.w1, "max"] >= r.frame + 12) and (fm.loc[r.w2, "min"] <= r.frame - 12) and (fm.loc[r.w2, "max"] >= r.frame + 12) for r in ev.itertuples()]
print("raw events", len(ev))
if not a.nopersist: ev = ev[ok]
print(a.vid, "events", len(ev)); 
if len(ev): print(ev.sort_values("min_dist_px").head(a.top).to_string(index=False))
