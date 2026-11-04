#!/usr/bin/env python3
"""Run the trained heatmap U-Net over a whole plate and draw detections.
  CUDA_VISIBLE_DEVICES=1 python show_unet_plate.py <d04|d01tl> [threshold=0.5]   env: deep-pose-tracker
Red circle = U-Net peak; green circle = your hand mark; cyan box = reviewed block (hand marks exist only inside)."""
import sys, os, numpy as np, cv2, torch
import heatmap_unet as hu
key = sys.argv[1]; thr = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
name = hu.NAMES[key]; img, fl = hu.flat(name); H, W = fl.shape
net = hu.Net().to("cuda"); net.load_state_dict(torch.load(f"{hu.OUT}/best.pt")); net.eval()
T, P = 512, 32; heat = np.zeros((H, W), np.float32); den = np.zeros((H, W), np.float32)
for y in range(0, H, T):
    for x in range(0, W, T):
        y0, x0, y1, x1 = y - P, x - P, min(y + T, H) + P, min(x + T, W) + P
        crop = np.pad(fl[max(y0, 0):min(y1, H), max(x0, 0):min(x1, W)], ((max(-y0, 0), max(y1 - H, 0)), (max(-x0, 0), max(x1 - W, 0))), mode="edge")
        ph, pw = (-crop.shape[0]) % 8, (-crop.shape[1]) % 8; crop = np.pad(crop, ((0, ph), (0, pw)), mode="edge")
        with torch.no_grad(): o = net(torch.from_numpy(crop)[None, None].float().cuda())[0].cpu()
        h = torch.sigmoid(o[0]).numpy(); d = o[1].numpy() / 10
        hh, ww = min(y + T, H) - y, min(x + T, W) - x
        heat[y:y + hh, x:x + ww] = h[P:P + hh, P:P + ww]; den[y:y + hh, x:x + ww] = d[P:P + hh, P:P + ww]
pk, sc = hu.peaks(heat, thr)
reg = hu.blocks("val" if key == "d04" else "test", name) + (hu.blocks("train", name) if key == "d04" else [])
eggs = hu.marks(name)
print(f"{name}: {len(pk)} peaks at threshold {thr}; density-map total {den.sum():.0f}; hand marks {len(eggs)} (eggs {sum(e['n'] for e in eggs)}) in {len(reg)} reviewed blocks")
vis = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
for bx, by in reg: cv2.rectangle(vis, (bx, by), (bx + 256, by + 256), (255, 200, 0), 2)
for e in eggs: cv2.circle(vis, (e["x"], e["y"]), 9, (0, 200, 0), 2)
for x, y in pk: cv2.circle(vis, (int(x), int(y)), 6, (0, 0, 255), 2)
os.makedirs(f"{hu.OUT}/show", exist_ok=True)
cv2.imwrite(f"{hu.OUT}/show/{key}_full.png", cv2.resize(vis, (1500, int(1500 * H / W)), interpolation=cv2.INTER_AREA))
# zoom: 4x on a reviewed block and on an unreviewed patch
def zoom(x, y, s=320, f=3, tag="z"):
    c = vis[y:y + s, x:x + s]; cv2.imwrite(f"{hu.OUT}/show/{key}_{tag}.png", cv2.resize(c, None, fx=f, fy=f, interpolation=cv2.INTER_CUBIC))
bx, by = reg[len(reg) // 2]; zoom(max(bx - 32, 0), max(by - 32, 0), tag="zoom_reviewed")
mask = np.zeros((H, W), bool)
for bx, by in reg: mask[by:by + 256, bx:bx + 256] = True
cand = [(int(x), int(y)) for x, y in pk if not mask[int(y), int(x)] and img[int(y), int(x)] > 40]
if cand:
    cx, cy = cand[len(cand) // 2]; zoom(int(np.clip(cx - 160, 0, W - 320)), int(np.clip(cy - 160, 0, H - 320)), tag="zoom_unreviewed")
