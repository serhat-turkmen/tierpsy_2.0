#!/usr/bin/env python3
"""Self-contained HTML record of the optimised fat-aging analysis (env `tierpsy`):  python build_optimized_report.py
-> optimized_report.html. Numbers are read from the result files at build time (group stats, domains, catch-up, cleanup
comparison), so re-running after more days are processed keeps the page current. Figures are embedded as base64."""
import base64, glob, os, re
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); FIG = f"{HERE}/figures"
days = sorted(int(re.search(r"d(\d+)_group_stats\.csv", p).group(1)) for p in glob.glob(f"{HERE}/d0*_group_stats.csv"))
ndays = sorted(int(re.search(r"d(\d+)_group_stats_norm\.csv", p).group(1)) for p in glob.glob(f"{HERE}/d0*_group_stats_norm.csv"))


PUB = os.environ.get("PUBLISH_DIR")      # publish mode: images as separate files, page without document wrapper
def img(name, alt, w=None):
    p = f"{FIG}/{name}"
    if PUB and os.path.exists(p):
        from PIL import Image
        im = Image.open(p)
        if im.width > 1800: im = im.resize((1800, round(im.height * 1800 / im.width)), Image.LANCZOS)
        os.makedirs(f"{PUB}/img", exist_ok=True); fn = os.path.splitext(name)[0] + ".jpg"; im.convert("RGB").save(f"{PUB}/img/{fn}", "JPEG", quality=85)
        return f'<figure class="plate"><img alt="{alt}" src="img/{fn}" loading="lazy"></figure>'
    if not os.path.exists(p): return f"<p class=miss>figure not yet made: <code>{name}</code></p>"
    from PIL import Image; import io
    im = Image.open(p)
    if im.width > 1800: im = im.resize((1800, round(im.height * 1800 / im.width)), Image.LANCZOS)   # embedded copy; full-res files stay in figures/
    buf = io.BytesIO(); im.convert("RGB").save(buf, "JPEG", quality=88); b = base64.b64encode(buf.getvalue()).decode()
    return f'<figure class="plate"{f" style=max-width:{w}px" if w else ""}><img alt="{alt}" src="data:image/jpeg;base64,{b}"></figure>'


def table(df, idx=True):
    df = df.reset_index() if idx else df
    h = "<div class=scroll><table><thead><tr>" + "".join(f"<th>{c}</th>" for c in df.columns) + "</tr></thead><tbody>"
    for _, r in df.iterrows():
        h += "<tr>" + "".join((f"<th scope=row>{v}</th>" if i == 0 else f"<td>{v}</td>") for i, v in enumerate(r)) + "</tr>"
    return h + "</tbody></table></div>"


def nsig(tag=""):
    rows = []
    for a in (ndays if tag else days):
        S = pd.read_csv(f"{HERE}/d{a:02d}_group_stats{tag}.csv", index_col=0)
        rows.append({"Day": f"D{a:02d}", "features": len(S), "FAT-1 vs N2": int((S["q_FAT-1"] < 0.05).sum()),
                     "FAT-4 vs N2": int((S["q_FAT-4"] < 0.05).sum()), "any strain effect": int((S.q_strain < 0.05).sum())})
    return pd.DataFrame(rows).set_index("Day")


def key_table(tag=""):
    KEY = {"motion_mode_paused_fraction": "paused fraction", "motion_mode_forward_fraction": "forward fraction",
           "speed_w_forward_90th": "forward speed, 90th pct", "speed_head_tip_w_forward_50th": "head-tip forward speed, 50th pct",
           "angular_velocity_head_tip_abs_50th": "head angular velocity", "curvature_head_w_forward_abs_50th": "head curvature (forward)"}
    rows = []
    for a in (ndays if tag else days):
        S = pd.read_csv(f"{HERE}/d{a:02d}_group_stats{tag}.csv", index_col=0)
        for k, lab in KEY.items():
            if k in S.index:
                f = lambda s: f"{S.loc[k, f'dz_{s}']:+.2f}{'*' if S.loc[k, f'q_{s}'] < 0.05 else ''}"
                rows.append({"feature": lab, "day": f"D{a:02d}", "FAT-1 − N2 (z)": f("FAT-1"), "FAT-4 − N2 (z)": f("FAT-4")})
    return pd.DataFrame(rows).pivot(index="feature", columns="day")


