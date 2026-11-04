#!/usr/bin/env python3
"""Cleaned copy of DT_C metadata_featuresN.hdf5 files: keep only real, well-tracked individuals (env `tierpsy`).
  python clean_tracks.py <src_root> <dst_root> [min_cov=0] [still_px=20]
Individual = tracks joined across short losses (track_quality.py: gap <= 250 frames, <= 30 px). Default: keep every individual
(min_cov=0) - dropping worms whose tracks fragment biases the data (Serhat, 2026-10-28); only still junk is removed: an individual
present for >= 50% of the video whose centre moves <= still_px (drops still junk: bubble/plate-rim skeletons move 2-12 px;
slow real FAT-4 worms move 35-60 px, so the cutoff must stay well below that - 60 px removed real worms). All tables are row-aligned, so rows of dropped worms are removed from
every table and skeleton_id is renumbered. Writes <dst_root>/<same relative path> plus cleanup_log.csv.
Dead worms (dead_sites): a track >= 250 frames is immobile if its centre moves <= 0.15 body lengths and its head/tail barely
change shape (90th pct of the 1-s tip displacement relative to the centre <= 2 px/s; a dead worm's skeleton only jitters by
~0.02 px/frame from fit noise). Immobile tracks within 30 px form a site; a site immobile for >= 50% of the video is a dead worm
(a living worm may pause, not freeze in place for half the video). Dead worms are removed from the behaviour data and counted
per plate (dead_worms.csv). Still junk (bubble rims etc.) is also immobile, so the dead list is for review (dead_gallery.py).
Outside the arena: the plate is the largest bright region of the median of 12 frames (closed to fill worms); a track with < 50% of
its skeleton points inside it is junk in the black surround (e.g. D06 BM N2 r2 tracks 42, 89) and is removed everywhere."""
import sys, os, glob, csv, time, numpy as np, tables, h5py, cv2
import track_quality as q
sys.path.insert(0, os.path.expanduser("~/tierpsy-tracker"))
from tierpsy.gui.dtc_video import find_dtc_video

def arena_mask(results_path, n=12):
    """plate = largest bright connected region of the median of n frames (None if the video cannot be read)"""
    v = find_dtc_video(results_path)
    for _ in range(4):                                         # the NAS occasionally fails a read
        if v is None: return None
        cap = cv2.VideoCapture(v); N = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); fr = []
        for k in np.linspace(0, max(N - 1, 0), n).astype(int):
            cap.set(cv2.CAP_PROP_POS_FRAMES, k); ok, im = cap.read()
            if ok: fr.append(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY))
        if len(fr) >= n // 2: break
        time.sleep(5)
    else: return None
    med = np.median(np.array(fr), 0).astype(np.uint8)
    bright = cv2.morphologyEx((med > 40).astype(np.uint8), cv2.MORPH_OPEN, np.ones((15, 15), np.uint8))
    nl, lab, st, _ = cv2.connectedComponentsWithStats(bright); k = 1 + np.argmax(st[1:, 4])
    return cv2.morphologyEx((lab == k).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((41, 41), np.uint8))

def outside_ids(path, arena, min_inside=0.5):
    """track ids with < min_inside of their skeleton points inside the arena"""
    if arena is None: return set()
    h = h5py.File(path, "r"); t = h["trajectories_data"][:]; ok = t["skeleton_id"] >= 0
    S = h["skeleton"][:][t["skeleton_id"][ok]]; w = t["worm_index_joined"][ok]; H, W = arena.shape; out = set()
    for i in np.unique(w):
        p_ = S[w == i].reshape(-1, 2); p_ = p_[np.isfinite(p_).all(1)].astype(int)
        if len(p_) and arena[p_[:, 1].clip(0, H - 1), p_[:, 0].clip(0, W - 1)].mean() < min_inside: out.add(int(i))
    return out

def keep_ids(path, min_cov, still_px):
    nf, tr, chains, member = q.analyse(path, members=True)
    h = h5py.File(path, "r"); t = h["trajectories_data"][:]; sk = h["skeleton"]
    ok = t["skeleton_id"] >= 0; w = t["worm_index_joined"][ok]
    with np.errstate(invalid="ignore"): cen = np.nanmean(sk[:][t["skeleton_id"][ok]], axis=1)
    info = []
    for c, (n, k) in enumerate(chains):
        ids = [i for i, x in member.items() if x == c]; m = np.isin(w, ids) & np.isfinite(cen).all(1)
        move = float(np.ptp(cen[m], axis=0).max()) if m.any() else 0.0
        info.append(dict(chain=c, ids=ids, cov=n / nf, move=move))
    junk = lambda d: d["cov"] >= 0.5 and d["move"] <= still_px     # long-present + never moves (a pausing worm's short piece is kept)
    still = [d for d in info if junk(d)]
    good = [d for d in info if d["cov"] >= min_cov and not junk(d)]
    return nf, info, good, still

