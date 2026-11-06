#!/usr/bin/env python3
"""One-page summary of two NVENC settings on the five 35 mm panel videos: file sizes, accuracy criteria, mean percent change of the Tierpsy 256 features.
Settings: NVENC H.264 cq28 and cq33.
Heatmaps are HTML tables (colour computed here), so the page is small and follows the light/dark theme.
usage: make_summary_page.py  -> results/share/codec_summary.html   (needs results/tierpsy256_codec/{orig,crf23,cq28,cq33}, results/codec_panel_scores*.csv)"""
import glob, os, re, numpy as np, pandas as pd

R = "results"; TC = f"{R}/tierpsy256_codec"
CODECS = [("cq28", "v45", "N28", "NVENC cq28", "higher quality"), ("cq33", "v46", "N33", "NVENC cq33", "smallest, can run live")]
PLATES = {"P1-35D1-02": "D1", "P3-35D3-05": "D3", "P3-35D10-06": "D10", "P1-35D30-01": "D30 (a)", "P3-35D30-02": "D30 (b)"}
FAM = [("Motion mode", "motion_mode"), ("Path", "path_"), ("Relative to body", "relative_to"), ("Curvature", "curvature"), ("Angular velocity", "angular_velocity"),
       ("Speed", "speed"), ("Size and shape", ("length", "width", "area", "quirk", "major", "minor", "head_tail")), ("Posture (eigen)", "eigen")]
KEY = [("speed_10th", "Speed, 10th percentile"), ("speed_w_forward_90th", "Speed forward, 90th percentile"), ("speed_head_tip_w_forward_50th", "Head-tip speed forward, median"),
       ("length_IQR", "Length, spread (IQR)"), ("minor_axis_w_forward_90th", "Minor axis, 90th percentile"), ("quirkiness_50th", "Quirkiness, median"),
       ("curvature_midbody_abs_IQR", "Midbody curvature, spread (IQR)"), ("curvature_midbody_abs_90th", "Midbody curvature, 90th percentile"),
       ("angular_velocity_abs_IQR", "Angular velocity, spread (IQR)"), ("angular_velocity_head_tip_abs_50th", "Head-tip angular velocity, median"),
       ("motion_mode_forward_fraction", "Time moving forward"), ("motion_mode_paused_fraction", "Time paused"), ("motion_mode_forward_frequency", "Forward bouts per second")]


def read(name):
    f = glob.glob(f"{TC}/{name}/features_summary_tierpsy_256_*.csv")[0]; fn = glob.glob(f"{TC}/{name}/filenames_summary_tierpsy_256_*.csv")[0]
    sk = lambda p: [k for k, x in enumerate(open(p).read().split("\n")) if x.startswith("file_id")][0]
    F = pd.read_csv(f, skiprows=sk(f)); N = pd.read_csv(fn, skiprows=sk(fn))
    F["stem"] = F.file_id.map(dict(zip(N.file_id, N.filename.map(lambda p: os.path.basename(p).replace("_featuresN.hdf5", "")))))
    return F.drop(columns="file_id").set_index("stem").sort_index().astype(float)


def fam(c):
    c = c[2:] if c.startswith("d_") else c
    for g, k in FAM:
        if (c.startswith(k) if isinstance(k, tuple) else (k in c if g == "Relative to body" else c.startswith(k) or (g == "Motion mode" and k in c))): return g
    return "Other"


O = read("orig"); PC = {}                      # per-video percent change, per codec: (video x feature)
for key, *_ in CODECS:
    V = read(key).reindex(O.index); PC[key] = 100 * (V - O) / O.abs().replace(0, np.nan)
VAL = {k: read(k).reindex(O.index) for k, *_ in CODECS}

# ---- sizes
S0 = pd.read_csv(f"{R}/codec_panel_sizes_original.csv", header=None, names=["stem", "b"]).set_index("stem").b
SV = pd.read_csv(f"{R}/codec_panel_sizes_variants.csv", header=None, names=["stem", "variant", "b"]); SV["v"] = SV.variant.str[:3]
SZ = SV.pivot_table(index="stem", columns="v", values="b")
stems = {s: PLATES[re.match(r"(P\d-35D\d+-\d+)", s).group(1)[:-3] if False else next(k for k in PLATES if s.startswith(k))] for s in O.index}
tot0 = sum(S0[s] for s in stems)
gb = lambda b: f"{b/1e9:.2f} GB" if b >= 1e9 else (f"{b/1e6:.0f} MB" if b >= 1e8 else f"{b/1e6:.1f} MB")

