#!/usr/bin/env python3
"""Self-contained HTML report of the fat-aging (N2 / FAT-1 / FAT-4) DT_C analysis -> fat_aging/aging_report.html.
Run with the `tierpsy` env after feature_summary_256.py and plot_feature_heatmap.py. Figures are embedded as base64."""
import base64, glob, os, re
import numpy as np, pandas as pd
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
plt.style.use(os.path.expanduser("~/projects/tierpsy-tracker-1.5/tools/nature.mplstyle"))
COL = {"N2": "#000000", "FAT-1": "#0072B2", "FAT-4": "#D55E00"}
MRK = {"N2": "o", "FAT-1": "s", "FAT-4": "^"}


def read(p):
    t = open(p).read().split("\n")
    i = [k for k, x in enumerate(t) if x.startswith("file_id")][0]
    return pd.read_csv(p, skiprows=i)


parts = []
for sub in sorted(glob.glob(f"{HERE}/tierpsy256/*/")):
    fs = glob.glob(f"{sub}features_summary_tierpsy_256_*.csv")[0]
    Fi, Ni = read(fs), read(fs.replace("features_summary", "filenames_summary"))
    Fi["name"] = Fi.file_id.map(dict(zip(Ni.file_id, Ni.filename.map(os.path.basename))))
    parts.append(Fi)
F = pd.concat(parts, ignore_index=True)
m = F.name.str.extract(r"_(?P<cam>TL|TM|BL|BM|BR)_(?P<strain>N2|FAT-1|FAT-4)_D(?P<age>\d+)_(?P<rnd>r\d|exp\d+)")
F = pd.concat([F, m], axis=1).dropna(subset=["strain"])
F["age"] = F.age.astype(int)
F = F[F.rnd != "exp12500"]

# length / speed / adult counts straight from the per-frame tables, same adult rule as feature_summary_256.py
LMIN = {"d01_d02": 700, "d03_plus": 1000}
rows = []
for grp, lmin in LMIN.items():
    for p in glob.glob(f"{HERE}/tierpsy256/{grp}/links/*_featuresN.hdf5"):
        nm = os.path.basename(p)
        ts = pd.read_hdf(p, "/timeseries_data", columns=["worm_index", "length", "speed"])
        g = ts.groupby("worm_index")
        keep = g.size()[lambda x: x >= 250].index
        L = g.length.mean().loc[keep]
        ad = L[L >= lmin].index
        a = ts[ts.worm_index.isin(ad)]
        rows.append({"name": nm.replace("_featuresN.hdf5", ""), "adult_tracks": len(ad), "length_um": a.length.median(), "speed_um_s": a.speed.abs().median()})
R = pd.DataFrame(rows)
R["key"] = R.name.str.extract(r"(\d{8}_\d{4}_\d+_\w+_(?:N2|FAT-1|FAT-4)_D\d+_(?:r\d|exp\d+))")[0]
F["key"] = F.name.str.extract(r"(\d{8}_\d{4}_\d+_\w+_(?:N2|FAT-1|FAT-4)_D\d+_(?:r\d|exp\d+))")[0]
F = F.merge(R[["key", "adult_tracks", "length_um", "speed_um_s"]], on="key", how="left")
PANELS = [("length_um", "Body length, median (µm)"), ("speed_um_s", "|Speed|, median (µm/s)"),
          ("adult_tracks", "Adult tracks (≥250 frames)"),
          ("motion_mode_paused_fraction", "Fraction of time paused"),
          ("motion_mode_forward_fraction", "Fraction of time moving forward"),
          ("curvature_midbody_abs_90th", "Midbody |curvature|, 90th percentile")]
PANELS = [(c, l) for c, l in PANELS if c in F.columns]
fig, axs = plt.subplots(2, 3, figsize=(11, 6.2))
ages = sorted(F.age.unique())
for ax, (c, lab) in zip(axs.flat, PANELS):
    for s in COL:
        d = F[F.strain == s]
        ax.scatter(d.age + {"N2": -.12, "FAT-1": 0, "FAT-4": .12}[s], d[c], s=14, color=COL[s], marker=MRK[s], alpha=.7, lw=0)
        mm = d.groupby("age")[c].mean()
        ax.plot(mm.index, mm.values, color=COL[s], lw=1.4, label=s)
    ax.set_xticks(ages); ax.set_xticklabels([f"D{a}" for a in ages]); ax.set_ylabel(lab)
