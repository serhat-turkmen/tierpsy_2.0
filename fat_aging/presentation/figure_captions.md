# Fat-aging: figure captions

N2 vs FAT-1 vs FAT-4, D01-D09, DT_C (Tierpsy 2.0). Figure files: `fat_aging/figures/`. PDFs (vector) sit next to every PNG.

## Figure 1 — Detection quality: DT_C skeletons on the three strains
`skel_D08_strains.png`

Representative D08 frames for N2, FAT-1 and FAT-4. Red lines are the skeletons predicted by DT_C, yellow dots mark the head end. Coiled or touching worms are resolved at detection time. The scale factor was tuned per day and then per plate from body length (D01 1.10, D02 0.90, D03 0.80, D04–D09 = 970 / plate median length), with background removal off so that still worms are kept.

## Figure 2 — Lipid logic: what each mutant lacks
`story.png`

(a) C. elegans PUFA synthesis. FAT-1 (blue ×) blocks n-6 -> n-3 conversion, so fat-1 lacks all n-3 PUFAs including EPA and accumulates n-6 (more ARA). FAT-4 (orange ×) blocks the Δ5 step, so fat-4 lacks ARA and EPA and accumulates DGLA and ETA. (b) Approximate fatty-acid state per strain (+ present, +++ major, ↑ increased; from Watts & Browse 2002 and Kahn-Kirby et al. 2004; not measured on these worms). (c) Eleven key behaviours grouped by prediction: shared (both mutants change the same way -> EPA/n-3 loss), opposite (follows ARA dose: fat-4 < N2 < fat-1) and fat-4 only (ARA/Δ5-product loss). Bars = mean difference from N2 over days (z, size-normalised); dots = single days (D1 light to D9 dark); outlined = q < 0.05 that day.

## Figure 3 — Eleven key behaviours across age
`key_lines.png`

Strain trajectories over D1–D9 (lines = strain mean of 3 plates, shaded = s.e.m.). Bracketed names are the Tierpsy parameters. (a) Body length. (b) Forward speed, 90th percentile, body lengths/s. (c) Head-tip speed. (d) Fraction of time moving forward. (e) Fraction of time paused. (f) Pause frequency. (g) Reversal frequency. (h) Head turning speed. (i) Head bend. (j) Body bend. (k) Bend variability. (l) Dwelling time. Stars at the top mark days that differ from N2 (q < 0.05, size-normalised; strain colour). FAT-4 is smaller, slower, pauses more and dwells longer on D1–D4 (every day for speed); FAT-1 is faster per body length than N2 early. After D6 most differences are no longer significant.

## Figure 4 — Strain trajectories (per-plate values)
`strain_by_day_optimized.png`

Each marker is one plate (per-worm medians over tracks ≥ 10 s, then median over worms); lines connect strain means. Body length, midbody speed (µm/s), speed in body lengths/s, fraction of time moving, angular velocity and midbody curvature s.d. FAT-4 is consistently shortest and slowest. All strains share a dip at D7 (common day/recording effect), so compare strains within a day.

## Figure 5 — Worm-level distributions
`boxes_by_day.png`

Distributions of single-worm values per strain and day (small dots = individual worms, box = IQR, whiskers 5–95%, large markers = the three plate medians). Panels: (a) length, (b) speed per body length, (c) fraction of time paused, (d) pauses/min, (e) reversals/min, (f) fraction of time backward, (g) head angular velocity, (h) head sweep, (i) head curvature, (j) midbody curvature, (k) path curvature (log). Size-dependent measures are per body length (×L or /L). Between-worm spread is large; inference uses the plate medians.

## Figure 6 — Rate of decline D3–D9
`decline.png`

(a) Six behaviours as % of each strain's own D3 value (lines = smoothed means, markers = plates). (b) Change per day with 95% CI from a model value ~ strain × age + camera; no strain's rate differs from N2 (smallest q = 0.14). (c) Per-plate activity score (speed, forward time, head turning up; pausing and dwelling down): slopes N2 −0.23 ± 0.08, FAT-1 −0.38 ± 0.13 (p = 0.07 vs N2), FAT-4 −0.23 ± 0.08 per day (p = 0.9). All strains decline at similar rates; FAT-4 starts lower, so its differences are present from early adulthood rather than emerging with age.

## Figure 7 — Which features differ, day by day
`volcano_by_day_norm.png`

Volcano plots of all size-normalised features (x = strain − N2 in z units, y = −log10 q; colour = feature family when significant; dashed = q = 0.05). Top: FAT-1 vs N2, significant features D01 51, D02 0, D03 26, D04 1, D06 4, D07 1, D08 0, D09 0. Bottom: FAT-4 vs N2: D01 177, D02 151, D03 107, D04 140, D06 7, D07 1, D08 9, D09 0. FAT-4 differs broadly early; the number of significant features collapses from D06, when recording moved to the new rig and between-plate variance rose, so this reflects reduced power as well as convergence.

