"""Build the fat-aging talk (PPTX + captions.md) from fat_aging/figures.
Run:  python fat_aging/build_presentation.py   (needs python-pptx)
Output: fat_aging/presentation/FatAging_talk.pptx, figure_captions.md
"""
import os
from PIL import Image
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = f"{HERE}/figures"
OUT = f"{HERE}/presentation"
os.makedirs(OUT, exist_ok=True)

INK, MUTED = RGBColor(0x1F, 0x1F, 0x1F), RGBColor(0x59, 0x59, 0x59)
N2C, F1C, F4C = RGBColor(0, 0, 0), RGBColor(0x00, 0x72, 0xB2), RGBColor(0xD5, 0x5E, 0x00)

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]
cap_md = ["# Fat-aging: figure captions\n", "N2 vs FAT-1 vs FAT-4, D01-D09, DT_C (Tierpsy 2.0). Figure files: `fat_aging/figures/`. PDFs (vector) sit next to every PNG.\n"]
n_fig = 0


def text(slide, x, y, w, h, s, size=14, bold=False, color=INK, align=None):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    paras = s if isinstance(s, list) else [s]
    for i, p in enumerate(paras):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        r = para.add_run()
        r.text = p
        r.font.size, r.font.bold, r.font.color.rgb, r.font.name = Pt(size), bold, color, "Calibri"
        if align:
            para.alignment = align
        para.space_after = Pt(size * 0.45)
    return tb


def title(slide, t, sub=None):
    text(slide, 0.5, 0.25, 12.3, 0.7, t, 28, True)
    if sub:
        text(slide, 0.5, 0.88, 12.3, 0.4, sub, 15, False, MUTED)


def notes(slide, s):
    if s:
        slide.notes_slide.notes_text_frame.text = s


def bullets(t, items, sub=None, note=None, size=20):
    s = prs.slides.add_slide(BLANK)
    title(s, t, sub)
    tb = text(s, 0.7, 1.5, 11.9, 5.6, ["• " + i for i in items], size)
    notes(s, note)
    return s


def figure(t, files, caption, sub=None, note=None, label=None):
    """files: one name or list; wide figures -> caption below, tall -> caption right."""
    global n_fig
    files = [files] if isinstance(files, str) else files
    s = prs.slides.add_slide(BLANK)
    title(s, t, sub)
    ims = [Image.open(f"{FIG}/{f}") for f in files]
    asp = sum(i.size[0] for i in ims) / max(i.size[1] for i in ims) if len(ims) > 1 else ims[0].size[0] / ims[0].size[1]
    tall = asp < 2.2
    if asp < 1.25:
        box = (0.5, 1.3, 7.2, 5.95)
        cx, cy, cw, ch = 8.0, 1.5, 4.9, 5.6
    elif tall:
        box = (0.4, 1.3, 8.5, 5.95)
        cx, cy, cw, ch = 9.1, 1.4, 3.95, 5.8
    else:
        box = (0.5, 1.3, 12.3, 4.55)
        cx, cy, cw, ch = 0.6, 5.9, 12.1, 1.5
    bx, by, bw, bh = box
    k = len(files)
    slot_w = bw / k
    for i, f in enumerate(files):
        w, h = ims[i].size
        sc = min(slot_w / w, bh / h)
        pw, ph = w * sc, h * sc
        s.shapes.add_picture(f"{FIG}/{f}", Inches(bx + i * slot_w + (slot_w - pw) / 2), Inches(by + (bh - ph) / 2), Inches(pw), Inches(ph))
    n_fig += 1
    text(s, cx, cy, cw, ch, [f"Figure {n_fig}. " + caption], 12.5 if not tall else (13 if asp < 1.25 else 11.5), False, MUTED)
    notes(s, note)
    cap_md.append(f"## Figure {n_fig} — {t}\n`{'`, `'.join(files)}`\n\n{caption}\n")
    return s


# ---------------------------------------------------------------- slides
s = prs.slides.add_slide(BLANK)
text(s, 0.8, 2.3, 11.7, 1.4, "Lipid desaturase mutants change C. elegans behaviour through adulthood", 38, True)
text(s, 0.8, 4.0, 11.7, 0.6, "N2 vs FAT-1 vs FAT-4, days 1–9 of adulthood, tracked with Tierpsy 2.0 (DeepTangle-Crawling)", 20, False, MUTED)
text(s, 0.8, 5.6, 11.7, 0.5, "Serhat Turkmen · Sun Lab, UAB", 16)
s.shapes.add_shape  # keep simple

