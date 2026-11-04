#!/usr/bin/env python3
"""
One-off food-patch contour detection directly on raw mp4 (no masked hdf5 needed).

Reuses Tierpsy 1.5's morphology-based food contour algorithm
(tierpsy.analysis.food_cnt.getFoodContourMorph: get_patch_mask + mask_to_food_contour)
but builds the input background image from the raw video's first frames instead
of a masked hdf5's /full_data node (get_food_contour_morph() hardcodes
`np.max(full_data[:2], axis=0)` for that image; this script reproduces the same
max-projection-of-first-2-frames step directly off the mp4).

Run with the `tierpsy` conda env (has tierpsy-tracker installed + cv2/skimage/statsmodels):
    ~/miniconda3/envs/tierpsy/bin/python tools/food_contour_from_raw.py \
        --video /path/to/video.mp4 --out-dir /path/to/out
"""
import argparse
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.expanduser("~/tierpsy-tracker"))
from tierpsy.analysis.food_cnt.getFoodContourMorph import get_patch_mask, mask_to_food_contour


def crop_to_arena(img):
    """
    fullFOV frames show the whole dish: a bright plate interior on a black
    background. That outer dish-rim edge is the strongest circular edge in
    the frame and hijacks get_patch_mask/mask_to_food_contour (tuned for
    pre-cropped well images where the food patch itself is the dominant
    circular feature). Crop to the plate interior first so only the food
    patch remains as a strong circular edge.
    """
    _, arena_mask = cv2.threshold(img, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    contours, _ = cv2.findContours(arena_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[-2:]
    largest = max(contours, key=cv2.contourArea)
    x, y, w, h = cv2.boundingRect(largest)
    margin = int(0.02 * max(w, h))
    x0, y0 = max(0, x + margin), max(0, y + margin)
    x1, y1 = min(img.shape[1], x + w - margin), min(img.shape[0], y + h - margin)
    return img[y0:y1, x0:x1], (x0, y0)


def read_first_n_gray(video_path, n=2):
    cap = cv2.VideoCapture(video_path)
    frames = []
    for _ in range(n):
        ok, frame = cap.read()
        if not ok:
            break
        if frame.ndim == 3:
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        frames.append(frame)
    cap.release()
    if not frames:
        raise RuntimeError(f"could not read any frames from {video_path}")
    return frames


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--n-bins", type=int, default=180)
    ap.add_argument("--frac-lowess", type=float, default=0.1)
    args = ap.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    stem = os.path.splitext(os.path.basename(args.video))[0]

    frames = read_first_n_gray(args.video, n=2)
    full_img = np.max(np.stack(frames, axis=0), axis=0).astype(np.uint8)
    img, (x0, y0) = crop_to_arena(full_img)

    mask = get_patch_mask(img)
    circx, circy, best_fit = mask_to_food_contour(
        mask, n_bins=args.n_bins, frac_lowess=args.frac_lowess
    )
    food_cnt = np.vstack((circy, circx)).T  # (N, 2) x,y, relative to the crop
    food_cnt_full = food_cnt + np.array([x0, y0])  # in full-frame coordinates

    np.savetxt(os.path.join(args.out_dir, f"{stem}_food_cnt.csv"), food_cnt_full,
               delimiter=",", header="x,y (full-frame coords)", comments="")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.figure(figsize=(6, 6))
    plt.imshow(full_img, cmap="gray")
    plt.plot(food_cnt_full[:, 0], food_cnt_full[:, 1], "r-", linewidth=1.5)
    plt.title(stem)
    plt.axis("off")
    plt.savefig(os.path.join(args.out_dir, f"{stem}_food_cnt.png"), dpi=150, bbox_inches="tight")
    print(f"{stem}: wrote food_cnt CSV + PNG to {args.out_dir}")


if __name__ == "__main__":
    main()