def domain_table(tag=""):
    p = f"{HERE}/domains_by_age{tag}.csv"
    if not os.path.exists(p): return "<p class=miss>not yet computed</p>"
    R = pd.read_csv(p); R["cell"] = R.apply(lambda r: f"{r['size']:.2f}{'*' if r.q < 0.05 else ''}", axis=1)
    return table(R.pivot_table(index=["strain", "domain"], columns="day", values="cell", aggfunc="first").rename(columns=lambda c: f"D{c:02d}"))


def catch_counts(tag=""):
    rows = []
    for s in ("FAT-4", "FAT-1"):
        p = f"{HERE}/catchup_{s}{tag}.csv"
        if os.path.exists(p): rows.append(pd.read_csv(p).category.value_counts().rename(s))
    return table(pd.concat(rows, axis=1).fillna(0).astype(int)) if rows else ""


oldnew = pd.read_csv(f"{HERE}/strain_by_day_old_vs_new.csv") if os.path.exists(f"{HERE}/strain_by_day_old_vs_new.csv") else None
if oldnew is not None:
    on = oldnew.groupby(["age", "strain", "stage"])[["speed_um_s", "frac_moving", "length_um", "tracks_kept"]].mean().unstack("stage")
    on = pd.DataFrame({f"{c}": [f"{a:.2f} → {b:.2f}" for a, b in zip(on[(c, 'original')], on[(c, 'optimized')])] for c in
                       ["speed_um_s", "frac_moving", "length_um", "tracks_kept"]}, index=[f"D{a:02d} {s}" for a, s in on.index])
    on.columns = ["speed (µm/s)", "fraction moving", "length (µm)", "tracks ≥10 s"]; on.index.name = "day, strain"

settings = pd.DataFrame({"Day": ["D01", "D02", "D03 / D04+"], "scale_factor": ["1.10", "0.90", "0.80 / 970 ÷ plate median length (µm)"],
                         "background removal": ["off", "off", "off"], "median adult length": ["840 µm", "1142 µm", "1184–1267 µm"],
                         "how chosen": ["clip sweep 0.90–1.20 + by eye (1.10 best; 1.20 breaks tracks; 1.15 more false detections)",
                                        "clip sweep 0.90–1.10; full videos vs old 0.85: +0.2–2.2 worms/frame",
                                        "clip sweep 0.72–0.85; full D03 vs old 0.72: 30.7 → 32.1 worms/frame; growth plateaus after D02"]}).set_index("Day")

CSS = """:root{--bg:#f7f7f5;--surface:#fff;--ink:#16161a;--ink2:#55555c;--rule:#dcdcd6;--accent:#2a78d6;--warn:#fbeee4;--ok:#e6f3ec}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#141416;--surface:#1c1c20;--ink:#ececee;--ink2:#a4a4ac;--rule:#33333a;--accent:#5b9bec;--warn:#3a2a1c;--ok:#1d3326;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#141416;--surface:#1c1c20;--ink:#ececee;--ink2:#a4a4ac;--rule:#33333a;--accent:#5b9bec;--warn:#3a2a1c;--ok:#1d3326;color-scheme:dark}
body{background:var(--bg);color:var(--ink);font:15px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif;margin:0;padding-block:28px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
main{max-width:1180px;margin:0 auto;display:flex;flex-direction:column;gap:30px}
h1{font-size:26px;margin:0 0 6px} h2{font-size:19px;margin:0 0 4px} h3{font-size:15px;margin:12px 0 0} p{margin:0;max-width:80ch;color:var(--ink2)} .lede{color:var(--ink);font-size:16px}
ul{margin:0;padding-left:1.2em;display:flex;flex-direction:column;gap:6px;max-width:86ch} li b{color:var(--ink)}
section{display:flex;flex-direction:column;gap:10px;min-width:0} .plate{background:#fff;border:1px solid var(--rule);border-radius:6px;padding:8px;margin:0}
.plate img{display:block;width:100%;height:auto} .two{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:12px}
.scroll{overflow-x:auto} table{border-collapse:collapse;font-variant-numeric:tabular-nums;width:100%;min-width:420px}
th,td{padding:6px 10px;border-bottom:1px solid var(--rule);text-align:right;font-weight:400} th[scope=row],thead th:first-child{text-align:left}
thead th{font-size:12px;letter-spacing:.03em;color:var(--ink2)} .warn{background:var(--warn);padding:10px 14px;border-radius:6px;max-width:86ch}
.ok{background:var(--ok);padding:10px 14px;border-radius:6px;max-width:86ch} .miss{font-style:italic}
nav{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:13px} nav a{color:var(--accent)} code{font-size:12.5px}
@media (max-width:600px){body{padding-block:20px}.two{grid-template-columns:1fr}}"""