bullets("Question and design", [
    "Do lipid desaturase mutants age differently from wild type? FAT-1 (ω-3 desaturase) and FAT-4 (Δ5 desaturase) vs N2.",
    "Eggs plated 7 Oct (D00); D01 = 10 Oct = first day of adulthood (70–72 h); same worms followed to D09; no FUDR; plate transfers at D02 and D05.",
    "Recorded D01–D04 and D06–D09 on a 3-camera rig (D01–D04 top row, D06–D09 new bottom-row rig); each strain visits each camera per day.",
    "n = 3 independent plates per strain per day (rounds r1–r3 are separate plates and worms), about 20–36 live adults per plate on average.",
    "Detection and tracking: DT_C neural-network skeleton detector -> Tierpsy features (256 set); features size-normalised for body length.",
    "Statistics per day: linear model strain + camera, Benjamini–Hochberg FDR across features; decline rates D3–D9 from strain x age + camera.",
], note="n=3 plates per strain/day is the biological replicate. Within-plate worms are not independent replicates.")

figure("Detection quality: DT_C skeletons on the three strains", "skel_D08_strains.png",
       "Representative D08 frames for N2, FAT-1 and FAT-4. Red lines are the skeletons predicted by DT_C, yellow dots mark the head end. "
       "Coiled or touching worms are resolved at detection time. The scale factor was tuned per day and then per plate from body length "
       "(D01 1.10, D02 0.90, D03 0.80, D04–D09 = 970 / plate median length), with background removal off so that still worms are kept.",
       note="Why re-analysed: background removal erased still worms (FAT-4 D01 went from 11-13 to ~30 worms/frame once off). Scale follows body size from D04 on.")

figure("Lipid logic: what each mutant lacks", "story.png",
       "(a) C. elegans PUFA synthesis. FAT-1 (blue ×) blocks n-6 -> n-3 conversion, so fat-1 lacks all n-3 PUFAs including EPA and accumulates n-6 (more ARA). "
       "FAT-4 (orange ×) blocks the Δ5 step, so fat-4 lacks ARA and EPA and accumulates DGLA and ETA. "
       "(b) Approximate fatty-acid state per strain (+ present, +++ major, ↑ increased; from Watts & Browse 2002 and Kahn-Kirby et al. 2004; not measured on these worms). "
       "(c) Eleven key behaviours grouped by prediction: shared (both mutants change the same way -> EPA/n-3 loss), opposite (follows ARA dose: fat-4 < N2 < fat-1) "
       "and fat-4 only (ARA/Δ5-product loss). Bars = mean difference from N2 over days (z, size-normalised); dots = single days (D1 light to D9 dark); outlined = q < 0.05 that day.",
       note="Hypotheses only: each mutant changes several fatty acids. Test = dietary EPA/ARA rescue and GC-MS.")

figure("Eleven key behaviours across age", "key_lines.png",
       "Strain trajectories over D1–D9 (lines = strain mean of 3 plates, shaded = s.e.m.). Bracketed names are the Tierpsy parameters. "
       "(a) Body length. (b) Forward speed, 90th percentile, body lengths/s. (c) Head-tip speed. (d) Fraction of time moving forward. (e) Fraction of time paused. "
       "(f) Pause frequency. (g) Reversal frequency. (h) Head turning speed. (i) Head bend. (j) Body bend. (k) Bend variability. (l) Dwelling time. "
       "Stars at the top mark days that differ from N2 (q < 0.05, size-normalised; strain colour). FAT-4 is smaller, slower, pauses more and dwells longer on D1–D4 "
       "(every day for speed); FAT-1 is faster per body length than N2 early. After D6 most differences are no longer significant.",
       note="FAT-4: slower even per body length (not just smaller). Time paused and dwell time higher; head bend converges on N2 by D4. FAT-1 close to N2 with a transient speed advantage.")

figure("Strain trajectories (per-plate values)", "strain_by_day_optimized.png",
       "Each marker is one plate (per-worm medians over tracks ≥ 10 s, then median over worms); lines connect strain means. "
       "Body length, midbody speed (µm/s), speed in body lengths/s, fraction of time moving, angular velocity and midbody curvature s.d. "
       "FAT-4 is consistently shortest and slowest. All strains share a dip at D7 (common day/recording effect), so compare strains within a day.",
       note="D7 dip in all strains = day effect. D6-D9 on the new rig.")

