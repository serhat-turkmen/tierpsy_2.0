#!/usr/bin/env python3
"""Build the full documentation page results/share/codec_results.html (self-contained, figures embedded).
Reads results/codec_benchmark_*.csv, results/feature_fidelity.csv, results/codec_panel_draft.csv, results/figures/*.png.
usage: python hpc/codec_test/build_report.py"""
import base64, html, pathlib, re
import numpy as np, pandas as pd

R = pathlib.Path("results")
DIRS = {"A": ["A", "R3"], "B": ["B", "B2", "B3"], "C": ["C", "C2", "C3"]}
B = {v: pd.concat([pd.read_csv(R / f"codec_benchmark_{d}.csv") for d in ds]).drop_duplicates("variant").set_index("variant")
     for v, ds in DIRS.items()}
FF = pd.read_csv(R / "feature_fidelity.csv")
SPEED = FF[FF.feature == "speed_midbody"].set_index(["video", "variant"]).pop_pct
VID = "ABC"

def img(name, alt):
    data = (R / "figures" / name).read_bytes()
    if name.startswith(("fig10", "fig11", "fig12", "fig13")):          # very tall heatmaps: reduce to a 64-colour palette PNG to keep the page small
        import io; from PIL import Image
        buf = io.BytesIO(); Image.open(io.BytesIO(data)).convert("RGB").quantize(64, dither=Image.Dither.NONE).save(buf, "PNG", optimize=True); data = buf.getvalue()
    b = base64.b64encode(data).decode()
    return f'<div class="plate"><img alt="{html.escape(alt)}" src="data:image/png;base64,{b}"></div>'

def size(mb):
    return "–" if pd.isna(mb) else (f"{mb/1000:.1f} GB" if mb >= 1000 else (f"{mb:.0f} MB" if mb >= 100 else f"{mb:.1f} MB"))

def n(vid, v, col, fmt="{:.0f}"):
    try:
        x = B[vid].loc[v, col]
        return "–" if pd.isna(x) else fmt.format(x)
    except KeyError:
        return "–"

def len_pct(vid, v):
    try:
        return f"{100*(B[vid].loc[v,'median_length_um']/B[vid].loc['v00_orig_rerun','median_length_um']-1):+.1f}%"
    except (KeyError, ValueError):
        return "–"

def spd(vid, v):
    x = SPEED.get((vid, v), np.nan)
    return "–" if pd.isna(x) else f"{x:+.1f}%"

def passes(vid, v):
    """draft criteria (fixed before results) -> (tracking_ok, speed_ok) or None if not tested/ no features"""
    try:
        r, o = B[vid].loc[v], B[vid].loc["v00_orig_rerun"]
    except KeyError:
        return None
    if r.status != "ok":
        return None
    t = (r.tracks <= 1.1 * o.tracks) and abs(r.max_conc - o.max_conc) <= 1 and r.dup_rate <= 0.02 and \
        abs(r.median_length_um / o.median_length_um - 1) <= 0.01 and r.recall_manual >= o.recall_manual - 0.01
    s = abs(SPEED.get((vid, v), np.nan)) <= 2
    return bool(t), bool(s)

def label(v):
    p = v.split("_"); k = int(p[0][1:])
    if k == 0: return "Original raw video (re-run)"
    nm = {"h264": "x264 (H.264)", "hevc": "x265 (HEVC)", "av1": "AV1", "mjpeg": "MJPEG", "h264intra": "x264 all-intra",
          "hevcnvenc": "NVENC HEVC", "h264nvenc": "NVENC H.264"}[p[1]]
    res = {"s100": "100%", "s075": "75%", "s050": "50%", "s035": "35%"}[p[2]]
    q = p[3].upper().replace("CRF", "CRF ").replace("CQ", "cq ").replace("Q5", "q 5")
    return f"{nm}, {res}, {q}"

COMP = [f"v{k:02d}" for k in list(range(1, 19)) + list(range(33, 48))]
names = sorted({v for vid in VID for v in B[vid].index if v[:3] in COMP}, key=lambda v: int(v[1:3]))
CAND = {"v03_h264_s100_crf28", "v42_h264_s100_crf30", "v46_h264nvenc_s100_cq33"}