S = []
S.append(f"""<header><h1>Fat-aging, optimised DT_C analysis</h1>
<p class=lede>N2, FAT-1 and FAT-4 across age, re-analysed with per-age scale factors, background removal off and a junk-only
track cleanup. This page records what was changed, why, and what the D{days[0]:02d}–D{days[-1]:02d} results show, with and
without body-size normalisation. Built {pd.Timestamp.today():%Y-%m-%d %H:%M}; days with group statistics: {", ".join(f"D{a:02d}" for a in days)}.</p></header>
<nav><a href=#highlights>Highlights</a><a href=#decline>Decline rates</a><a href=#allfeat>All features</a><a href=#lipids>Lipid logic</a><a href=#traj>Strain trajectories</a><a href=#survival>Dead & live worms</a><a href=#why>Why re-analyse</a><a href=#settings>Settings per day</a><a href=#sizerule>Scale follows body size</a><a href=#cleanup>Cleanup</a><a href=#oldnew>Original vs optimised</a>
<a href=#design>Design & statistics</a><a href=#perday>Per-day heatmaps</a><a href=#volcano>Volcano & PCA</a><a href=#domains>Domains over age</a>
<a href=#catchup>Catch-up</a><a href=#norm>Size normalisation</a><a href=#path>Path features</a><a href=#eggs>Eggs</a><a href=#next>Status & next</a></nav>""")

def zq(day, feat, strain, tag="_norm"):
    p = f"{HERE}/d{day:02d}_group_stats{tag}.csv"
    if not os.path.exists(p): return None
    S_ = pd.read_csv(p, index_col=0)
    return (S_.loc[feat, f"dz_{strain}"], S_.loc[feat, f"q_{strain}"]) if feat in S_.index else None
def series(feat, strain, tag="_norm"):
    out = []
    for a in (ndays if tag else days):
        v = zq(a, feat, strain, tag)
        if v: out.append(f"D{a:02d} {v[0]:+.1f}{'*' if v[1] < 0.05 else ''}")
    return ", ".join(out)
dom = pd.read_csv(f"{HERE}/domains_by_age_norm.csv") if os.path.exists(f"{HERE}/domains_by_age_norm.csv") else None
def domain_change(strain):
    if dom is None: return ""
    d = dom[dom.strain == strain].sort_values("day")
    return "; ".join(f"{k} " + " → ".join(f"{v:.2f}" for v in g["size"]) for k, g in d.groupby("domain", sort=False))
S.append(f"""<section id=highlights><h2>Highlights so far</h2>
<p>Effects are strain − N2 in z units (SD of that day's plates), size-normalised features, * = q &lt; 0.05. D04 uses the size rule (N2 0.70, FAT-1 0.75, FAT-4 0.80; see <a href=#sizerule>size rule</a>).</p><ul>
<li><b>FAT-4 is slower even per body length.</b> Forward speed (90th pct, body lengths/s): {series("speed_w_forward_90th", "FAT-4")}. Not explained by its smaller size.</li>
<li><b>FAT-4 pauses more from the start, and pauses more often from D02.</b> Paused fraction: {series("motion_mode_paused_fraction", "FAT-4")}; pause frequency: {series("motion_mode_paused_frequency", "FAT-4")} — longer pauses at D01, then also more frequent ones.</li>
<li><b>FAT-4's gap to N2 is not closing steadily.</b> Mean gap size per domain, D{days[0]:02d} → D{days[-1]:02d}: {domain_change("FAT-4")}. It narrowed from D01 to D03, then widened again at D04 — and D04 is now tracked with the size rule, so that is not the N2 fragmentation artefact. Whether D03 or D04 is the outlier should become clear with D06–D09.</li>
<li><b>Some FAT-4 differences are body size.</b> Head curvature (rad/µm) is higher in FAT-4 on raw features at D04 (+1.9 z, q = 0.03) but not after size normalisation (+0.1): a shorter worm bends the same shape at a higher curvature per µm.</li>
<li><b>FAT-1 is close to N2, with a transient speed advantage.</b> Forward speed: {series("speed_w_forward_90th", "FAT-1")}. About half of FAT-1's D01 differences disappeared after size normalisation (D01: 76 → 42 significant features); at D04, with N2 tracked properly, FAT-1 differs from N2 in only 1 normalised feature (52 with the fragmented N2 run).</li>
<li><b>Method findings that change counts a lot:</b> background removal erased still worms (FAT-4 D01 went from 11–13 to ≈30 worms/frame), and the scale factor must follow body size — with sizes diverging between strains from D04, per plate rather than per day.</li>
</ul></section>""")

