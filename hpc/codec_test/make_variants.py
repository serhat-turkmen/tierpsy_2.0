#!/usr/bin/env python3
"""Generate variants.tsv + per-variant DT_C params for the codec/resolution/crop benchmark.

Rule: a video downsampled by s (video px per recorded px) must run with
  microns_per_pixel = 11.12/s   and   scale_factor = e/s
where e = effective network scale (worm scale in the net relative to recorded px; trained-scale
match = 0.9). So the baseline e=0.9 gives scale_factor 0.9/s; Stage-1 variants lower e.

Usage: python make_variants.py OUT BASE_PARAMS.json [--W 4024 --H 3036 --only a,b,c
                                                     --crop CX,CY,CW,CH --nocrop]
  --only : keep just these variant names (core subset for extra videos)
  --crop : arena crop (x,y,w,h in recorded px) -> adds the Stage-2 crop / masked-crop variants;
           arena_mask.png (CWxCH, white inside the arena) must exist in the test dir.
Line order is stable for the default (video A) so already-submitted array indices stay valid.
"""
import json, sys, pathlib, argparse

ap = argparse.ArgumentParser()
ap.add_argument("out"); ap.add_argument("base")
ap.add_argument("--W", type=int, default=4024); ap.add_argument("--H", type=int, default=3036)
ap.add_argument("--only", default=""); ap.add_argument("--crop", default="798,127,2670,2670")
ap.add_argument("--nocrop", action="store_true")
a = ap.parse_args()
W, H = a.W, a.H
BASE_UM, BASE_E = 11.12, 0.9

H264 = lambda crf, extra="": f"-c:v libx264 -preset medium -crf {crf} {extra}".strip()
H265 = lambda crf: f"-c:v libx265 -preset medium -crf {crf} -tag:v hvc1 -x265-params log-level=error"
AV1 = lambda crf: f"-c:v libsvtav1 -preset 6 -crf {crf}"
MJPG = lambda q: f"-c:v mjpeg -q:v {q}"

# name, scale, codec-args, pix_fmt
V = [
    ("v01_h264_s100_crf18", 1.00, H264(18), "yuv420p"),
    ("v02_h264_s100_crf23", 1.00, H264(23), "yuv420p"),
    ("v03_h264_s100_crf28", 1.00, H264(28), "yuv420p"),
    ("v04_h264_s100_crf33", 1.00, H264(33), "yuv420p"),
    ("v05_h264_s075_crf23", 0.75, H264(23), "yuv420p"),
    ("v06_h264_s050_crf18", 0.50, H264(18), "yuv420p"),
    ("v07_h264_s050_crf23", 0.50, H264(23), "yuv420p"),
    ("v08_h264_s050_crf28", 0.50, H264(28), "yuv420p"),
    ("v09_h264_s035_crf23", 0.35, H264(23), "yuv420p"),
    ("v10_hevc_s100_crf28", 1.00, H265(28), "yuv420p"),
    ("v11_hevc_s050_crf28", 0.50, H265(28), "yuv420p"),
    ("v12_hevc_s050_crf33", 0.50, H265(33), "yuv420p"),
    ("v13_av1_s050_crf35", 0.50, AV1(35), "yuv420p"),
    ("v14_av1_s050_crf45", 0.50, AV1(45), "yuv420p"),
    ("v15_mjpeg_s050_q5", 0.50, MJPG(5), "yuvj420p"),
    ("v16_h264intra_s050_crf23", 0.50, H264(23, "-g 1"), "yuv420p"),
    # v17/v18 were encoded LOCALLY on the A4000 (NVENC; A100s have no encoder) -- same CPU
    # area-downscale, then: hevc_nvenc -preset p4 -rc vbr -cq 28 / h264_nvenc -preset p4 -rc vbr -cq 23
    ("v17_hevcnvenc_s050_cq28", 0.50, "NVENC_LOCAL", "yuv420p"),
    ("v18_h264nvenc_s050_cq23", 0.50, "NVENC_LOCAL", "yuv420p"),
]
# Stage-0 repeats + Stage-1 network-scale variants. No new encode: they symlink an existing
# video (the original, or another variant) and only change e. (name, link-source, video scale s, e)
EXTRA = [
    ("v19_orig_rerun2",         None,                  1.0, 0.9),
    ("v20_orig_rerun3",         None,                  1.0, 0.9),
    ("v21_h264_s050_crf23_rep", "v07_h264_s050_crf23", 0.5, 0.9),
    ("v22_orig_e070",           None,                  1.0, 0.7),
    ("v23_orig_e050",           None,                  1.0, 0.5),
    ("v24_orig_e035",           None,                  1.0, 0.35),
    ("v25_h264_s050_e070",      "v07_h264_s050_crf23", 0.5, 0.7),
    ("v26_h264_s050_e050",      "v07_h264_s050_crf23", 0.5, 0.5),
    ("v27_h264_s050_e035",      "v07_h264_s050_crf23", 0.5, 0.35),
]
# Stage 2: arena crop (+ optional mask of everything outside the circle = median disk grey).
# Arena position differs per camera: crop geometry is per video (--crop).
CX, CY, CW, CH = map(int, a.crop.split(","))
GREY = "0x858585"
CROPS = [
    ("v28_crop_h264_s100_crf23",     1.0, False, H264(23)),
    ("v29_cropmask_h264_s100_crf23", 1.0, True,  H264(23)),
    ("v30_crop_h264_s050_crf23",     0.5, False, H264(23)),
    ("v31_cropmask_h264_s050_crf23", 0.5, True,  H264(23)),
    ("v32_cropmask_hevc_s050_crf28", 0.5, True,  H265(28)),
]