def dead_sites(path, nf, min_frames=250, move_L=0.15, posture_px_s=2.0, site_px=30, min_frac=0.5, fps=25):
    """immobile tracks -> sites; returns (dead sites, ids of their tracks)"""
    h = h5py.File(path, "r"); t = h["trajectories_data"][:]; sk = h["skeleton"][:]
    ok = t["skeleton_id"] >= 0; w = t["worm_index_joined"][ok]; S = sk[t["skeleton_id"][ok]]
    imm = []
    for i in np.unique(w):
        s_ = S[w == i]; s_ = s_[np.isfinite(s_).all((1, 2))]
        if len(s_) < min_frames: continue
        c = s_.mean(1); L = np.median(np.linalg.norm(np.diff(s_, axis=1), axis=2).sum(1))
        rel = s_ - c[:, None, :]; d = np.linalg.norm(rel[fps:] - rel[:-fps], axis=2)[:, [0, -1]].max(1)
        if np.ptp(c, axis=0).max() <= move_L * L and np.percentile(d, 90) <= posture_px_s:
            imm.append(dict(id=int(i), x=float(c[:, 0].mean()), y=float(c[:, 1].mean()), frames=len(s_), len_px=float(L)))
    sites = []
    for d in sorted(imm, key=lambda d: -d["frames"]):          # greedy clustering by position
        for st in sites:
            if np.hypot(st["x"] - d["x"], st["y"] - d["y"]) <= site_px: st["ids"].append(d["id"]); st["frames"] += d["frames"]; break
        else: sites.append(dict(x=d["x"], y=d["y"], ids=[d["id"]], frames=d["frames"], len_px=d["len_px"]))
    dead = [st for st in sites if st["frames"] >= min_frac * nf]
    return dead, {i for st in dead for i in st["ids"]}

def write_clean(src, dst, ids):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with tables.open_file(src) as fi, tables.open_file(dst, "w") as fo:
        wj = fi.root.trajectories_data.col("worm_index_joined"); rows = np.where(np.isin(wj, list(ids)))[0]
        for node in fi.root:
            name = node._v_name
            if isinstance(node, tables.Table):
                data = node.read_coordinates(rows) if len(node) == len(wj) else node.read()
                if name == "trajectories_data":
                    sid = data["skeleton_id"]; data["skeleton_id"] = np.where(sid >= 0, np.arange(len(data)), -1)
                new = fo.create_table("/", name, description=node.description, filters=node.filters, expectedrows=max(len(data), 1))
                new.append(data)
            elif isinstance(node, tables.EArray) and len(node) == len(wj):
                new = fo.create_earray("/", name, atom=node.atom, shape=(0,) + node.shape[1:], filters=node.filters)
                new.append(node[:][rows] if len(rows) else np.zeros((0,) + node.shape[1:], node.dtype))
            else:
                fi.copy_node(node, fo.root, recursive=True); continue
            for a in node.attrs._v_attrnamesuser: new.attrs[a] = node.attrs[a]
    return len(rows), len(wj)

if __name__ == "__main__":
    src_root, dst_root = sys.argv[1], sys.argv[2]
    min_cov = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0; still_px = float(sys.argv[4]) if len(sys.argv) > 4 else 20
    log, deadlog = [], []
    for src in sorted(glob.glob(f"{src_root}/**/metadata_featuresN.hdf5", recursive=True)):
        nf, info, good, still = keep_ids(src, min_cov, still_px)
        arena = arena_mask(src); outside = outside_ids(src, arena)
        dead, dead_ids = dead_sites(src, nf)
        dead = [st for st in dead if not set(st["ids"]) & outside]; dead_ids = {i for st in dead for i in st["ids"]}
        ids = {i for d in good for i in d["ids"]} - dead_ids - outside
        dst = os.path.join(dst_root, os.path.relpath(src, src_root)); nk, nt = write_clean(src, dst, ids)
        name = os.path.basename(os.path.dirname(src)).replace("_cropped", "")
        log.append(dict(video=name, individuals_all=len(info), kept=len(good), dropped_short=len(info) - len(good) - len(still),
                        dropped_still=len(still), still_moves_px=";".join(f"{d['move']:.0f}" for d in still), dead_worms=len(dead), outside_tracks=len(outside), arena="ok" if arena is not None else "VIDEO NOT READ", rows_kept=f"{nk/nt:.0%}"))
        deadlog += [dict(video=name, site=k, x=round(st["x"]), y=round(st["y"]), frames=st["frames"], frac_video=round(st["frames"] / nf, 2),
                         len_px=round(st["len_px"]), track_ids=";".join(map(str, st["ids"]))) for k, st in enumerate(dead)]
        print(log[-1], flush=True)
    with open(f"{dst_root}/cleanup_log.csv", "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=log[0].keys()); wr.writeheader(); wr.writerows(log)
    with open(f"{dst_root}/dead_worms.csv", "w", newline="") as f:
        cols = ["video", "site", "x", "y", "frames", "frac_video", "len_px", "track_ids"]
        wr = csv.DictWriter(f, fieldnames=cols); wr.writeheader(); wr.writerows(deadlog)
