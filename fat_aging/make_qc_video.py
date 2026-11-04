#!/usr/bin/env python3
"""Proxy video showing ONLY individuals tracked >= MIN_COV of the video (env `tierpsy`).
  python make_qc_video.py <video-name> <metadata_featuresN.hdf5> [min_cov=0.9] [out.mp4]
Uses the 1280px proxy in ~/viewer_proxies. Pieces of one individual (track_quality chaining) share one number
and colour, so a renumbering after a loss is visible as a number that stays. Skeletons of other tracks are not drawn."""
import sys, os, subprocess, h5py, numpy as np, cv2
import track_quality as q

name, feat = sys.argv[1], sys.argv[2]
cov = float(sys.argv[3]) if len(sys.argv) > 3 else 0.9
out = sys.argv[4] if len(sys.argv) > 4 else os.path.expanduser(f"~/viewer_proxies/QC90_{name}.mp4")
proxy = os.path.expanduser(f"~/viewer_proxies/{name}.mp4")
nf, tr, chains, member = q.analyse(feat, members=True)
keep = {i for i, (n, k) in enumerate(chains) if n >= cov * nf}
h = h5py.File(feat, "r"); t = h["trajectories_data"][:]; sk = h["skeleton"]
m = t["skeleton_id"] >= 0
rows = {}
for fr, sid, w in zip(t["frame_number"][m], t["skeleton_id"][m], t["worm_index_joined"][m]):
    c = member.get(int(w))
    if c in keep: rows.setdefault(int(fr), []).append((c, int(sid)))
cap = cv2.VideoCapture(proxy); W = int(cap.get(3)); H = int(cap.get(4)); N = int(cap.get(7))
src_px = h["skeleton"].shape and None
# source width: proxy is the source scaled to W; infer from max skeleton extent is unreliable, so use the known crop size
SRC = float(os.environ.get("SRC_W", 2792)); sc = W / SRC
rng = np.random.RandomState(3); cols = {c: tuple(int(x) for x in rng.randint(90, 256, 3)) for c in keep}
ff = subprocess.Popen(["/usr/bin/ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", "25", "-i", "-",
                       "-c:v", "h264_nvenc", "-gpu", "1", "-preset", "p4", "-cq", "28", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE,
                      env={k: v for k, v in os.environ.items() if k not in ("LD_LIBRARY_PATH", "CONDA_PREFIX")})  # conda libs break /usr/bin/ffmpeg
f = 0
while True:
    ok, img = cap.read()
    if not ok: break
    for c, sid in rows.get(f, []):
        s = sk[sid] * sc
        if not np.isfinite(s).all(): continue
        cv2.polylines(img, [s.astype(np.int32)], False, cols[c], 2, cv2.LINE_AA)
        x, y = s[len(s) // 2].astype(int); cv2.putText(img, str(c), (x + 6, y - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.5, cols[c], 1, cv2.LINE_AA)
    cv2.rectangle(img, (0, 0), (W, 30), (0, 0, 0), -1)
    cv2.putText(img, f"{name}  frame {f}  |  {len(keep)} individuals tracked >= {cov:.0%} of video (of {len(chains)})", (8, 21), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1, cv2.LINE_AA)
    ff.stdin.write(img.tobytes()); f += 1
ff.stdin.close(); ff.wait(); print(out, f, "frames,", len(keep), "individuals kept of", len(chains))
