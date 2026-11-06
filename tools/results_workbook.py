#!/usr/bin/env python3
"""Excel workbook of a DT_C session: one tab per video (worm-number pictures + per-worm results) and a plate-summary tab.
  ~/miniconda3/envs/tierpsy/bin/python tools/results_workbook.py SESSION_DIR OUT.xlsx [VIDEO_NAME_TEXT]   (optional: only videos whose name contains the text)
SESSION_DIR = e.g. ~/DT_C_results/IAN_all_videos, containing summary/IAN_*_combined.csv, summary/IAN_worm_id_lookup.csv and worm_id_images/.
"""
import sys, os, io, math, glob
import pandas as pd
from PIL import Image as PILImage
from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

D = os.path.expanduser(sys.argv[1]); OUT = os.path.expanduser(sys.argv[2]); S = f"{D}/summary"
look = pd.read_csv(f"{S}/IAN_worm_id_lookup.csv")
w16 = pd.read_csv(f"{S}/IAN_worm_16_combined.csv"); w256 = pd.read_csv(f"{S}/IAN_worm_256_combined.csv")
p16 = pd.read_csv(f"{S}/IAN_plate_16_combined.csv"); p256 = pd.read_csv(f"{S}/IAN_plate_256_combined.csv")
ONLY = sys.argv[3] if len(sys.argv) > 3 else None
if ONLY:
    look = look[look.video.str.contains(ONLY)]; w16, w256, p16, p256 = (t[t.video.isin(look.video)] for t in (w16, w256, p16, p256))
HEAD = Font(bold=True, color="FFFFFF"); HFILL = PatternFill("solid", fgColor="1D6F8A"); BOLD = Font(bold=True); GREY = Font(color="666666", italic=True)
IMG_W, ROW_PX = 520, 20

def write_table(ws, r0, df, title, note=None):
    ws.cell(r0, 1, title).font = Font(bold=True, size=12); r = r0 + 1
    if note: ws.cell(r, 1, note).font = GREY; r += 1
    for j, c in enumerate(df.columns, 1):
        x = ws.cell(r, j, c); x.font = HEAD; x.fill = HFILL; x.alignment = Alignment(wrap_text=True, vertical="top")
    for i, row in enumerate(df.itertuples(index=False), r + 1):
        for j, v in enumerate(row, 1):
            if isinstance(v, float): v = None if math.isnan(v) else round(v, 4)
            elif hasattr(v, "item"): v = v.item()
            ws.cell(i, j, v)
    return r + len(df) + 2

wb = Workbook(); ov = wb.active; ov.title = "Plate summary"
ov["A1"] = "DT_C results: " + os.path.basename(D.rstrip("/")); ov["A1"].font = Font(bold=True, size=14)
ov["A2"] = ("Tierpsy 2.0 (DeepTangle-Crawling), scale factor 0.9, 11.12 um/px, 25 fps. Per-worm tables keep tracks >= 250 frames (10 s) and worm length 0.7-3 mm. "
            "Width features are empty because DT_C does not measure width.")
ov["A2"].font = GREY
info = look.groupby(["video", "strain_folder", "camera"]).agg(worms_in_tables=("worm_index", "nunique")).reset_index()
pl = p16.merge(info, on="video"); pl = pl[["video", "strain_folder", "camera", "worms_in_tables"] + [c for c in p16.columns if c != "video"]]
r = write_table(ov, 4, pl, "Plate level, Tierpsy-16 features (one row per video)")
pl2 = p256.merge(info, on="video"); pl2 = pl2[["video", "strain_folder", "camera", "worms_in_tables"] + [c for c in p256.columns if c != "video"]]
write_table(ov, r, pl2, "Plate level, Tierpsy-256 features (one row per video)")
for j in range(1, 8): ov.column_dimensions[get_column_letter(j)].width = 22

for (video, strain, cam), g in look.groupby(["video", "strain_folder", "camera"], sort=True):
    ws = wb.create_sheet(f"{strain}_{cam}")
    ws["A1"] = f"{video}  (folder {strain}, camera {cam})"; ws["A1"].font = Font(bold=True, size=14)
    ws["A2"] = "Worm numbers in the pictures are the worm_index column in the tables below. Coloured outline = DT_C skeleton on the frame."; ws["A2"].font = GREY
    for j in range(1, 30): ws.column_dimensions[get_column_letter(j)].width = 14
    r = 4; col = 0; row_h = 0
    for img, gg in g.groupby("image", sort=False):
        im = PILImage.open(f"{D}/worm_id_images/{img}").convert("RGB"); h = round(im.height * IMG_W / im.width); im = im.resize((IMG_W, h), PILImage.LANCZOS)
        buf = io.BytesIO(); im.save(buf, "JPEG", quality=88); buf.seek(0); xi = XLImage(buf); xi.width, xi.height = IMG_W, h
        c0 = 1 if col == 0 else 7; fr = int(gg.image_frame.iloc[0])
        ws.cell(r, c0, f"frame {fr} ({fr / 25:.1f} s): worms {', '.join(str(int(x)) for x in sorted(gg.worm_index))}").font = BOLD
        ws.add_image(xi, f"{get_column_letter(c0)}{r + 1}"); row_h = max(row_h, math.ceil(h / ROW_PX) + 2)
        if col == 0: col = 1
        else: r += row_h; col = 0; row_h = 0
    if col == 1: r += row_h
    r += 1
    key = look[look.video == video][["worm_index", "image", "image_frame", "first_frame", "last_frame", "n_frames", "first_s", "last_s"]].rename(columns={"image": "picture"})
    a = w16[w16.video == video].drop(columns=["video"]); a = key.merge(a, on="worm_index"); a = a.drop(columns=[c for c in ("n_skeletons",) if False])
    r = write_table(ws, r, a, "Per-worm results, Tierpsy-16 features", "picture = image file in worm_id_images/ that shows this worm; first/last_frame = when DT_C tracks it (25 frames = 1 s).")
    b = w256[w256.video == video].drop(columns=["video"]); b = key[["worm_index"]].merge(b, on="worm_index")
    write_table(ws, r, b, "Per-worm results, Tierpsy-256 features")
wb.save(OUT); print("saved", OUT, [s.title for s in wb.worksheets])
