#!/usr/bin/env python3
"""One-graph summary: behaviour read through the lipid logic of the two mutants (env `tierpsy`):  python plot_lipid_logic.py
fat-1 (omega-3 desaturase): no n-3 PUFAs (no EPA), more ARA.  fat-4 (delta-5 desaturase): no ARA and no EPA (DGLA/ETA accumulate).
Each feature = one point: x = FAT-1 - N2, y = FAT-4 - N2 (size-normalised, z per day, mean over the recorded days; error bars =
SD over days for the labelled key behaviours). Zones: both mutants changed the same way (diagonal) = consistent with EPA / n-3 loss;
FAT-4 only (vertical) = consistent with ARA loss; FAT-1 only (horizontal) = n-6/n-3 balance (FAT-1 has extra ARA).
Inset: the key behaviours' (x, y) on early (D1-D3) vs late (D6-D9) days. Interpretation only - dietary EPA/ARA rescue is the test.
Writes figures/lipid_logic.{png,pdf} and lipid_logic.csv (zone per feature)."""
import glob, os, re, numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__))
KEY = {"speed_w_forward_90th": "Forward speed", "speed_head_tip_w_forward_50th": "Head speed",
       "motion_mode_forward_fraction": "Time forward", "motion_mode_paused_fraction": "Time paused",
       "motion_mode_paused_frequency": "Pause frequency", "motion_mode_backward_frequency": "Reversal frequency",
       "angular_velocity_head_tip_abs_50th": "Head turning", "curvature_head_w_forward_abs_50th": "Head bend",
       "curvature_midbody_w_forward_abs_50th": "Body bend", "curvature_std_midbody_abs_50th": "Bend variability",
       "path_transit_time_body_norm_95th": "Dwelling time"}
st = {int(re.search(r"d(\d+)_group_stats_norm", p).group(1)): pd.read_csv(p, index_col=0) for p in glob.glob(f"{HERE}/d0*_group_stats_norm.csv")}
days = sorted(st)
X = pd.concat({a: s["dz_FAT-1"] for a, s in st.items()}, axis=1); Y = pd.concat({a: s["dz_FAT-4"] for a, s in st.items()}, axis=1)
common = X.dropna().index.intersection(Y.dropna().index); X, Y = X.loc[common], Y.loc[common]
x, y = X.mean(1), Y.mean(1)

def zone(a, b, t=0.7):
    if abs(a) < t and abs(b) < t: return "no clear change"
    if abs(a) >= t and abs(b) >= t: return "both, same direction (EPA / n-3 loss?)" if np.sign(a) == np.sign(b) else "opposite directions (ARA dose? FAT-4 none < N2 < FAT-1 more)"
    return "FAT-4 only (ARA loss?)" if abs(b) >= t else "FAT-1 only (n-6/n-3 balance?)"
Z = pd.DataFrame({"fat1_minus_N2": x, "fat4_minus_N2": y, "zone": [zone(a, b) for a, b in zip(x, y)]})
Z.to_csv(f"{HERE}/lipid_logic.csv")
ZC = {"both, same direction (EPA / n-3 loss?)": "#7B3294", "FAT-4 only (ARA loss?)": "#D55E00", "FAT-1 only (n-6/n-3 balance?)": "#0072B2",
      "opposite directions (ARA dose? FAT-4 none < N2 < FAT-1 more)": "#009E73", "no clear change": "#BBBBBB"}

plt.style.use("/home/serhat/projects/tierpsy-tracker-1.5/tools/nature.mplstyle")
fig, ax = plt.subplots(figsize=(5.2, 5.0), constrained_layout=True); lim = 2.4
ax.fill_between([-lim, lim], [-lim, lim], [-lim + 0.7 * 1.41, lim + 0.7 * 1.41], color="#7B3294", alpha=0.0)
for zname, c in ZC.items():
    m = Z.zone == zname; ax.scatter(Z.fat1_minus_N2[m], Z.fat4_minus_N2[m], s=5, color=c, alpha=0.35, lw=0, label=f"{zname} ({int(m.sum())})")
ax.plot([-lim, lim], [-lim, lim], color="#7B3294", lw=0.6, ls="--"); ax.axhline(0, color="0.6", lw=0.5); ax.axvline(0, color="0.6", lw=0.5)
for f, lab in KEY.items():
    if f not in Z.index: continue
    a, b = Z.loc[f, "fat1_minus_N2"], Z.loc[f, "fat4_minus_N2"]
    ax.errorbar(a, b, xerr=X.loc[f].std(), yerr=Y.loc[f].std(), fmt="o", ms=4, color=ZC[Z.loc[f, "zone"]], mec="k", mew=0.5, elinewidth=0.5, capsize=0, zorder=4)
    ax.annotate(f"{lab}\n[{f}]", (a, b), xytext=(4, 3), textcoords="offset points", fontsize=4.6, zorder=5)
ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim); ax.set_aspect("equal")
ax.set_xlabel("FAT-1 − N2 (z; no EPA/n-3, extra ARA)"); ax.set_ylabel("FAT-4 − N2 (z; no ARA, no EPA)")
ax.text(lim * 0.95, lim * 0.9, "both changed\n→ EPA / n-3 loss?", ha="right", fontsize=6, color="#7B3294")
ax.text(0.08, lim * 0.93, "FAT-4 only\n→ ARA loss?", fontsize=6, color="#D55E00")
ax.text(lim * 0.95, 0.12, "FAT-1 only →\nn-6/n-3 balance?", ha="right", fontsize=6, color="#0072B2")
ax.legend(frameon=False, fontsize=5, loc="lower right", markerscale=2)
ax.set_title(f"Behaviour through the lipid logic of fat-1 and fat-4 (D{days[0]}–D{days[-1]}, size-normalised)\n"
             "dots: all features (faint) and 11 key behaviours (mean over days ± SD)", fontsize=6.5)
early = [a for a in days if a <= 3]; late = [a for a in days if a >= 6]
if early and late:
    ins = ax.inset_axes([0.03, 0.03, 0.32, 0.32]); ins.axhline(0, color="0.7", lw=0.4); ins.axvline(0, color="0.7", lw=0.4)
    ins.plot([-lim, lim], [-lim, lim], color="#7B3294", lw=0.4, ls="--")
    for f, lab in KEY.items():
        if f not in X.index: continue
        a0, b0, a1, b1 = X.loc[f, early].mean(), Y.loc[f, early].mean(), X.loc[f, late].mean(), Y.loc[f, late].mean()
        ins.annotate("", (a1, b1), (a0, b0), arrowprops=dict(arrowstyle="->", lw=0.6, color="0.25")); ins.plot(a0, b0, "o", ms=1.8, color="0.25")
    ins.set_xlim(-lim, lim); ins.set_ylim(-lim, lim); ins.set_xticks([]); ins.set_yticks([])
    ins.set_title(f"D{early[0]}–D{early[-1]} → D{late[0]}–D{late[-1]}", fontsize=5)
fig.savefig(f"{HERE}/figures/lipid_logic.png", dpi=300); fig.savefig(f"{HERE}/figures/lipid_logic.pdf")
print("days", days); print(Z.loc[[f for f in KEY if f in Z.index]].assign(name=lambda d: [KEY[f] for f in d.index]).round(2).to_string())
print(Z.zone.value_counts().to_string())
