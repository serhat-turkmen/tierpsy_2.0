#!/usr/bin/env python3
"""Score finished panel variants (compare_variants.py + key-feature fidelity) and apply the fixed criteria.

usage: score_panel.py   (reads /data/recordings/DT_C_codec_test/{panel_res,ref_panel}; writes results/codec_panel_scores.csv)
Criteria (fixed before running): tracks <= +10% of reference, max conc +-1, dup <= 2%, recall_manual >= ref-1pt,
length within 1%, body speed (speed_midbody) median within 2%, speed Spearman >= 0.95, curvature_midbody within 3%.
"""
import subprocess, pathlib, sys
import numpy as np, pandas as pd
from scipy.spatial import cKDTree
from scipy.stats import spearmanr

D = pathlib.Path("/data/recordings/DT_C_codec_test"); RES = D / "panel_res"; REF = D / "ref_panel"
HERE = pathlib.Path(__file__).parent
PY = sys.executable
BORDER = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0       # recorded px; 0 = score all detections
SUFFIX = "" if not BORDER else "_interior"
FE = ["speed_midbody", "length", "curvature_midbody"]


def load(f, wh):
    t = pd.read_hdf(f, "/timeseries_data")
    if BORDER:                                   # same border rule as compare_variants --border (rows align with trajectories_data)
        tr = pd.read_hdf(f, "/trajectories_data"); x, y = tr.coord_x.values, tr.coord_y.values
        t = t[np.isfinite(x) & np.isfinite(y) & (x >= BORDER) & (x <= wh[0] - BORDER) & (y >= BORDER) & (y <= wh[1] - BORDER)]
    return t[["timestamp", "coord_x_body", "coord_y_body"] + FE].dropna(subset=["coord_x_body", "coord_y_body"]).reset_index(drop=True)


out = []
for sd in sorted(RES.iterdir()):
    if not sd.is_dir(): continue
    stem = sd.name
    names = sorted(p.parent.name for p in sd.glob("Results_NN/*/metadata_featuresN.hdf5"))
    if not names: continue
    vt = pd.read_csv(sd / "variants.tsv", sep="\t", header=None) if (sd / "variants.tsv").exists() else None
    tmp = sd / "_variants_done.tsv"
    full = (sd / "variants.tsv").read_text().splitlines()
    keep = [l for l in full if l.split("\t")[0] in names]
    tmp.write_text("\n".join(keep) + "\n")
    csv = sd / f"scores{SUFFIX}.csv"; wh = tuple(int(q) for q in keep[0].split("\t")[1:3])
    subprocess.run([PY, str(HERE / "compare_variants.py"), "--root", str(sd), "--variants", str(tmp),
                    "--ref", str(REF / stem / "orig_featuresN.hdf5"), "--manual", str(REF / stem / "manual_featuresN.hdf5"),
                    "--out", str(csv), "--border", str(BORDER)], check=True, stdout=subprocess.DEVNULL)
    sc = pd.read_csv(csv); sc.insert(0, "stem", stem)
    ref = load(REF / stem / "orig_featuresN.hdf5", wh)
    P = lambda t: np.c_[t.coord_x_body, t.coord_y_body, t.timestamp * 1e6]
    tree = cKDTree(P(ref)); rows = []
    for n in names:
        t = load(sd / "Results_NN" / n / "metadata_featuresN.hdf5", wh)
        dist, idx = tree.query(P(t), distance_upper_bound=50.0); ok = np.isfinite(dist)
        r = dict(variant=n)
        for ft in FE:
            v = lambda s: s.abs() if ft.startswith("curv") else s
            r[ft + "_pct"] = 100 * (v(t[ft]).median() / v(ref[ft]).median() - 1)
            x = t[ft].values[ok]; y = ref[ft].values[idx[ok]]; g = np.isfinite(x) & np.isfinite(y)
            if ft == "speed_midbody":
                r["speed_rho"] = spearmanr(x[g], y[g])[0] if g.sum() > 30 else np.nan
                r["speed_abs_pct"] = 100 * (t[ft].abs().median() / ref[ft].abs().median() - 1)
                r["speed_abs_rho"] = spearmanr(np.abs(x[g]), np.abs(y[g]))[0] if g.sum() > 30 else np.nan
                r["speed_sign_agree"] = float((np.sign(x[g]) == np.sign(y[g])).mean())
        rows.append(r)
    out.append(sc.merge(pd.DataFrame(rows), on="variant"))
    print(stem, names, flush=True)

d = pd.concat(out, ignore_index=True)
print(d.columns.tolist())
d.to_csv(f"results/codec_panel_scores_raw{SUFFIX}.csv", index=False)