figure("Worm-level distributions", "boxes_by_day.png",
       "Distributions of single-worm values per strain and day (small dots = individual worms, box = IQR, whiskers 5–95%, large markers = the three plate medians). "
       "Panels: (a) length, (b) speed per body length, (c) fraction of time paused, (d) pauses/min, (e) reversals/min, (f) fraction of time backward, "
       "(g) head angular velocity, (h) head sweep, (i) head curvature, (j) midbody curvature, (k) path curvature (log). Size-dependent measures are per body length (×L or /L). "
       "Between-worm spread is large; inference uses the plate medians.")

figure("Rate of decline D3–D9", "decline.png",
       "(a) Six behaviours as % of each strain's own D3 value (lines = smoothed means, markers = plates). (b) Change per day with 95% CI from a model value ~ strain × age + camera; "
       "no strain's rate differs from N2 (smallest q = 0.14). (c) Per-plate activity score (speed, forward time, head turning up; pausing and dwelling down): "
       "slopes N2 −0.23 ± 0.08, FAT-1 −0.38 ± 0.13 (p = 0.07 vs N2), FAT-4 −0.23 ± 0.08 per day (p = 0.9). All strains decline at similar rates; FAT-4 starts lower, "
       "so its differences are present from early adulthood rather than emerging with age.",
       note="Only large rate differences would be detectable with n=3. FAT-1 faster decline is a hint (p=0.07), not a result.")

figure("Which features differ, day by day", "volcano_by_day_norm.png",
       "Volcano plots of all size-normalised features (x = strain − N2 in z units, y = −log10 q; colour = feature family when significant; dashed = q = 0.05). "
       "Top: FAT-1 vs N2, significant features D01 51, D02 0, D03 26, D04 1, D06 4, D07 1, D08 0, D09 0. "
       "Bottom: FAT-4 vs N2: D01 177, D02 151, D03 107, D04 140, D06 7, D07 1, D08 9, D09 0. FAT-4 differs broadly early; the number of significant features collapses from D06, "
       "when recording moved to the new rig and between-plate variance rose, so this reflects reduced power as well as convergence.",
       note="Be explicit that the fall after D06 is partly power / rig change.")

figure("Global phenotype: PCA of all features", "pca_strain_age_norm.png",
       "PCA of all plates on size-normalised features (left; faint points = plates, lines join each strain's mean per day, labels = day). "
       "PC1 (49%) mostly tracks maturation and ageing; PC2 (14%) separates D1 from later days. FAT-4 sits apart from N2 and FAT-1 at every age. "
       "Right: mean absolute loading of each feature family on PC1 and PC2.")

figure("Behavioural domains over age", "domains_by_age_norm.png",
       "Per feature domain (number of features in brackets): top row = gap size, mean |strain − N2| (z) with stars for domain PC1 score q < 0.05; "
       "bottom row = the gap measured in its D01 direction (falling to 0 = catching up, < 0 = reversed). FAT-4's gap narrows from D1 to D3, widens at D4, then narrows again "
       "in morphology, curvature and speed; angular velocity and path gaps stay large. A closing gap does not say which strain moved (see Fig. 3 for the raw curves).")

figure("Lipid logic across all features", "lipid_logic.png",
       "Every feature as a point (x = FAT-1 − N2, y = FAT-4 − N2, size-normalised, mean over days; faint). Highlighted: the 11 key behaviours (mean ± s.d. over days). "
       "Zones: both changed in the same direction (EPA/n-3 loss?) 14 features; FAT-4 only (ARA loss?) 132; FAT-1 only 25; opposite directions (ARA dose?) 24; no clear change 30. "
       "Inset: shift of each key behaviour from D1–D3 to D6–D9. Most differences are FAT-4 specific, pointing to ARA / Δ5-product loss rather than EPA alone.",
       note="Hypothesis map for the rescue experiment.")

figure("Key behaviours vs N2, day by day", "story_c_by_day.png",
       "Panel (c) of Fig. 2 resolved by day: difference from N2 (z, size-normalised) for each key behaviour, FAT-1 (blue) and FAT-4 (orange); filled = significant that day (q < 0.05), "
       "dashed = the mean shown as the bar in Fig. 2c.")

