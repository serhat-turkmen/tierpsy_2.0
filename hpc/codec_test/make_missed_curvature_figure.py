#!/usr/bin/env python3
"""Examples of coiled worms found by the original (production) run but not by NVENC cq32.
Each row: the same frame of the ORIGINAL video; left = skeletons of the original run, right = skeletons of the cq32 run.
usage: make_missed_curvature_figure.py   -> results/figures/fig9_missed_coiled_cq32.png"""
import glob, h5py, numpy as np, pandas as pd, cv2, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.style.use("/home/serhat/projects/tierpsy-tracker-1.5/tools/nature.mplstyle")
from scipy.spatial import cKDTree


def ee_ratio(p):
    """end-to-end distance / body length of a skeleton (near 0 = closed loop)"""
    d = np.diff(p, axis=0); return np.hypot(*(p[-1] - p[0])) / np.hypot(*d.T).sum()


def unmatched(a, b, R=40):
    """bool per row of a: no row of b within R px in the same frame"""
    gb = {k: g[["coord_x", "coord_y"]].values for k, g in b.groupby("frame_number")}; m = np.zeros(len(a), bool)
    for k, g in a.groupby("frame_number"):
        m[g.index.values] = cKDTree(gb[k]).query(g[["coord_x", "coord_y"]].values)[0] >= R if k in gb else True
    return m


D = "/data/recordings/DT_C_codec_test"; st = "P3-35D30-02_20260707_1553_21_BL"; VID = D + "/overlay/src_BL.mp4"
fo = f"{D}/ref_panel/{st}/orig_featuresN.hdf5"; so = h5py.File(fo)["skeleton"][:]
fv = glob.glob(f"{D}/panel_res/{st}/Results_NN/v54*/metadata_featuresN.hdf5")[0]
v = pd.read_hdf(fv, "/trajectories_data"); sv = h5py.File(fv)["skeleton"][:]; v["i"] = np.arange(len(v)); v = v.dropna(subset=["coord_x", "coord_y"])
o = pd.read_hdf(fo, "/trajectories_data"); o["i"] = np.arange(len(o)); o = o.dropna(subset=["coord_x", "coord_y"]).reset_index(drop=True)
o["miss"] = unmatched(o, v); o["ee"] = [ee_ratio(so[i]) for i in o.i.values]
m = o[o.miss].sort_values(["worm_index_joined", "frame_number"]).copy()        # runs of consecutive missed frames per worm
m["run"] = ((m.worm_index_joined != m.worm_index_joined.shift()) | (m.frame_number.diff() != 1)).cumsum()
r = m.groupby("run").agg(w=("worm_index_joined", "first"), f0=("frame_number", "min"), n=("i", "size"), ee=("ee", "min"))
EX = r[r.n >= 6].sort_values("ee").index[:3].tolist(); HALF = 110     # the three most closed-loop runs of at least 6 frames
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
