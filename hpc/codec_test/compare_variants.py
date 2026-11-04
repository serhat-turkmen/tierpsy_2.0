#!/usr/bin/env python3
"""Score every codec/resolution/crop variant against the original DT_C result and manual truth.

usage: compare_variants.py --root <dir with Results_NN/<variant>/metadata_featuresN.hdf5>
         --variants variants.tsv --ref orig_featuresN.hdf5 --manual manual_featuresN.hdf5
         [--meta meta.tsv] --out out.csv [--max-frame N] [--R 40]
All positions are mapped to RECORDED-frame pixels: rec = coord/sx + (crop_x, crop_y)  (sx and crop
offset parsed from variants.tsv). R = match radius in recorded px (a worm is ~90 px long).
Columns: recall/precision vs manual (worm_label==1) and vs the original DT_C run; max_conc, dup rate,
track count (fragmentation), frame coverage, median length, skeleton position error, feature drift.
"""
import argparse, re, pathlib, numpy as np, pandas as pd
from scipy.spatial import cKDTree

ap = argparse.ArgumentParser()
ap.add_argument("--root", required=True); ap.add_argument("--variants", required=True)
ap.add_argument("--ref", required=True); ap.add_argument("--manual", required=True)
ap.add_argument("--meta"); ap.add_argument("--out", required=True)
ap.add_argument("--max-frame", type=int, default=None); ap.add_argument("--R", type=float, default=40.0)
ap.add_argument("--border", type=float, default=0.0, help="drop detections within this many recorded px of the frame edge, in the reference, manual and every variant (same rule for all)")
ap.add_argument("--dup", type=float, default=15.0); ap.add_argument("--skel-every", type=int, default=25)
a = ap.parse_args()

def load(path, label=False):
    t = pd.read_hdf(path, "/trajectories_data")
    if a.max_frame: t = t[t.frame_number < a.max_frame]
    return t.reset_index(drop=True)

def by_frame(t, x, y):
    out = {}
    ok = np.isfinite(x) & np.isfinite(y)          # detections with no usable position are skipped
    for f, g in t[ok].groupby("frame_number"):
        out[f] = (np.c_[x[g.index], y[g.index]], g.index.values)
    return out

def match_rate(src, dst, frames, R):
    """fraction of src points with a dst point within R in the same frame (frames = set to score)."""
    hit = tot = 0
    for f in frames:
        if f not in src: continue
        p = src[f][0]; tot += len(p)
        if f in dst: hit += int((cKDTree(dst[f][0]).query(p)[0] <= R).sum())
    return hit / tot if tot else np.nan

_l = open(a.variants).readline().split("\t"); BW, BH = int(_l[1]), int(_l[2])
def inside(x, y):
    """rows kept by --border (all rows when 0); rows without a position are dropped in border mode"""
    x = np.asarray(x, float); y = np.asarray(y, float)
    if not a.border: return np.ones(len(x), bool)
    return np.isfinite(x) & np.isfinite(y) & (x >= a.border) & (x <= BW - a.border) & (y >= a.border) & (y <= BH - a.border)
ref_t = load(a.ref); man_t = load(a.manual)
ref_keep = inside(ref_t.coord_x, ref_t.coord_y); ref_t = ref_t[ref_keep].reset_index(drop=True)
man_t = man_t[inside(man_t.coord_x, man_t.coord_y)].reset_index(drop=True)
man_t = man_t[man_t.worm_label == 1].reset_index(drop=True)
ref_f = by_frame(ref_t, ref_t.coord_x.values, ref_t.coord_y.values)
man_f = by_frame(man_t, man_t.coord_x.values, man_t.coord_y.values)
ref_ts = pd.read_hdf(a.ref, "/timeseries_data")[ref_keep]
num = [c for c in ref_ts.columns if ref_ts[c].dtype.kind == "f" and ref_ts[c].notna().mean() > 0.5]
ref_med = ref_ts[num].median(); ref_sd = ref_ts[num].std().replace(0, np.nan)

