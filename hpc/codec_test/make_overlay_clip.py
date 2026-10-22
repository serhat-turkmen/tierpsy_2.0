#!/usr/bin/env python3
"""Side-by-side skeleton overlay clip: production run (left) vs a compressed variant (right), drawn on the ORIGINAL video.
Skeletons in the two runs are matched (same frame, centroid within --R px); a skeleton with no partner in the other run is drawn
red (only in this run), matched ones green. Picks the 10 s window with the most unmatched skeletons unless --start is given.
usage: make_overlay_clip.py --video src.mp4 --orig orig_featuresN.hdf5 --var metadata_featuresN.hdf5 --out clip.mp4
          [--label "NVENC cq33"] [--start FRAME] [--seconds 10] [--scale 1.5]"""
import argparse, subprocess, numpy as np, pandas as pd, h5py, cv2
from scipy.spatial import cKDTree

ap = argparse.ArgumentParser()
ap.add_argument("--video", required=True); ap.add_argument("--orig", required=True); ap.add_argument("--var", required=True)
ap.add_argument("--out", required=True); ap.add_argument("--label", default="compressed"); ap.add_argument("--start", type=int)
ap.add_argument("--seconds", type=float, default=10); ap.add_argument("--R", type=float, default=40); ap.add_argument("--scale", type=float, default=1.5)
ap.add_argument("--interior", type=int, default=0, help="only consider windows scored on detections farther than N px from the border")
a = ap.parse_args()


def load(f):
    t = pd.read_hdf(f, "/trajectories_data")
    with h5py.File(f) as h: sk = h["skeleton"][:]
    t["i"] = np.arange(len(t)); t = t.dropna(subset=["coord_x", "coord_y"])
    return t.reset_index(drop=True), sk


def unmatched(a_, b_, R):
    """bool per row of a_: no row of b_ within R px in the same frame."""
    miss = np.ones(len(a_), bool); gb = {f: g for f, g in b_.groupby("frame_number")}
    for f, g in a_.groupby("frame_number"):
        if f in gb:
            d, _ = cKDTree(gb[f][["coord_x", "coord_y"]].values).query(g[["coord_x", "coord_y"]].values)
            miss[g.index.values] = d >= R
    return miss


o, so = load(a.orig); v, sv = load(a.var)
o["miss"] = unmatched(o, v, a.R); v["miss"] = unmatched(v, o, a.R)
cap = cv2.VideoCapture(a.video); W = int(cap.get(3)); H = int(cap.get(4)); n = int(a.seconds * 25)
if a.start is None:
    both = pd.concat([o, v]); both = both[both.miss]
    if a.interior:
        m = a.interior; both = both[(both.coord_x > m) & (both.coord_x < W - m) & (both.coord_y > m) & (both.coord_y < H - m)]
    c = both.groupby("frame_number").size().reindex(range(int(o.frame_number.max()) + 1), fill_value=0).values
    w = np.convolve(c, np.ones(n), "valid"); a.start = int(w.argmax())
print("window start frame", a.start, "t =", a.start / 25, "s; unmatched skeletons in window:", int(w.max()) if 'w' in dir() else "n/a")
by = lambda t: {f: g for f, g in t.groupby("frame_number")}
bo, bv = by(o), by(v)
S = a.scale
for _ in range(a.start): cap.grab()          # cv2 seeking fails on these files -> skip sequentially
OW, OH = 2 * int(W * S), int(H * S) + 30
ff = subprocess.Popen(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{OW}x{OH}", "-r", "25",
                       "-i", "-", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", a.out], stdin=subprocess.PIPE)
GREEN, RED = (80, 200, 80), (60, 60, 230)


def draw(img, grp, sk, label, count):
    im = cv2.resize(img, None, fx=S, fy=S, interpolation=cv2.INTER_LINEAR)
    if grp is not None:
        for _, r in grp.iterrows():
            p = (sk[int(r.i)] * S).astype(np.int32)
            if np.isfinite(p).all(): cv2.polylines(im, [p.reshape(-1, 1, 2)], False, RED if r.miss else GREEN, 2, cv2.LINE_AA)
    bar = np.zeros((30, im.shape[1], 3), np.uint8)
    cv2.putText(bar, f"{label}: {count} skeletons", (8, 21), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA)
    return np.vstack([bar, im])


for k in range(n):
    ok, fr = cap.read()
    if not ok: break
    f = a.start + k
    go, gv = bo.get(f), bv.get(f)
    L = draw(fr, go, so, "production (original)", 0 if go is None else len(go))
    Rr = draw(fr, gv, sv, a.label, 0 if gv is None else len(gv))
    cv2.putText(L, f"frame {f}  t={f/25:.1f}s  green=in both runs  red=only in this run", (8, L.shape[0] - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
    ff.stdin.write(np.ascontiguousarray(np.hstack([L, Rr])).tobytes())
ff.stdin.close(); ff.wait(); print("wrote", a.out)
