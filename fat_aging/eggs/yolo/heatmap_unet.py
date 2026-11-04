#!/usr/bin/env python3
"""Heatmap U-Net for egg counting on the worm-free median images (same blocks/splits as the YOLO run).

Input : background-flattened darkness  (local median(31) - image) / 30   (eggs are positive blobs)
Output: ch0 = egg-centre heatmap (Gaussian sigma 2 at each mark; a clump is one peak)
        ch1 = density map (each mark adds mass n, so the sum over an area = number of eggs, clumps included)
Train : D04 BM N2 r3 blocks (minus the 5 held-out) + 40 empty D01 FAT-1 blocks; random 128 px crops, flips, rot90, contrast jitter
Val   : the 5 held-out D04 blocks -> picks the peak threshold.   Test: D01 TL N2 r1 (other day / camera), threshold fixed from val.
Scoring as eval_sliced.py: only inside hand-reviewed blocks, a peak is correct if within 6 px of an unmatched mark.

  CUDA_VISIBLE_DEVICES=1 python heatmap_unet.py [steps=4000]       env: deep-pose-tracker
"""
import os, sys, json, glob
import numpy as np, cv2, torch, torch.nn as nn, torch.nn.functional as F

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.expanduser("~/egg_label_cache"); DATA = os.path.expanduser("~/egg_yolo/data"); OUT = os.path.expanduser("~/egg_yolo/unet")
os.makedirs(OUT, exist_ok=True)
B, SIG, MATCH, CROP, PAD = 256, 2.0, 6, 128, 32
NAMES = {"d04": "20261013_1103_83_BM_N2_D04_r3", "d01tl": "20261010_1204_44_TL_N2_D01_r1", "d01tm": "20261010_1204_80_TM_FAT-1_D01_r1"}
dev = "cuda"


def flat(name):
    img = cv2.imread(f"{CACHE}/{name}_median.png", 0)
    bg = cv2.medianBlur(img, 31).astype(np.float32)
    return img, ((bg - img.astype(np.float32)) / 30.0).clip(-2, 6)


def marks(name):
    return json.load(open(f"{HERE}/../labels/{name}.json"))["eggs"]


def blocks(split, name):
    return [tuple(int(v) for v in os.path.basename(p)[len(name) + 1:-4].split("_"))
            for p in sorted(glob.glob(f"{DATA}/{split}/images/{name}_*.png"))]


def targets(eggs, bx, by, size=B):
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32); heat = np.zeros((size, size), np.float32); den = np.zeros_like(heat)
    for e in eggs:
        x, y = e["x"] - bx, e["y"] - by
        if -8 <= x < size + 8 and -8 <= y < size + 8:
            g = np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * SIG ** 2))
            heat = np.maximum(heat, g); den += e["n"] * g / (2 * np.pi * SIG ** 2)
    return heat, den


class Net(nn.Module):
    def __init__(s, c=(16, 32, 64, 128)):
        super().__init__()
        blk = lambda i, o: nn.Sequential(nn.Conv2d(i, o, 3, padding=1), nn.BatchNorm2d(o), nn.ReLU(True), nn.Conv2d(o, o, 3, padding=1), nn.BatchNorm2d(o), nn.ReLU(True))
        s.e = nn.ModuleList([blk(1, c[0]), blk(c[0], c[1]), blk(c[1], c[2]), blk(c[2], c[3])])
        s.u = nn.ModuleList([blk(c[3] + c[2], c[2]), blk(c[2] + c[1], c[1]), blk(c[1] + c[0], c[0])])
        s.o = nn.Conv2d(c[0], 2, 1)

    def forward(s, x):
        f = []
        for i, b in enumerate(s.e):
            x = b(x if i == 0 else F.max_pool2d(x, 2)); f.append(x)
        for b, sk in zip(s.u, (f[2], f[1], f[0])):
            x = b(torch.cat([F.interpolate(x, scale_factor=2, mode="bilinear", align_corners=False), sk], 1))
        return s.o(x)


def train_set():
    items = []
    for key, split in (("d04", "train"), ("d01tm", "train")):
        n = NAMES[key]; _, fl = flat(n); eg = marks(n)
        for bx, by in blocks(split, n):
            h, d = targets(eg, bx, by)
            items.append((fl[by:by + B, bx:bx + B].copy(), h, d))
    return items


def batch(items, bs):
    X, H, D = [], [], []
    for _ in range(bs):
        x, h, d = items[np.random.randint(len(items))]
        i, j = np.random.randint(0, B - CROP + 1, 2); sl = (slice(i, i + CROP), slice(j, j + CROP))
        x, h, d = x[sl], h[sl], d[sl]; k = np.random.randint(4); fl = np.random.rand() < 0.5
        x, h, d = (np.rot90(a, k) for a in (x, h, d))
        if fl: x, h, d = (a[:, ::-1] for a in (x, h, d))
        X.append(x * np.random.uniform(0.7, 1.3)); H.append(h); D.append(d)
    t = lambda a: torch.from_numpy(np.ascontiguousarray(np.array(a)))[:, None].float().to(dev)
    return t(X), t(H), t(D)