comp = pd.DataFrame({"fatty acid": ["LA 18:2 n-6", "ALA 18:3 n-3", "DGLA 20:3 n-6", "ARA 20:4 n-6", "ETA 20:4 n-3", "EPA 20:5 n-3"],
                     "N2": ["~5–8%", "~1–2%", "~1–3%", "~2–5%", "~1–3%", "~10–20% (main C20 PUFA)"],
                     "fat-1 (ω-3 desaturase)": ["higher", "absent", "higher", "strongly increased", "absent", "absent"],
                     "fat-4 (Δ5 desaturase)": ["≈ N2", "≈ N2", "strongly increased", "absent", "strongly increased", "absent"]}).set_index("fatty acid")
lz = pd.read_csv(f"{HERE}/lipid_logic.csv", index_col=0) if os.path.exists(f"{HERE}/lipid_logic.csv") else None
S.append(f"""<section id=lipids><h2>Lipid logic: reading behaviour through the fatty-acid defects</h2>
<p>FAT-1 converts n-6 to n-3 fatty acids; FAT-4 is the Δ5 desaturase that makes ARA (n-6) and EPA (n-3). So fat-1 lacks all n-3 PUFAs
(no EPA) and accumulates n-6 (more ARA); fat-4 lacks both ARA and EPA and accumulates their precursors DGLA and ETA. Behaviours changed in
<b>both</b> mutants the same way are consistent with <b>EPA / n-3 loss</b>; changed only in <b>fat-4</b> with <b>ARA (or Δ5-product) loss</b>;
changed in <b>opposite</b> directions with an <b>ARA dose</b> (fat-4 none &lt; N2 &lt; fat-1 more).</p>
<h3>Approximate fatty-acid composition (% of total fatty acids)</h3>
{table(comp)}
<p class=miss>From the literature (Watts &amp; Browse 2002, PNAS; Kahn-Kirby et al. 2004, Cell), OP50 at 20 °C; approximate and to be checked against those papers — not measured on these worms. GC-MS on the same strains and days would give measured composition per age.</p>
{img("story.png", "story")}
<p>Panel c day by day: the difference from N2 on each recorded day (filled = significant that day; dashed = the mean shown as the bar in panel c).</p>
{img("story_c_by_day.png", "story panel c by day")}
<p>One-graph summary: every feature as a point (x = fat-1 − N2, y = fat-4 − N2, size-normalised, mean over days); the 11 key behaviours labelled with their Tierpsy parameter; inset = early (D1–D3) → late (D6–D9) shift.</p>
{img("lipid_logic.png", "lipid logic")}
{f"<p>Zones over all {len(lz)} features: " + ", ".join(f"{k}: {v}" for k, v in lz.zone.value_counts().items()) + ".</p>" if lz is not None else ""}
<div class=warn>These are hypotheses from two mutants: each changes several fatty acids, and fat-4 accumulates DGLA and ETA. The test is dietary rescue — e.g. if ARA restores fat-4 speed and head turning but EPA does not, and EPA restores pausing and body bend in both mutants.</div></section>""")

