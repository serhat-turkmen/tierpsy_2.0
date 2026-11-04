#!/usr/bin/env python3
"""Rate of behavioural decline per strain, D03-D09 (env `tierpsy`):  python plot_decline.py
Size-normalised plate summaries (tierpsy256_<day>_norm), adults (>= 1000 um), D03-D09 (D01-D02 = growth/development, own settings).
a: each behaviour as % of the strain's own D03 mean (curve = PCHIP through daily means, dots = plates).
b: decline rate per strain (% of its D03 mean per day, 95% CI) from OLS  value ~ strain * age + camera  on plates; * = slope differs
   from N2 (strain x age interaction, BH-FDR over the behaviours). Also refitted without D07 (odd day: two rounds + exposure tests).
c: activity score per plate = mean z of speed, time forward, head turning (+) and time paused, dwelling (-), pooled D03-D09;
   linear fit per strain, slope +- 95% CI in the legend, interaction vs N2.
Writes figures/decline.{png,pdf} and decline_rates.csv."""
import glob, os, numpy as np, pandas as pd
from scipy import stats
from scipy.interpolate import PchipInterpolator
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__))
FEATS = [("speed_w_forward_90th", "Forward speed", +1), ("motion_mode_forward_fraction", "Time moving forward", +1),
         ("angular_velocity_head_tip_abs_50th", "Head turning", +1), ("curvature_midbody_w_forward_abs_50th", "Body bend", +1),
         ("motion_mode_paused_fraction", "Time paused", -1), ("path_transit_time_body_norm_95th", "Dwelling time", -1)]

def read(p):
    t = open(p).read().split("\n"); i = [k for k, x in enumerate(t) if x.startswith("file_id")][0]; return pd.read_csv(p, skiprows=i)
parts = []
for a in (3, 4, 6, 7, 8, 9):
    fs = glob.glob(f"{HERE}/tierpsy256_d{a:02d}_norm/features_summary*.csv")
    if not fs: continue
    F, N = read(fs[0]), read(fs[0].replace("features_summary", "filenames_summary"))
    F["name"] = F.file_id.map(dict(zip(N.file_id, N.filename.map(os.path.basename)))); parts.append(F)
F = pd.concat(parts, ignore_index=True)
F = pd.concat([F, F.name.str.extract(r"_(?P<cam>TL|TM|BL|BM|BR)_(?P<strain>N2|FAT-1|FAT-4)_D(?P<age>\d+)_(?P<plate>r\d|exp\d+)")], axis=1)
F = F.dropna(subset=["strain"]); F = F[F.plate != "exp12500"].copy(); F["age"] = F.age.astype(int)
STR = ["N2", "FAT-1", "FAT-4"]

def fit(D, y):
    """OLS y ~ strain*age + camera; returns per-strain slope, SE, and interaction p vs N2"""
    a = D.age.values - 3.0; f1 = D.strain.eq("FAT-1").values * 1.0; f4 = D.strain.eq("FAT-4").values * 1.0
    cams = sorted(D.cam.unique())[1:]
    X = np.column_stack([np.ones(len(D)), f1, f4, a, a * f1, a * f4] + [D.cam.eq(c).values * 1.0 for c in cams])
    ok = np.isfinite(y); X, y = X[ok], y[ok]; b, *_ = np.linalg.lstsq(X, y, rcond=None); r = y - X @ b; dof = len(y) - X.shape[1]
    V = (r @ r / dof) * np.linalg.pinv(X.T @ X)
    out = {"N2": (b[3], np.sqrt(V[3, 3]))}
    for s, k in (("FAT-1", 4), ("FAT-4", 5)):
        g = np.zeros(len(b)); g[3] = 1; g[k] = 1; out[s] = (g @ b, np.sqrt(g @ V @ g))
        out[f"p_{s}"] = 2 * stats.t.sf(abs(b[k] / np.sqrt(V[k, k])), dof)
    out["dof"] = dof; return out

rows = []
for f, lab, sgn in FEATS:
    for excl in (False, True):
        D = F[F.age != 7] if excl else F
        base = D[D.age == 3].groupby("strain")[f].mean()
        y = 100 * D[f].values / D.strain.map(base).values        # % of the strain's own D03 mean
        o = fit(D, y)
        for s in STR:
            rows.append(dict(feature=f, behaviour=lab, without_D07=excl, strain=s, slope_pct_per_day=o[s][0], se=o[s][1],
                             ci95=stats.t.ppf(0.975, o["dof"]) * o[s][1], p_vs_N2=o.get(f"p_{s}", np.nan)))
R = pd.DataFrame(rows)
for excl in (False, True):
    m = (R.without_D07 == excl) & R.strain.ne("N2"); p = R.loc[m, "p_vs_N2"].values; o = np.argsort(p)
    q = p[o] * len(p) / np.arange(1, len(p) + 1); q = np.minimum.accumulate(q[::-1])[::-1]; qq = np.empty_like(q); qq[o] = np.minimum(q, 1)
    R.loc[m, "q_vs_N2"] = qq
R.to_csv(f"{HERE}/decline_rates.csv", index=False)

# activity score
Z = pd.DataFrame({f: sgn * (F[f] - F[f].mean()) / F[f].std() for f, _, sgn in FEATS if f != "curvature_midbody_w_forward_abs_50th"})
F["activity"] = Z.mean(1)

