#!/usr/bin/env python3
"""Whole-plate egg suggestions for the labelling page.
  python prelabel_cli.py <video-name>      -> ~/egg_label_cache/<video-name>_unet.json  {"peaks": [[x, y, score], ...]}
Needs the worm-free median ~/egg_label_cache/<video-name>_median.png (the labelling page makes it) and the trained heatmap
U-Net (yolo/unet_best.pt).  env: deep-pose-tracker (torch + cuda); the server starts it on GPU 1.  Peaks with score >= 0.1 are kept;
the page filters with its threshold slider."""
import os, sys, json
import numpy as np, torch
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import heatmap_unet as hu
name = sys.argv[1]; img, fl = hu.flat(name); H, W = fl.shape
net = hu.Net().to(hu.dev); net.load_state_dict(torch.load(f"{HERE}/unet_best.pt", map_location=hu.dev)); net.eval()
T, P = 512, 32; heat = np.zeros((H, W), np.float32)
for y in range(0, H, T):
    for x in range(0, W, T):
        y0, x0, y1, x1 = y - P, x - P, min(y + T, H) + P, min(x + T, W) + P
        crop = np.pad(fl[max(y0, 0):min(y1, H), max(x0, 0):min(x1, W)], ((max(-y0, 0), max(y1 - H, 0)), (max(-x0, 0), max(x1 - W, 0))), mode="edge")
        ph, pw = (-crop.shape[0]) % 8, (-crop.shape[1]) % 8; crop = np.pad(crop, ((0, ph), (0, pw)), mode="edge")
        with torch.no_grad(): o = net(torch.from_numpy(crop)[None, None].float().to(hu.dev))[0].cpu()
        h = torch.sigmoid(o[0]).numpy(); hh, ww = min(y + T, H) - y, min(x + T, W) - x
        heat[y:y + hh, x:x + ww] = h[P:P + hh, P:P + ww]
pk, sc = hu.peaks(heat, 0.1)
keep = [(int(x), int(y), round(float(s), 3)) for (x, y), s in zip(pk, sc) if img[int(y), int(x)] > 40]   # inside the plate
tmp = f"{hu.CACHE}/{name}_unet.json.tmp"; json.dump(dict(peaks=keep, model="unet_best.pt"), open(tmp, "w")); os.replace(tmp, f"{hu.CACHE}/{name}_unet.json")
print(name, len(keep), "suggestions")
