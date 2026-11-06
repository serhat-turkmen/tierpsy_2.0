#!/usr/bin/env python3
"""Paired test of every Tierpsy 256 feature, original vs each setting, over the five 35 mm videos (n = 5 pairs).
Per feature: paired t-test on the 5 per-video values (setting vs original); p and Benjamini-Hochberg FDR over the 226 features;
dz = mean paired difference / SD of the paired differences. Output: results/codec_tierpsy256_paired_tests.csv (long) and a printed summary.
usage: paired_tests256.py  (needs results/tierpsy256_codec/<setting>/ from summary256_codec.py)"""
import glob, os, numpy as np, pandas as pd
from scipy import stats
R = "results/tierpsy256_codec"; SETS = ["rerun", "cq19", "cq28", "cq29", "cq30", "cq31", "cq32", "cq33", "crf23"]


def read(name):
    f = glob.glob(f"{R}/{name}/features_summary_tierpsy_256_*.csv")[0]; fn = glob.glob(f"{R}/{name}/filenames_summary_tierpsy_256_*.csv")[0]
    sk = lambda p: [k for k, x in enumerate(open(p).read().split("\n")) if x.startswith("file_id")][0]
    F = pd.read_csv(f, skiprows=sk(f)); N = pd.read_csv(fn, skiprows=sk(fn))
    F["stem"] = F.file_id.map(dict(zip(N.file_id, N.filename.map(lambda p: os.path.basename(p).replace("_featuresN.hdf5", "")))))
    return F.drop(columns="file_id").set_index("stem").sort_index().astype(float)


def bh(p):
    p = np.asarray(p); o = np.argsort(p); q = np.empty_like(p); n = len(p)
    q[o] = np.minimum.accumulate((p[o] * n / (np.arange(n) + 1))[::-1])[::-1]; return np.minimum(q, 1)


O = read("orig"); rows = []; read_cache = {}
for s in SETS:
    V = read(s).reindex(O.index); read_cache[s] = V; D = V - O
    for f in O.columns:
        d = D[f].values
        if not np.isfinite(d).all() or O[f].isna().any(): continue
        sd = d.std(ddof=1)
        t, p = stats.ttest_rel(V[f], O[f]) if sd > 0 else (np.nan, 1.0)
        rows.append(dict(setting=s, feature=f, mean_orig=O[f].mean(), mean_setting=V[f].mean(), mean_diff=d.mean(), dz=d.mean() / sd if sd > 0 else np.nan,
                         diff_in_between_video_sd=d.mean() / O[f].std(ddof=1) if O[f].std(ddof=1) > 0 else np.nan, p=p))
MARGINS = [0.1, 0.25, 0.5]                              # equivalence margins in SDs of the feature across the 5 original videos
n = len(O); df = n - 1


def tost(d, margin):
    """two one-sided paired t-tests: mean difference inside (-margin, +margin)? returns the larger one-sided p (small = equivalent)"""
    se = d.std(ddof=1) / np.sqrt(n)
    if se == 0: return 0.0 if abs(d.mean()) < margin else 1.0
    return max(stats.t.sf((d.mean() + margin) / se, df), stats.t.cdf((d.mean() - margin) / se, df))


for r_ in rows:
    f = r_["feature"]; d = (read_cache[r_["setting"]][f] - O[f]).values; sdb = O[f].std(ddof=1)
    for m in MARGINS: r_[f"p_equiv_{m}"] = tost(d, m * sdb) if sdb > 0 else np.nan
T = pd.DataFrame(rows); T["fdr"] = T.groupby("setting").p.transform(lambda x: bh(x.values))
T.to_csv("results/codec_tierpsy256_paired_tests.csv", index=False)
g = T.groupby("setting")
S = pd.DataFrame({"features": g.size(), "p<0.05": g.p.apply(lambda x: (x < .05).sum()), "FDR<0.05": g.fdr.apply(lambda x: (x < .05).sum()),
                  "median |diff| in SD": g.diff_in_between_video_sd.apply(lambda x: x.abs().median())}).reindex(SETS)
print(S.round(3).to_string())
print("expected by chance at p<0.05:", round(0.05 * len(O.columns)), "of", T[T.setting == "cq33"].shape[0])
for s in ["crf23", "cq33"]:
    x = T[(T.setting == s) & (T.fdr < .05)].sort_values("p").head(6)
    print("\n", s, "top significant:"); print(x[["feature", "mean_orig", "mean_setting", "dz", "diff_in_between_video_sd", "p", "fdr"]].round(4).to_string(index=False))

print("\nequivalent (TOST p<0.05) features out of", T[T.setting == "cq33"].shape[0], "by margin (SD of the feature across the 5 original videos):")
E = pd.DataFrame({m: T.groupby("setting")[f"p_equiv_{m}"].apply(lambda x: int((x < .05).sum())) for m in MARGINS}).reindex(SETS); print(E.to_string())
E.to_csv("results/codec_tierpsy256_equivalence_counts.csv")
x = T[(T.setting == "cq33") & (T["p_equiv_0.5"] >= .05)].sort_values("p_equiv_0.5", ascending=False).head(8)
print("\ncq33 features NOT shown equivalent at 0.5 SD (largest p):"); print(x[["feature", "diff_in_between_video_sd", "p_equiv_0.5"]].round(3).to_string(index=False))