## Figure 8 — Global phenotype: PCA of all features
`pca_strain_age_norm.png`

PCA of all plates on size-normalised features (left; faint points = plates, lines join each strain's mean per day, labels = day). PC1 (49%) mostly tracks maturation and ageing; PC2 (14%) separates D1 from later days. FAT-4 sits apart from N2 and FAT-1 at every age. Right: mean absolute loading of each feature family on PC1 and PC2.

## Figure 9 — Behavioural domains over age
`domains_by_age_norm.png`

Per feature domain (number of features in brackets): top row = gap size, mean |strain − N2| (z) with stars for domain PC1 score q < 0.05; bottom row = the gap measured in its D01 direction (falling to 0 = catching up, < 0 = reversed). FAT-4's gap narrows from D1 to D3, widens at D4, then narrows again in morphology, curvature and speed; angular velocity and path gaps stay large. A closing gap does not say which strain moved (see Fig. 3 for the raw curves).

## Figure 10 — Lipid logic across all features
`lipid_logic.png`

Every feature as a point (x = FAT-1 − N2, y = FAT-4 − N2, size-normalised, mean over days; faint). Highlighted: the 11 key behaviours (mean ± s.d. over days). Zones: both changed in the same direction (EPA/n-3 loss?) 14 features; FAT-4 only (ARA loss?) 132; FAT-1 only 25; opposite directions (ARA dose?) 24; no clear change 30. Inset: shift of each key behaviour from D1–D3 to D6–D9. Most differences are FAT-4 specific, pointing to ARA / Δ5-product loss rather than EPA alone.

## Figure 11 — Key behaviours vs N2, day by day
`story_c_by_day.png`

Panel (c) of Fig. 2 resolved by day: difference from N2 (z, size-normalised) for each key behaviour, FAT-1 (blue) and FAT-4 (orange); filled = significant that day (q < 0.05), dashed = the mean shown as the bar in Fig. 2c.

## Figure 12 — Survival proxy and dead worms
`dead_live_by_day.png`

(a) Dead adults per plate (video-based count). (b) Live adults per plate. (c) Live adults relative to D1. Filled = strain mean, open = plates. Live adults fall to ~0.6 of D1 for N2 and FAT-1 by D6–D9 but stay ~0.95 for FAT-4. The drop coincides with the move to the new rig at D06 and there are no hand counts after D05, so losses from death, escape or detection cannot yet be separated. Hand counts at D02 agree with video counts (r = 0.95, +0.4 worms).

## Figure 13 — Which features catch up (FAT-4)
`catchup_FAT-4_norm.png`

First vs last day per feature (size-normalised): catching up = significant early and the gap at least halved; persistent = not halved; emerging = |z| < 0.5 early and significant later; reversed = opposite sign.

## Figure 14 — Which features catch up (FAT-1)
`catchup_FAT-1_norm.png`

As the previous figure, for FAT-1 vs N2 (size-normalised).

## Figure 15 — Category trajectories, FAT-4
`category_lines_FAT-4.png`

For each feature category the three strongest FAT-4 features (size-normalised), drawn as raw strain trajectories (line = strain mean per day, dots = plates). Shows whether a gap closes because the mutant changes or because N2 does.

## Figure 16 — Category trajectories, FAT-1
`category_lines_FAT-1.png`

As the previous figure for the strongest FAT-1 features.

## Figure 17 — All features: fold change by day
`fc_heatmap_by_day.png`

Every size-normalised feature: log2 fold change of strain mean vs N2 per day (z where a feature can be zero/negative); stars = daily q < 0.05; right block = decline slope D3–D9 per strain.

## Figure 18 — Original vs optimised analysis (D01–D03)
`strain_by_day_old_vs_new.png`

Same per-video measure with the original settings (dashed, open) and the optimised settings (solid, filled): the optimised run finds slower and stiller worms that were missed, lowering median speed slightly.

## Figure 19 — Per-day group heatmaps: D01 and D04
`d01_group_heatmap_norm.png`, `d04_group_heatmap_norm.png`

Size-normalised features, strain mean (z over the day's plates) and strain − N2 (z); faded = not significant, stars = q. Heatmaps for every day are in figures/dXX_group_heatmap*.png.

## Figure 20 — PCA and volcano, raw features
`pca_strain_age.png`

As the size-normalised PCA, on raw (not body-length-normalised) features.

## Figure 21 — Dead-worm galleries (D06)
`dead_gallery_d06.png`

Worms scored as dead on D06 (12 in total across plates), cropped from the video for checking.