axs.flat[0].legend(frameon=False)
fig.tight_layout()
fig.savefig(f"{HERE}/figures/strain_by_day_adults.png", dpi=170)
used = [c for c, _ in PANELS]
tab = F.groupby(["age", "strain"])[used].mean().round(3)
tab["n_videos"] = F.groupby(["age", "strain"]).size()
tab.to_csv(f"{HERE}/strain_by_day_adults_summary.csv")


def img(p, alt):
    b = base64.b64encode(open(p, "rb").read()).decode()
    return f'<div class="plate"><img alt="{alt}" src="data:image/png;base64,{b}"></div>'


def html_table(df, cls=""):
    h = "<div class=scroll><table class='%s'><thead><tr>%s</tr></thead><tbody>" % (cls, "".join(f"<th>{c}</th>" for c in df.columns))
    for _, r in df.iterrows():
        h += "<tr>" + "".join(f"<td>{v}</td>" if i else f"<th scope=row>{v}</th>" for i, v in enumerate(r)) + "</tr>"
    return h + "</tbody></table></div>"


scale = pd.DataFrame({"Day": ["D01", "D02", "D03", "D04", "D06–D09"], "scale_factor": [0.90, 0.85, 0.72, 0.70, 0.72],
                      "Adult cutoff (mean length)": ["700 µm", "700 µm", "1000 µm", "1000 µm", "1000 µm"]})
d07 = pd.read_csv(f"{HERE}/d07_summary.csv")
d07 = d07[d07.cond.isin(["exp9000", "r1", "r3"])][["cam", "strain", "cond", "tracks", "kept", "skel_per_frame", "length", "speed"]]
d07.columns = ["Camera", "Strain", "Cond.", "Tracks", "Tracks ≥250 fr", "Worms/frame", "Length (µm)", "Speed (µm/s)"]

CSS = """:root{--bg:#f7f7f5;--surface:#fff;--ink:#16161a;--ink2:#55555c;--rule:#dcdcd6;--accent:#2a78d6;--warn:#fbeee4}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#141416;--surface:#1c1c20;--ink:#ececee;--ink2:#a4a4ac;--rule:#33333a;--accent:#5b9bec;--warn:#3a2a1c;color-scheme:dark}}
body{background:var(--bg);color:var(--ink);font:15px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif;padding:28px 16px;margin:0}
main{max-width:1180px;margin:0 auto;display:flex;flex-direction:column;gap:28px}
h1{font-size:26px;margin:0 0 6px} h2{font-size:18px;margin:0 0 4px} h3{font-size:15px;margin:10px 0 0} p{margin:0;max-width:75ch;color:var(--ink2)} .lede{color:var(--ink);font-size:16px}
ul{margin:0;padding-left:1.2em;display:flex;flex-direction:column;gap:6px;max-width:82ch} li b{color:var(--ink)}
section{display:flex;flex-direction:column;gap:10px;min-width:0} .plate{background:#fff;border:1px solid var(--rule);border-radius:6px;padding:8px}
.plate img{display:block;width:100%;height:auto} .scroll{overflow-x:auto} table{border-collapse:collapse;font-variant-numeric:tabular-nums;width:100%;min-width:480px}
th,td{padding:7px 10px;border-bottom:1px solid var(--rule);text-align:right;font-weight:400} th[scope=row],thead th:first-child{text-align:left}
thead th{font-size:12px;letter-spacing:.04em;text-transform:uppercase;color:var(--ink2)} .warn{background:var(--warn);padding:10px 14px;border-radius:6px;max-width:82ch}
nav{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:13px} nav a{color:var(--accent)} code{font-size:12.5px}"""