meta = pd.read_csv(a.meta, sep="\t").set_index("variant") if a.meta else None
rows = []
for line in open(a.variants).read().splitlines():
    name, W, H, sx, vf, args = line.split("\t"); sx = float(sx)
    f = pathlib.Path(a.root) / "Results_NN" / name / "metadata_featuresN.hdf5"
    r = dict(variant=name, video_w=int(W), video_h=int(H), s=sx)
    if meta is not None and name in meta.index:
        m = meta.loc[name]; r["file_MB"] = pd.to_numeric(m.file_bytes, errors="coerce") / 1e6
        r["peak_gpu_MiB"] = pd.to_numeric(m.peak_gpu_mem_MiB, errors="coerce")
        r["detect_min"] = pd.to_numeric(m.detect_seconds, errors="coerce") / 60
    if not f.exists():
        r["status"] = "no_features"; rows.append(r); continue
    cm = re.search(r"crop=(\d+):(\d+):(\d+):(\d+)", vf); ox, oy = (int(cm[3]), int(cm[4])) if cm else (0, 0)
    try:
        t = load(f)
    except Exception as e:                       # file still being written / corrupt -> re-pull later
        r["status"] = "unreadable"; rows.append(r); continue
    keep = inside(t.coord_x.values / sx + ox, t.coord_y.values / sx + oy); t = t[keep].reset_index(drop=True)
    if len(t) == 0:
        r["status"] = "empty"; rows.append(r); continue
    x = t.coord_x.values / sx + ox; y = t.coord_y.values / sx + oy
    vf_ = by_frame(t, x, y)
    frames = set(vf_) | set(ref_f)
    if a.max_frame: frames = {q for q in frames if q < a.max_frame}
    man_frames = set(man_f) & set(range(int(t.frame_number.min()), int(t.frame_number.max()) + 1))
    cnt = t.groupby("frame_number").size()
    r.update(status="ok", n_rows=len(t), tracks=t.worm_index_joined.nunique(),
             max_conc=int(cnt.max()), p99_conc=float(cnt.quantile(.99)),
             frame_cov=len(vf_) / max(1, len(frames)),
             recall_manual=match_rate(man_f, vf_, man_frames, a.R),
             precision_manual=match_rate(vf_, man_f, man_frames, a.R),
             recall_ref=match_rate(ref_f, vf_, set(ref_f) & set(vf_), a.R),
             precision_ref=match_rate(vf_, ref_f, set(ref_f) & set(vf_), a.R))
    dup = n = 0
    for fr, (p, _) in vf_.items():
        n += len(p)
        if len(p) > 1:
            d, _ = cKDTree(p).query(p, k=2); dup += int((d[:, 1] <= a.dup).sum())
    r["dup_rate"] = dup / n
    ts = pd.read_hdf(f, "/timeseries_data")[keep]
    r["median_length_um"] = float(ts.length.median())
    cols = [c for c in num if c in ts.columns]
    z = ((ts[cols].median() - ref_med[cols]).abs() / ref_sd[cols]).dropna()
    r["feat_drift_med"], r["feat_drift_p90"] = float(z.median()), float(z.quantile(.9))
    # skeleton position error vs the original run on matched detections (every k-th frame)
    try:
        import h5py
        with h5py.File(f) as h, h5py.File(a.ref) as hr:
            sk, skr = h["/skeleton"], hr["/skeleton"]
            errs = []
            for fr in sorted(set(vf_) & set(ref_f))[:: a.skel_every]:
                (p, ix), (q, iy) = vf_[fr], ref_f[fr]
                d, j = cKDTree(q).query(p)
                for k in np.where(d <= a.R)[0]:
                    s1 = sk[int(t.skeleton_id.values[ix[k]])] / sx + [ox, oy]
                    s2 = skr[int(ref_t.skeleton_id.values[iy[j[k]]])]
                    if np.isnan(s1).any() or np.isnan(s2).any(): continue
                    errs.append(min(np.linalg.norm(s1 - s2, axis=1).mean(), np.linalg.norm(s1[::-1] - s2, axis=1).mean()))
            r["skel_err_px"] = float(np.median(errs)) if errs else np.nan
    except Exception as e:
        r["skel_err_px"] = np.nan; r["note"] = f"skel:{e}"
    rows.append(r)
df = pd.DataFrame(rows); df.to_csv(a.out, index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
print(df.round(3).to_string(index=False))
