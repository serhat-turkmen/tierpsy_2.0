#!/usr/bin/env python3
"""Self-contained HTML: frame 87 with DT_C skeletons for each scale / background setting + progress log.
Inputs are the 1000-frame clip tests in ~/sftest_local (see PROGRESS 2026-10-26). Run in env `tierpsy`."""
import base64, glob, os, cv2, h5py, numpy as np
from scipy.spatial import cKDTree

S = os.path.expanduser("~/sftest_local")
FRAME = 87
N2CLIP = glob.glob("/tmp/claude-1000/-home-serhat-projects-tierpsy-2-0/01d647bd-a8dc-4fcb-99fa-fd92aee452b1/scratchpad/sftest/clipD01/clip_TL_N2_D01r1_1000f.mp4")[0]
SETS = {
 "FAT-1 · D01 · TM camera": dict(clip=f"{S}/fat1/clip_TM_FAT1_D01_1000f.mp4", base="sf110",
    runs=[("scale 0.90", f"{S}/fat1/cheaha/sf09/**/clip_TM_*/metadata_featuresN.hdf5"),
          ("scale 1.05", f"{S}/fat1/cheaha/sf105/**/clip_TM_*/metadata_featuresN.hdf5"),
          ("scale 1.10", f"{S}/fat1/cheaha/sf110/**/clip_TM_*/metadata_featuresN.hdf5"),
          ("scale 1.20", f"{S}/fat1/cheaha/sf120/**/clip_TM_*/metadata_featuresN.hdf5"),
          ("scale 1.10 - background removal OFF", f"{S}/fat1/cheaha/sf110nobg/**/clip_TM_*/metadata_featuresN.hdf5")]),
 "N2 · D01 · TL camera": dict(clip=N2CLIP, base="sf105",
    runs=[("scale 0.90", f"{S}/cheaha/sf09/**/metadata_featuresN.hdf5"),
          ("scale 1.05", f"{S}/cheaha/sf105/**/metadata_featuresN.hdf5"),
          ("scale 1.05 - background removal OFF", f"{S}/n2bg/sf105nobg/**/metadata_featuresN.hdf5")]),
}

def skels(path, frame):
    h = h5py.File(glob.glob(path, recursive=True)[0], "r"); t = h["trajectories_data"][:]
    m = (t["frame_number"] == frame) & (t["skeleton_id"] >= 0)
    S_ = h["skeleton"][t["skeleton_id"][m]]; return [s for s in S_ if np.isfinite(s).all()], t["worm_index_joined"][m]

def score(path):
    h = h5py.File(glob.glob(path, recursive=True)[0], "r"); t = h["trajectories_data"][:]
    ok = t["skeleton_id"] >= 0; ids = t["skeleton_id"][ok]
    good = np.isfinite(h["skeleton"][:][ids]).all((1, 2))  # same filter as the clip scoring (drop NaN skeletons)
    fr = t["frame_number"][ok][good]; w = t["worm_index_joined"][ok][good]
    tl = np.array([(w == i).sum() for i in np.unique(w)])
    return len(fr) / len(np.unique(fr)), len(tl), float(np.median(tl))

def b64(img, q=85):
    return base64.b64encode(cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, q])[1]).decode()

