#!/usr/bin/env python3
"""Per-plate comparison page: for each of the five 35 mm plates, NVENC cq28 and cq33 against the original run.
Per plate: file sizes, the eight tracking checks (original reference vs each setting), feature-family heatmap, and a table of every Tierpsy 256 feature
(percent change from the original on that plate, value in brackets). Standalone HTML tables (theme-aware); no images.
usage: make_plate_page.py -> results/share/codec_plates.html   (needs results/tierpsy256_codec/{orig,cq28,cq33}, results/codec_panel_scores.csv)"""
import glob, os, re, numpy as np, pandas as pd

R = "results"; TC = f"{R}/tierpsy256_codec"
CODECS = [("cq28", "v45", "N28", "NVENC cq28"), ("cq33", "v46", "N33", "NVENC cq33")]
PLATES = {"P1-35D1-02": "D1 (1 worm)", "P3-35D3-05": "D3 (3 worms)", "P3-35D10-06": "D10 (10 worms)", "P1-35D30-01": "D30 (a) (30 worms)", "P3-35D30-02": "D30 (b) (30 worms)"}
FAM = [("Motion mode", "motion_mode"), ("Path", "path_"), ("Relative to body", "relative_to"), ("Curvature", "curvature"), ("Angular velocity", "angular_velocity"),
       ("Speed", "speed"), ("Size and shape", ("length", "width", "area", "quirk", "major", "minor", "head_tail"))]


def read(name):
    f = glob.glob(f"{TC}/{name}/features_summary_tierpsy_256_*.csv")[0]; fn = glob.glob(f"{TC}/{name}/filenames_summary_tierpsy_256_*.csv")[0]
    sk = lambda p: [k for k, x in enumerate(open(p).read().split("\n")) if x.startswith("file_id")][0]
    F = pd.read_csv(f, skiprows=sk(f)); N = pd.read_csv(fn, skiprows=sk(fn))
    F["stem"] = F.file_id.map(dict(zip(N.file_id, N.filename.map(lambda p: os.path.basename(p).replace("_featuresN.hdf5", "")))))
    return F.drop(columns="file_id").set_index("stem").sort_index().astype(float)


def fam(c):
    c = c[2:] if c.startswith("d_") else c
    for g, k in FAM:
        if g == "Relative to body":
            if k in c: return g
        elif g == "Motion mode":
            if k in c: return g
        elif (c.startswith(k) if isinstance(k, tuple) else c.startswith(k)): return g
    return "Other"


O = read("orig"); VAL = {k: read(k).reindex(O.index) for k, *_ in CODECS}
PC = {k: 100 * (VAL[k] - O) / O.abs().replace(0, np.nan) for k in VAL}
S0 = pd.read_csv(f"{R}/codec_panel_sizes_original.csv", header=None, names=["stem", "b"]).set_index("stem").b
SV = pd.read_csv(f"{R}/codec_panel_sizes_variants.csv", header=None, names=["stem", "variant", "b"]); SV["v"] = SV.variant.str[:3]
SZ = SV.pivot_table(index="stem", columns="v", values="b")
SC = pd.read_csv(f"{R}/codec_panel_scores.csv")
gb = lambda b: f"{b/1e9:.2f} GB" if b >= 1e9 else (f"{b/1e6:.0f} MB" if b >= 1e8 else f"{b/1e6:.1f} MB")
NEUT = (244, 243, 240); BLUE = (43, 108, 176); ORNG = (214, 96, 40); SEQ = (200, 108, 40)
lerp = lambda a, b, t: tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))
div = lambda x, lim: lerp(NEUT, BLUE if x < 0 else ORNG, min(abs(x) / lim, 1.0))
seq = lambda x, lim: lerp(NEUT, SEQ, min(x / lim, 1.0))


def cell(text, rgb, title=""):
    fg = "#fff" if (0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]) < 140 else "#1b1b1a"
    return f'<td style="background:rgb{rgb};color:{fg}" title="{title}">{text}</td>'


def num(x, f="{:.4g}"):
    return "–" if not np.isfinite(x) else f.format(x)