def row_all(v):
    cells = [size(B[x].loc[v, "file_MB"]) if v in B[x].index else "–" for x in VID]
    cells += [n(x, v, "tracks") for x in VID] + [n(x, v, "recall_manual", "{:.3f}") for x in VID]
    cells += [len_pct(x, v) for x in VID] + [spd(x, v) for x in VID]
    ps = [passes(x, v) for x in VID]; ps = [p for p in ps if p is not None]
    tp = f"{sum(p[0] for p in ps)}/{len(ps)}" if ps else "–"; sp = f"{sum(p[1] for p in ps)}/{len(ps)}" if ps else "–"
    cls = ' class="cand"' if v in CAND else ""
    return f'<tr{cls}><th scope="row">{label(v)}</th>' + "".join(f"<td>{c}</td>" for c in cells) + f"<td>{tp}</td><td>{sp}</td></tr>"

ref = ('<tr class="ref"><th scope="row">Original raw video</th>' +
       "".join(f"<td>{size(B[x].loc['v00_orig_rerun','file_MB'])}</td>" for x in VID) +
       "".join(f"<td>{n(x,'v00_orig_rerun','tracks')}</td>" for x in VID) +
       "".join(f"<td>{n(x,'v00_orig_rerun','recall_manual','{:.3f}')}</td>" for x in VID) +
       "".join(f"<td>{n(x,'v00_orig_rerun','median_length_um')} µm</td>" for x in VID) + "<td>reference</td>" * 3 + "<td></td><td></td></tr>")
hdr = ('<thead><tr><th></th><th class="g" colspan="3">File size</th><th class="g" colspan="3">Track IDs</th>'
       '<th class="g" colspan="3">Recall of manual worms</th><th class="g" colspan="3">Length vs original</th>'
       '<th class="g" colspan="3">Body speed vs original</th><th class="g" colspan="2">Videos passing</th></tr><tr><th>Variant</th>' +
       "<th>A</th><th>B</th><th>C</th>" * 4 + "<th>tracking</th><th>speed ≤2%</th></tr></thead>")
T_ALL = f'<div class="scroll"><table class="wide">{hdr}<tbody>{ref}{"".join(row_all(v) for v in names)}</tbody></table></div>'

# ---- other experiments: network scale, crops, controls (videos A and B) ----
def row_x(v, lab, vids="AB"):
    c = []
    for x in vids:
        if v not in B[x].index or B[x].loc[v, "status"] != "ok":
            c += ["–"] * 5; continue
        r = B[x].loc[v]
        c += [size(r.file_MB), f"{r.tracks:.0f}", f"{r.recall_manual:.3f}", len_pct(x, v),
              "–" if pd.isna(r.peak_gpu_MiB) else f"{r.peak_gpu_MiB/1024:.1f} GB"]
    return f'<tr><th scope="row">{lab}</th>' + "".join(f"<td>{k}</td>" for k in c) + "</tr>"
hx = ('<thead><tr><th></th>' + "".join(f'<th class="g" colspan="5">Video {x}</th>' for x in "AB") +
      '</tr><tr><th>Variant</th>' + "<th>Size</th><th>Tracks</th><th>Recall</th><th>Length</th><th>Peak GPU</th>" * 2 + "</tr></thead>")
oref = row_x("v00_orig_rerun", "Original video, e = 0.9 (reference)")
T_CTRL = (f'<div class="scroll"><table class="wide">{hx}<tbody>{oref}' + row_x("v19_orig_rerun2", "Original re-run 2") +
          row_x("v20_orig_rerun3", "Original re-run 3") + row_x("v07_h264_s050_crf23", "x264 50% CRF 23") +
          row_x("v21_h264_s050_crf23_rep", "x264 50% CRF 23, repeat") + "</tbody></table></div>")
T_E = (f'<div class="scroll"><table class="wide">{hx}<tbody>{oref}' +
       "".join(row_x(v, l) for v, l in [("v22_orig_e070", "Original video, e = 0.7"), ("v23_orig_e050", "Original video, e = 0.5"),
                                       ("v24_orig_e035", "Original video, e = 0.35"), ("v25_h264_s050_e070", "x264 50% video, e = 0.7"),
                                       ("v26_h264_s050_e050", "x264 50% video, e = 0.5"), ("v27_h264_s050_e035", "x264 50% video, e = 0.35")]) +
       "</tbody></table></div>")
