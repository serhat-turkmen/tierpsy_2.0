#!/usr/bin/env python3
"""Figures for the codec benchmark: (1) metrics vs file size per video, (2) worm-crop montages.
usage: python make_figures.py   (reads results/codec_benchmark_*.csv + /data/recordings/DT_C_codec_test)"""
import pathlib, re, numpy as np, pandas as pd, h5py, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from scipy.spatial import cKDTree

ROOT = pathlib.Path("/home/serhat/projects/tierpsy_2.0"); D = pathlib.Path("/data/recordings/DT_C_codec_test")
OUT = ROOT / "results" / "figures"; OUT.mkdir(parents=True, exist_ok=True)
plt.style.use("/home/serhat/projects/tierpsy-tracker-1.5/tools/nature.mplstyle")
plt.rcParams.update({"font.size": 9, "axes.labelsize": 9, "axes.titlesize": 10, "xtick.labelsize": 8, "ytick.labelsize": 8,
                     "legend.fontsize": 8, "figure.dpi": 150, "savefig.dpi": 150})
BLUE, ORANGE, AQUA, GREY, INK = "#2a78d6", "#eb6834", "#1baf7a", "#8a8a86", "#0b0b0b"
CODEC = {"h264": ("H.264", BLUE), "hevc": ("H.265 (HEVC)", ORANGE), "av1": ("AV1", AQUA)}
MARK = {100: ("o", "100%"), 75: ("^", "75%"), 50: ("s", "50%"), 35: ("D", "35%")}
REC = "v03_h264_s100_crf28"                           # recommended candidate -> ringed
VIDEOS = {"A": ("A: D30 plate, 35 mm, crowded", ["A"]), "B": ("B: D10 plate, 35 mm, other camera", ["B", "B2"]),
          "C": ("C: sparse 24-well crop", ["C", "C2"])}
REFDIR = {"A": "A", "B": "B", "C": "C"}

def parse(v):
    p = v.split("_"); n = int(p[0][1:])
    if v == "v00_orig_rerun": return "orig", 100
    if n in range(19, 33): return None                  # reruns, network-scale (e) and crop variants: not compression
    return p[1], int(p[2][1:]) // 1 if p[2][0] == "s" and int(p[2][1:]) in (100, 75, 50, 35) else int(p[2][1:]) // 1

def med_speed(path):
    ts = pd.read_hdf(path, "/timeseries_data", columns=["speed"]); return float(ts.speed.abs().median())

# ---------------- metrics table (adds median |speed| to the benchmark csv) ----------------
rows = []
for vid, (_, dirs) in VIDEOS.items():
    ref = D / "ref" / vid / "orig_featuresN.hdf5"
    for d in dirs:
        df = pd.read_csv(ROOT / "results" / f"codec_benchmark_{d}.csv"); df = df[df.status == "ok"]
        dt = pd.read_csv(ROOT / "results" / "detect_times.csv"); dt = dt[dt["dir"] == d].drop_duplicates("variant").set_index("variant").detect_min
        df["detect_min"] = df.variant.map(dt)
        for _, r in df.iterrows():
            pv = parse(r.variant)
            if pv is None: continue
            f = D / d / "Results_NN" / r.variant / "metadata_featuresN.hdf5"
            rows.append(dict(video=vid, variant=r.variant, codec=pv[0], s=pv[1], speed=med_speed(f), **{k: r[k] for k in
                ["file_MB", "tracks", "recall_manual", "median_length_um", "skel_err_px", "detect_min", "peak_gpu_MiB", "dup_rate"]}))
M = pd.DataFrame(rows).drop_duplicates(["video", "variant"]); M.to_csv(ROOT / "results" / "codec_figure_data.csv", index=False)

# ---------------- Figure 1: metrics vs file size ----------------
ROWS = [("tracks", "Track IDs / original\n(1 = same; >1 = fragmentation)", "ratio", True),
        ("recall_manual", "Recall of manual worms\n(points vs original)", "diff_pp", False),
        ("median_length_um", "Median worm length\n(% vs original)", "pct", False),
        ("speed", "Median worm speed\n(% vs original)", "pct", False),
        ("skel_err_px", "Skeleton position error\n(recorded px vs original)", "raw", False),
        ("detect_min", "DT_C detect time\n(min, A100)", "raw", False)]