# ---- criteria
SC = pd.read_csv(f"{R}/codec_panel_scores.csv"); SCI = pd.read_csv(f"{R}/codec_panel_scores_interior.csv")
CR = {"c_tracks": "tracks", "c_conc": "max concurrent", "c_dup": "duplicates", "c_rec": "recall", "c_len": "length", "c_spd": "body speed", "c_rho": "speed correlation", "c_curv": "curvature"}
panel_pass = {c: (int(SC[SC.cand == c].all_ok.sum()), int(SCI[SCI.cand == c].all_ok.sum())) for _, _, c, *_ in CODECS}


def verdict(stem, cand):
    r = SC[(SC.stem == stem) & (SC.cand == cand)].iloc[0]
    return None if r.all_ok else ", ".join(v for k, v in CR.items() if not r[k])


# ---- headline feature statistics (226 features with values; mean over videos of per-video percent change)
head = {}
for key, *_ in CODECS:
    m = PC[key].mean().dropna(); head[key] = (m.abs().median(), 100 * (m.abs() > 5).mean(), 100 * (m.abs() > 10).mean())

# ---- colours
def lerp(a, b, t): return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))
NEUT = (244, 243, 240); BLUE = (43, 108, 176); ORNG = (214, 96, 40); SEQ = (200, 108, 40)


def div_colour(x, lim):
    t = min(abs(x) / lim, 1.0); c = lerp(NEUT, BLUE if x < 0 else ORNG, t); return c


def seq_colour(x, lim):
    return lerp(NEUT, SEQ, min(x / lim, 1.0))


def cell(text, rgb, title=""):
    lum = (0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]); fg = "#fff" if lum < 140 else "#1b1b1a"
    return f'<td style="background:rgb{rgb};color:{fg}" title="{title}">{text}</td>'


# heatmap A: key features, signed percent change of the mean over the 5 videos, three codecs
rows = []
for f, lab in KEY:
    tds = ""
    for key, *_ in CODECS:
        x = PC[key][f].mean(); tds += cell(f"{x:+.1f}%", div_colour(x, 10), f"{lab}: original {O[f].mean():.4g} -> {VAL[key][f].mean():.4g}")
    rows.append(f'<tr><th scope="row">{lab}</th><td class="num">{O[f].mean():.3g}</td>{tds}</tr>')
HA = "".join(rows)

# heatmap B: per plate, median |percent change| over the features of each family
valid = [c for c in O.columns if O[c].notna().all() and all(VAL[k][c].notna().all() for k, *_ in CODECS)]
FM = {c: fam(c) for c in valid}; fams = [g for g, _ in FAM]
head_cols = "".join(f'<th colspan="{len(CODECS)}" scope="colgroup">{p}</th>' for p in dict.fromkeys(stems.values()))
sub_cols = "".join(f'<th scope="col" class="sub">{n}</th>' for _ in PLATES for n in [c[3].replace("NVENC ", "") for c in CODECS])
rowsB = ""
for g in fams + ["All features"]:
    fs = valid if g == "All features" else [c for c in valid if FM[c] == g]
    if not fs: continue
    tds = ""
    for s in O.index:
        for key, *_ in CODECS:
            x = PC[key].loc[s, fs].abs().median(); tds += cell(f"{x:.1f}", seq_colour(x, 8), f"{g}: median absolute change over {len(fs)} features")
    rowsB += f'<tr><th scope="row">{g} <span class="n">({len(fs)})</span></th>{tds}</tr>'
order_stems = list(O.index)
order_plates = [stems[s] for s in order_stems]
head_cols = "".join(f'<th colspan="{len(CODECS)}" scope="colgroup">{p}</th>' for p in order_plates)

# every feature (all 226 with a value in at least one plate): mean over plates of the per-plate percent change
allf = [c for c in O.columns if O[c].notna().any() and all(PC[k][c].notna().any() for k, *_ in CODECS)]
gord = [g for g, _ in FAM] + ["Other"]
allf.sort(key=lambda c: (gord.index(fam(c)), c[2:] if c.startswith("d_") else c))
rowsC = ""; last = None
for c in allf:
    g = fam(c)
    if g != last: rowsC += f'<tr class="grp"><th colspan="{3 + len(CODECS)}" scope="colgroup">{g}</th></tr>'; last = g
    n = int(O[c].notna().sum()); tds = "".join(cell(f"{PC[k][c].mean():+.1f}%", div_colour(PC[k][c].mean(), 10), f"original {O[c].mean():.4g} -> {VAL[k][c].mean():.4g}") for k, *_ in CODECS)
    rowsC += f'<tr><th scope="row">{c}</th><td class="num">{O[c].mean():.3g}</td><td class="num">{n}</td>{tds}</tr>'

