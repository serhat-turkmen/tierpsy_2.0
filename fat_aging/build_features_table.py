#!/usr/bin/env python3
"""Per-video feature table for the fat-aging study (one row per video).

Reads DT_C features (metadata_featuresN.hdf5) for every FATaging_D0x result, keeps worm tracks
>= MIN_TRACK frames, takes a per-worm median of each feature, then a per-video median over worms.
Strain/age/round/camera come from the video folder name: <date>_<HHMM>_<serial>_<cam>_<strain>_D<age>_r<round>_cropped.
"""
import glob, os, re
import numpy as np, pandas as pd

ROOT = "/data/recordings/DT_C_new"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "features_per_video.csv")
MIN_TRACK = 250          # frames (10 s at 25 fps)
NAME = re.compile(r"_(TL|TM|BM)_(N2|FAT-1|FAT-4)_D(\d+)_r(\d)_cropped$")
FEATS = ["length", "speed_midbody", "angular_velocity_midbody", "curvature_mean_midbody",
         "curvature_std_midbody", "head_tail_distance"]


def per_worm(d):
    t = pd.read_hdf(f"{d}/metadata_featuresN.hdf5", "/timeseries_data", columns=["worm_index"] + FEATS)
    n = t.groupby("worm_index").size()
    t = t[t.worm_index.isin(n[n >= MIN_TRACK].index)]
    t = t.assign(speed_abs=t.speed_midbody.abs(), angvel_abs=t.angular_velocity_midbody.abs(),
                 moving=(t.speed_midbody.abs() > 20).astype(float))      # >20 um/s
    g = t.groupby("worm_index")
    w = g[["length", "speed_abs", "angvel_abs", "curvature_std_midbody", "moving"]].median()
    w["moving"] = g["moving"].mean()          # fraction of time moving
    w["frames"] = g.size()
    return w, n


rows = []
for d in sorted(glob.glob(f"{ROOT}/FATaging_D0?_*_cropped/Results_NN/*") ):
    m = NAME.search(os.path.basename(d))
    if not m or not os.path.exists(f"{d}/metadata_featuresN.hdf5"):
        continue
    cam, strain, age, rnd = m.group(1), m.group(2), int(m.group(3)), int(m.group(4))
    w, n_all = per_worm(d)
    rows.append(dict(age=age, round=rnd, cam=cam, strain=strain, video=os.path.basename(d).replace("_cropped", ""),
                     tracks_all=len(n_all), tracks_kept=len(w), worm_frames=int(w.frames.sum()),
                     length_um=w.length.median(), speed_um_s=w.speed_abs.median(),
                     angvel_deg_s=np.degrees(w.angvel_abs.median()) if w.angvel_abs.median() < 20 else w.angvel_abs.median(),
                     curv_std=w.curvature_std_midbody.median(), frac_moving=w.moving.median()))
df = pd.DataFrame(rows).sort_values(["age", "strain", "round"])
df.to_csv(OUT, index=False)
pd.set_option("display.width", 220)
print(df.round(2).to_string(index=False))