S.append(f"""<section id=traj><h2>Strain trajectories (optimised analysis)</h2>
<p>Each dot is one plate (per-worm medians over tracks ≥10 s, then the median over worms); lines are strain means. Speed is shown in µm/s and per body length.</p>
{img("strain_by_day_optimized.png", "strain trajectories")}
<h3>Worm-level distributions</h3>
<p>Box = all worms of a strain on that day, pooled over its 3 plates (per-worm values; tracks ≥10 s, length 700–3000 µm); whiskers 1.5 IQR; open markers = the 3 plate medians. Size-dependent measures are per body length (×L or /L). Pause and reversal rates are starts per minute of tracking, from DT_C's motion mode.</p>
{img("boxes_by_day.png", "worm-level boxes")}</section>""")

mc = pd.read_csv(f"{HERE}/manual_vs_video_counts.csv") if os.path.exists(f"{HERE}/manual_vs_video_counts.csv") else None
S.append(f"""<section id=survival><h2>Dead and live worms</h2>
<p>Protocol: eggs plated 7 Oct (D00); D01 = 10 Oct = first day of adulthood (70–72 h after plating); same worms followed, no FUDR,
transferred to new plates at D02 (11 Oct) and D05 (14 Oct, not recorded), dead worms left behind. Live adults per plate = the 95th
percentile of adult worms visible together (dead and off-plate tracks removed). Dead worms = immobile at one site for ≥ half the video
(numbered 9000+ in the review files).</p>
{img("dead_live_by_day.png", "dead and live worms")}
<h3>Hand counts vs video at the plate change (D02)</h3>
{table(mc.round(1), idx=False) if mc is not None else ""}</section>""")

dr = pd.read_csv(f"{HERE}/decline_rates.csv") if os.path.exists(f"{HERE}/decline_rates.csv") else None
if dr is not None:
    t_ = dr[~dr.without_D07].assign(rate=lambda d: d.slope_pct_per_day.map("{:+.1f}".format) + " ± " + d.ci95.map("{:.1f}".format))
    t_ = t_.pivot(index="behaviour", columns="strain", values="rate")[["N2", "FAT-1", "FAT-4"]]
    qmin = dr[dr.strain != "N2"].q_vs_N2.min()
S.append(f"""<section id=decline><h2>Rate of behavioural decline (D3–D9)</h2>
<p>Each behaviour as a percentage of the strain's own D3 value, so strains that start at different levels can be compared by how fast they change. Rates come from a model of value ~ strain × age + camera on the plates of D3–D9 (D1–D2 are still growth, with their own settings). A star would mark a strain whose rate differs from N2; the smallest q-value was {qmin:.2f}, so no rate differs significantly, with or without D7.</p>
{img("decline.png", "decline rates")}
<h3>Change per day, % of own D3 value (95% CI)</h3>{table(t_) if dr is not None else ""}
<p>All three strains decline at similar rates over D3–D9: speed, forward movement and head turning fall and pausing and dwelling rise in each. FAT-4 stays slower and more paused throughout, so its differences are present from early adulthood rather than appearing with age. With three plates per strain, only large differences in rate would be detectable; the activity score hints at a faster decline in FAT-1 (p = 0.07), which more plates or days would settle.</p></section>""")

afd = pd.read_csv(f"{HERE}/all_features_decline.csv", index_col=0) if os.path.exists(f"{HERE}/all_features_decline.csv") else None
S.append(f"""<section id=allfeat><h2>All 225 features: daily differences and decline</h2>
<p>Every size-normalised feature, per day: log2 fold change of the strain mean against N2 (features that can be zero or negative, such as signed velocities, show the standardised difference instead, marked z). Stars are the daily test (q &lt; 0.05). The right-hand block is each strain's decline slope over D3–D9 in pooled-SD units per day; a star marks a slope that differs from N2 (strain × age interaction, corrected over all features){f": FAT-1 {int((afd['q_FAT-1'] < 0.05).sum())} features, FAT-4 {int((afd['q_FAT-4'] < 0.05).sum())} features" if afd is not None else ""}.</p>
{img("fc_heatmap_by_day.png", "fold change by day")}
<p>Smooth line graphs for every feature are in <code>fat_aging/figures/all_features_lines.pdf</code> (12 pages, grouped by family); the first page:</p>
{img("all_features_lines_p1.png", "all features page 1")}</section>""")