body = f"""<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Fat-aging DT_C analysis</title><style>{CSS}</style></head><body><main>
<header><h1>Fat-strain aging: N2 vs FAT-1 vs FAT-4 with Tierpsy 2.0</h1>
<p class=lede>Daily 5-minute recordings of N2, FAT-1 and FAT-4 plates (D01–D09) on the 3-camera MAT rig, analysed with DeepTangle-Crawling (DT_C) on Cheaha. This page covers what was done, what was found and what is still open. Updated {pd.Timestamp.today():%Y-%m-%d}.</p></header>
<nav><a href="#design">Design</a><a href="#pipeline">Pipeline</a><a href="#scale">Scale factor</a><a href="#traj">Strain trajectories</a><a href="#growth">Growth</a><a href="#skel">Skeletons</a><a href="#heat">256-feature heatmap</a><a href="#d07">D07 progeny</a><a href="#issues">Issues</a><a href="#next">Next</a></nav>
<section id=design><h2>Design</h2><ul>
<li><b>Strains and plates.</b> Each day, three plates (N2, FAT-1, FAT-4) are filmed for 5 minutes at 25 fps (7500 frames). Each strain has three independent plates per day (rounds r1–r3, separate plates and worms), and the strains rotate across cameras so every strain visits every camera.</li>
<li><b>Rigs.</b> D01–D04 on cameras TL/TM/BM; from D06 on the new recorder with BL/BM/BR (3000×3000 px, calibrated 10.89–10.92 µm/px by ruler).</li>
<li><b>D07 exposure test.</b> The same plates were filmed at exposure 12500 µs and 9000 µs. This is confounded by recording order, so no conclusion. 9000 µs is the standard from then on, and the 12500 µs run is excluded from the analysis.</li></ul></section>
<section id=pipeline><h2>Pipeline</h2><ul>
<li>Raw mp4 → rename and metadata check → Cheaha: DT_C detection (one A100, about 45 min per video) then feature extraction (about 9 min).</li>
<li>Results pulled to <code>/data/recordings/DT_C_new/&lt;session&gt;/Results_NN</code>. Tierpsy-256 plate summaries come from <code>tierpsy.summary</code>, tracks of at least 250 frames only.</li>
<li><b>Adults only.</b> Tracks are kept if their mean length is at least 1000 µm from D03 on, and at least 700 µm for D01–D02. A flat 1 mm cut would remove almost all of D01 and about half of D02 FAT-4, whose worms are smaller than 1 mm at that age. The 700 µm cutoff for D01–D02 is a judgement call and has been checked in the viewer on N2 and FAT-4 videos.</li></ul></section>
<section id=scale><h2>Scale factor follows worm size</h2>
<p>The network was trained at a different µm/px than the rig, so DT_C needs a scale factor. The best value shrinks as worms grow, and cropping or re-encoding is not the cause of bad tracking.</p>
{html_table(scale)}
<p>Results at the wrong scale factor are unreliable (D03 at 0.9, for example). Changing the factor only rescales lengths and speeds by the µm/px ratio when the tracks stay the same, which was verified on all D01–D02 videos (<code>scale_change_check.csv</code>).</p></section>
<section id=traj><h2>Strain trajectories across age (adults)</h2>
{img(f"{HERE}/figures/strain_by_day_adults.png", "strain by day")}
<p>Lines are the mean over videos for each strain; points are single videos. FAT-4 is smaller and slower than N2 on every day. FAT-1 is similar to N2 apart from the earliest days. Statistics have not been run, because the three videos per strain and day are technical repeats.</p>
{html_table(tab.reset_index().rename(columns={"age": "Day", "strain": "Strain"}))}</section>
<section id=growth><h2>Growth curve and specific growth rate</h2>
<p>Adult body length per day (median per video, then mean over the three videos of each strain and day) and the specific growth rate between consecutive recorded days, SGR = ln(L2/L1) / Δt, in % per day. D05 was not recorded, so D4→D6 is a two-day average. Error bars are the spread of the three technical repeats only, not between plates.</p>
{img(f"{HERE}/figures/growth_curve.png", "growth curve")}
<ul><li><b>D1→D2:</b> all three strains grow about 26–31% per day. FAT-1 is not different from N2 here.</li>
<li><b>After D3:</b> N2 keeps growing to a peak of about 1360 µm on D4. FAT-1 peaks lower (about 1260 µm) and FAT-4 plateaus at about 1150 µm.</li>
<li><b>FAT-1 after D4:</b> its length declines (SGR slightly negative from D4 on) and ends about 1150–1200 µm by D9, while N2 stays near 1300 µm. The spread between repeats is large for FAT-1 on D6 and D9.</li>
<li><b>Caveat:</b> lengths are for adults above the age-dependent length cutoff, so they are biased towards bigger worms on D01–D02 (700 µm cutoff), especially for the small FAT-4 worms. The rounds are repeats of the same plates, so these curves have no real replication yet.</li></ul></section>
<section id=skel><h2>What the skeletons look like</h2>
<p>Single frames (frame 3000) from the masked videos, DT_C skeleton in red and head in yellow. Each crop is the most worm-dense part of the frame.</p>
<h3>Scale factor: the same D03 N2 video at 0.90 and 0.72</h3>{img(f"{HERE}/figures/skel_scale_D03.png", "scale D03")}
<p>Same window, same frame. The count in the window changes from 38 skeletons at 0.90 to 32 at 0.72. The two settings differ most where worms touch. D03 at 0.90 was judged unreliable and replaced by 0.72.</p>
<h3>D01–D02: good and poor tracking</h3>{img(f"{HERE}/figures/skel_D01_D02.png", "D01 D02")}
<p>D01 N2, D02 N2 and D02 FAT-4 have a skeleton on nearly every worm. In D01 FAT-4 (second panel) several clearly visible worms have no skeleton, 13 skeletons against about 30 in the others. That is the video being rerun at other scale factors.</p>
<h3>D07 and D08</h3>{img(f"{HERE}/figures/skel_D07_vs_D08.png", "D07 D08")}
<p>D07 N2 is crowded with small progeny; many have no skeleton and the adult filter removes them. D08 N2 has far fewer worms, and the skeletons sit on the adults.</p>
<h3>D08: the three strains</h3>{img(f"{HERE}/figures/skel_D08_strains.png", "D08 strains")}
</section>
<section id=heat><h2>Tierpsy-256 feature heatmap</h2>
<p>Left: z-score of each feature across all videos, averaged per strain and day. Right: each strain minus N2 on the same day, in z units (red = higher than N2, blue = lower). Features are grouped by family and clustered within each family. Adults only, D01–D09.</p>
{img(f"{HERE}/figures/feature_heatmap_256.png", "heatmap")}
<p>Curvature and angular velocity change strongly with age. The clearest and most consistent difference is lower angular velocity in FAT-4 than N2 on most days. <b>Do not interpret the D01 FAT-4 column yet</b> (see Issues).</p></section>
<section id=d07><h2>D07: crowded with progeny</h2>
<p>The D07 N2 plates had 1100–1750 tracks per video, far more than other days. Viewer inspection confirmed that most are progeny and fragments. In D07 N2, 55 of 334 tracks of 250+ frames (16%) are adults, against 46% for FAT-1 and 78% for FAT-4. D08 N2 is clean again (22 of 25 adult tracks). The adult filter handles this, but D07 N2 rests on few worms.</p>
{html_table(d07)}</section>
<section id=issues><h2>Issues and checks</h2><ul>
<li class=warn><b>D01 FAT-4 (BM) tracking is poor.</b> 338 tracks and 14 worms per frame, against about 100 tracks and 28 per frame for the other D01 and D02 videos. Reruns at scale 0.80 and 1.00 are running on Cheaha (jobs 41015188–41015191). The D01 FAT-4 column stays provisional until they are compared.</li>
<li><b>Viewer checks.</b> D08 (all strains), D02 N2 and FAT-4, and D01 N2 look very good. The food traces visible in masked video are not tracked as worms.</li>
<li><b>Disk.</b> A full disk killed one recording. Raw files are deleted locally only after a verified copy exists on the NAS or Cheaha.</li></ul></section>
<section id=next><h2>Next</h2><ul>
<li>Compare the D01 FAT-4 reruns and choose the scale factor.</li>
<li>D09 is included. Open D09 videos in the viewer to check skeletons.</li>
<li>Rotation rounds on later days, then group statistics with the rotation as a technical factor.</li></ul></section>
</main></body></html>"""
open(f"{HERE}/aging_report.html", "w").write(body)
print("wrote", f"{HERE}/aging_report.html", os.path.getsize(f"{HERE}/aging_report.html") // 1024, "KB; panels:", used)
