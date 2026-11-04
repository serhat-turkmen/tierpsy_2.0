#!/usr/bin/env python3
"""Per-worm body-length normalisation of DT_C feature files, keeping the original column names (env `tierpsy`).
  python normalize_features.py D01 D02 D03     # ~/dtc_<day>_nobg_clean  ->  ~/dtc_<day>_norm
Uses Tierpsy's own rule (tierpsy_features/summary_stats.py feats2normalize / _normalize_by_w_length): with L = the worm's
median length, distance/speed/radial-velocity columns (and their d_ derivatives) are divided by L, curvature and path
curvature columns multiplied by L, area divided by L^2. The tierpsy_256 summary of the result is the size-normalised feature
set (speeds in body lengths/s, dimensionless curvature). 'length' itself is left in um (needed by the summary's length filter)."""
import os, sys, glob, shutil, numpy as np, pandas as pd, tables
from tierpsy.features.tierpsy_features.summary_stats import feats2normalize
for DAY in sys.argv[1:]:
    d = DAY.lower(); src_root = os.path.expanduser(f"~/dtc_{d}_nobg_clean"); dst_root = os.path.expanduser(f"~/dtc_{d}_norm")
    for src in sorted(glob.glob(f"{src_root}/*/Results_NN/*/metadata_featuresN.hdf5")):
        dst = os.path.join(dst_root, os.path.relpath(src, src_root)); os.makedirs(os.path.dirname(dst), exist_ok=True)
        with tables.open_file(src) as fi, tables.open_file(dst, "w") as fo:
            for node in fi.root:                                    # copy everything except timeseries_data unchanged
                if node._v_name != "timeseries_data": fi.copy_node(node, fo.root, recursive=True)
            T = fi.root.timeseries_data; data = T.read(); names = T.colnames      # whole table in memory, one rewrite
            L = pd.Series(data["length"]).groupby(data["worm_index"]).transform("median").values
            done = []
            for unit, feats in feats2normalize.items():
                fac = 1 / L if unit == "L" else L if unit == "1/L" else 1 / L ** 2
                # keep plain 'length' in um: the summary's 700-3000 um worm filter needs it (d_length etc. are still normalised)
                for c in [n for n in names if any(n.startswith(p) for p in feats) and n != "length"]:
                    data[c] = (data[c] * fac).astype(data.dtype[c]); done.append(c)
            new = fo.create_table("/", "timeseries_data", description=T.description, filters=T.filters, expectedrows=len(data)); new.append(data)
            for a in T.attrs._v_attrnamesuser: new.attrs[a] = T.attrs[a]
            new.attrs["length_normalised_columns"] = ",".join(done)
        print(DAY, os.path.basename(os.path.dirname(dst)), len(done), "columns normalised", flush=True)