S.append("""<section id=why><h2>Why re-analyse</h2><ul>
<li><b>Fragmentation was not the crop or codec.</b> The same D03 clip, cropped vs raw (Cheaha A100): 179 vs 190 track IDs, 93% of detections matched at 0.61 px.</li>
<li><b>The scale factor has to follow worm size.</b> DT_C expects worms of a certain size in pixels; the young D01 worms (≈840 µm) need upscaling, adults (≈1.2 mm) downscaling. A wrong scale misses small worms or splits and duplicates large ones.</li>
<li><b>Background removal erased still worms.</b> With <code>remove_background: true</code>, DT_C subtracts the video's mean image and masks pixels within 6 grey levels of it (<code>tierpsynn/analysis/detect_track_process.py:112-113</code>), so a worm that does not move becomes part of the background. Turning it off found the missed worms: FAT-1 D01 TM clip 31.0 → 36.4 worms/frame, matching Serhat's count of ≈36.</li>
</ul></section>""")

S.append(f"""<section id=settings><h2>Settings per day</h2>
<p>Chosen with 1000-frame clip sweeps on Cheaha, then checked on full videos (clips over-predicted fragmentation: background-off fragments build up over 5 min) and by eye in the Tierpsy viewer.</p>
{table(settings)}
<div class=warn>The scale changes between D01, D02 and D03. Strain differences <i>within</i> a day are unaffected, but part of the absolute D01 → D02 → D03 change can come from the pipeline. D03–D09 share one setting, so decline rates should be fitted on D03–D09.</div></section>""")

rule = pd.DataFrame({"case": ["D01, all strains", "D02, all strains", "D03, all strains", "D04 FAT-4", "D04 N2", "D04 N2 (fragmented)"],
                     "scale": [1.10, 0.90, 0.80, 0.80, 0.70, 0.80], "median length (µm)": [840, 1142, 1235, 1150, 1370, 1370]})
rule["scale × length"] = (rule.scale * rule["median length (µm)"]).round().astype(int); rule["result"] = ["good"] * 5 + ["fragmented (≈500 pieces/video)"]
rule = rule.set_index("case")
st = pd.read_csv(f"{HERE}/d04_scale_test.csv") if os.path.exists(f"{HERE}/d04_scale_test.csv") else None
S.append(f"""<section id=sizerule><h2>Scale follows body size (rule from D04 on)</h2>
<p>At D04 the strains have different sizes (N2 ≈1370 µm, FAT-1 ≈1260 µm, FAT-4 ≈1150 µm). Scale 0.80 suited FAT-4 but split the larger N2 worms (≈500 track pieces per video, only 11–14 worms followed for most of the video vs 23–29). Every setting that worked lands at the same scaled worm size:</p>
{table(rule)}
<div class=ok><b>Rule:</b> scale ≈ 970 ÷ the plate's median worm length (µm), so every plate is presented to DT_C at about the same worm size, whatever strain or day. For D06–D09 this gives ≈0.74 for N2, ≈0.77 for FAT-1, ≈0.85 for FAT-4.</div>
<h3>D04 N2 / FAT-1, full videos</h3>
<p>Track pieces and individuals measure fragmentation; worms per frame counts worms in tracks ≥10 s after still-junk removal; the last column counts worms followed for at least half the video.</p>
{table(st.set_index(["video", "setting"]), idx=True) if st is not None else "<p class=miss>running</p>"}</section>""")

S.append("""<section id=cleanup><h2>Track cleanup</h2><ul>
<li><b>Kept:</b> every tracked worm, including fragmented ones. Dropping worms whose track breaks (an earlier "≥50% of the video" rule) removes worms that cross others or pause more often and biases strain comparisons — rejected.</li>
<li><b>Removed:</b> still junk only: an object present for ≥50% of the video whose centre moves ≤20 px (bubble rims, plate-edge shading, a thin streak moved 2–12 px). A 60 px cutoff removed real slow FAT-4 worms (35–59 px), so 20 px. This drops 0–4 objects per video and keeps 90–100% of the data.</li>
<li><b>Summary filters</b> (as before): tracks ≥250 frames (10 s), per-worm mean length 700–3000 µm.</li>
<li>Tools: <code>clean_tracks.py</code>, <code>track_quality.py</code> (joins a track that restarts ≤250 frames / ≤30 px later), <code>make_qc_video.py</code>.</li>
</ul></section>""")

