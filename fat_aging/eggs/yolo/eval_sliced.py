#!/usr/bin/env python3
"""Compare plain full-image YOLO inference with sliced inference (256 px windows, 64 px overlap,
each upscaled to 512 by the model, boxes merged by NMS).  Scored only inside the hand-reviewed
256 px blocks (unreviewed areas have no ground truth).  A detection is correct if it is within
MATCH px of an unmatched ground-truth mark.   Reports precision / recall and the egg count error
(clump box = 2 eggs).

  python eval_sliced.py <weights>    -> prints a table, writes overlay PNGs to ~/egg_yolo/out
"""
import os, sys, json, glob
import numpy as np, cv2, torch, torchvision
from ultralytics import YOLO

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.expanduser("~/egg_cache") if False else os.path.expanduser("~/egg_label_cache")
OUT = os.path.expanduser("~/egg_yolo/out"); os.makedirs(OUT, exist_ok=True)
B, MATCH, CONF = 256, 6, float(os.environ.get("CONF", 0.25))
SETS = {"val (D04 held-out blocks)": ("20261013_1103_83_BM_N2_D04_r3", "val"),
        "test (D01 TL, other day)": ("20261010_1204_44_TL_N2_D01_r1", "test")}


def blocks_of(split, name):
    return [tuple(int(v) for v in os.path.basename(p)[len(name) + 1:-4].split("_"))
            for p in sorted(glob.glob(os.path.expanduser(f"~/egg_yolo/data/{split}/images/{name}_*.png")))]


def predict_plain(model, img):
    r = model.predict(cv2.cvtColor(img, cv2.COLOR_GRAY2BGR), imgsz=1280, conf=CONF, verbose=False, max_det=3000)[0]
    return r.boxes.xywh.cpu().numpy()[:, :2], r.boxes.cls.cpu().numpy(), r.boxes.conf.cpu().numpy()


def predict_sliced(model, img, size=B, overlap=64):
    H, W = img.shape; step = size - overlap; P, C, S = [], [], []
    for y in range(0, max(H - overlap, 1), step):
        for x in range(0, max(W - overlap, 1), step):
            y0, x0 = min(y, H - size), min(x, W - size)
            crop = cv2.cvtColor(img[y0:y0 + size, x0:x0 + size], cv2.COLOR_GRAY2BGR)
            r = model.predict(crop, imgsz=512, conf=CONF, verbose=False)[0]
            b = r.boxes
            if len(b):
                xy = b.xywh.cpu().numpy()[:, :2] + [x0, y0]
                P.append(xy); C.append(b.cls.cpu().numpy()); S.append(b.conf.cpu().numpy())
    if not P:
        return np.zeros((0, 2)), np.zeros(0), np.zeros(0)
    P, C, S = np.concatenate(P), np.concatenate(C), np.concatenate(S)
    boxes = torch.tensor(np.c_[P - 6, P + 6], dtype=torch.float32)
    keep = torchvision.ops.nms(boxes, torch.tensor(S), 0.3).numpy()
    return P[keep], C[keep], S[keep]


def score(pred, cls, gt, region):
    """pred (N,2), cls (N), gt list of dict, region list of (bx,by)"""
    inreg = lambda x, y: any(bx <= x < bx + B and by <= y < by + B for bx, by in region)
    keep = [i for i, (x, y) in enumerate(pred) if inreg(x, y)]
    pred, cls = pred[keep], cls[keep]
    g = np.array([[e["x"], e["y"]] for e in gt if inreg(e["x"], e["y"])]).reshape(-1, 2)
    gn = np.array([e["n"] for e in gt if inreg(e["x"], e["y"])])
    used = np.zeros(len(g), bool); tp = 0
    for p in pred:
        if len(g) == 0: break
        d = np.hypot(*(g - p).T); d[used] = 1e9; j = d.argmin()
        if d[j] <= MATCH: used[j] = True; tp += 1
    fp, fn = len(pred) - tp, len(g) - tp
    n_pred = int((1 + (cls == 1)).sum()); n_gt = int(gn.sum())
    return dict(gt=len(g), pred=len(pred), tp=tp, fp=fp, fn=fn, P=tp / max(len(pred), 1), R=tp / max(len(g), 1),
                eggs_gt=n_gt, eggs_pred=n_pred), pred


def main(w):
    model = YOLO(w)
    print(f"weights {w}  conf {CONF}  match {MATCH}px")
    print(f"{'set':28s} {'method':8s} {'GT':>4s} {'pred':>5s} {'TP':>4s} {'FP':>4s} {'FN':>4s} {'prec':>6s} {'recall':>6s} {'eggs GT':>8s} {'eggs pred':>9s}")
    for label, (name, split) in SETS.items():
        img = cv2.imread(f"{CACHE}/{name}_median.png", 0)
        gt = json.load(open(f"{HERE}/../labels/{name}.json"))["eggs"]; reg = blocks_of(split, name)
        for meth, fn in (("plain", predict_plain), ("sliced", predict_sliced)):
            pred, cls, conf = fn(model, img)
            s, kept = score(pred, cls, gt, reg)
            print(f"{label:28s} {meth:8s} {s['gt']:4d} {s['pred']:5d} {s['tp']:4d} {s['fp']:4d} {s['fn']:4d} {s['P']:6.2f} {s['R']:6.2f} {s['eggs_gt']:8d} {s['eggs_pred']:9d}")
            if meth == "sliced":
                vis = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
                for bx, by in reg: cv2.rectangle(vis, (bx, by), (bx + B, by + B), (255, 200, 0), 1)
                for e in gt: cv2.circle(vis, (e["x"], e["y"]), 9, (0, 200, 0), 1)
                for x, y in kept: cv2.circle(vis, (int(x), int(y)), 6, (0, 0, 255), 1)
                x0, y0 = min(b[0] for b in reg), min(b[1] for b in reg)
                x1, y1 = max(b[0] for b in reg) + B, max(b[1] for b in reg) + B
                cv2.imwrite(f"{OUT}/{split}_sliced.png", vis[y0:y1, x0:x1])
        # full plate, no ground truth outside reviewed blocks
        pred, cls, conf = predict_sliced(model, img)
        print(f"{'':28s} full-plate sliced detections: {len(pred)}  (eggs {int((1 + (cls == 1)).sum())}); hand-marked in {len(reg)} reviewed blocks only")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/egg_yolo/runs/n512/weights/best.pt"))
