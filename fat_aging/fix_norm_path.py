#!/usr/bin/env python3
"""In tierpsy256_<day>_norm: path features are computed from coordinates (not touched by normalize_features.py), so replace
path_transit_time_* with Tierpsy's body-length-grid versions ('_norm', from tierpsy_all_<day>_nobg_clean) and drop
path_coverage_head (pools all worms: scales with worm number - see report)."""
import glob, os, sys, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
def split(p):
    t = open(p).read().split("\n"); i = [k for k, x in enumerate(t) if x.startswith("file_id")][0]; return t[:i], pd.read_csv(p, skiprows=i)
for DAY in sys.argv[1:]:
    d = DAY.lower(); fn = glob.glob(f"{HERE}/tierpsy256_{d}_norm/features_summary*.csv")[0]; head, A = split(fn)
    fa = glob.glob(f"{HERE}/tierpsy_all_{d}_nobg_clean/features_summary*.csv")[0]; _, B = split(fa)
    na = split(fn.replace("features_summary", "filenames_summary"))[1]; nb = split(fa.replace("features_summary", "filenames_summary"))[1]
    idb = A.file_id.map(dict(zip(na.file_id, na.filename.map(os.path.basename)))).map(dict(zip(nb.filename.map(os.path.basename), nb.file_id)))
    B = B.set_index("file_id").loc[idb.values]
    for c in [c for c in A.columns if c.startswith("path_transit_time_") and "_norm" not in c]:   # idempotent
        n = c.replace("_95th", "_norm_95th").replace("_50th", "_norm_50th"); A[n] = B[n].values; A = A.drop(columns=c)
    A = A.drop(columns=[c for c in A.columns if c.startswith("path_coverage_")])
    open(fn, "w").write("\n".join(head) + "\n" + A.to_csv(index=False)); print(DAY, "path features ->", [c for c in A.columns if c.startswith("path_")])
