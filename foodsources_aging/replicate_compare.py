#!/usr/bin/env python3
"""D01 food sources, scale 0.90, 9 populated plates (2 per group, OP50..HB101; trial-3 TM empty plate excluded) -> replicate_compare.csv (env `tierpsy`).
Per-track median (tracks >= 250 frames, no adult cutoff), plate median. Effect vs OP50 = (group mean of 2 plate medians - OP50 mean) / pooled within-plate IQR-sd.
Replicate agreement = |plate1 - plate2| / pooled sd. Plates: trial 2 and trial 3 (n = 2 per group; camera and trial are confounded with group)."""
import os, glob, h5py, numpy as np, pandas as pd
C = os.path.expanduser("~/dtc_foodsources_clean")
S = ["FoodSourcesAging_D01_scaletest_sf090", "FoodSourcesAging_D01_sf090_rest"]
V = {"20261031_1614_80_TM_OP50": ("OP50", 2), "20261031_1624_46_TR_OP50": ("OP50", 3), "20261031_1614_44_TL_NA22": ("NA22", 2), "20261031_1624_83_BM_NA22": ("NA22", 3),
     "20261031_1614_83_BM_NA22toOP50": ("NA22toOP50", 2), "20261031_1614_46_TR_HB101toOP50": ("HB101toOP50", 2), "20261031_1624_21_BL_HB101toOP50": ("HB101toOP50", 3),
     "20261031_1614_21_BL_HB101": ("HB101", 2), "20261031_1624_44_TL_HB101": ("HB101", 3)}
SKIP = ("d_", "eigen", "coord", "food", "orientation", "well", "worm_index", "timestamp"); ABS = ("speed", "velocity", "curvature", "path_curv", "turn")
plate, sd, cnt = {}, {}, {}
for v, (g, tr) in V.items():
    p = [x for s in S for x in glob.glob(f"{C}/{s}/Results_NN/{v}/metadata_featuresN.hdf5")][0]
    f = h5py.File(p, "r"); t = f["trajectories_data"][:]; ts = f["timeseries_data"][:]; ok = t["skeleton_id"] >= 0
    w = t["worm_index_joined"][ok]; ids = [i for i in np.unique(w) if (w == i).sum() >= 250]; P = {}
    for k in ts.dtype.names:
        if k.startswith(SKIP) or ts[k].dtype.kind not in "fi": continue
        x = ts[k][ok].astype(float)
        if any(s in k for s in ABS): x = np.abs(x)
        P[k] = np.array([np.nanmedian(x[w == i]) for i in ids])
    plate[v] = {k: np.nanmedian(a) for k, a in P.items()}; sd[v] = {k: (np.nanpercentile(a, 75) - np.nanpercentile(a, 25)) / 1.349 for k, a in P.items()}
    fr = t["frame_number"][ok]; m = np.isin(w, ids); cnt[v] = m.sum() / max(1, len(np.unique(fr)))
rows = []; G = ["OP50", "NA22", "NA22toOP50", "HB101toOP50", "HB101"]
for k in plate["20261031_1614_80_TM_OP50"]:
    s = np.nanmean([sd[v][k] for v in V])
    if not (s > 0 and np.isfinite(s)): continue
    gm = {g: np.nanmean([plate[v][k] for v in V if V[v][0] == g]) for g in G}
    for g in G:
        pv = [plate[v][k] for v in V if V[v][0] == g]
        rows.append(dict(feature=k, group=g, mean=gm[g], effect_vs_OP50=(gm[g] - gm["OP50"]) / s, n=len(pv), rep_diff=abs(pv[0] - pv[1]) / s if len(pv) == 2 else np.nan))
D = pd.DataFrame(rows); D.to_csv("replicate_compare.csv", index=False)
pd.set_option("display.width", 170)
print("worm-tracks per frame (>=250 frames):", {V[v][0] + f"_t{V[v][1]}": round(c, 1) for v, c in cnt.items()})
for k in ["speed", "length", "width_midbody", "curvature_neck", "curvature_head", "head_tail_angular_velocity"]:
    d = D[D.feature == k]
    if len(d): print(d.round(2).to_string(index=False, header=(k == "speed")))
x = D[D.group != "OP50"]; print("\nreplicate noise: median rep_diff", round(D.rep_diff.median(), 2), "SD; median |effect| vs OP50:", x.groupby("group").effect_vs_OP50.apply(lambda a: a.abs().median()).round(2).to_dict())
big = x[(x.effect_vs_OP50.abs() > 1) & (x.rep_diff < x.effect_vs_OP50.abs())]
print("\neffects >1 SD vs OP50 and larger than replicate disagreement:\n", big.sort_values("effect_vs_OP50", key=abs, ascending=False).groupby("group").head(5).round(2).to_string(index=False))