bullets("Summary", [
    "FAT-4 is the stronger phenotype: smaller, slower even per body length, more time paused and longer dwelling; 177 of ~225 features differ from N2 at D01.",
    "FAT-1 is close to N2: a transient speed advantage and variable curvature at D01; far fewer significant features on every day.",
    "Behaviour declines with age in all strains at similar rates (no rate differs from N2, min q = 0.14); FAT-4's differences are present from early adulthood.",
    "Pattern of changes: shared (time forward/paused, body bend) -> EPA/n-3?; opposite (speed) -> ARA dose?; FAT-4 only (head turning, pause frequency, bend variability, dwelling) -> ARA/Δ5 loss?",
    "Methodological lesson: the scale factor must follow body size and background removal must be off, or still and small worms are lost and large worms fragment.",
])

bullets("Caveats and next steps", [
    "n = 3 plates per strain per day from one cohort; D06–D09 recorded on a different rig (D05 is not in the dataset). Need independent cohorts.",
    "Fatty-acid composition is from the literature, not measured here: GC-MS on the same strains and days.",
    "Rescue experiment: dietary ARA and EPA supplementation (fat-4 speed/head turning vs shared pausing/body bend).",
    "Extend to a full fat-strain panel x 3 independent cohorts (NSC Exploratory draft); eggs detector for reproductive output.",
], size=20)

# backup
s = prs.slides.add_slide(BLANK)
text(s, 0.8, 3.0, 11.7, 1.2, "Backup", 44, True)

figure("Survival proxy and dead worms", "dead_live_by_day.png",
       "(a) Dead adults per plate (video-based count). (b) Live adults per plate. (c) Live adults relative to D1. Filled = strain mean, open = plates. "
       "Live adults fall to ~0.6 of D1 for N2 and FAT-1 by D6–D9 but stay ~0.95 for FAT-4. The drop coincides with the move to the new rig at D06 and there are no hand counts "
       "after D05, so losses from death, escape or detection cannot yet be separated. Hand counts at D02 agree with video counts (r = 0.95, +0.4 worms).",
       note="Do not claim FAT-4 extended survival - this is a proxy and confounded by rig change. Needs hand counts / survival curve.")

figure("Which features catch up (FAT-4)", ["catchup_FAT-4_norm.png"],
       "First vs last day per feature (size-normalised): catching up = significant early and the gap at least halved; persistent = not halved; emerging = |z| < 0.5 early and significant later; reversed = opposite sign.")
figure("Which features catch up (FAT-1)", ["catchup_FAT-1_norm.png"],
       "As the previous figure, for FAT-1 vs N2 (size-normalised).")
figure("Category trajectories, FAT-4", "category_lines_FAT-4.png",
       "For each feature category the three strongest FAT-4 features (size-normalised), drawn as raw strain trajectories (line = strain mean per day, dots = plates). "
       "Shows whether a gap closes because the mutant changes or because N2 does.")
figure("Category trajectories, FAT-1", "category_lines_FAT-1.png",
       "As the previous figure for the strongest FAT-1 features.")
figure("All features: fold change by day", "fc_heatmap_by_day.png",
       "Every size-normalised feature: log2 fold change of strain mean vs N2 per day (z where a feature can be zero/negative); stars = daily q < 0.05; right block = decline slope D3–D9 per strain.")
figure("Original vs optimised analysis (D01–D03)", "strain_by_day_old_vs_new.png",
       "Same per-video measure with the original settings (dashed, open) and the optimised settings (solid, filled): the optimised run finds slower and stiller worms that were missed, lowering median speed slightly.")
figure("Per-day group heatmaps: D01 and D04", ["d01_group_heatmap_norm.png", "d04_group_heatmap_norm.png"],
       "Size-normalised features, strain mean (z over the day's plates) and strain − N2 (z); faded = not significant, stars = q. Heatmaps for every day are in figures/dXX_group_heatmap*.png.")
figure("PCA and volcano, raw features", "pca_strain_age.png",
       "As the size-normalised PCA, on raw (not body-length-normalised) features.")
figure("Dead-worm galleries (D06)", "dead_gallery_d06.png",
       "Worms scored as dead on D06 (12 in total across plates), cropped from the video for checking.")

prs.save(f"{OUT}/FatAging_talk.pptx")
open(f"{OUT}/figure_captions.md", "w").write("\n".join(cap_md))
print("slides:", len(prs.slides._sldIdLst), "figures:", n_fig)
