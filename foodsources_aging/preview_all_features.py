#!/usr/bin/env python3
"""Exploratory: all per-track features, 5 plates at scale 0.90 (n = 1 per group) -> preview_all_features.csv (env `tierpsy`).
Per-track median (tracks >= 250 frames), plate median; effect = (plate median - median of the other 4 plate medians) / pooled within-plate IQR-sd."""
import os, h5py, numpy as np, pandas as pd
R = os.path.expanduser("~/dtc_foodsources_clean/FoodSourcesAging_D01_scaletest_sf090/Results_NN")
V = [("OP50", "20261031_1614_80_TM_OP50"), ("NA22", "20261031_1614_44_TL_NA22"), ("NA22toOP50", "20261031_1614_83_BM_NA22toOP50"),
     ("HB101toOP50", "20261031_1614_46_TR_HB101toOP50"), ("HB101", "20261031_1624_44_TL_HB101")]
SKIP = ("d_", "eigen", "coord", "food", "orientation", "well", "worm_index", "timestamp")
ABS = ("speed", "velocity", "curvature", "path_curv", "turn")
plate = {}; sd = {}
for g, v in V:
    f = h5py.File(f"{R}/{v}/metadata_featuresN.hdf5", "r"); t = f["trajectories_data"][:]; ts = f["timeseries_data"][:]; ok = t["skeleton_id"] >= 0
    w = t["worm_index_joined"][ok]; ids = [i for i in np.unique(w) if (w == i).sum() >= 250]; P = {}
    for k in ts.dtype.names:
        if k.startswith(SKIP) or ts[k].dtype.kind not in "fi": continue
        x = ts[k][ok].astype(float)
        if any(s in k for s in ABS): x = np.abs(x)
        P[k] = np.array([np.nanmedian(x[w == i]) for i in ids])
    plate[g] = {k: np.nanmedian(a) for k, a in P.items()}; sd[g] = {k: (np.nanpercentile(a, 75) - np.nanpercentile(a, 25)) / 1.349 for k, a in P.items()}
rows = []
for k in plate["OP50"]:
    for g in plate:
        oth = [plate[o][k] for o in plate if o != g]; s = np.nanmean([sd[o][k] for o in plate])
        if s > 0 and np.isfinite(s): rows.append(dict(feature=k, group=g, value=plate[g][k], others=np.nanmedian(oth), effect=(plate[g][k] - np.nanmedian(oth)) / s))
D = pd.DataFrame(rows); D.to_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "preview_all_features.csv"), index=False)
top = D.reindex(D.effect.abs().sort_values(ascending=False).index).groupby("group").head(6)
pd.set_option("display.width", 170); print(top.sort_values(["group", "effect"], key=lambda c: c if c.name == "group" else -c.abs()).round(3).to_string(index=False))
