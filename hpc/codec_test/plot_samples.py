#!/usr/bin/env python3
"""Side-by-side sample crops of every codec/resolution variant, with file sizes.
Usage: python plot_samples.py <crops_dir> <out.png>   (crops_dir has *.png + sizes.tsv)"""
import sys, pathlib, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.image as mpimg

plt.style.use("/home/serhat/projects/tierpsy-tracker-1.5/tools/nature.mplstyle")
d = pathlib.Path(sys.argv[1])
rows = [l.split("\t") for l in (d / "sizes.tsv").read_text().splitlines()]
sizes = {n: int(b) for n, b in rows}
orig = sizes["v00_orig_rerun"]

def label(n):
    if n.startswith("v00"):
        return "Original (H.264, 100%)"
    _, codec, s, q = n.split("_")[:4]
    codec = {"h264": "H.264", "hevc": "H.265", "av1": "AV1", "mjpeg": "MJPEG", "h264intra": "H.264 all-intra"}[codec]
    return f"{codec}  {int(s[1:])}%  {q.upper().replace('CRF','CRF ')}"

names = sorted(sizes)
ncol = 6; nrow = -(-len(names) // ncol)
fig, axs = plt.subplots(nrow, ncol, figsize=(15, 3.1 * nrow))
for ax in axs.flat: ax.axis("off")
for ax, n in zip(axs.flat, names):
    im = mpimg.imread(d / f"{n}.png")
    ax.imshow(im, cmap="gray", vmin=0, vmax=1, interpolation="nearest")
    mb = sizes[n] / 1e6
    sz = f"{mb/1000:.2f} GB" if mb >= 1000 else (f"{mb:.0f} MB" if mb >= 10 else f"{mb:.1f} MB")
    ratio = "" if n.startswith("v00") else f"  ({orig/sizes[n]:.0f}x smaller)"
    ax.set_title(f"{label(n)}\n{im.shape[1]}x{im.shape[0]} px | {sz}{ratio}", fontsize=8)
fig.suptitle("Same frame (t=150 s) and same 640x480 px region of the reference D30 plate, "
             "shown at equal display size (nearest-neighbour: blockiness = lost resolution)", fontsize=9)
fig.tight_layout()
fig.savefig(sys.argv[2], dpi=130)
