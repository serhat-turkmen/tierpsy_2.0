#!/usr/bin/env python3
"""Two colliding worms: same frame cropped from each compression, with each variant's skeletons overlaid.
Events (found with find_collisions.py on the original run): A frame 6700 (t=268 s) worms 17+57, centre (1567,2308);
C frame 4480 (t=179.2 s) worms 0+4, centre (1461,1238). Crops from extract_collision.sh.
usage: python make_collision_figure.py"""
import pathlib, numpy as np, pandas as pd, h5py, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
D = pathlib.Path("/data/recordings/DT_C_codec_test"); OUT = pathlib.Path("results/figures"); OUT.mkdir(parents=True, exist_ok=True)
plt.style.use("/home/serhat/projects/tierpsy-tracker-1.5/tools/nature.mplstyle")
COLS = ["#ff5a1f", "#1ec8e8", "#c8e81e", "#e81ec8", "#8f5aff"]
EV = {"A": dict(frame=6700, c=(1567, 2308), dirs=["A", "R3"], what="D30 35 mm plate (video A), t = 268 s, 240 px crop"),
      "C": dict(frame=4480, c=(1461, 1218), dirs=["C", "C2", "C3"], what="sparse 24-well (video C), t = 179 s, 200 px crop")}
def label(v):
    p = v.split("_")
    if v.startswith("v00"): return "Original (raw)"
    nm = {"h264": "x264", "hevc": "HEVC", "av1": "AV1", "hevcnvenc": "NVENC HEVC", "h264nvenc": "NVENC H.264"}[p[1]]
    return f"{nm} {int(p[2][1:])}%  {p[3].upper().replace('CRF', 'CRF ').replace('CQ', 'cq ')}"
def order(v):  # original, full-res by codec/strength, then downsampled
    if v.startswith("v00"): return (0, "", 0)
    p = v.split("_"); s = int(p[2][1:])
    return (1 if s == 100 else 2, p[1], int(p[3][3:]) if p[3][:3] in ("crf", "cq") else 0)
for tag, e in EV.items():
    rg = pd.read_csv(D / "coll" / tag / "regions.tsv", sep=" ", header=None, index_col=0)
    rg = rg[~rg.index.duplicated()]
    size = pd.concat([pd.read_csv(f"results/codec_benchmark_{d}.csv") for d in e["dirs"]]).drop_duplicates("variant").set_index("variant").file_MB
    vs = sorted(rg.index, key=order); nc = 6; nr = -(-len(vs) // nc)
    fig, axs = plt.subplots(nr, nc, figsize=(15, 2.75 * nr)); axs = axs.ravel()
    for ax in axs: ax.axis("off")
    for ax, v in zip(axs, vs):
        sx, x0, y0, sz = rg.loc[v, 1], int(rg.loc[v, 2]), int(rg.loc[v, 3]), int(rg.loc[v, 4])
        img = plt.imread(D / "coll" / tag / f"{v}.png"); img = img[..., 0] if img.ndim == 3 else img
        ax.imshow(img, cmap="gray", vmin=0.08, vmax=0.68, extent=[x0, x0 + sz, y0 + sz, y0], interpolation="nearest")
        n = 0
        for d in e["dirs"]:
            f = D / d / "Results_NN" / v / "metadata_featuresN.hdf5"
            if not f.exists(): continue
            t = pd.read_hdf(f, "/trajectories_data"); g = t[(t.frame_number == e["frame"]) & t.coord_x.notna() & (t.skeleton_id >= 0)]
            with h5py.File(f) as h:
                for r in g.itertuples():
                    sk = h["/skeleton"][int(r.skeleton_id)] / sx
                    if not ((x0 - 10 < sk[:, 0].mean() < x0 + sz + 10) and (y0 - 10 < sk[:, 1].mean() < y0 + sz + 10)): continue
                    ax.plot(sk[:, 0], sk[:, 1], color=COLS[n % len(COLS)], lw=1.2); ax.plot(*sk[0], "o", color=COLS[n % len(COLS)], ms=2.5); n += 1
            break
        mb = size[v]; sz_s = f"{mb/1000:.2f} GB" if mb >= 1000 else (f"{mb:.0f} MB" if mb >= 10 else f"{mb:.1f} MB")
        ax.set_title(f"{label(v)}\n{sz_s}  |  {n} skeleton{'s' if n != 1 else ''}", fontsize=8, loc="left")
        ax.set_xlim(x0, x0 + sz); ax.set_ylim(y0 + sz, y0)
    fig.suptitle(f"Two colliding worms, same frame in every compression: {e['what']}. Each colour = one skeleton from that video's run", x=0.01, ha="left", fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.97), h_pad=2.0); fig.savefig(OUT / f"fig4_collision_{tag}.png", dpi=130); plt.close(fig)
    print(tag, len(vs), "panels")
