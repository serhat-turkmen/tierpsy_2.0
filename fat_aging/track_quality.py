#!/usr/bin/env python3
"""Per-individual track quality for a DT_C metadata_featuresN.hdf5 (env `tierpsy`).
  python track_quality.py <metadata_featuresN.hdf5> [...]
A 'break' = a track ends and another starts <=GAP frames later within DIST px (same worm, new number,
e.g. after a crossing). Breaks are chained into 'individuals'. Reports how much of the video each
individual is covered by a single number, not just the mean track length."""
import sys, h5py, numpy as np
GAP, DIST = 250, 30

def analyse(path, members=False, max_frame=None):
    h = h5py.File(path, "r"); t = h["trajectories_data"][:]; sk = h["skeleton"][:]
    ok = t["skeleton_id"] >= 0
    if max_frame is not None: ok &= t["frame_number"] < max_frame   # compare a clip with the same frames of a full run
    S = sk[t["skeleton_id"][ok]]; g = np.isfinite(S).all((1, 2))
    fr = t["frame_number"][ok][g]; w = t["worm_index_joined"][ok][g]; c = S[g].mean(1)
    nf = int(fr.max()) + 1; tr = []
    for i in np.unique(w):
        m = w == i; o = np.argsort(fr[m]); f = fr[m][o]; p = c[m][o]
        tr.append(dict(id=int(i), n=int(m.sum()), f0=int(f[0]), f1=int(f[-1]), p0=p[0], p1=p[-1]))
    # chain breaks: link each ending track to the nearest starting track (greedy, one-to-one)
    ends = sorted(tr, key=lambda a: a["f1"]); used = set(); nxt = {}
    for a in ends:
        best = None
        for b in tr:
            if b["id"] in used or b["id"] == a["id"] or not (0 < b["f0"] - a["f1"] <= GAP): continue
            d = np.linalg.norm(a["p1"] - b["p0"])
            if d <= DIST and (best is None or d < best[0]): best = (d, b)
        if best: nxt[a["id"]] = best[1]["id"]; used.add(best[1]["id"])
    starts = set(nxt.values()); chains = []; member = {}
    byid = {a["id"]: a for a in tr}
    for a in tr:
        if a["id"] in starts: continue
        n, cur, k = a["n"], a["id"], 1; member[cur] = len(chains)
        while cur in nxt: cur = nxt[cur]; n += byid[cur]["n"]; k += 1; member[cur] = len(chains)
        chains.append((n, k))
    return (nf, tr, chains, member) if members else (nf, tr, chains)

def report(path):
    nf, tr, chains = analyse(path); L = np.array(sorted([a["n"] for a in tr], reverse=True)); C = np.array(sorted([c[0] for c in chains], reverse=True))
    print(path.split("Results_NN/")[-1].split("/")[0] or path)
    print(f"  video {nf} frames | {len(tr)} tracks -> {len(chains)} individuals after joining {len(tr)-len(chains)} breaks")
    print(f"  tracks:       >=90% of video: {(L>=.9*nf).sum():3d} | >=50%: {(L>=.5*nf).sum():3d} | <100 frames: {(L<100).sum():3d} | longest {L[0]} shortest {L[-1]}")
    big = C[C >= 100]
    print(f"  individuals:  >=90% of video: {(C>=.9*nf).sum():3d} | >=50%: {(C>=.5*nf).sum():3d} | <100 frames: {(C<100).sum():3d}")
    one = np.array([x["n"] for x in tr if x["n"] >= 100])
    print(f"  mean share of the video covered: per track number {one.mean()/nf:.0%} ({len(one)} tracks >=100f) | per individual {big.mean()/nf:.0%} ({len(big)} individuals >=100f)")
    sw = sorted([(c[1], c[0]) for c in chains if c[1] > 1], reverse=True)[:5]
    print(f"  most-broken individuals (breaks+1, frames): {sw}")

if __name__ == "__main__":
    for p in sys.argv[1:]: report(p)
