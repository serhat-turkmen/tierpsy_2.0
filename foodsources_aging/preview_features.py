#!/usr/bin/env python3
"""PREVIEW (n = 1 plate per group, scale 0.90, cleaned, tracks >= 250 frames, no adult cutoff) -> preview_features.csv (env `tierpsy`).
Per-worm median over its track, then median over the plate's worms. Generic 11.12 um/px (not ruler-calibrated)."""
import os, h5py, numpy as np, pandas as pd
R = os.path.expanduser("~/dtc_foodsources_clean/FoodSourcesAging_D01_scaletest_sf090/Results_NN")
V = [("OP50", "20261031_1614_80_TM_OP50"), ("NA22", "20261031_1614_44_TL_NA22"), ("NA22toOP50", "20261031_1614_83_BM_NA22toOP50"),
     ("HB101toOP50", "20261031_1614_46_TR_HB101toOP50"), ("HB101", "20261031_1624_44_TL_HB101")]
rows = []
for g, v in V:
    f = h5py.File(f"{R}/{v}/metadata_featuresN.hdf5", "r"); t = f["trajectories_data"][:]; ts = f["timeseries_data"][:]; ok = t["skeleton_id"] >= 0
    w = t["worm_index_joined"][ok]; d = {k: ts[k][ok] for k in ["length", "speed_midbody", "motion_mode", "curvature_mean_midbody", "curvature_mean_head"]}
    per = []
    for i in np.unique(w):
        m = w == i
        if m.sum() < 250: continue
        mm = d["motion_mode"][m]; mm = mm[np.isfinite(mm)]
        per.append(dict(length=np.nanmedian(d["length"][m]), speed=np.nanmedian(np.abs(d["speed_midbody"][m])), forward=(mm == 1).mean(), paused=(mm == 0).mean(),
                        backward=(mm == -1).mean(), curv_mid=np.nanmedian(np.abs(d["curvature_mean_midbody"][m])), curv_head=np.nanmedian(np.abs(d["curvature_mean_head"][m]))))
    P = pd.DataFrame(per); rows.append(dict(group=g, worms=len(P), **P.median().round(3).to_dict()))
R_ = pd.DataFrame(rows); R_.to_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "preview_features.csv"), index=False); print(R_.to_string(index=False))
