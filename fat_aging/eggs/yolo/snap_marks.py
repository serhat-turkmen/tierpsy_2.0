#!/usr/bin/env python3
"""Snap hand marks to the local dark blob centre (offline, original labels untouched).
For each non-clump mark: weights = max(0, local background - smoothed intensity) inside radius R of the mark,
background = median of a 31x31 window; snapped point = weighted centroid of pixels darker than `K` x the
darkest contrast.  Marks with weak contrast or a move > R are left where they were.  Writes eggs/yolo/snapped/<video>.json
and prints the shift distribution.   env: tierpsy (cv2, numpy)"""
import os, json, glob, sys
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); LAB = f"{HERE}/../labels"
CACHE = os.path.expanduser("~/egg_label_cache"); OUT = f"{HERE}/snapped"; os.makedirs(OUT, exist_ok=True)
R, K, MINC = 6, 0.5, 8

def snap(img, bg, x, y):
    g = cv2.GaussianBlur(img, (0, 0), 1.0).astype(np.float32)
    y0, y1, x0, x1 = max(y - R, 0), y + R + 1, max(x - R, 0), x + R + 1
    w = np.clip(bg[y0:y1, x0:x1] - g[y0:y1, x0:x1], 0, None)
    yy, xx = np.mgrid[y0:y0 + w.shape[0], x0:x0 + w.shape[1]]; w = w * (np.hypot(xx - x, yy - y) <= R)
    if w.max() < MINC: return None
    w = np.where(w >= K * w.max(), w, 0)
    return float((w * xx).sum() / w.sum()), float((w * yy).sum() / w.sum()), float(w.max())

for f in sorted(glob.glob(f"{LAB}/*.json")):
    d = json.load(open(f)); name = d["video"]; img = cv2.imread(f"{CACHE}/{name}_median.png", 0)
    bg = cv2.medianBlur(img, 31).astype(np.float32); sh, kept = [], 0; res = []
    for e in d["eggs"]:
        s = snap(img, bg, e["x"], e["y"]) if e["n"] == 1 else None
        if s is None: res.append(dict(e, sx=e["x"], sy=e["y"], snapped=False)); continue
        sx, sy, c = s; dist = float(np.hypot(sx - e["x"], sy - e["y"])); sh.append(dist)
        res.append(dict(e, sx=round(sx, 1), sy=round(sy, 1), snapped=True, shift=round(dist, 1), contrast=round(c, 1)))
    json.dump(dict(video=name, eggs=res), open(f"{OUT}/{name}.json", "w"))
    sh = np.array(sh)
    if len(sh): print(f"{name}: {len(d['eggs'])} marks, snapped {len(sh)}; shift px median {np.median(sh):.1f} p75 {np.percentile(sh,75):.1f} p90 {np.percentile(sh,90):.1f} max {sh.max():.1f}; unsnapped (clump/low contrast) {len(d['eggs'])-len(sh)}")