sections, nav = "", ""
for stem in sorted(O.index, key=lambda s: list(PLATES).index(next(k for k in PLATES if s.startswith(k)))):
    key = next(k for k in PLATES if stem.startswith(k)); lab = PLATES[key]; nav += f'<a href="#{key}">{lab.split(" (")[0] + (" (a)" if "(a)" in lab else " (b)" if "(b)" in lab else "")}</a>'
    v = {c: SC[(SC.stem == stem) & (SC.cand == c)].iloc[0] for _, _, c, _ in CODECS}
    # checks
    def chk(label, limit, fmt):
        row = f'<tr><th scope="row">{label}</th><td class="lim">{limit}</td>'
        for _, _, c, _ in CODECS: r = v[c]; row += fmt(r)
        return row + "</tr>"
    ok = lambda b: "ok" if b else "bad"
    rows = ""
    rows += chk("Tracks", "&le; +10% of original", lambda r: f'<td class="{ok(r.c_tracks)}">{int(r.tracks)} <span class="x">(original {int(r.ref_tracks)})</span></td>')
    rows += chk("Max concurrent worms", "&plusmn;1", lambda r: f'<td class="{ok(r.c_conc)}">{int(r.max_conc)} <span class="x">(original {int(r.ref_max_conc)})</span></td>')
    rows += chk("Duplicates", "&le; 2%", lambda r: f'<td class="{ok(r.c_dup)}">{100*r.dup_rate:.1f}%</td>')
    rows += chk("Recall of manual annotations", "&ge; original &minus; 1 pt", lambda r: f'<td class="{ok(r.c_rec)}">{100*r.recall_manual:.1f}% <span class="x">(original {100*r.ref_recall_manual:.1f}%)</span></td>')
    rows += chk("Length", "within 1%", lambda r: f'<td class="{ok(r.c_len)}">{r.length_pct:+.2f}%</td>')
    rows += chk("Body speed (median |speed|)", "within 2%", lambda r: f'<td class="{ok(r.c_spd)}">{r.speed_abs_pct:+.2f}%</td>')
    rows += chk("Speed rank correlation", "&ge; 0.95", lambda r: f'<td class="{ok(r.c_rho)}">{r.speed_abs_rho:.3f}</td>')
    rows += chk("Curvature (midbody)", "within 3%", lambda r: f'<td class="{ok(r.c_curv)}">{r.curvature_midbody_pct:+.2f}%</td>')
    sizes = "".join(f'<div class="kv"><span>{n}</span><b>{gb(SZ.loc[stem, vv])}</b><span class="x">{S0[stem]/SZ.loc[stem, vv]:.0f}&times; smaller</span></div>' for _, vv, _, n in CODECS)
    passed = "".join(f'<span class="pill {"ok" if v[c].all_ok else "bad"}">{n}: {"passes all 8" if v[c].all_ok else "misses " + ", ".join(k for k, t in [("tracks","c_tracks"),("concurrent","c_conc"),("duplicates","c_dup"),("recall","c_rec"),("length","c_len"),("speed","c_spd"),("speed correlation","c_rho"),("curvature","c_curv")] if not v[c][t])}</span>' for _, _, c, n in CODECS)
    feats = [c for c in O.columns if np.isfinite(O.loc[stem, c]) and all(np.isfinite(VAL[k].loc[stem, c]) for k, *_ in CODECS)]
    # family heatmap
    famrows = ""
    for g in [g for g, _ in FAM] + ["Other", "All features"]:
        fs = feats if g == "All features" else [c for c in feats if fam(c) == g]
        if not fs: continue
        famrows += f'<tr><th scope="row">{g} <span class="n">({len(fs)})</span></th>' + "".join(
            cell(f"{PC[k].loc[stem, fs].abs().median():.1f}%", seq(PC[k].loc[stem, fs].abs().median(), 8), f"median absolute change over {len(fs)} features") for k, *_ in CODECS) + "</tr>"
    order = sorted(feats, key=lambda c: ([g for g, _ in FAM].index(fam(c)) if fam(c) != "Other" else 99, c[2:] if c.startswith("d_") else c))
    frows, last = "", None
    for c in order:
        g = fam(c)
        if g != last: frows += f'<tr class="grp"><th colspan="4" scope="colgroup">{g}</th></tr>'; last = g
        tds = "".join(cell(f"{PC[k].loc[stem, c]:+.1f}% <span class='b'>({num(VAL[k].loc[stem, c], '{:.3g}')})</span>", div(PC[k].loc[stem, c], 10)) if np.isfinite(PC[k].loc[stem, c]) else
                      f'<td class="na">original is 0 ({num(VAL[k].loc[stem, c], "{:.3g}")})</td>' for k, *_ in CODECS)
        frows += f'<tr><th scope="row">{c}</th><td class="num">{O.loc[stem, c]:.3g}</td>{tds}</tr>'
    sections += f'''<section id="{key}"><h2>{lab}</h2>
<p class="meta">{stem} &middot; original {gb(S0[stem])}</p>
<div class="sizes">{sizes}</div><div class="pills">{passed}</div>
<div class="two"><div><h3>Tracking checks</h3><div class="scroll"><table><thead><tr><th scope="col" style="text-align:left">Check</th><th>Limit</th>{"".join(f"<th>{n}</th>" for _, _, _, n in CODECS)}</tr></thead><tbody>{rows}</tbody></table></div></div>
<div><h3>Feature families</h3><div class="scroll"><table class="heat"><thead><tr><th scope="col" style="text-align:left">Median absolute change (features)</th>{"".join(f"<th>{n}</th>" for _, _, _, n in CODECS)}</tr></thead><tbody>{famrows}</tbody></table></div></div></div>
<h3>Every feature on this plate ({len(feats)})</h3>
<div class="scroll tall"><table class="heat heatA"><thead><tr><th scope="col" style="text-align:left">Feature</th><th>Original</th>{"".join(f"<th>{n}</th>" for _, _, _, n in CODECS)}</tr></thead><tbody>{frows}</tbody></table></div>
</section>'''