S.append(f"""<section id=oldnew><h2>Original vs optimised (D01–D03)</h2>
<p>Same per-video measure as the original strain-by-day figure (per-worm medians over tracks ≥10 s). Dashed / open = original analysis, solid / filled = optimised. Strain order is the same in every panel and day; the optimised run finds slower and stiller worms that were missed, which lowers median speed slightly.</p>
{img("strain_by_day_old_vs_new.png", "original vs optimised")}
{table(on) if oldnew is not None else ""}</section>""")

S.append("""<section id=design><h2>Design and statistics</h2><ul>
<li><b>Replication:</b> three independent plates (rounds r1–r3, independent worms) per strain per day, filmed under rotating cameras.</li>
<li><b>Model per feature and day:</b> value ~ strain + camera (camera = block), t-tests FAT-1 − N2 and FAT-4 − N2 on the model coefficients (residual df = 4), Benjamini–Hochberg FDR over the features.</li>
<li><b>Effect size</b> z = (strain − N2) / SD of that day's plates. With 3 plates per strain, q-values flag large, consistent effects; many features are correlated, so counts of significant features overstate the number of independent effects.</li>
</ul></section>""")

perday = "".join(f"<h3>D{a:02d}</h3><div class=two>{img(f'd{a:02d}_group_heatmap.png', f'D{a:02d} raw')}{img(f'd{a:02d}_group_heatmap_norm.png', f'D{a:02d} normalised')}</div>" for a in days)
S.append(f"""<section id=perday><h2>Per-day group heatmaps</h2>
<p>Left: raw features. Right: size-normalised (see <a href=#norm>normalisation</a>). Columns: strain mean (z over the day's plates) and strain − N2 (z); faded = not significant, stars = q.</p>
<h3>Significant features (q &lt; 0.05), raw</h3>{table(nsig())}
<h3>Significant features (q &lt; 0.05), size-normalised</h3>{table(nsig("_norm")) if ndays else "<p class=miss>not yet computed</p>"}
<h3>Key features (z; * = q &lt; 0.05), raw</h3>{table(key_table())}
{perday}</section>""")

S.append(f"""<section id=volcano><h2>Volcano plots and PCA</h2>
<p>Volcano: each dot a feature; x = strain − N2 (z), y = −log10 q, coloured by family when significant. PCA: all plates of all days; lines join each strain's mean per day. PC1 is mostly maturation (all strains move right D1 → D2); FAT-4 sits apart at every age.</p>
<h3>Raw</h3>{img("volcano_by_day.png", "volcano raw")}{img("pca_strain_age.png", "pca raw")}
<h3>Size-normalised</h3>{img("volcano_by_day_norm.png", "volcano norm")}{img("pca_strain_age_norm.png", "pca norm")}</section>""")

S.append(f"""<section id=domains><h2>Feature domains over age</h2>
<p>Per domain: top row = gap size (mean |strain − N2| over the domain's features; * = the domain's PC1 score differs from N2, q &lt; 0.05); bottom row = gap measured in its D01 direction (falling to 0 = catching up). A closing gap does not say which strain moved — the raw per-strain curves answer that.</p>
<h3>Raw</h3>{img("domains_by_age.png", "domains raw")}{domain_table()}
<h3>Size-normalised</h3>{img("domains_by_age_norm.png", "domains norm")}{domain_table("_norm")}</section>""")

S.append(f"""<section id=catchup><h2>Which features catch up</h2>
<p>First vs last day, per feature: <b>catching up</b> = significant early and the gap at least halved; <b>persistent</b> = not halved; <b>emerging</b> = |z| &lt; 0.5 early and significant later; <b>reversed</b> = opposite sign. Raw:</p>
{catch_counts()}
<div class=two>{img("catchup_FAT-4.png", "catchup FAT-4")}{img("catchup_FAT-1.png", "catchup FAT-1")}</div>
<p>Size-normalised:</p>{catch_counts("_norm")}
<div class=two>{img("catchup_FAT-4_norm.png", "catchup FAT-4 norm")}{img("catchup_FAT-1_norm.png", "catchup FAT-1 norm")}</div>
<h3>Line graphs over all days, by category</h3>
<p>For each category the three strongest features (size-normalised), drawn as raw strain trajectories: line = strain mean per day, dots = plates. These show whether a gap closes because the mutant changes or because N2 does.</p>
{img("category_lines_FAT-4.png", "category lines FAT-4")}{img("category_lines_FAT-1.png", "category lines FAT-1")}</section>""")

