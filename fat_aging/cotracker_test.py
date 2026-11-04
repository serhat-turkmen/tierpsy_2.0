#!/usr/bin/env python3
"""CoTracker3 vs DT_C on one fat-aging plate (D04 BM N2 r3, 7500 frames at 25 fps).

Question: when DT_C breaks one worm into two tracks (track A ends, track B starts nearby a few
frames later), does a point tracker that was seeded on A's skeleton land on B?  Also: while A
exists, how far is CoTracker from DT_C's own skeleton?

  python cotracker_test.py cands            # list fragmentation candidates (no GPU)
  python cotracker_test.py run [n=6]        # run CoTracker on the first n candidates, write results + figure
env: deep-pose-tracker (torch + cuda), GPU 1.
"""
import os, sys, json
import numpy as np, cv2

RES = ("/data/recordings/DT_C_new/FATaging_D04_BM_cropped_sf070/Results_NN/"
       "20261013_1103_83_BM_N2_D04_r3_cropped/metadata_featuresN.hdf5")
VID = ("/data/recordings/20261013_1103_FATaging_D04_r3/cropped/"
       "20261013_1103_83_BM_N2_D04_r3_cropped.mp4")
OUT = os.path.expanduser("~/cotracker_out"); os.makedirs(OUT, exist_ok=True)
PRE, POST, ROI = 40, 60, 448      # frames before the end of A / after the end of A, crop size (px)
IDX = [0, 12, 24, 36, 48]         # skeleton points seeded: head tip .. tail tip


CACHE = os.path.expanduser("~/cotracker_out/skel_cache.npz")


def load():
    """skeleton table; read from the hdf5 once (needs h5py: env tierpsy), then from an npz cache (any env)"""
    if not os.path.exists(CACHE):
        import h5py
        h = h5py.File(RES, "r"); t = h["timeseries_data"][:]
        np.savez(CACHE, wi=t["worm_index"], fr=t["timestamp"].astype(int), sk=h["skeleton"][:])
    z = np.load(CACHE); wi, fr, sk = z["wi"], z["fr"], z["sk"]
    tr = {}
    for w in np.unique(wi):
        m = np.where(wi == w)[0]; o = m[np.argsort(fr[m])]
        tr[int(w)] = dict(frames=fr[o], sk=sk[o])
    return tr


def candidates(tr, gap=100, dist=150):
    """A ends at fa, B starts at fb with 0 < fb - fa <= gap, midbodies within `dist` px"""
    out = []
    for a, A in tr.items():
        fa = A["frames"][-1]
        if fa > 7400 or len(A["frames"]) < PRE + 10: continue
        pa = A["sk"][-1, 24]
        for b, B in tr.items():
            if a == b: continue
            fb = B["frames"][0]
            if 0 < fb - fa <= gap:
                d = float(np.hypot(*(B["sk"][0, 24] - pa)))
                if d <= dist: out.append(dict(a=a, b=b, fa=int(fa), fb=int(fb), d=d, len_a=len(A["frames"]), len_b=len(B["frames"])))
    return sorted(out, key=lambda c: c["fa"])


def read_clip(f0, f1, x0, y0):
    cap = cv2.VideoCapture(VID); cap.set(cv2.CAP_PROP_POS_FRAMES, f0); fr = []
    for _ in range(f1 - f0):
        ok, im = cap.read()
        if not ok: break
        fr.append(cv2.cvtColor(im[y0:y0 + ROI, x0:x0 + ROI], cv2.COLOR_BGR2RGB))
    return np.array(fr)


def skel_at(T, f):
    m = np.where(T["frames"] == f)[0]
    return T["sk"][m[0]] if len(m) else None