def infer_block(net, fl, bx, by):
    """heat, density for one 256 px block, using PAD px of real image context around it"""
    H, W = fl.shape
    x0, y0, x1, y1 = bx - PAD, by - PAD, bx + B + PAD, by + B + PAD
    crop = np.pad(fl[max(y0, 0):min(y1, H), max(x0, 0):min(x1, W)],
                  ((max(-y0, 0), max(y1 - H, 0)), (max(-x0, 0), max(x1 - W, 0))), mode="edge")
    with torch.no_grad():
        o = net(torch.from_numpy(crop)[None, None].float().to(dev))[0].cpu()
    return torch.sigmoid(o[0]).numpy()[PAD:PAD + B, PAD:PAD + B], (o[1].numpy() / 10.0)[PAD:PAD + B, PAD:PAD + B]


def peaks(heat, t):
    h = torch.from_numpy(heat)[None, None]; m = (F.max_pool2d(h, 5, 1, 2) == h) & (h > t)
    ys, xs = np.where(m[0, 0].numpy()); return np.c_[xs, ys].astype(np.float32), heat[ys, xs]


def score(preds, gt_xy, gt_n):
    used = np.zeros(len(gt_xy), bool); tp = 0
    for p in preds:
        if len(gt_xy) == 0: break
        d = np.hypot(*(gt_xy - p).T); d[used] = 1e9; j = d.argmin()
        if d[j] <= MATCH: used[j] = True; tp += 1
    return tp, len(preds) - tp, len(gt_xy) - tp


def evaluate(net, key, split, ts):
    n = NAMES[key]; _, fl = flat(n); eg = marks(n); res = {t: [0, 0, 0] for t in ts}; dens = 0.0; ngt = 0; npk = {t: 0 for t in ts}
    for bx, by in blocks(split, n):
        heat, den = infer_block(net, fl, bx, by); dens += float(den.sum())
        sel = [e for e in eg if bx <= e["x"] < bx + B and by <= e["y"] < by + B]
        gxy = np.array([[e["x"] - bx, e["y"] - by] for e in sel]).reshape(-1, 2); ngt += sum(e["n"] for e in sel)
        for t in ts:
            p, _ = peaks(heat, t); r = score(p, gxy, None)
            for i in range(3): res[t][i] += r[i]
            npk[t] += len(p)
    return res, dens, ngt, npk


def main(steps):
    torch.manual_seed(0); np.random.seed(0)
    items = train_set(); print("train blocks", len(items), "with eggs", sum(h.max() > 0.5 for _, h, _ in items), flush=True)
    net = Net().to(dev); opt = torch.optim.AdamW(net.parameters(), 2e-3, weight_decay=1e-4)
    sch = torch.optim.lr_scheduler.OneCycleLR(opt, 2e-3, total_steps=steps)
    ts = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7]; best = (-1, None, None)
    for it in range(1, steps + 1):
        net.train(); x, h, d = batch(items, 32); o = net(x)
        w = 1 + 30 * h; lh = (F.binary_cross_entropy_with_logits(o[:, :1], h, reduction="none") * w).mean()
        ld = F.mse_loss(o[:, 1:], d * 10.0) * 100
        loss = lh + ld; opt.zero_grad(); loss.backward(); opt.step(); sch.step()
        if it % 500 == 0:
            net.eval(); res, dens, ngt, _ = evaluate(net, "d04", "val", ts)
            f1 = {t: 2 * r[0] / max(2 * r[0] + r[1] + r[2], 1) for t, r in res.items()}; tb = max(f1, key=f1.get)
            print(f"step {it} loss {loss.item():.3f} (heat {lh.item():.3f} dens {ld.item():.3f}) val best F1 {f1[tb]:.2f} @t={tb}; density count {dens:.1f} vs {ngt}", flush=True)
            if f1[tb] >= best[0]: best = (f1[tb], tb, {k: v.clone() for k, v in net.state_dict().items()})
    net.load_state_dict(best[2]); net.eval(); torch.save(best[2], f"{OUT}/best.pt"); tb = best[1]
    print(f"\nbest val F1 {best[0]:.2f} at threshold {tb} (chosen on val)")
    print(f"{'set':26s} {'thr':>4s} {'GT':>4s} {'pred':>5s} {'TP':>4s} {'FP':>4s} {'FN':>4s} {'prec':>5s} {'recall':>6s}   density-sum vs eggs GT")
    for key, split, lab in (("d04", "val", "val (D04 held-out)"), ("d01tl", "test", "test (D01 TL, other day)")):
        res, dens, ngt, npk = evaluate(net, key, split, ts)
        for t in ts:
            tp, fp, fn = res[t]; mark = " <- chosen" if t == tb else ""
            print(f"{lab:26s} {t:4.1f} {tp + fn:4d} {tp + fp:5d} {tp:4d} {fp:4d} {fn:4d} {tp / max(tp + fp, 1):5.2f} {tp / max(tp + fn, 1):6.2f}{mark}")
        print(f"{'':26s} density-map count {dens:.1f} vs hand-marked eggs {ngt}  (error {100 * (dens - ngt) / max(ngt, 1):+.0f}%)")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 4000)
