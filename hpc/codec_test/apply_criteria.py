#!/usr/bin/env python3
"""Apply the fixed acceptance criteria to scored panel variants.
usage: apply_criteria.py raw.csv known.csv out.csv
raw.csv   = score_panel.py output; known.csv = earlier scored table that carries ref_tracks/ref_max_conc/ref_recall_manual per stem.
Criteria: tracks <= 1.10*ref, |max_conc-ref|<=1, dup<=0.02, recall >= ref-0.01, |length|<=1%, |speed_abs|<=2%, speed_abs_rho>=0.95, |curv|<=3%."""
import sys, pandas as pd
raw, known, out = sys.argv[1:4]
d = pd.read_csv(raw); k = pd.read_csv(known).drop_duplicates("stem").set_index("stem")[["ref_tracks", "ref_max_conc", "ref_recall_manual"]]
d = d.drop(columns=[c for c in k.columns if c in d.columns]).join(k, on="stem")
d["cand"] = d.variant.str.split("_").str[0].map({"v02": "X23", "v03": "X28", "v42": "X30", "v45": "N28", "v46": "N33", "v51": "N29", "v52": "N30", "v53": "N31", "v54": "N32", "v55": "N19"})
d = d[d.cand.notna()].copy()
d["c_tracks"] = d.tracks <= 1.10 * d.ref_tracks
d["c_conc"] = (d.max_conc - d.ref_max_conc).abs() <= 1
d["c_dup"] = d.dup_rate <= 0.02
d["c_rec"] = d.recall_manual >= d.ref_recall_manual - 0.01
d["c_len"] = d.length_pct.abs() <= 1
d["c_spd"] = d.speed_abs_pct.abs() <= 2
d["c_rho"] = d.speed_abs_rho >= 0.95
d["c_curv"] = d.curvature_midbody_pct.abs() <= 3
C = [c for c in d.columns if c.startswith("c_")]
d["all_ok"] = d[C].all(axis=1); d.to_csv(out, index=False)
