#!/usr/bin/env python3
"""Size-normalised version of the tierpsy_256 plate summaries (env `tierpsy`):  python build_norm256.py D01 D02 D03
For every feature of tierpsy256_<day>_nobg_clean, use its per-worm length-normalised twin ('_norm', Tierpsy's
_normalize_by_w_length: distances/speeds / L, curvatures * L, areas / L^2, path grid in body lengths) from the full summary
tierpsy_all_<day>_nobg_clean (summaries_all.py) when one exists; size-independent features (angular velocity, motion modes,
fractions, durations, ...) are kept as they are. Writes tierpsy256_<day>_norm/ in the same CSV format, plus norm_mapping.csv."""
import glob, os, sys, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
def split(p):
    t = open(p).read().split("\n"); i = [k for k, x in enumerate(t) if x.startswith("file_id")][0]
    return t[:i], pd.read_csv(p, skiprows=i)
maps = []
for DAY in sys.argv[1:]:
    d = DAY.lower(); f256 = glob.glob(f"{HERE}/tierpsy256_{d}_nobg_clean/features_summary*.csv")[0]
    fall = glob.glob(f"{HERE}/tierpsy_all_{d}_nobg_clean/features_summary*.csv")[0]
    head, A = split(f256); _, B = split(fall)
    nf = {c.replace("_norm", ""): c for c in B.columns if "_norm" in c}
    out = A[["file_id"]].copy()
    fn_a = split(f256.replace("features_summary", "filenames_summary"))[1]
    fn_b = split(fall.replace("features_summary", "filenames_summary"))[1]
    key_b = dict(zip(fn_b.filename.map(os.path.basename), fn_b.file_id)); idb = A.file_id.map(dict(zip(fn_a.file_id, fn_a.filename.map(os.path.basename)))).map(key_b)
    Bi = B.set_index("file_id")
    for c in A.columns[1:]:
        src = nf.get(c, c); out[src] = Bi.loc[idb.values, src].values if src in Bi.columns else A[c].values
        if DAY == sys.argv[1]: maps.append(dict(feature=c, used=src, normalised=src != c))
    o = f"{HERE}/tierpsy256_{d}_norm"; os.makedirs(o, exist_ok=True)
    name = os.path.basename(f256); open(f"{o}/{name}", "w").write("\n".join(head) + "\n" + out.to_csv(index=False))
    fa = f256.replace("features_summary", "filenames_summary"); open(f"{o}/{os.path.basename(fa)}", "w").write(open(fa).read())
    print(DAY, "normalised", sum(m["normalised"] for m in maps) if maps else "", "of", len(A.columns) - 1)
pd.DataFrame(maps).to_csv(f"{HERE}/norm_mapping.csv", index=False)
