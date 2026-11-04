#!/usr/bin/env python3
"""Build a YOLO egg dataset from the hand labels (only reviewed windows are used: unreviewed
specks are NOT negatives).  Crops are 256 px blocks of the worm-free median image.

  train : D04 BM N2 r3 reviewed blocks (except hold-out) + D01 TM FAT-1 reviewed blocks (0 eggs)
  val   : D04 hold-out blocks (spatially separate from train, same plate)
  test  : D01 TL N2 r1 reviewed blocks (other day, other camera)  -> written to out/test, not used in training

Classes: 0 = egg, 1 = clump (n >= 2 eggs in one mark).  Box = BOX px square around the mark.
"""
import os, sys, json, glob, random
import numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.join(HERE, "..", "labels")
CACHE = os.path.expanduser("~/egg_label_cache")
OUT = os.path.expanduser("~/egg_yolo/data")
BOX, B = 12, 256
HOLD = 5          # D04 blocks held out for validation
random.seed(0)


def blocks(tiles):
    """reviewed windows -> list of 256 px blocks [x, y]"""
    out = set()
    for t in tiles:
        x, y = t[0], t[1]; s = t[2] if len(t) > 2 else B
        for yy in range(y, y + s, B):
            for xx in range(x, x + s, B):
                out.add((xx, yy))
    return sorted(out)


def write(split, name, img, bx, by, eggs):
    H, W = img.shape
    crop = img[by:by + B, bx:bx + B]
    if crop.shape != (B, B):
        return 0
    stem = f"{name}_{bx}_{by}"
    os.makedirs(f"{OUT}/{split}/images", exist_ok=True); os.makedirs(f"{OUT}/{split}/labels", exist_ok=True)
    cv2.imwrite(f"{OUT}/{split}/images/{stem}.png", crop)
    lines = []
    for e in eggs:
        x, y = e["x"] - bx, e["y"] - by
        if 0 <= x < B and 0 <= y < B:
            cls = 0 if e["n"] == 1 else 1
            lines.append(f"{cls} {x / B:.6f} {y / B:.6f} {BOX / B:.6f} {BOX / B:.6f}")
    open(f"{OUT}/{split}/labels/{stem}.txt", "w").write("\n".join(lines))
    return len(lines)


def main():
    stats = {}
    for f in sorted(glob.glob(f"{LAB}/*.json")):
        d = json.load(open(f)); name = d["video"]
        img = cv2.imread(f"{CACHE}/{name}_median.png", 0)
        bl = blocks(d["reviewed_tiles"])
        if "D04" in name:
            random.shuffle(bl)
            parts = {"val": bl[:HOLD], "train": bl[HOLD:]}
        elif "TL_N2_D01" in name:
            parts = {"test": bl}
        else:   # FAT-1 D01: all-negative blocks inside the plate, subsampled so they do not swamp the eggs
            bl = [(x, y) for x, y in bl if (img[y:y + B, x:x + B] > 40).mean() > 0.5]
            random.shuffle(bl); parts = {"train": bl[:40]}
        for split, lst in parts.items():
            n = sum(write(split, name, img, bx, by, d["eggs"]) for bx, by in lst)
            stats[(name, split)] = (len(lst), n)
    for k, v in stats.items():
        print(k, "blocks, marks =", v)
    open(f"{OUT}/egg.yaml", "w").write(
        f"path: {OUT}\ntrain: train/images\nval: val/images\nnames:\n  0: egg\n  1: clump\n")


if __name__ == "__main__":
    main()