plt.style.use("/home/serhat/projects/tierpsy-tracker-1.5/tools/nature.mplstyle")
COL = {"N2": "#000000", "FAT-1": "#0072B2", "FAT-4": "#D55E00"}; MRK = {"N2": "o", "FAT-1": "s", "FAT-4": "^"}
ages = sorted(F.age.unique()); xs = np.linspace(min(ages), max(ages), 150); rng = np.random.default_rng(0)
fig = plt.figure(figsize=(7.2, 6.4), constrained_layout=True); gs = fig.add_gridspec(2, 1, height_ratios=[1.0, 1.05])
top = gs[0].subgridspec(1, 6); bot = gs[1].subgridspec(1, 2, width_ratios=[1.25, 1])
for k, (f, lab, sgn) in enumerate(FEATS):
    ax = fig.add_subplot(top[k]); base = F[F.age == 3].groupby("strain")[f].mean()
    for s in STR:
        d = F[F.strain == s]; v = 100 * d[f] / base[s]; mu = v.groupby(d.age).mean()
        P = PchipInterpolator(mu.index.values, mu.values); ax.plot(xs, P(xs), color=COL[s], lw=0.9)
        ax.scatter(d.age + rng.uniform(-0.12, 0.12, len(d)), v, s=3, marker=MRK[s], facecolor="white", edgecolor=COL[s], lw=0.4, zorder=3)
    ax.axhline(100, color="0.7", lw=0.5, ls="--"); ax.set_xticks(ages); ax.set_xticklabels([str(a) for a in ages], fontsize=5)
    ax.set_title(lab, fontsize=6.2); ax.spines[["top", "right"]].set_visible(False); ax.tick_params(labelsize=5)
    if k == 0:
        ax.set_ylabel("% of own D3 value"); ax.text(-0.55, 1.08, "a", transform=ax.transAxes, fontweight="bold", fontsize=8)
        ax.legend(handles=[plt.Line2D([], [], color=COL[s_], marker=MRK[s_], mfc="white", ms=3, lw=0.9, label=s_) for s_ in STR], frameon=False, fontsize=5, loc="lower left")
    ax.set_xlabel("day", fontsize=5)
ax = fig.add_subplot(bot[0]); r0 = R[~R.without_D07]
for i, (f, lab, sgn) in enumerate(FEATS):
    for j, s in enumerate(STR):
        g = r0[(r0.feature == f) & (r0.strain == s)].iloc[0]; yy = i + (1 - j) * 0.24
        ax.errorbar(g.slope_pct_per_day, yy, xerr=g.ci95, fmt=MRK[s], ms=3.5, color=COL[s], mfc="white" if s == "N2" else COL[s], elinewidth=0.7, capsize=0)
        if s != "N2" and g.q_vs_N2 < 0.05: ax.text(g.slope_pct_per_day + g.ci95 + 0.4, yy, "*", color=COL[s], va="center", fontsize=8, fontweight="bold")
ax.axvline(0, color="0.5", lw=0.6); ax.set_yticks(range(len(FEATS))); ax.set_yticklabels([lab for _, lab, _ in FEATS], fontsize=6); ax.invert_yaxis()
ax.set_xlabel("change per day (% of own D3 value), 95% CI"); ax.spines[["top", "right"]].set_visible(False)
ax.text(-0.3, 1.02, "b", transform=ax.transAxes, fontweight="bold", fontsize=8)
ax.set_title("decline rate D3–D9 (* slope differs from N2, q<0.05; none did)", fontsize=6.2)
ax.legend(handles=[plt.Line2D([], [], ls="", marker=MRK[s_], color=COL[s_], mfc="white" if s_ == "N2" else COL[s_], ms=4, label=s_) for s_ in STR], frameon=False, fontsize=5.5, loc="lower right")
ax = fig.add_subplot(bot[1]); a3 = F.age.values - 3.0
for s in STR:
    d = F[F.strain == s]; ax.scatter(d.age + rng.uniform(-0.1, 0.1, len(d)), d.activity, s=8, marker=MRK[s], facecolor="white", edgecolor=COL[s], lw=0.6)
    sl, ic, rr, pp, se = stats.linregress(d.age, d.activity); ax.plot(xs, ic + sl * xs, color=COL[s], lw=1.0, label=f"{s}: {sl:+.2f} ± {1.96 * se:.2f} /day")
o = fit(F, F.activity.values)
ax.set_xticks(ages); ax.set_xlabel("day of adulthood"); ax.set_ylabel("activity score (mean z)"); ax.spines[["top", "right"]].set_visible(False)
ax.legend(frameon=False, fontsize=5.5, loc="lower left",
          title=f"slope vs N2: FAT-1 p={o['p_FAT-1']:.2g}, FAT-4 p={o['p_FAT-4']:.2g}", title_fontsize=5.5)
ax.text(-0.18, 1.02, "c", transform=ax.transAxes, fontweight="bold", fontsize=8)
ax.set_title("activity score per plate\n(speed, forward, head turning up; paused, dwelling down)", fontsize=6.2)
fig.savefig(f"{HERE}/figures/decline.png", dpi=300); fig.savefig(f"{HERE}/figures/decline.pdf")
pd.set_option("display.width", 200)
print(R.pivot_table(index=["behaviour", "strain"], columns="without_D07", values=["slope_pct_per_day", "q_vs_N2"]).round(3).to_string())
print("activity slope interaction p:", {k: round(v, 4) for k, v in o.items() if k.startswith("p_")})