html = f'''<title>Codec Comparison, Each 35 mm Plate</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap">
<style>
:root {{ --bg:#f6f5f2; --surface:#ffffff; --fg:#1d1d1b; --muted:#60605b; --rule:#d9d7d0; --accent:#b4501f; --ok:#256b3a; --okbg:#e3f0e6; --bad:#8f2d1f; --badbg:#f6e1dc;
  --sans:"IBM Plex Sans",system-ui,-apple-system,"Segoe UI",sans-serif; --mono:"IBM Plex Mono",ui-monospace,Menlo,monospace; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --bg:#161614; --surface:#1f1f1c; --fg:#ecebe6; --muted:#a3a29b; --rule:#3a3a35; --accent:#e58a57; --ok:#8fd0a0; --okbg:#1d3324; --bad:#f0a595; --badbg:#3b211c; color-scheme:dark }} }}
:root[data-theme="dark"] {{ --bg:#161614; --surface:#1f1f1c; --fg:#ecebe6; --muted:#a3a29b; --rule:#3a3a35; --accent:#e58a57; --ok:#8fd0a0; --okbg:#1d3324; --bad:#f0a595; --badbg:#3b211c; color-scheme:dark }}
body {{ margin:0; background:var(--bg); color:var(--fg); font:15px/1.5 var(--sans); padding-block:28px 56px; padding-left:max(16px,env(safe-area-inset-left,0px)); padding-right:max(16px,env(safe-area-inset-right,0px)); }}
main {{ max-width:1100px; margin:0 auto; display:flex; flex-direction:column; gap:40px; }}
h1 {{ font-size:clamp(24px,4vw,32px); line-height:1.15; margin:0 0 8px; font-weight:600; text-wrap:balance; }}
h2 {{ font-size:22px; margin:0 0 2px; font-weight:600; }} h3 {{ font-size:13px; letter-spacing:.08em; text-transform:uppercase; color:var(--muted); margin:18px 0 8px; font-weight:600; }}
p {{ margin:0 0 8px; max-width:72ch; }} .meta {{ color:var(--muted); font:12.5px var(--mono); margin-bottom:12px; }} .note {{ color:var(--muted); font-size:13px; }}
nav {{ display:flex; gap:8px; flex-wrap:wrap; position:sticky; top:0; background:var(--bg); padding:8px 0; z-index:5; border-bottom:1px solid var(--rule); }}
nav a {{ color:var(--fg); text-decoration:none; border:1px solid var(--rule); background:var(--surface); padding:4px 12px; border-radius:14px; font-size:13px; }} nav a:hover,nav a:focus-visible {{ border-color:var(--accent); color:var(--accent); }}
section {{ min-width:0; scroll-margin-top:60px; }}
.sizes {{ display:flex; flex-wrap:wrap; gap:10px; margin-bottom:10px; }}
.kv {{ background:var(--surface); border:1px solid var(--rule); border-radius:6px; padding:8px 14px; display:flex; gap:10px; align-items:baseline; flex-wrap:wrap; }} .kv b {{ font:500 17px var(--mono); }} .kv span {{ color:var(--muted); font-size:13px; }}
.pills {{ display:flex; flex-wrap:wrap; gap:8px; margin-bottom:6px; }} .pill {{ font-size:13px; padding:3px 12px; border-radius:12px; }} .pill.ok {{ background:var(--okbg); color:var(--ok); }} .pill.bad {{ background:var(--badbg); color:var(--bad); }}
.two {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(340px,1fr)); gap:18px; align-items:start; }} .two > div {{ min-width:0; }}
.scroll {{ overflow-x:auto; border:1px solid var(--rule); border-radius:6px; background:var(--surface); }} .tall {{ max-height:620px; overflow:auto; }}
table {{ border-collapse:collapse; width:100%; font-size:13px; }} th,td {{ padding:6px 10px; border-bottom:1px solid var(--rule); text-align:center; white-space:nowrap; }}
th[scope=row] {{ text-align:left; font-weight:500; }} thead th {{ font-weight:600; background:var(--surface); position:sticky; top:0; z-index:2; }}
.lim {{ color:var(--muted); font-size:12px; }} .x {{ color:var(--muted); font-size:11.5px; margin-left:3px; }} .n {{ color:var(--muted); font-weight:400; }} .num {{ font-family:var(--mono); text-align:right; }}
td.ok {{ background:var(--okbg); color:var(--ok); }} td.bad {{ background:var(--badbg); color:var(--bad); }} td.na {{ color:var(--muted); font-size:11.5px; }}
.heat td {{ font-family:var(--mono); font-size:12px; padding:6px 10px; border-bottom:1px solid var(--surface); border-right:1px solid var(--surface); min-width:92px; }} .b {{ opacity:.8; font-size:11px; }}
.heatA th[scope=row] {{ font:400 11.5px var(--mono); max-width:430px; overflow:hidden; text-overflow:ellipsis; }}
.grp th {{ text-align:left; background:var(--bg); color:var(--muted); font:600 12px var(--sans); letter-spacing:.06em; text-transform:uppercase; position:sticky; top:30px; }}
.legend {{ display:flex; align-items:center; gap:8px; font-size:12px; color:var(--muted); flex-wrap:wrap; }} .bar {{ height:10px; width:200px; border-radius:2px; }}
</style>
<main>
<header>
<h1>Each 35 mm plate against its original: NVENC cq28 and cq33</h1>
<p>Five 35 mm plates (1, 3, 10 and 30 worms; two plates at 30). For each plate: file sizes, the eight tracking checks against the original run, the feature families, and every Tierpsy 256 feature that has a value on that plate. Cells give the percent change from the original on that plate with the compressed value in brackets; hover for the original. Colour is &minus;10% (blue) to +10% (orange); the family heatmap is 0% to 8% or more of absolute change.</p>
<p class="note">Percent change is unreliable where the original value is near zero. A plate with few worms (D1 has a single track) has fewer features with values.</p>
</header>
<nav>{nav}</nav>
{sections}
</main>'''
open(f"{R}/share/codec_plates_artifact.html", "w").write(html)
open(f"{R}/share/codec_plates.html", "w").write('<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"></head><body>\n' + html + "\n</body></html>")
print("wrote", len(html) // 1024, "KB")