def label(img, text):
    cv2.rectangle(img, (0, 0), (img.shape[1], 34), (0, 0, 0), -1)
    cv2.putText(img, text, (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2, cv2.LINE_AA); return img

sections = []
for title, cfg in SETS.items():
    cap = cv2.VideoCapture(cfg["clip"]); cap.set(cv2.CAP_PROP_POS_FRAMES, FRAME); _, img = cap.read()
    runs = [(n, p, *skels(p, FRAME)) for n, p in cfg["runs"]]
    ref = [r for r in runs if "OFF" not in r[0]][-1 if "FAT-1" not in title else 2]  # baseline for 'new worm' test
    base_pts = np.array([s.mean(0) for s in ref[2]])
    nobg = runs[-1]
    new = [s for s in nobg[2] if np.linalg.norm(base_pts - s.mean(0), axis=1).min() > 40]
    cx, cy = (new[0].mean(0) if new else np.array([img.shape[1] / 2, img.shape[0] / 2])).astype(int)
    R = 260; x0 = int(np.clip(cx - R, 0, img.shape[1] - 2 * R)); y0 = int(np.clip(cy - R, 0, img.shape[0] - 2 * R))
    full, zoom = [], []
    for n, p, sk, w in runs:
        a = img.copy(); newset = [s for s in sk if np.linalg.norm(base_pts - s.mean(0), axis=1).min() > 40] if "OFF" in n else []
        for s in sk:
            col = (255, 0, 255) if any(s is q for q in newset) else (0, 255, 0)
            cv2.polylines(a, [s.astype(np.int32)], False, col, 3)
        f = cv2.resize(a, (900, int(900 * a.shape[0] / a.shape[1])), interpolation=cv2.INTER_AREA)
        z = cv2.resize(a[y0:y0 + 2 * R, x0:x0 + 2 * R], (600, 600), interpolation=cv2.INTER_CUBIC)
        full.append((n, len(sk), b64(label(f, f"{n}: {len(sk)} worms"))))
        zoom.append((n, b64(label(z, n))))
    sc = [(n, *score(p)) for n, p in cfg["runs"]]
    sections.append((title, full, zoom, sc, len(new), (x0, y0)))

rows_progress = [
 ("Found", "D01-D04 DT_C results looked fragmented and duplicated. Cropping and re-encoding were ruled out (cropped vs raw: 179 vs 190 IDs, 93% detection match, 0.61 px offset)."),
 ("Scale vs age", "Best scale_factor depends on worm size: D03 aged adults 0.70-0.80, D01 young worms 0.90 was best in the 0.75-0.90 sweep; 0.9 on D03 gave ~130 tracks vs 33 at 0.8."),
 ("D01 scale sweep", "Young worms: scale above 0.90 was never tested. 0.95 / 1.00 / 1.05 on the N2 TL clip: worms per frame 25.9 → 27.3 → 28.4 → 29.0, tracks 37 → 31. 1.05 judged good by eye."),
 ("FAT-1 scale sweep", "1.05-1.20 on FAT-1 TM/TL/BM: 1.10 has the longest tracks; 1.15 starts fragmenting BM; 1.20 breaks TM/BM (median track 933 → ~200 frames). 1.20 rejected by eye."),
 ("Small worms missed", "Still-small worms were missed even at 1.05-1.10. Cause found in code: remove_background subtracts the video mean and masks pixels within SVD_threshold (6) of it, erasing worms that do not move (detect_track_process.py:112-113)."),
 ("Background test", "SVD_threshold 3 barely helps. Background removal OFF finds +1.8 worms/frame on N2 TL and +5.4 / +4.1 / +2.6 on FAT-1 TM / TL / BM at 1.10; user confirmed by eye that it detects the previously missed worms."),
 ("Running now", "D01 full rerun (9 videos, 1.10, background off) and an age check on D03 and D06 clips (background on vs off) on Cheaha. Not yet reviewed."),
 ("Not done", "D02-D09 not rerun; best scale for older worms still to be set; N2 at 1.10 and FAT-4 not tested with background off."),
]

html = ["""<!doctype html><html><head><meta charset="utf-8"><title>Scale and background test</title>
<meta name="viewport" content="width=device-width,initial-scale=1"><style>
:root{--bg:#fff;--fg:#1c1c1e;--mut:#6b6b70;--line:#e2e2e6;--acc:#0a7d4f}
@media (prefers-color-scheme:dark){:root{--bg:#161618;--fg:#ececee;--mut:#9a9aa2;--line:#303034;--acc:#4cc38a}}
body{background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,sans-serif;max-width:1200px;margin:0 auto;padding:24px 16px}
h1{font-size:26px;margin:0 0 4px}h2{font-size:20px;margin:36px 0 8px}h3{font-size:15px;margin:18px 0 6px;color:var(--mut);font-weight:600}
.sub{color:var(--mut);margin-bottom:20px}table{border-collapse:collapse;width:100%;margin:8px 0 16px}
td,th{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}th{color:var(--mut);font-weight:600}
td.n{text-align:right;font-variant-numeric:tabular-nums}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(380px,1fr));gap:10px}
.grid img{width:100%;border:1px solid var(--line);border-radius:4px}.key{display:inline-block;width:12px;height:12px;border-radius:2px;vertical-align:-1px}
tr.hl td{color:var(--acc);font-weight:600}.note{color:var(--mut);font-size:13px}
</style></head><body>
<h1>Scale factor and background removal</h1>
<div class="sub">Fat-aging D01 · 1000-frame clips · DT_C skeletons on frame 87 · <span class="key" style="background:#0f0"></span> detected by the baseline run &nbsp;<span class="key" style="background:#f0f"></span> detected only with background removal off</div>
<h2>Progress</h2><table><tr><th style="width:150px">Step</th><th>What we found</th></tr>"""]
for a, b in rows_progress: html.append(f"<tr><td><b>{a}</b></td><td>{b}</td></tr>")
html.append("</table>")
for title, full, zoom, sc, nnew, (x0, y0) in sections:
    html.append(f"<h2>{title}</h2><table><tr><th>Run</th><th>Worms / frame</th><th>Tracks</th><th>Median track (frames)</th></tr>")
    for n, a, b, c in sc: html.append(f"<tr{' class=hl' if 'OFF' in n else ''}><td>{n}</td><td class=n>{a:.1f}</td><td class=n>{b}</td><td class=n>{c:.0f}</td></tr>")
    cap = f"zoomed on a worm found only with background off ({nnew} extra worm(s) in this frame)" if nnew else "zoomed on the centre of the frame (no extra worm with background off in this frame)"
    html.append(f"</table><h3>Frame {FRAME}, {cap}</h3><div class='grid'>")
    for n, im in zoom: html.append(f"<img alt='{n}' src='data:image/jpeg;base64,{im}'>")
    html.append("</div><h3>Frame %d, whole clip frame</h3><div class='grid'>" % FRAME)
    for n, k, im in full: html.append(f"<img alt='{n}' src='data:image/jpeg;base64,{im}'>")
    html.append("</div>")
html.append("<p class='note'>Worm counts are skeletons, not verified worms; judge false detections by eye in the viewer. Clip tests only; the full D01 rerun and the D03/D06 age check were still running when this page was made.</p></body></html>")
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scale_background_report.html")
open(out, "w").write("\n".join(html)); print(out, os.path.getsize(out) // 1024, "KB", [(s[0], s[4]) for s in sections])
