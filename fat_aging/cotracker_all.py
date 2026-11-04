#!/usr/bin/env python3
"""CoTracker3 on every DT_C fragmentation break of the D03 + D04 N2 plates, with a control.

Break = track A ends at fa, track B starts at fb (0 < fb-fa <= 100 frames, midbodies <= 150 px apart).
Seed 5 points (head..tail) on A at fa-40, track them with CoTracker3 through the gap to fb+25.
  frame ok  = >= 3 of 5 points within 10 px of some point on the skeleton of the candidate track
  link ok   = frame ok in >= 70% of the frames after fb where the candidate track exists (>= 10 frames)
Control: the same test against C, the nearest OTHER track (not A, not B) to B's first midbody that is
alive in those frames.  link ok on C = CoTracker "agrees" with joining A to a different worm, i.e. the
false-agreement rate of the rule.  (There is no ground truth that A->B is the same worm.)

  env tierpsy:           python cotracker_all.py cache     # skeleton tables -> ~/cotracker_out/cache/*.npz
  env deep-pose-tracker: CUDA_VISIBLE_DEVICES=1 python cotracker_all.py run
"""
import os, sys, json, time, glob
import numpy as np, cv2

OUT = os.path.expanduser("~/cotracker_out"); CACHE = f"{OUT}/cache"; os.makedirs(CACHE, exist_ok=True)
PRE, ROI, GAP, DIST, POST_PAD = 40, 448, 100, 150, 25
IDX = [0, 12, 24, 36, 48]; R, FRAC, NPTS = 10, 0.7, 3


def plates():
    return json.load(open(f"{OUT}/plates.json"))


def cache():
    import h5py
    for p in plates():
        f = f"{CACHE}/{p['name']}.npz"
        if os.path.exists(f): continue
        h = h5py.File(p["feat"], "r"); t = h["timeseries_data"][:]
        np.savez(f, wi=t["worm_index"], fr=t["timestamp"].astype(int), sk=h["skeleton"][:])
        print("cached", p["name"], flush=True)


def tracks(name):
    z = np.load(f"{CACHE}/{name}.npz"); wi, fr, sk = z["wi"], z["fr"], z["sk"]; tr = {}
    for w in np.unique(wi):
        m = np.where(wi == w)[0]; o = m[np.argsort(fr[m])]; tr[int(w)] = dict(frames=fr[o], sk=sk[o])
    return tr


def skel_at(T, f):
    m = np.where(T["frames"] == f)[0]
    return T["sk"][m[0]] if len(m) else None


def breaks(tr, nframes):
    out = []
    for a, A in tr.items():
        fa = int(A["frames"][-1])
        if fa > nframes - 120 or len(A["frames"]) < PRE + 10: continue
        pa = A["sk"][-1, 24]
        for b, B in tr.items():
            fb = int(B["frames"][0])
            if a != b and 0 < fb - fa <= GAP:
                d = float(np.hypot(*(B["sk"][0, 24] - pa)))
                if d <= DIST: out.append(dict(a=a, b=b, fa=fa, fb=fb, d=d))
    return sorted(out, key=lambda c: c["fa"])


def frame_ok(trk, T, f0, f_from, f_to):
    """per-frame: >= NPTS of the 5 CoTracker points within R px of T's skeleton; returns list over frames where T exists"""
    ok = []
    for t in range(f_from - f0, min(f_to - f0, len(trk))):
        s = skel_at(T, f0 + t)
        if s is None: continue
        d = np.hypot(*(s[None] - trk[t][:, None]).transpose(2, 0, 1)).min(1)
        ok.append(int((d < R).sum() >= NPTS))
    return ok


def pick_control(tr, c, f_from, f_to, x0, y0):
    """nearest other track to B's first midbody that exists in >= 10 of the evaluation frames and lies in the crop"""
    ref = tr[c["b"]]["sk"][0, 24]; best = None
    for k, T in tr.items():
        if k in (c["a"], c["b"]): continue
        fr = T["frames"]; n = int(((fr >= f_from) & (fr < f_to)).sum())
        if n < 10: continue
        s = skel_at(T, max(f_from, int(fr[0])))
        if s is None: continue
        m = s[24]
        if not (x0 + 20 < m[0] < x0 + ROI - 20 and y0 + 20 < m[1] < y0 + ROI - 20): continue
        d = float(np.hypot(*(m - ref)))
        if best is None or d < best[0]: best = (d, k)
    return best


