#!/usr/bin/env python3
"""Review gallery of the dead worms found by clean_tracks.py (env `tierpsy`):  python dead_gallery.py D06 [D07 ...]
For every site in ~/dtc_<day>_nobg_clean/dead_worms.csv: the plate around the site at the start (frame 100) and the end of the
video (frame N-100) with the site's skeleton drawn on the end frame. A dead worm looks identical in both. Labels:
strain camera round, site number, fraction of the video immobile. Writes figures/dead_gallery_<day>.png."""
import glob, os, re, sys, numpy as np, pandas as pd, cv2, h5py
sys.path.insert(0, os.path.expanduser("~/tierpsy-tracker"))
from tierpsy.gui.dtc_video import find_dtc_video
HERE = os.path.dirname(os.path.abspath(__file__)); R = 90; Z = 2


def frame(v, k):
    for _ in range(4):
        cap = cv2.VideoCapture(v); cap.set(cv2.CAP_PROP_POS_FRAMES, k); ok, im = cap.read()
        if ok: return im
    return None


for DAY in sys.argv[1:]:
    d = DAY.lower(); log = f"{os.path.expanduser('~')}/dtc_{d}_nobg_clean/dead_worms.csv"
    if not os.path.exists(log) or not len(pd.read_csv(log)): print(DAY, "no dead worms"); continue
    D = pd.read_csv(log); tiles = []
    if "worm_like" in D.columns: D = D.sort_values("worm_like", ascending=False)
    for video, g in D.groupby("video"):
        res = (glob.glob(os.path.expanduser(f"~/dtc_{d}_nobg/*/Results_NN/{video}*/metadata_featuresN.hdf5")) or [None])[0]
        v = find_dtc_video(res) if res else None
        if v is None: continue
        N = int(cv2.VideoCapture(v).get(cv2.CAP_PROP_FRAME_COUNT)); a, b = frame(v, 100), frame(v, N - 100)
        if a is None or b is None: continue
        h = h5py.File(res, "r"); t = h["trajectories_data"][:]; sk = h["skeleton"]
        m = re.search(r"_(TL|TM|BL|BM|BR)_(N2|FAT-1|FAT-4)_D\d+_(r\d|exp\d+)", video)
        for _, r in g.iterrows():
            x0 = int(np.clip(r.x - R, 0, a.shape[1] - 2 * R)); y0 = int(np.clip(r.y - R, 0, a.shape[0] - 2 * R))
            ca, cb = a[y0:y0 + 2 * R, x0:x0 + 2 * R].copy(), b[y0:y0 + 2 * R, x0:x0 + 2 * R].copy()
            ids = [int(i) for i in str(r.track_ids).split(";")]
            rows = np.where(np.isin(t["worm_index_joined"], ids) & (t["skeleton_id"] >= 0))[0]
            if len(rows):
                s_ = sk[t["skeleton_id"][rows[-1]]]
                if np.isfinite(s_).all(): cv2.polylines(cb, [(s_ - [x0, y0]).astype(np.int32)], False, (255, 0, 255), 1)
            tile = np.hstack([cv2.resize(ca, None, fx=Z, fy=Z), np.full((2 * R * Z, 4, 3), 255, np.uint8), cv2.resize(cb, None, fx=Z, fy=Z)])
            lab = f"{m.group(2)} {m.group(1)} {m.group(3)}  site {r.site}  {r.frac_video:.0%} immobile" if m else f"{video} site {r.site}"
            if "worm_like" in r: lab += ("  DEAD WORM" if str(r.worm_like) == "True" else "  junk (thin/faint)") + f"  c={r.contrast:.2f} w={r.width_px:.0f}"
            cv2.rectangle(tile, (0, 0), (tile.shape[1], 22), (0, 0, 0), -1)
            cv2.putText(tile, lab, (6, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
            tiles.append(tile)
    if not tiles: continue
    cols = 3; W = tiles[0].shape[1]; Ht = tiles[0].shape[0]
    while len(tiles) % cols: tiles.append(np.full((Ht, W, 3), 255, np.uint8))
    grid = np.vstack([np.hstack([np.pad(x, ((4, 4), (4, 4), (0, 0)), constant_values=255) for x in tiles[i:i + cols]]) for i in range(0, len(tiles), cols)])
    out = f"{HERE}/figures/dead_gallery_{d}.png"; cv2.imwrite(out, grid); print(DAY, len(D), "sites ->", out)