# size table per plate
srows = ""
for s in order_stems:
    srows += f'<tr><th scope="row">{stems[s]}</th><td class="num">{gb(S0[s])}</td>' + "".join(f'<td class="num">{gb(SZ.loc[s, v])} <span class="x">{S0[s]/SZ.loc[s, v]:.0f}&times;</span></td>' for _, v, *_ in CODECS) + "</tr>"
srows += f'<tr class="tot"><th scope="row">Five plates</th><td class="num">{gb(tot0)}</td>' + "".join(
    f'<td class="num">{gb(sum(SZ.loc[s, v] for s in order_stems))} <span class="x">{tot0/sum(SZ.loc[s, v] for s in order_stems):.0f}&times;</span></td>' for _, v, *_ in CODECS) + "</tr>"

# criteria per plate
crow = ""
for s in order_stems:
    crow += f'<tr><th scope="row">{stems[s]}</th>' + "".join(
        ('<td class="ok">pass</td>' if verdict(s, c) is None else f'<td class="bad">{verdict(s, c)}</td>') for _, _, c, *_ in CODECS) + "</tr>"

cards = ""
for key, v, c, name, role in CODECS:
    tot = sum(SZ.loc[s, v] for s in order_stems); passed = sum(verdict(s, c) is None for s in order_stems)
    cards += f'''<div class="card"><div class="role">{role}</div><h3>{name}</h3>
<div class="big">{tot0/tot:.0f}&times;<span> smaller</span></div>
<dl><dt>Five plates</dt><dd>{gb(tot)} from {gb(tot0)}</dd><dt>Per 5-min video</dt><dd>{gb(tot/5)} from 4.4 GB</dd>
<dt>Plates passing all 8 checks</dt><dd>{passed} of 5</dd><dt>Panel of 11 (all / interior)</dt><dd>{panel_pass[c][0]} / {panel_pass[c][1]}</dd>
<dt>Median feature change</dt><dd>{head[key][0]:.1f}%</dd><dt>Features changed &gt; 5%</dt><dd>{head[key][1]:.0f}%</dd></dl></div>'''