def run():
    import torch
    model = torch.hub.load("facebookresearch/co-tracker", "cotracker3_offline", trust_repo=True).cuda()
    rows = []; t00 = time.time()
    for p in plates():
        tr = tracks(p["name"]); cap = cv2.VideoCapture(p["src"])
        nfr, W, Hh = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)), int(cap.get(3)), int(cap.get(4))
        cs = breaks(tr, nfr)
        print(f"{p['name']}: {len(tr)} tracks, {len(cs)} breaks", flush=True)
        for c in cs:
            A, B = tr[c["a"]], tr[c["b"]]; f0, f1 = c["fa"] - PRE, c["fb"] + POST_PAD
            sk0 = skel_at(A, f0)
            if sk0 is None: continue
            cx, cy = skel_at(A, c["fa"])[24]
            x0 = int(np.clip(cx - ROI // 2, 0, W - ROI)); y0 = int(np.clip(cy - ROI // 2, 0, Hh - ROI))
            cap.set(cv2.CAP_PROP_POS_FRAMES, f0); fr = []
            for _ in range(f1 - f0):
                ok, im = cap.read()
                if not ok: break
                fr.append(cv2.cvtColor(im[y0:y0 + ROI, x0:x0 + ROI], cv2.COLOR_BGR2RGB))
            vid = torch.from_numpy(np.array(fr)).permute(0, 3, 1, 2)[None].float().cuda()
            q = torch.tensor([[0, sk0[i, 0] - x0, sk0[i, 1] - y0] for i in IDX], dtype=torch.float32)[None].cuda()
            with torch.no_grad():
                trk, vis = model(vid, queries=q)
            trk = trk[0].cpu().numpy() + [x0, y0]; del vid, q; torch.cuda.empty_cache()
            # accuracy vs DT_C while A exists (head/tail flip allowed)
            e = []
            for t in range(len(trk)):
                s = skel_at(A, f0 + t)
                if s is not None:
                    e.append(min(np.hypot(*(trk[t] - s[IDX]).T).mean(), np.hypot(*(trk[t] - s[IDX][::-1]).T).mean()))
            okB = frame_ok(trk, B, f0, c["fb"], f1)
            ctl = pick_control(tr, c, c["fb"], f1, x0, y0)
            okC = frame_ok(trk, tr[ctl[1]], f0, c["fb"], f1) if ctl else []
            fB = float(np.mean(okB)) if okB else np.nan; fC = float(np.mean(okC)) if okC else np.nan
            r = dict(plate=p["name"], day=p["day"], **c, errA_mean_px=float(np.mean(e)), nB=len(okB), fracB=fB,
                     linkB=bool(len(okB) >= 10 and fB >= FRAC), ctl=ctl[1] if ctl else None, ctl_dist=ctl[0] if ctl else None,
                     nC=len(okC), fracC=fC, linkC=bool(len(okC) >= 10 and fC >= FRAC))
            rows.append(r)
            print(f"  A{c['a']}->B{c['b']} f{c['fa']}->{c['fb']} d={c['d']:.0f}  B:{fB:.2f}{'*' if r['linkB'] else ' '}  ctl C{r['ctl']}: {fC:.2f}{'*' if r['linkC'] else ' '}  ({time.time()-t00:.0f}s)", flush=True)
    import csv
    with open(f"{OUT}/results_all.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    summary(rows)


def summary(rows):
    n = len(rows); lb = sum(r["linkB"] for r in rows)
    ev = [r for r in rows if r["nB"] >= 10]; ec = [r for r in rows if r["nC"] >= 10]
    print(f"\nbreaks {n}; evaluable (>=10 frames of B) {len(ev)}; CoTracker agrees with the DT_C link: {sum(r['linkB'] for r in ev)} ({np.mean([r['linkB'] for r in ev]):.0%})")
    print(f"control (nearest other worm, evaluable {len(ec)}): CoTracker 'agrees' with joining to the wrong worm: {sum(r['linkC'] for r in ec)} ({np.mean([r['linkC'] for r in ec]):.0%})")
    both = [r for r in rows if r["nB"] >= 10 and r["nC"] >= 10]
    print(f"paired (both evaluable, n={len(both)}): B only {sum(r['linkB'] and not r['linkC'] for r in both)}, C only {sum(r['linkC'] and not r['linkB'] for r in both)}, both {sum(r['linkB'] and r['linkC'] for r in both)}, neither {sum(not r['linkB'] and not r['linkC'] for r in both)}")
    print("median error vs DT_C while A exists (px):", round(float(np.median([r['errA_mean_px'] for r in rows])), 1))


if __name__ == "__main__":
    if sys.argv[1] == "cache": cache()
    elif sys.argv[1] == "summary":
        import csv
        rows = [dict(r, linkB=r["linkB"] == "True", linkC=r["linkC"] == "True", nB=int(r["nB"]), nC=int(r["nC"]), errA_mean_px=float(r["errA_mean_px"])) for r in csv.DictReader(open(f"{OUT}/results_all.csv"))]
        summary(rows)
    else: run()
