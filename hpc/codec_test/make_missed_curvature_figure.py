#!/usr/bin/env python3
"""Examples of coiled worms found by the original (production) run but not by NVENC cq32.
Each row: the same frame of the ORIGINAL video; left = skeletons of the original run, right = skeletons of the cq32 run.
usage: make_missed_curvature_figure.py   -> results/figures/fig9_missed_coiled_cq32.png"""
import glob, h5py, numpy as np, pandas as pd, cv2, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.style.use("/home/serhat/projects/tierpsy-tracker-1.5/tools/nature.mplstyle")
D = "/data/recordings/DT_C_codec_test"; st = "P3-35D30-02_20260707_1553_21_BL"; VID = D + "/overlay/src_BL.mp4"
o = pd.read_pickle("/tmp/bl_o.pkl"); r = pd.read_pickle("/tmp/bl_r.pkl")
fo = f"{D}/ref_panel/{st}/orig_featuresN.hdf5"; so = h5py.File(fo)["skeleton"][:]
fv = glob.glob(f"{D}/panel_res/{st}/Results_NN/v54*/metadata_featuresN.hdf5")[0]
v = pd.read_hdf(fv, "/trajectories_data"); sv = h5py.File(fv)["skeleton"][:]; v["i"] = np.arange(len(v)); v = v.dropna(subset=["coord_x", "coord_y"])
EX = [1, 40, 20]; HALF = 110
picks = []
for k in EX:
    q = r.loc[k]; g = o[(o.worm_index_joined == q.w) & (o.frame_number >= q.f0) & (o.frame_number < q.f0 + q.n)]
    row = g.loc[g.ee.idxmin()]; picks.append(row)
want = {int(p.frame_number): p for p in picks}
cap = cv2.VideoCapture(VID); frames = {}
for f in range(max(want) + 1):
    if not cap.grab(): break
    if f in want: frames[f] = cap.retrieve()[1]
fig, ax = plt.subplots(len(picks), 2, figsize=(5.2, 2.6 * len(picks)))
for n, p in enumerate(picks):
    f = int(p.frame_number); im = frames[f]; cx, cy = int(p.coord_x), int(p.coord_y)
    x0, y0 = max(cx - HALF, 0), max(cy - HALF, 0); crop = im[y0:y0 + 2 * HALF, x0:x0 + 2 * HALF]
    for j, (tag, t, sk) in enumerate([("original run", o, so), ("NVENC cq32 run", v, sv)]):
        a = ax[n, j]; a.imshow(crop[..., ::-1]); a.set_xticks([]); a.set_yticks([])
        g = t[(t.frame_number == f) & (abs(t.coord_x - cx) < HALF) & (abs(t.coord_y - cy) < HALF)]
        for _, q in g.iterrows():
            s = sk[int(q.i)] - [x0, y0]; a.plot(s[:, 0], s[:, 1], color="#e6194b" if j == 0 else "#2a9d4a", lw=1.2)
        a.set_title(f"{tag}: {len(g)} skeleton{'s' if len(g) != 1 else ''}", fontsize=6.5)
    ax[n, 0].set_ylabel(f"frame {f}\nend-to-end/length {p.ee:.2f}", fontsize=6)
fig.suptitle("Coiled worms found in the original run but not at cq32 (35 mm D30, same frame of the original video)", fontsize=7, y=1.0)
fig.tight_layout(); fig.savefig("results/figures/fig9_missed_coiled_cq32.png", dpi=170, bbox_inches="tight"); print("ok", [(int(p.frame_number), round(p.ee, 2)) for p in picks])
