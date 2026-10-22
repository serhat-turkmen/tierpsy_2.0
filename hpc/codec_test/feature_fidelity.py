#!/usr/bin/env python3
"""Per-feature fidelity of every codec variant vs the original run (speed, curvature, width, ...).

For each video (A, B, C) and each variant with a features file:
  * pop_pct   = % change of the population median of the feature (median |x| for signed features)
                -> what a density/behaviour study would actually read out.
  * spearman  = rank correlation of the feature on MATCHED worm-frames (same frame, nearest
                detection within --R um of the original's) -> per-worm-frame agreement.
Coordinates in timeseries_data are in um (microns_per_pixel = 11.12/s is set per variant), so
downsampled variants are directly comparable.

usage: feature_fidelity.py --out results/feature_fidelity.csv
"""
import argparse, pathlib
import numpy as np, pandas as pd
from scipy.spatial import cKDTree
from scipy.stats import spearmanr

D = pathlib.Path("/data/recordings/DT_C_codec_test")
VIDEOS = {"A": ["A", "R3"], "B": ["B", "B2", "B3"], "C": ["C", "C2", "C3"]}
RES = {"A": ["codec_benchmark_A", "codec_benchmark_R3"],
       "B": ["codec_benchmark_B", "codec_benchmark_B2", "codec_benchmark_B3"],
       "C": ["codec_benchmark_C", "codec_benchmark_C2", "codec_benchmark_C3"]}
SIGNED = {"angular_velocity", "angular_velocity_head_tip", "angular_velocity_tail_tip",
          "curvature_head", "curvature_neck", "curvature_midbody", "curvature_hips", "curvature_tail",
          "curvature_mean_midbody", "path_curvature_body", "path_curvature_midbody",
          "eigen_projection_1", "eigen_projection_2", "eigen_projection_3"}
FEATS = ["speed", "speed_midbody", "speed_head_tip", "speed_tail_tip", "angular_velocity",
         "relative_to_body_speed_midbody", "length", "width_midbody", "width_head_base",
         "width_tail_base", "area", "quirkiness", "head_tail_distance", "curvature_head",
         "curvature_midbody", "curvature_tail", "curvature_mean_midbody", "curvature_std_midbody",
         "path_curvature_body", "eigen_projection_1", "eigen_projection_2", "eigen_projection_3"]

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="results/feature_fidelity.csv"); ap.add_argument("--R", type=float, default=50.0)
a = ap.parse_args()


def load(f):
    t = pd.read_hdf(f, "/timeseries_data")
    cols = ["timestamp", "coord_x_body", "coord_y_body"] + [c for c in FEATS if c in t.columns]
    return t[cols].dropna(subset=["coord_x_body", "coord_y_body"]).reset_index(drop=True)


def val(s, f):
    return s.abs() if f in SIGNED else s


rows = []
for vid, dirs in VIDEOS.items():
    ref = load(D / "ref" / vid / "orig_featuresN.hdf5")
    P = lambda t: np.c_[t.coord_x_body, t.coord_y_body, t.timestamp * 1e6]
    tree = cKDTree(P(ref))
    size = pd.concat([pd.read_csv(f"results/{r}.csv") for r in RES[vid]]).drop_duplicates("variant").set_index("variant").file_MB
    seen = set()
    for d in dirs:
        for f in sorted((D / d / "Results_NN").glob("*/metadata_featuresN.hdf5")):
            name = f.parent.name
            if name in seen:
                continue
            seen.add(name)
            try:
                t = load(f)
            except Exception as e:
                print("skip", vid, name, e); continue
            dist, idx = tree.query(P(t), distance_upper_bound=a.R)
            ok = np.isfinite(dist)
            for ft in FEATS:
                if ft not in t or ft not in ref:
                    continue
                rm, vm = val(ref[ft], ft).median(), val(t[ft], ft).median()
                x = t[ft].values[ok]; y = ref[ft].values[idx[ok]]
                g = np.isfinite(x) & np.isfinite(y)
                rho = spearmanr(x[g], y[g])[0] if g.sum() > 30 else np.nan
                rows.append(dict(video=vid, variant=name, file_MB=size.get(name, np.nan), feature=ft,
                                 ref_median=rm, var_median=vm, pop_pct=100 * (vm - rm) / rm if rm else np.nan,
                                 spearman=rho, n_matched=int(g.sum())))
            print(vid, name, "done", flush=True)
pd.DataFrame(rows).to_csv(a.out, index=False)
print("wrote", a.out, len(rows))
