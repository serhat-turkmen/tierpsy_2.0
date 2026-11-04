#!/usr/bin/env python3
"""Re-count dead worms with an appearance check (env `tierpsy`):  python recount_dead.py D01 [D02 ...]
Dead-worm candidates from clean_tracks.dead_sites (immobile >= 50% of the video at one site, inside the plate) are kept only if
the object looks like a worm on the worm-free median image (12 frames): across the skeleton, contrast (dip / background) >= 0.65
and dip width >= 6 px. Calibrated 2026-10-30: 5 dead worms Serhat confirmed (D06 BM N2 r2: width 9-11 px, contrast 0.70-0.84)
vs 5 immobile junk sites in D01 (agar grooves, streak, bubble rim: width 3-7 px, contrast 0.35-0.61). Rewrites
~/dtc_<day>_nobg_clean/dead_worms.csv (with width/contrast and a 'worm_like' flag; dead_counts.py uses worm_like rows)."""
import glob, os, sys, numpy as np, pandas as pd, h5py, cv2
from scipy.ndimage import map_coordinates
import clean_tracks as ct, track_quality as q
from tierpsy.gui.dtc_video import find_dtc_video
MIN_CONTRAST, MIN_WIDTH = 0.65, 6

def median_img(v, n=12):
    for _ in range(4):
        cap = cv2.VideoCapture(v); N = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); fr = []
        for k in np.linspace(0, max(N - 1, 0), n).astype(int):
            cap.set(cv2.CAP_PROP_POS_FRAMES, k); ok, im = cap.read()
            if ok: fr.append(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY))
        if len(fr) >= n // 2: return np.median(np.array(fr), 0).astype(float)
    return None

def appearance(g, s):
    d = np.gradient(s, axis=0); d /= (np.linalg.norm(d, axis=1, keepdims=True) + 1e-9); nrm = np.stack([-d[:, 1], d[:, 0]], 1); off = np.arange(-14, 15); W, C = [], []
    for i in range(6, len(s) - 6, 2):
        pts = s[i][None, :] + off[:, None] * nrm[i][None, :]; v = map_coordinates(g, [pts[:, 1], pts[:, 0]], order=1)
        bg = np.median(np.r_[v[:5], v[-5:]]); dip = bg - v; dep = dip[11:18].max()
        W.append((dip > dep / 2).sum() if dep > 1 else 0); C.append(dep / max(bg, 1))
    return float(np.median(W)), float(np.median(C))

for DAY in sys.argv[1:]:
    d = DAY.lower(); rows = []
    for src in sorted(glob.glob(os.path.expanduser(f"~/dtc_{d}_nobg/**/metadata_featuresN.hdf5"), recursive=True)):
        name = os.path.basename(os.path.dirname(src)).replace("_cropped", "")
        nf, tr, ch, mem = q.analyse(src, members=True); A = ct.arena_mask(src); out = ct.outside_ids(src, A)
        dead, _ = ct.dead_sites(src, nf); dead = [st for st in dead if not set(st["ids"]) & out]
        if not dead: continue
        v = find_dtc_video(src); g = median_img(v) if v else None
        h = h5py.File(src, "r"); t = h["trajectories_data"][:]; sk = h["skeleton"]
        for k, st in enumerate(dead):
            rws = np.where(np.isin(t["worm_index_joined"], st["ids"]) & (t["skeleton_id"] >= 0))[0]
            s_ = np.nanmedian(np.array([sk[t["skeleton_id"][j]] for j in rws[::max(1, len(rws) // 50)]]), 0)
            w, c = appearance(g, s_) if g is not None else (np.nan, np.nan)
            rows.append(dict(video=name, site=k, x=round(st["x"]), y=round(st["y"]), frames=st["frames"], frac_video=round(st["frames"] / nf, 2),
                             len_px=round(st["len_px"]), track_ids=";".join(map(str, st["ids"])), width_px=w, contrast=round(c, 3),
                             worm_like=bool(c >= MIN_CONTRAST and w >= MIN_WIDTH)))
    R = pd.DataFrame(rows, columns=["video", "site", "x", "y", "frames", "frac_video", "len_px", "track_ids", "width_px", "contrast", "worm_like"])
    R.to_csv(os.path.expanduser(f"~/dtc_{d}_nobg_clean/dead_worms.csv"), index=False)
    print(DAY, "candidates", len(R), "worm-like (dead worms)", int(R.worm_like.sum()) if len(R) else 0, flush=True)
