#!/usr/bin/env python3
"""Step-1 check: calibrated vs generic (11.12 um/px) features for D01/D02.
Expect new/old length & speed ratio == calibrated_um_per_px / 11.12 per camera."""
import glob, os, re
import pandas as pd

ROOT = "/data/recordings/DT_C_new"
CAL = {"TL": 11.0327, "TM": 11.0231, "BM": 10.9745}
rows = []
for day in ("D01", "D02"):
    for d in sorted(glob.glob(f"{ROOT}/FATaging_{day}/Results_NN/*")):
        cam = re.search(r"_(TL|TM|BM)_", os.path.basename(d)).group(1)
        new = pd.read_hdf(f"{d}/metadata_featuresN.hdf5", "/timeseries_data", columns=["worm_index", "timestamp", "length", "speed"])
        old = pd.read_hdf(f"{d}/metadata_featuresN_generic11.12.hdf5", "/timeseries_data", columns=["worm_index", "timestamp", "length", "speed"])
        same_rows = len(new) == len(old) and (new.worm_index.values == old.worm_index.values).all()
        rows.append(dict(
            video=os.path.basename(d).replace("_cropped", ""), cam=cam,
            same_tracks=same_rows, n_rows=len(new),
            len_old=old.length.median(), len_new=new.length.median(),
            len_ratio=new.length.median() / old.length.median(),
            spd_ratio=new.speed.abs().median() / old.speed.abs().median(),
            expected=CAL[cam] / 11.12))
df = pd.DataFrame(rows)
pd.set_option("display.width", 200)
print(df.round(4).to_string(index=False))
print("\nmax |len_ratio - expected| =", (df.len_ratio - df.expected).abs().max().round(5))
print("all track sets identical:", df.same_tracks.all())
df.to_csv("/home/serhat/projects/tierpsy_2.0/fat_aging/scale_change_check.csv", index=False)