T_CROP = (f'<div class="scroll"><table class="wide">{hx}<tbody>{oref}' +
          "".join(row_x(v, l) for v, l in [("v28_crop_h264_s100_crf23", "Arena crop, 100%, CRF 23"), ("v29_cropmask_h264_s100_crf23", "Crop + mask, 100%, CRF 23"),
                                          ("v30_crop_h264_s050_crf23", "Arena crop, 50%, CRF 23"), ("v31_cropmask_h264_s050_crf23", "Crop + mask, 50%, CRF 23"),
                                          ("v32_cropmask_hevc_s050_crf28", "Crop + mask, 50%, HEVC CRF 28")]) + "</tbody></table></div>")


# ---- 10 s clips (videos/<A|C>/<variant>.mp4 next to the page) ----
def _order(v):
    if v.startswith("v00"): return (0, "", 0)
    q = v.split("_"); return (1 if q[2] == "s100" else 2, q[1], int(re.sub(r"\D", "", q[3])))
def clips(vid, what):
    vs = sorted((f.stem for f in (R / "share" / "videos" / vid).glob("*.mp4")), key=_order)
    cells = "".join(
        f'<figure><video muted loop playsinline preload="metadata" controls src="videos/{vid}/{v}.mp4"></video>'
        f'<figcaption><b>{label(v)}</b><br>{size(B[vid].loc[v, "file_MB"])}</figcaption></figure>' for v in vs)
    return (f'<h3>{what}</h3><div class="ctl" data-grid="g{vid}"><button type="button" data-act="play">Play all together</button>'
            f'<button type="button" data-act="pause">Pause all</button></div><div class="vgrid" id="g{vid}">{cells}</div>')
CLIPS_A = clips("A", "Video A (crowded plate): 10 s from t = 263 s, 280 px square crop, shown at 2×")
CLIPS_C = clips("C", "Video C (sparse well): 10 s from t = 176 s, 300 px square crop, shown at 2×")

# ---- panel draft ----
P = pd.read_csv(R / "codec_panel_draft.csv")
T_PANEL = ('<div class="scroll"><table><thead><tr><th>#</th><th>Regime</th><th>Video</th><th>Raw size</th></tr></thead><tbody>' +
           "".join(f'<tr><td>{i+1}</td><th scope="row">{r.regime}</th><td style="text-align:left">{r.stem}</td><td>{r.size_GB:.2f} GB</td></tr>'
                   for i, r in P.iterrows()) + "</tbody></table></div>")


# ---- panel results (11 new videos, 5 candidates) ----
PS = pd.read_csv(R / "codec_panel_scores.csv")
PO = pd.read_csv(R / "codec_panel_sizes_original.csv", header=None, names=["stem", "orig"]).set_index("stem").orig
PV = pd.read_csv(R / "codec_panel_sizes_variants.csv", header=None, names=["stem", "variant", "b"]).set_index(["stem", "variant"]).b
REGN = {"35D1": "35 mm D1", "35D3": "35 mm D3", "35D10": "35 mm D10", "35D30": "35 mm D30", "6wD10": "6-well D10", "6wD30": "6-well D30",
        "24wD1": "24-well D1", "24wD3": "24-well D3", "96wD1": "96-well D1", "96wD3": "96-well D3"}
CODE = {"c_tracks": "tracks", "c_conc": "max concurrent", "c_dup": "duplicates", "c_rec": "recall", "c_len": "length",
        "c_spd": "body speed", "c_rho": "speed correlation", "c_curv": "curvature"}
