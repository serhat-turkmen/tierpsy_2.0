#!/usr/bin/env python3
"""Early video frame with the DT_C worm number drawn on each worm, to match worms to another program (e.g. WormLab).
  ~/miniconda3/envs/tierpsy/bin/python tools/label_frame.py RESULTS_featuresN.hdf5 VIDEO.mp4 OUT_PREFIX [--frame N] [--summary worms.csv --video STEM]
Worm numbers are the `worm_index` column of the per-worm feature tables.  With --summary only the worms that are in that table
are labelled in colour (the others, if any, in grey).  Writes OUT_PREFIX_full.png (whole frame) and OUT_PREFIX_zoom.png (worms only).
"""
import argparse, h5py, numpy as np, pandas as pd, cv2
ap = argparse.ArgumentParser(); ap.add_argument("feat"); ap.add_argument("video"); ap.add_argument("out")
ap.add_argument("--frame", type=int); ap.add_argument("--summary"); ap.add_argument("--video-stem", dest="stem")
a = ap.parse_args()
h = h5py.File(a.feat, "r"); t = h["timeseries_data"][:]; sk = h["skeleton"][:]
wi, fr = t["worm_index"], t["timestamp"].astype(int)
keep = None
if a.summary:
    s = pd.read_csv(a.summary); keep = set(s[s.video == a.stem].worm_index.astype(int))
want = keep if keep else set(np.unique(wi).tolist())
if a.frame is None:   # earliest frame >= 50 where all wanted worms exist (else the frame with the most)
    best = None
    for f in range(50, int(fr.max()), 25):
        n = len(want & set(wi[fr == f].tolist()))
        if best is None or n > best[0]: best = (n, f)
        if n == len(want): break
    a.frame = best[1]
if a.video.lower().endswith(".png"):   # a frame already saved as an image
    im = cv2.imread(a.video); ok = im is not None
else:
    cap = cv2.VideoCapture(a.video); cap.set(cv2.CAP_PROP_POS_FRAMES, a.frame); ok, im = cap.read()
assert ok, "cannot read frame"
if im.ndim == 2: im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGR)
pal = [(40, 40, 255), (255, 120, 0), (0, 170, 0), (200, 0, 200), (0, 170, 220), (120, 60, 0), (0, 0, 160), (130, 130, 0)]
m = np.where(fr == a.frame)[0]; labels = []
for i in m:
    w = int(wi[i]); col = pal[w % len(pal)] if (keep is None or w in keep) else (150, 150, 150)
    p = sk[i]; 
    if np.isnan(p).any(): continue
    labels.append((w, p, col))
for w, p, col in labels:
    cv2.polylines(im, [np.round(p).astype(np.int32)], False, col, 3)
placed = []   # label boxes already drawn, so numbers do not cover each other
FS, TH = 2.2, 6
for w, p, col in labels:
    x, y = p[len(p) // 2]; x, y = int(x), int(y)
    txt = str(w); (tw, th), _ = cv2.getTextSize(txt, cv2.FONT_HERSHEY_SIMPLEX, FS, TH)
    bw, bh = tw + 16, th + 20; choice = None
    for r in (60, 110, 170, 240):
        for dx, dy in ((1, -1), (-1, -1), (1, 1), (-1, 1), (0, -1), (0, 1), (1, 0), (-1, 0)):
            cx, cy = x + dx * r, y + dy * r; bx0, by0 = cx - (bw if dx < 0 else 0 if dx > 0 else bw // 2), cy - (bh if dy < 0 else 0 if dy > 0 else bh // 2)
            box = (bx0, by0, bx0 + bw, by0 + bh)
            if all(box[2] < q[0] or box[0] > q[2] or box[3] < q[1] or box[1] > q[3] for q in placed) and box[0] >= 0 and box[1] >= 0:
                choice = (cx, cy, box); break
        if choice: break
    cx, cy, box = choice or (x + 60, y - 60, (x + 60, y - 60 - bh, x + 60 + bw, y - 60))
    placed.append(box)
    cv2.line(im, (x, y), (cx, cy), col, 3); cv2.rectangle(im, (box[0], box[1]), (box[2], box[3]), (255, 255, 255), -1)
    cv2.putText(im, txt, (box[0] + 8, box[3] - 10), cv2.FONT_HERSHEY_SIMPLEX, FS, col, TH, cv2.LINE_AA)
cv2.putText(im, f"frame {a.frame} ({a.frame / 25:.1f} s)", (30, 110), cv2.FONT_HERSHEY_SIMPLEX, 3.0, (0, 0, 0), 10, cv2.LINE_AA)
cv2.putText(im, f"frame {a.frame} ({a.frame / 25:.1f} s)", (30, 110), cv2.FONT_HERSHEY_SIMPLEX, 3.0, (255, 255, 255), 5, cv2.LINE_AA)
H, W = im.shape[:2]
cv2.imwrite(a.out + "_full.png", cv2.resize(im, (W // 2, H // 2), interpolation=cv2.INTER_AREA))
if labels:
    pts = np.vstack([p for _, p, _ in labels]); x0, y0 = np.maximum(pts.min(0) - 250, 0).astype(int); x1, y1 = np.minimum(pts.max(0) + 450, [W, H]).astype(int)
    cv2.imwrite(a.out + "_zoom.png", im[y0:y1, x0:x1])
print("frame", a.frame, "worms labelled:", sorted(w for w, _, _ in labels))