def run(n):
    import torch
    tr = load(); cs = candidates(tr)[:n]
    model = torch.hub.load("facebookresearch/co-tracker", "cotracker3_offline", trust_repo=True).cuda()
    rows = []
    for k, c in enumerate(cs):
        A, B = tr[c["a"]], tr[c["b"]]
        f0, f1 = c["fa"] - PRE, c["fb"] + 25
        mid = skel_at(A, c["fa"]); cx, cy = mid[24]
        x0 = int(np.clip(cx - ROI // 2, 0, 2702 - ROI)); y0 = int(np.clip(cy - ROI // 2, 0, 2702 - ROI))
        vid = read_clip(f0, f1, x0, y0)
        sk0 = skel_at(A, f0)
        if sk0 is None: continue
        q = np.array([[0, sk0[i, 0] - x0, sk0[i, 1] - y0] for i in IDX], dtype=np.float32)
        v = torch.from_numpy(vid).permute(0, 3, 1, 2)[None].float().cuda()
        with torch.no_grad():
            tracks, vis = model(v, queries=torch.from_numpy(q)[None].cuda())
        tracks = tracks[0].cpu().numpy() + [x0, y0]; vis = vis[0].cpu().numpy()   # (T,N,2) full-frame px
        # 1) accuracy while A exists: distance to A's skeleton point with the same index
        errA = []
        for t in range(len(tracks)):
            s = skel_at(A, f0 + t)
            if s is not None: errA.append(np.hypot(*(tracks[t] - s[IDX]).T))
        errA = np.array(errA)
        # 2) after the break: distance to the nearest skeleton point of B
        dB, nB = [], 0
        for t in range(len(tracks)):
            s = skel_at(B, f0 + t)
            if s is not None and f0 + t > c["fa"]:
                dd = np.hypot(*(s[None] - tracks[t][:, None]).transpose(2, 0, 1)).min(1); dB.append(dd); nB += 1
        dB = np.array(dB)
        r = dict(c, f0=f0, f1=f1, errA_med=float(np.median(errA)), errA_p90=float(np.percentile(errA, 90)),
                 n_frames_B=nB, onB_5px=float((dB < 5).mean()) if nB else None, onB_10px=float((dB < 10).mean()) if nB else None,
                 vis_after=float(vis[PRE + 1:].mean()))
        rows.append(r); print(k, {a: (round(b, 2) if isinstance(b, float) else b) for a, b in r.items()}, flush=True)
        # figure: first frame, break frame, last frame with CoTracker points (red), DT_C A (green) and B (blue)
        panels = []
        for tt, lab in ((0, "start"), (PRE, "A ends"), (PRE + (c["fb"] - c["fa"]) + 15, "B exists")):
            tt = min(tt, len(vid) - 1); im = cv2.cvtColor(vid[tt], cv2.COLOR_RGB2BGR).copy()
            for T, col in ((A, (0, 200, 0)), (B, (255, 120, 0))):
                s = skel_at(T, f0 + tt)
                if s is not None: cv2.polylines(im, [np.round(s - [x0, y0]).astype(np.int32)], False, col, 1)
            for p in tracks[tt] - [x0, y0]: cv2.circle(im, (int(p[0]), int(p[1])), 4, (0, 0, 255), 1)
            cv2.putText(im, f"{lab} (f{f0 + tt})", (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
            panels.append(im[cy_i(cy, y0, 160):cy_i(cy, y0, 160) + 320, cx_i(cx, x0, 160):cx_i(cx, x0, 160) + 320])
        cv2.imwrite(f"{OUT}/cand_{k}_A{c['a']}_B{c['b']}.png", np.hstack([cv2.resize(p, (480, 480), interpolation=cv2.INTER_CUBIC) for p in panels]))
    json.dump(rows, open(f"{OUT}/results.json", "w"), indent=1)


def cx_i(cx, x0, half): return int(np.clip(cx - x0 - half, 0, ROI - 320))
def cy_i(cy, y0, half): return int(np.clip(cy - y0 - half, 0, ROI - 320))


if __name__ == "__main__":
    if sys.argv[1] == "cands":
        tr = load(); cs = candidates(tr)
        print(len(tr), "tracks;", len(cs), "fragmentation candidates")
        for c in cs[:25]: print(c)
    else:
        run(int(sys.argv[2]) if len(sys.argv) > 2 else 6)