def gb(b): return f"{b/1e9:.2f} GB" if b >= 1e9 else f"{b/1e6:.1f} MB"
def panel_table(cand, src=None):
    d = (PS if src is None else src); d = d[d.cand == cand].copy(); d["rg"] = d.stem.str.extract(r"-(\d+w?D\d+)-")[0].map(REGN)
    d["k"] = d.rg.map({k: i for i, k in enumerate(REGN.values())}); d = d.sort_values(["k", "stem"])
    rows = ""
    for r in d.itertuples():
        fails = [CODE[c] for c in CODE if not getattr(r, c)]
        cls = "" if not fails else ' class="cand"'
        rows += (f'<tr{cls}><th scope="row">{r.rg}</th><td>{gb(PO[r.stem])}</td><td>{gb(PV[(r.stem, r.variant)])}</td>'
                 f'<td>{PO[r.stem]/PV[(r.stem, r.variant)]:.0f}×</td><td>{r.ref_tracks:.0f} → {r.tracks:.0f}</td>'
                 f'<td>{r.max_conc:.0f} vs {r.ref_max_conc:.0f}</td><td>{r.recall_manual:.3f}</td><td>{r.length_pct:+.1f}%</td>'
                 f'<td>{r.speed_abs_pct:+.1f}%</td><td>{r.speed_abs_rho:.3f}</td><td>{r.curvature_midbody_pct:+.1f}%</td>'
                 f'<td style="text-align:left">{"pass" if not fails else "fails: " + ", ".join(fails)}</td></tr>')
    h = ('<thead><tr><th>Video</th><th>Original</th><th>Compressed</th><th>Smaller</th><th>Tracks (original → compressed)</th>'
         '<th>Max concurrent</th><th>Recall of manual</th><th>Length</th><th>|Body speed|</th><th>Speed rank corr.</th><th>Curvature</th><th>Verdict</th></tr></thead>')
    return f'<div class="scroll"><table class="wide">{h}<tbody>{rows}</tbody></table></div>'
PSI = pd.read_csv(R / "codec_panel_scores_interior.csv")
T_N33 = panel_table("N33"); T_X23 = panel_table("X23"); T_N33I = panel_table("N33", PSI); T_X23I = panel_table("X23", PSI)
# control re-runs (original video through the pipeline again)
CT = pd.read_csv(R / "codec_panel_control.csv")
T_PCTRL = ('<div class="scroll"><table><thead><tr><th>Video</th><th>Tracks (production → rerun)</th><th>Skeletons</th><th>|Body speed|</th><th>Speed rank corr.</th><th>Curvature</th><th>Sign agreement</th></tr></thead><tbody>' +
           "".join(f'<tr><th scope="row">{r.regime}</th><td>{r.ref_tracks:.0f} → {r.tracks:.0f}</td><td>{r.ref_rows:,.0f} → {r.n_rows:,.0f}</td><td>{r.speed_abs_pct:+.2f}%</td><td>{r.speed_abs_rho:.3f}</td><td>{r.curvature_midbody_pct:+.2f}%</td><td>{r.speed_sign_agree:.3f}</td></tr>' for r in CT.itertuples()) +
           "</tbody></table></div>")

CSS = open("hpc/codec_test/report.css").read() + \
    "\ntable.wide{min-width:1100px;font-size:12.5px} table.wide th,table.wide td{padding:5px 7px} h3{font-size:15px;margin:10px 0 0}\n" \
    "nav{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:13px} nav a{color:var(--accent)} code{font-size:12.5px}\n" \
    ".vgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:12px} figure{margin:0} figure video{width:100%;height:auto;display:block;background:#000;border-radius:4px}\n" \
    "figcaption{font-size:12px;color:var(--ink2);padding-top:3px} .ctl{display:flex;gap:8px;margin:6px 0}\n" \
    ".ctl button{font:inherit;font-size:13px;padding:5px 12px;border:1px solid var(--rule);background:var(--surface);color:var(--ink);border-radius:6px;cursor:pointer}\n"