fig, axs = plt.subplots(len(ROWS), 3, figsize=(13, 16), sharex=False)
for j, (vid, (title, _)) in enumerate(VIDEOS.items()):
    m = M[M.video == vid]; b = m[m.variant == "v00_orig_rerun"].iloc[0]
    for i, (col, lab, kind, log) in enumerate(ROWS):
        ax = axs[i, j]
        def tr(x):
            return {"ratio": x / b[col], "diff_pp": (x - b[col]) * 100, "pct": (x / b[col] - 1) * 100, "raw": x}[kind]
        base = {"ratio": 1, "diff_pp": 0, "pct": 0, "raw": (0 if col == "skel_err_px" else b[col])}[kind]
        if col == "tracks": ax.axhspan(0, 1.10, color="#e9e9e6", zorder=0)           # pass band: <= +10 %
        if col == "recall_manual": ax.axhspan(-1, 5, color="#e9e9e6", zorder=0)       # >= -1 point
        if col == "median_length_um": ax.axhspan(-1, 1, color="#e9e9e6", zorder=0)    # within 1 %
        ax.axhline(base, color=INK, lw=0.8, ls="--", zorder=1)
        CLIP = {"recall_manual": (-10, 3), "median_length_um": (-6, 4), "speed": (-30, 10), "skel_err_px": (-0.1, 3.6)}.get(col)
        nclip = 0
        for _, r in m.iterrows():
            if r.variant == "v00_orig_rerun": continue
            nm, c = CODEC.get(r.codec, ("other", GREY)); mk = MARK[r.s][0] if r.s in MARK else "x"
            y = tr(r[col])
            if pd.isna(y): continue
            if CLIP and (y < CLIP[0] or y > CLIP[1]):          # off-scale: park at the edge as a hollow arrow
                nclip += 1; up = y > CLIP[1]; yc = CLIP[1] if up else CLIP[0]
                ax.scatter(r.file_MB, yc, marker="^" if up else "v", s=34, facecolor="none", edgecolor=c, linewidth=1.2, zorder=3, clip_on=False)
                continue
            ax.scatter(r.file_MB, y, marker=mk, s=38, color=c, edgecolor="white", linewidth=0.8, zorder=3,
                       alpha=0.95 if nm != "other" else 0.8)
            if r.variant == REC: ax.scatter(r.file_MB, y, marker="o", s=150, facecolor="none", edgecolor=INK, linewidth=1.4, zorder=4)
        ax.scatter(b.file_MB, tr(b[col]), marker="*", s=110, color=INK, zorder=5)
        ax.set_xscale("log")
        if CLIP: ax.set_ylim(CLIP[0] - (CLIP[1]-CLIP[0])*0.04, CLIP[1] + (CLIP[1]-CLIP[0])*0.04)
        if nclip: ax.text(0.99, 0.02, f"{nclip} off-scale (hollow arrows)", transform=ax.transAxes, ha="right", fontsize=7, color="#52514e")
        if log:
            ax.set_yscale("log"); ax.set_yticks([1, 1.5, 2, 3, 5, 10]); ax.set_yticklabels(["1", "1.5", "2", "3", "5", "10"]); ax.minorticks_off()
            ax.set_ylim(0.85, max(m.tracks.max() / b.tracks, 3) * 1.2)
        if i == 0: ax.set_title(f"{title}\noriginal = {b.file_MB/1000:.1f} GB", loc="left")
        if j == 0: ax.set_ylabel(lab)
        if i == len(ROWS) - 1: ax.set_xlabel("File size (MB, log scale)")
        ax.grid(True, which="major", color="#e9e9e6", lw=0.5); ax.set_axisbelow(True)
        for s_ in ("top", "right"): ax.spines[s_].set_visible(False)
leg = [Line2D([], [], marker="o", color="w", markerfacecolor=c, markersize=8, label=n) for n, c in CODEC.values()]
leg += [Line2D([], [], marker="o", color="w", markerfacecolor=GREY, markersize=8, label="other (NVENC, MJPEG, all-intra)")]
leg += [Line2D([], [], marker=mk, color="w", markerfacecolor="#555", markersize=8, label=f"{t} resolution") for mk, t in MARK.values()]
leg += [Line2D([], [], marker="*", color="w", markerfacecolor=INK, markersize=12, label="original raw video (reference)"),
        Line2D([], [], marker="o", color="w", markerfacecolor="none", markeredgecolor=INK, markersize=11, label="H.264 100% CRF 28 (candidate)")]