S.append("""<section id=norm><h2>Size normalisation</h2><ul>
<li><b>Why:</b> FAT-4 is shorter, and speed (µm/s), radial velocity, curvature (rad/µm) and path area depend on body size by their units.</li>
<li><b>Not by regression on length:</b> across plates, length is almost the same thing as "is this FAT-4" (|r| ≈ 0.75 with most features across plates but ≈ 0.3 within a strain). Adding plate length as a covariate removed nearly all strain effects (FAT-4 vs N2 at D01: 203 → 1 significant), including ones whose units do not depend on size — that is the confound, not evidence that differences are size.</li>
<li><b>How:</b> per worm, with Tierpsy's own rule (<code>tierpsy_features/summary_stats.py</code>, <code>feats2normalize</code>): with L = that worm's median length, distances/speeds/radial velocities ÷ L (body lengths/s), curvatures × L (dimensionless), area ÷ L²; angular velocity, motion-mode fractions and durations unchanged. Applied to the time series before the 256-feature summary (<code>normalize_features.py</code>), so every size-dependent feature is converted. Length itself becomes 1; body length is reported from the raw set.</li>
</ul></section>""")

S.append("""<section id=path><h2>Path features</h2><ul>
<li><b>path_coverage_head</b> pools all worms on the plate: Tierpsy counts grid squares entered by any worm's head. It follows speed across plates (r = 0.88) and worm number within strain and day (r = 0.67). Dropped from the normalised set.</li>
<li><b>path_transit_time_*</b> (time spent in one grid square) is per worm and barely depends on worm number (r = 0.15); it reflects speed and pausing. In the normalised set the grid is scaled to body length (Tierpsy's <code>_norm</code> path features).</li>
</ul></section>""")

S.append("""<section id=eggs><h2>Eggs</h2><ul>
<li>Eggs are ≈4×3 px but visible as dark specks on the worm-free median image and moving-vs-still in time-lapse (e.g. D02 TL N2 r2).</li>
<li>Labelling page <code>eggs/egg_label_server.py</code> (http://localhost:8765): time-lapse / real-time / median views, zoom 1× (full resolution) to 4×, clumps labelled as 2–9 eggs. Labels: <code>eggs/labels/&lt;video&gt;.json</code>.</li>
<li>Plan: PyTorch (env <code>deep-pose-tracker</code>, GPU 1) — speck candidates → small patch CNN predicting 0/1/2/3+ eggs; validate against held-out hand counts; later a standalone package that optionally reads DT_C worm positions.</li>
</ul></section>""")

S.append(f"""<section id=next><h2>Status and next</h2><ul>
<li><b>Done:</b> D01–D03 re-run, cleaned, summarised (raw and size-normalised), statistics and figures on this page.</li>
<li><b>Running:</b> D04 N2 / FAT-1 scale test (0.70, 0.75). D06–D09 jobs (0.80) are on hold; they will be re-run with the size rule (per-plate scale) for N2 and FAT-1.</li>
<li><b>Then:</b> check rim junk on the uncropped D06+ videos; clean + summarise all days; per-strain aging curves (raw and normalised to each strain's own baseline); strain × age model for decline rates on D03–D09; re-run this page.</li>
</ul></section>""")

html = f"""<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Fat-aging optimised analysis</title><style>{CSS}</style></head><body><main>{"".join(S)}</main></body></html>"""
if PUB:
    page = f"""<title>Fat-Strain Aging Behaviour</title>\n<meta name="claude:viewport-fit-sides" content="cover">\n<style>{CSS}</style>\n<main>{"".join(S)}</main>"""
    out = f"{PUB}/index.html"; open(out, "w").write(page)
else:
    out = f"{HERE}/optimized_report.html"; open(out, "w").write(html)
print(out, f"{os.path.getsize(out) / 1e6:.1f} MB", "days", days, "norm days", ndays)
