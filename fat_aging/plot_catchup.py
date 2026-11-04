#!/usr/bin/env python3
"""Which features does a mutant 'catch up' on with age? (env `tierpsy`)  python plot_catchup.py [FAT-4|FAT-1]
Uses the per-day strain - N2 effects (dz = difference / SD of that day's plates; within-day units, so the per-day scale/
background settings largely cancel) and q-values from d0x_group_stats.csv. First day vs last available day:
  catching up  = significant early (q<0.05, |dz|>=1) and |dz| later <= half of early, same sign
  persistent   = significant early, same sign later and not halved (significant later or not)
  emerging     = not significant early (|dz|<0.5), significant later
  reversed     = significant at both, opposite sign
Writes figures/catchup_<strain>.{png,pdf} and catchup_<strain>.csv."""
import glob, os, re, sys, numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__))
S = sys.argv[1] if len(sys.argv) > 1 else "FAT-4"
TAG = os.environ.get("TAG", "nobg_clean"); SUF = "" if TAG == "nobg_clean" else f"_{TAG}"   # TAG=norm: size-normalised set
plt.style.use("/home/serhat/projects/tierpsy-tracker-1.5/tools/nature.mplstyle")
groups = pd.read_csv(os.path.expanduser("~/tierpsy-tools-python/tierpsytools/extras/feature_groups.csv"), index_col=0)
src = open(f"{HERE}/plot_feature_heatmap.py").read(); ns = {}; exec(src[src.index("DOMAIN_MAP = {"):src.index("DOMAINS = [")], ns)
fam = lambda f: (lambda b: ns["DOMAIN_MAP"].get(groups.loc[b, "group_label"], "other") if b in groups.index else "other")(f.replace("_norm", ""))
days = sorted(int(re.search(r"d(\d+)_group_stats" + SUF + r"\.csv", p).group(1)) for p in glob.glob(f"{HERE}/d0*_group_stats{SUF}.csv"))
E = pd.concat({a: pd.read_csv(f"{HERE}/d{a:02d}_group_stats{SUF}.csv", index_col=0)[f"dz_{S}"] for a in days}, axis=1).dropna()
Q = pd.concat({a: pd.read_csv(f"{HERE}/d{a:02d}_group_stats{SUF}.csv", index_col=0)[f"q_{S}"] for a in days}, axis=1).loc[E.index]
a0, a1 = days[0], days[-1]; e0, e1, q0, q1 = E[a0], E[a1], Q[a0], Q[a1]
sig0, sig1 = (q0 < 0.05) & (e0.abs() >= 1), q1 < 0.05
cat = pd.Series("no change", index=E.index)
half = e1.abs() <= e0.abs() / 2                      # gap at least halved (losing significance alone is not enough with n=3)
cat[sig0 & half & ~(sig1 & (np.sign(e0) != np.sign(e1)))] = "catching up"
cat[sig0 & ~half & (np.sign(e0) == np.sign(e1))] = "persistent"
cat[(e0.abs() < 0.5) & sig1] = "emerging"
cat[sig0 & sig1 & (np.sign(e0) != np.sign(e1))] = "reversed"
out = E.add_prefix("dz_D").assign(family=E.index.map(fam), category=cat, q_first=q0, q_last=q1, catch_up=(e0.abs() - e1.abs()))
out.sort_values(["category", "catch_up"], ascending=[True, False]).to_csv(f"{HERE}/catchup_{S}{SUF}.csv")
CC = {"catching up": "#009E73", "persistent": "#D55E00", "emerging": "#CC79A7", "reversed": "#0072B2", "no change": "#CCCCCC"}

fig = plt.figure(figsize=(7.2, 4.4), constrained_layout=True); gs = fig.add_gridspec(1, 2, width_ratios=[1, 1.15])
ax = fig.add_subplot(gs[0])
for c in ["no change", "persistent", "reversed", "emerging", "catching up"]:
    m = cat == c; ax.scatter(e0[m], e1[m], s=8 if c != "no change" else 5, color=CC[c], lw=0, label=f"{c} ({int(m.sum())})", zorder=2 if c != "no change" else 1)
lim = 2.6; ax.plot([-lim, lim], [-lim, lim], color="0.5", lw=0.5, ls="--"); ax.axhline(0, color="0.6", lw=0.4); ax.axvline(0, color="0.6", lw=0.4)
ax.fill_between([-lim, lim], [-lim / 2, lim / 2], [lim / 2, -lim / 2], color="#009E73", alpha=0.05, lw=0)
ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim); ax.set_aspect("equal")
ax.set_xlabel(f"D{a0:02d}: {S} − N2 (z)"); ax.set_ylabel(f"D{a1:02d}: {S} − N2 (z)")
ax.set_title(f"each dot = a feature; on the diagonal = gap unchanged\ntowards 0 on y = {S} catching up with N2", fontsize=6.5)
ax.legend(frameon=False, fontsize=5.5, loc="upper left")

# heatmap of the gap over days for the categorised features, sorted by category then catch-up
keep = out[out.category != "no change"].sort_values(["category", "catch_up"], ascending=[True, False])
ax2 = fig.add_subplot(gs[1]); M = keep[[f"dz_D{a}" for a in days]].values
im = ax2.imshow(M, aspect="auto", cmap="RdBu_r", vmin=-2.5, vmax=2.5, interpolation="nearest")
ax2.set_xticks(range(len(days))); ax2.set_xticklabels([f"D{a:02d}" for a in days], fontsize=7)
ax2.set_yticks([]); y0 = 0
for c, g in keep.groupby("category", sort=False):
    ax2.axhline(y0 - 0.5, color="k", lw=0.6); ax2.text(len(days) - 0.4, y0 + len(g) / 2, f"{c}\n({len(g)})", fontsize=6, va="center", color=CC[c]); y0 += len(g)
ax2.set_title(f"{S} − N2 gap per day (z), features in a category", fontsize=6.5)
fig.colorbar(im, ax=ax2, fraction=0.04, pad=0.18).ax.tick_params(labelsize=5)
fig.savefig(f"{HERE}/figures/catchup_{S}{SUF}.png", dpi=200); fig.savefig(f"{HERE}/figures/catchup_{S}{SUF}.pdf")
print(S, f"D{a0:02d} -> D{a1:02d}:", cat.value_counts().to_dict())
for c in ("catching up", "persistent", "emerging", "reversed"):
    g = out[out.category == c]
    if len(g): print(f"\n{c}: by family", g.family.value_counts().to_dict()); print(g.sort_values("catch_up", ascending=(c != "catching up"))[[f"dz_D{a}" for a in days]].head(6).round(2).to_string())