body = open("hpc/codec_test/report_body.html").read()
for k, v in {"{{T_ALL}}": T_ALL, "{{T_CTRL}}": T_CTRL, "{{T_E}}": T_E, "{{T_CROP}}": T_CROP, "{{T_PANEL}}": T_PANEL,
             "{{FIG1}}": img("fig1_metrics_vs_filesize.png", "Metrics against file size for three videos"),
             "{{FIG2B}}": img("fig2_worm_crops_bent.png", "Bent worm cropped from 21 versions of the video with skeletons"),
             "{{FIG2C}}": img("fig2_worm_crops_curved.png", "Curved worm cropped from 21 versions of the video with skeletons"),
             "{{FIG3}}": img("fig3_features_vs_filesize.png", "Six features against file size for three videos"),
             "{{FIG4A}}": img("fig4_collision_A.png", "Two colliding worms on the crowded plate cropped from 18 versions of the video"),
             "{{CLIPS_A}}": CLIPS_A, "{{CLIPS_C}}": CLIPS_C,
             "{{T_N33}}": T_N33, "{{T_N33I}}": T_N33I, "{{T_X23I}}": T_X23I, "{{FIG13}}": img("fig13_tierpsy256_paired_equivalence.png", "Paired test and equivalence test heatmap for the Tierpsy 256 features, original against each NVENC setting and x264 CRF 23"), "{{FIG12}}": img("fig12_tierpsy256_archive_live_sd.png", "Heatmap of the Tierpsy 256 features in units of the feature spread: original, archive x264 CRF 23 and live NVENC cq33"), "{{FIG11}}": img("fig11_tierpsy256_archive_live.png", "Heatmap of the Tierpsy 256 features: original, archive x264 CRF 23 and live NVENC cq33, with percent change and value"), "{{FIG10}}": img("fig10_tierpsy256_changes.png", "Heatmap of the percentage change of the Tierpsy 256 features for NVENC cq19 and cq28 to cq32"), "{{FIG9}}": img("fig9_missed_coiled_cq32.png", "Three coiled worms found by the original run and not by the NVENC cq32 run"), "{{FIG8}}": img("fig8_feature_changes.png", "Heatmap of the percentage change of every Tierpsy feature under each compression setting"), "{{FIG7}}": img("fig7_panel_matrix_interior.png", "Pass or fail matrix for 11 panel videos scored on interior detections only"), "{{T_X23}}": T_X23, "{{T_PCTRL}}": T_PCTRL,
             "{{FIG5}}": img("fig5_well_border_detections.png", "Detection positions in the 96-well D3 video for the production run, x264 CRF 23 and NVENC cq33"),
             "{{FIG6}}": img("fig6_panel_matrix.png", "Pass or fail matrix for 11 panel videos and 5 compression settings, and compression ratios"),
             "{{FIG4C}}": img("fig4_collision_C.png", "Two colliding worms in the sparse well cropped from 17 versions of the video")}.items():
    body = body.replace(k, v)
JS = """<script>
document.querySelectorAll('.ctl').forEach(function(c){
  var g=document.getElementById(c.dataset.grid);
  c.addEventListener('click',function(e){var a=e.target.dataset.act; if(!a) return;
    var vs=g.querySelectorAll('video');
    if(a==='play'){vs.forEach(function(v){v.currentTime=0;}); vs.forEach(function(v){var p=v.play(); if(p&&p.catch) p.catch(function(){});});}
    else vs.forEach(function(v){v.pause();});});
});
</script>"""
out = f'<!doctype html>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>Codec Benchmark Results</title>\n<style>{CSS}</style>\n{body}\n{JS}'
pathlib.Path("results/share/codec_results.html").write_text(out)
# network copy: the same report with the one-page summary (codec_summary.html) as its closing section; needs codec_summary.html next to it
FINAL = """<section id="final-summary"><h2>Summary: NVENC cq28 and cq33 on the 35 mm plates</h2>
<p>One-page summary of the two NVENC settings on the five 35 mm plates: file sizes, the eight tracking checks, mean percent change of the Tierpsy features and every feature. Also as its own page: <a href="codec_summary.html">codec_summary.html</a>; each plate against its original: <a href="codec_plates.html">codec_plates.html</a>.</p>
<iframe id="sumframe" src="codec_summary.html" title="Summary of NVENC cq28 and cq33" loading="lazy" style="width:100%;height:3400px;border:1px solid #c9c7c0;border-radius:6px;background:#fff"></iframe>
<script>(function(){var f=document.getElementById('sumframe');f.addEventListener('load',function(){try{f.style.height=(f.contentDocument.documentElement.scrollHeight+20)+'px';}catch(e){}});})();</script></section>"""
full = out.replace('<a href="#next">Next steps</a></nav>', '<a href="#next">Next steps</a><a href="#final-summary">Summary</a></nav>') + "\n" + FINAL
pathlib.Path("results/share/codec_full.html").write_text(full)
print("wrote codec_full.html", len(full) // 1024, "KB")
print("wrote", len(out) // 1024, "KB")
