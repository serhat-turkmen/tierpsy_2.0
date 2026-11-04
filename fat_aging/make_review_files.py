#!/usr/bin/env python3
"""Viewer copies that show what the analysis keeps (env `tierpsy`):  python make_review_files.py D06 [D07 ...]
~/dtc_<day>_nobg -> ~/dtc_<day>_review: tracks outside the plate removed (clean_tracks.outside_ids); every dead worm
(clean_tracks.dead_sites) renumbered to 9000 + site in trajectories_data and timeseries_data, so all its pieces share one
number and any 9000+ number in the Tierpsy viewer means "dead"; still junk that the analysis also drops (present >= 50% of the video,
centre moves <= 20 px, not a dead worm - e.g. a skeleton on an agar scratch) numbered 8000+. Everything else unchanged."""
import os, sys, glob, numpy as np, tables
import clean_tracks as ct, track_quality as q
for DAY in sys.argv[1:]:
    d = DAY.lower(); src_root = os.path.expanduser(f"~/dtc_{d}_nobg"); dst_root = os.path.expanduser(f"~/dtc_{d}_review")
    for src in sorted(glob.glob(f"{src_root}/**/metadata_featuresN.hdf5", recursive=True)):
        nf, tr, ch, mem = q.analyse(src, members=True)
        A = ct.arena_mask(src); out = ct.outside_ids(src, A); dead, _ = ct.dead_sites(src, nf)
        dead = [st for st in dead if not set(st["ids"]) & out]
        relabel = {i: 9000 + k for k, st in enumerate(dead) for i in st["ids"]}
        _, info, good, still = ct.keep_ids(src, 0.0, 20)
        relabel.update({i: 8000 + k for k, st in enumerate(still) for i in st["ids"] if i not in relabel and i not in out})
        with tables.open_file(src) as fi: wj = fi.root.trajectories_data.col("worm_index_joined")
        keep = set(np.unique(wj).tolist()) - out
        dst = os.path.join(dst_root, os.path.relpath(src, src_root)); ct.write_clean(src, dst, keep)
        with tables.open_file(dst, "a") as f:
            for tab, col in (("trajectories_data", "worm_index_joined"), ("timeseries_data", "worm_index")):
                T = getattr(f.root, tab); v = T.col(col); nv = v.copy()
                for i, k in relabel.items(): nv[v == i] = k
                T.modify_column(colname=col, column=nv)
        print(DAY, os.path.basename(os.path.dirname(dst)), f"removed {len(out)} outside-plate tracks; dead worms {len(dead)}, still junk {len(still)} -> numbers {sorted(set(relabel.values()))}", flush=True)