fig.legend(handles=leg, loc="lower center", ncol=5, frameon=False, bbox_to_anchor=(0.5, 0.0))
fig.suptitle("Tierpsy 2.0 tracking vs. raw-video compression  (grey band = draft pass range; dashed = original)", x=0.01, ha="left", fontsize=11)
fig.tight_layout(rect=(0, 0.065, 1, 0.97)); fig.savefig(OUT / "fig1_metrics_vs_filesize.png"); plt.close(fig)

# ---------------- Figure 2: worm crops with each variant's skeleton ----------------
LAB = lambda v: {"orig": "Original"}.get(v.split("_")[1], None)
def label(v):
    p = v.split("_"); 
    if v.startswith("v00"): return "Original (raw)"
    nm = {"h264": "H.264", "hevc": "H.265", "av1": "AV1", "hevcnvenc": "NVENC H.265"}[p[1]]
    return f"{nm} {int(p[2][1:])}%  {p[3].upper().replace('CRF','CRF ').replace('CQ','CQ ')}"
sizes = M[M.video == "A"].set_index("variant").file_MB
vt = pd.read_csv(D / "A" / "variants.tsv", sep="\t", header=None).set_index(0)
refT = pd.read_hdf(D / "ref" / "A" / "orig_featuresN.hdf5", "/trajectories_data")
def skeleton(variant, cx, cy):
    f = D / "A" / "Results_NN" / variant / "metadata_featuresN.hdf5"
    t = pd.read_hdf(f, "/trajectories_data"); sx = float(vt.loc[variant, 3])
    g = t[(t.frame_number == 3750) & t.coord_x.notna()]
    if g.empty: return None
    d = np.hypot(g.coord_x / sx - cx, g.coord_y / sx - cy)
    if d.min() > 50: return None
    sid = int(g.skeleton_id.values[d.values.argmin()])
    with h5py.File(f) as h: return h["/skeleton"][sid] / sx
for tag, (cx, cy) in {"bent": (2384, 2402), "curved": (2193, 1983)}.items():
    W = D / "worm" / f"worm_{tag}"; rg = pd.read_csv(W / "regions.tsv", sep=" ", header=None, index_col=0)
    vs = list(rg.index); n = len(vs); nc = 7; nr = -(-n // nc)
    fig, axs = plt.subplots(nr, nc, figsize=(15, 2.55 * nr)); axs = axs.ravel()
    L0 = None
    for ax in axs: ax.axis("off")
    for ax, v in zip(axs, vs):
        img = plt.imread(W / f"{v}.png"); x0, y0, sz = int(rg.loc[v, 2]), int(rg.loc[v, 3]), int(rg.loc[v, 4])
        if img.ndim == 3: img = img[..., 0]
        ax.imshow(img, cmap="gray", vmin=0.08, vmax=0.68, extent=[x0, x0 + sz, y0 + sz, y0], interpolation="nearest")
        sk = skeleton(v, cx, cy); info = ""
        if sk is not None:
            ax.plot(sk[:, 0], sk[:, 1], color="#ff5a1f", lw=1.2, solid_capstyle="round")
            ax.plot(*sk[0], "o", color="#ff5a1f", ms=2.5)
            Ls = np.linalg.norm(np.diff(sk, axis=0), axis=1).sum(); L0 = Ls if v.startswith("v00") else L0
            info = "" if v.startswith("v00") or L0 is None else f"\nskeleton length {100*(Ls/L0-1):+.1f}%"
        else: info = "\nno skeleton detected"
        mb = sizes[v]; sz_s = f"{mb/1000:.2f} GB" if mb >= 1000 else (f"{mb:.0f} MB" if mb >= 10 else f"{mb:.1f} MB")
        ax.set_title(f"{label(v)}\n{sz_s}{info}", fontsize=7.5, loc="left")
        ax.set_xlim(x0, x0 + sz); ax.set_ylim(y0 + sz, y0)
    fig.suptitle(f"Same worm, same frame (t = 150 s) of the D30 plate, 240 x 240 recorded-px crop; orange = Tierpsy 2.0 skeleton from each video "
                 f"({tag} worm)", x=0.01, ha="left", fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.96), h_pad=2.2); fig.savefig(OUT / f"fig2_worm_crops_{tag}.png"); plt.close(fig)
print(M.groupby("video").size().to_dict(), "figures in", OUT)