html = f'''<title>Codec Summary, 35 mm Plates</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap">
<style>
:root {{ --bg:#f6f5f2; --surface:#ffffff; --fg:#1d1d1b; --muted:#60605b; --rule:#d9d7d0; --accent:#b4501f; --ok:#256b3a; --okbg:#e3f0e6; --bad:#8f2d1f; --badbg:#f6e1dc;
  --sans:"IBM Plex Sans",system-ui,-apple-system,"Segoe UI",sans-serif; --mono:"IBM Plex Mono",ui-monospace,Menlo,monospace; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --bg:#161614; --surface:#1f1f1c; --fg:#ecebe6; --muted:#a3a29b; --rule:#3a3a35; --accent:#e58a57; --ok:#8fd0a0; --okbg:#1d3324; --bad:#f0a595; --badbg:#3b211c; color-scheme:dark }} }}
:root[data-theme="dark"] {{ --bg:#161614; --surface:#1f1f1c; --fg:#ecebe6; --muted:#a3a29b; --rule:#3a3a35; --accent:#e58a57; --ok:#8fd0a0; --okbg:#1d3324; --bad:#f0a595; --badbg:#3b211c; color-scheme:dark }}
body {{ margin:0; background:var(--bg); color:var(--fg); font:15px/1.5 var(--sans); padding-block:28px 48px; padding-left:max(16px,env(safe-area-inset-left,0px)); padding-right:max(16px,env(safe-area-inset-right,0px)); }}
main {{ max-width:1040px; margin:0 auto; display:flex; flex-direction:column; gap:30px; }}
h1 {{ font-size:clamp(24px,4vw,32px); line-height:1.15; margin:0 0 8px; font-weight:600; text-wrap:balance; }}
h2 {{ font-size:13px; letter-spacing:.09em; text-transform:uppercase; color:var(--muted); margin:0 0 10px; font-weight:600; }}
h3 {{ margin:0; font-size:18px; font-weight:600; }}
p {{ margin:0 0 8px; max-width:70ch; }} .lede {{ font-size:16px; color:var(--fg); max-width:72ch; }} .note {{ color:var(--muted); font-size:13px; max-width:80ch; }}
section {{ min-width:0; }}
.cards {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(250px,1fr)); gap:14px; }}
.card {{ background:var(--surface); border:1px solid var(--rule); border-radius:6px; padding:16px 18px; min-width:0; }}
.role {{ font:500 11px var(--mono); letter-spacing:.08em; text-transform:uppercase; color:var(--accent); margin-bottom:4px; }}
.big {{ font:500 38px/1.1 var(--mono); margin:6px 0 10px; }} .big span {{ font:400 14px var(--sans); color:var(--muted); }}
dl {{ display:grid; grid-template-columns:1fr auto; gap:4px 12px; margin:0; font-size:13.5px; }} dt {{ color:var(--muted); }} dd {{ margin:0; font-family:var(--mono); text-align:right; }}
.scroll {{ overflow-x:auto; border:1px solid var(--rule); border-radius:6px; background:var(--surface); }}
table {{ border-collapse:collapse; width:100%; font-size:13px; }} th,td {{ padding:6px 10px; border-bottom:1px solid var(--rule); text-align:center; white-space:nowrap; }}
th[scope=row] {{ text-align:left; font-weight:500; }} thead th {{ font-weight:600; background:var(--surface); }} th.sub {{ font-weight:400; color:var(--muted); font-size:11.5px; padding:3px 4px; }}
.num {{ font-family:var(--mono); text-align:right; }} .x {{ color:var(--muted); font-size:11.5px; margin-left:4px; }} .tot th,.tot td {{ border-top:2px solid var(--fg); font-weight:600; }}
td.ok {{ background:var(--okbg); color:var(--ok); }} td.bad {{ background:var(--badbg); color:var(--bad); white-space:normal; font-size:12px; }}
.heat td {{ font-family:var(--mono); font-size:12px; padding:6px 4px; min-width:44px; border-bottom:1px solid var(--surface); border-right:1px solid var(--surface); }}
.heatA td {{ min-width:92px; padding:7px 10px; }} .n {{ color:var(--muted); font-weight:400; }}
.legend {{ display:flex; align-items:center; gap:8px; font-size:12px; color:var(--muted); margin-top:8px; flex-wrap:wrap; }} .bar {{ height:10px; width:200px; border-radius:2px; }}
.verdict {{ background:var(--surface); border:1px solid var(--rule); border-left:4px solid var(--accent); padding:14px 18px; border-radius:4px; }} .verdict li {{ margin:4px 0; }} ul {{ margin:6px 0 0; padding-left:20px; }}
.grp th {{ text-align:left; background:var(--bg); color:var(--muted); font:600 12px var(--sans); letter-spacing:.06em; text-transform:uppercase; position:sticky; top:0; }}
.heatA th[scope=row] {{ font:400 11.5px var(--mono); max-width:430px; overflow:hidden; text-overflow:ellipsis; }}
thead th {{ position:sticky; top:0; z-index:2; }}
</style>
<main>
<header>
<h1>Video compression for Tierpsy 2.0: NVENC cq28 and cq33 on the 35 mm plates</h1>
<p class="lede">Raw recordings are 4.4 GB per camera per 5-minute video. Each video was compressed with NVENC H.264 at two quality settings, cq28 (higher quality) and cq33 (smaller files), run through the full Tierpsy 2.0 (DeepTangle) pipeline, and compared with the original run. Five 35 mm plates: densities of 1, 3, 10 and 30 worms (two plates at 30).</p>
</header>

<section><h2>File sizes</h2>
<div class="cards">{cards}</div>
<div class="scroll" style="margin-top:14px"><table><thead><tr><th scope="col" style="text-align:left">Plate (worms)</th><th>Original</th>{"".join(f"<th>{n}</th>" for _, _, _, n, _ in CODECS)}</tr></thead><tbody>{srows}</tbody></table></div>
</section>

<section><h2>Eight tracking checks, plate by plate</h2>
<div class="scroll"><table><thead><tr><th scope="col" style="text-align:left">Plate</th>{"".join(f"<th>{n}</th>" for _, _, _, n, _ in CODECS)}</tr></thead><tbody>{crow}</tbody></table></div>
<p class="note" style="margin-top:8px">Checks, fixed before scoring: number of tracks (within +10%), maximum concurrent worms, duplicates, recall of manual annotations, length, body speed, speed rank correlation, curvature. On the wider panel of 11 videos (adding 6-, 24- and 96-well plates) no codec reaches the 10-of-11 rule; the 24-well and one 6-well video are the common misses.</p>
</section>

<section><h2>How much do the features change? Mean percent change from the original</h2>
<p>Thirteen Tierpsy features in the 256 set. Each cell is the percent change of the mean over the five plates (the Original column gives the original means).</p>
<div class="scroll"><table class="heat heatA"><thead><tr><th scope="col" style="text-align:left">Feature</th><th scope="col">Original</th>{"".join(f"<th>{n}</th>" for _, _, _, n, _ in CODECS)}</tr></thead><tbody>{HA}</tbody></table></div>
<div class="legend"><span>&minus;10%</span><div class="bar" style="background:linear-gradient(90deg,rgb{BLUE},rgb{NEUT},rgb{ORNG})"></div><span>+10%</span><span>(colour clipped at &plusmn;10%)</span></div>
</section>

<section><h2>Where on each plate? Feature families</h2>
<p>For every plate, the median absolute percent change over the features of each family, against the original run on the same plate. The count in brackets is the number of features (of 147 present in all five plates).</p>
<div class="scroll"><table class="heat"><thead><tr><th scope="col" style="text-align:left" rowspan="2">Family</th>{head_cols}</tr><tr>{sub_cols}</tr></thead><tbody>{rowsB}</tbody></table></div>
<div class="legend"><span>0%</span><div class="bar" style="background:linear-gradient(90deg,rgb{NEUT},rgb{SEQ})"></div><span>8% or more</span></div>
<p class="note" style="margin-top:8px">The original video run through the pipeline a second time changes the median feature by about 0.06%, so these changes come from compression. Percent change is unreliable for features whose original value is near zero.</p>
</section>

<section><h2>Every feature</h2>
<p>All {len(allf)} Tierpsy 256 features that have a value, grouped by family. Percent change of the mean over the plates where the feature exists (the Plates column; 147 features exist on all five). Scroll inside the table; hover a cell for the original and compressed values. Percent change is not meaningful where the original is near zero.</p>
<div class="scroll" style="max-height:640px;overflow:auto"><table class="heat heatA"><thead><tr><th scope="col" style="text-align:left">Feature</th><th scope="col">Original</th><th scope="col">Plates</th>{"".join(f"<th>{n}</th>" for _, _, _, n, _ in CODECS)}</tr></thead><tbody>{rowsC}</tbody></table></div>
</section>

<section class="verdict"><h2 style="margin-bottom:6px">Reading across</h2>
<ul>
<li><b>Size:</b> cq28 keeps about 4.5% of the data ({tot0/sum(SZ.loc[s,"v45"] for s in order_stems):.0f}&times; smaller, about {sum(SZ.loc[s,"v45"] for s in order_stems)/5/1e6:.0f} MB per 5-minute video); cq33 keeps about 0.3% ({tot0/sum(SZ.loc[s,"v46"] for s in order_stems):.0f}&times;, about {sum(SZ.loc[s,"v46"] for s in order_stems)/5/1e6:.0f} MB). cq33 files are about 14 times smaller than cq28 files.</li>
<li><b>Tracking:</b> cq28 passes all five plates. cq33 passes four; it fails curvature on D10 (&minus;3.75% against a 3% limit). On the wider panel of 11 videos cq28 passes 8 (9 without border detections) and cq33 passes 6.</li>
<li><b>Features:</b> across the 226 features both settings change the median feature by 1.8 to 1.9%; 17% of features move by more than 5% at cq28 and 26% at cq33. The largest moves are the head-tip velocities in both; cq33 differs most from cq28 in path-curvature features.</li>
<li><b>Choice:</b> cq28 when accuracy matters most and 22&times; is enough; cq33 when size matters most or the recorder must encode live (the GPU does the work). Keep the raw video until group results (for example speed by density) are checked on compressed input.</li>
</ul>
</section>
</main>'''
open(f"{R}/share/codec_summary_artifact.html", "w").write(html)                      # fragment for publishing as an Artifact (host adds the document wrapper)
local = '<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"></head><body>\n' + html + "\n</body></html>"
open(f"{R}/share/codec_summary.html", "w").write(local)                               # standalone page: open directly or serve from results/share
print("wrote", len(html) // 1024, "KB; head:", {k: tuple(round(x, 2) for x in v) for k, v in head.items()}, "panel", panel_pass)