# Round 2 (2026-10-09): round-1 on video A showed full-res + strong compression passes and
# downsampling fragments tracks, with the best passer (v04, crf33) at the EDGE of the tested range
# -> push CRF higher at s100 / s075. APPENDED after CROPS so existing line numbers don't move.
EXTRA2 = [
    ("v33_h264_s100_crf36", 1.00, H264(36), "yuv420p"),
    ("v34_h264_s100_crf40", 1.00, H264(40), "yuv420p"),
    ("v35_h264_s100_crf45", 1.00, H264(45), "yuv420p"),
    ("v36_hevc_s100_crf33", 1.00, H265(33), "yuv420p"),
    ("v37_hevc_s100_crf38", 1.00, H265(38), "yuv420p"),
    ("v38_av1_s100_crf40",  1.00, AV1(40),  "yuv420p"),
    ("v39_av1_s100_crf50",  1.00, AV1(50),  "yuv420p"),
    ("v40_h264_s075_crf30", 0.75, H264(30), "yuv420p"),
]

out = pathlib.Path(a.out); (out / "params").mkdir(parents=True, exist_ok=True)
base = json.load(open(a.base))
rows = []
def params(name, sx, e):
    p = dict(base, microns_per_pixel=round(BASE_UM / sx, 4), scale_factor=round(e / sx, 4))
    json.dump(p, open(out / "params" / f"{name}.json", "w"), indent=4)

# v00: untouched original re-run through the same pipeline = GPU run-to-run noise floor
params("v00_orig_rerun", 1.0, BASE_E); rows.append(("v00_orig_rerun", W, H, 1.0, "-", "COPY"))
for name, s, args, pix in V:
    w, h = round(W * s / 2) * 2, round(H * s / 2) * 2
    sx = w / W; params(name, sx, BASE_E)
    rows.append((name, w, h, round(sx, 4), f"scale={w}:{h}:flags=area,format={pix}", args))
for name, link, sv, eff in EXTRA:
    w, h = round(W * sv / 2) * 2, round(H * sv / 2) * 2
    sx = w / W; params(name, sx, eff)
    rows.append((name, w, h, round(sx, 4), "-", "COPY" if link is None else f"LINK:{link}"))
if not a.nocrop:
    for name, sv, mask, args in CROPS:
        w, h = round(CW * sv / 2) * 2, round(CH * sv / 2) * 2
        sx = w / CW; params(name, sx, BASE_E)   # video px per recorded px
        if mask:
            vf = (f"FC:[0:v]crop={CW}:{CH}:{CX}:{CY},format=gray[v];[1:v]format=gray[m];"
                  f"color=c={GREY}:s={CW}x{CH}:r=25,format=gray[c];[c][v][m]maskedmerge,"
                  f"scale={w}:{h}:flags=area,format=yuv420p[out]")
        else:
            vf = f"crop={CW}:{CH}:{CX}:{CY},scale={w}:{h}:flags=area,format=yuv420p"
        rows.append((name, w, h, round(sx, 4), vf, args))
for name, s_, args, pix in EXTRA2:
    w, h = round(W * s_ / 2) * 2, round(H * s_ / 2) * 2
    sx = w / W; params(name, sx, BASE_E)
    rows.append((name, w, h, round(sx, 4), f"scale={w}:{h}:flags=area,format={pix}", args))
if a.only:
    keep = set(a.only.split(",")); rows = [r for r in rows if r[0] in keep]
    for p in (out / "params").glob("*.json"):
        if p.stem not in keep: p.unlink()
with open(out / "variants.tsv", "w") as f:
    for r in rows: f.write("\t".join(map(str, r)) + "\n")
print(*("\t".join(map(str, r))[:150] for r in rows), sep="\n")
