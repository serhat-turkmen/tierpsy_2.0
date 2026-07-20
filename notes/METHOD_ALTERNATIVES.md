# Alternative next-gen methods beyond Tierpsy 1.5 (for the MAT density study)

Two 2025/26 papers map onto our two hardest failure modes. Neither replaces DeepTangle (DT_C);
they complement it. Context: our study fails in (a) **isolated-worm coils/omega** (Tierpsy drops
the skeleton — proven at frame 846) and (b) **crowding/occlusion at D10/D30** (fragmentation, ID
loss; DT_C also under-counts D30 ~21–26 vs 30).

| failure mode | best tool | gives |
|---|---|---|
| isolated coil/omega (low density) | DeepTangle (DT_C) or Bozek embedding | skeleton through coil / skeleton-free behaviour embedding |
| crowding / occlusion / ID (D10/D30) | **UDMT** | correct multi-worm trajectories + IDs |
| morphology/standard features (clean) | Tierpsy (+CNN) | full feature set |

---

## 1. UDMT — Unsupervised Deep Multi-animal Tracking  (Li et al., Nature Methods 2026)
`s41592-026-03051-8` · **code: https://github.com/cabooster/UDMT** (cabooster lab)

**What it is:** unsupervised (no annotation) multi-animal *tracker* — bidirectional closed-loop
tracking + spatiotemporal transformer + ID-correction + auto param tuning. Built for **crowding,
occlusion, low contrast, rapid motion**; beats DLC/SLEAP/TRex/idtracker.ai especially at **>5
animals**. Tested on C. elegans. Works to 0.66 mm/px.

**Crucial:** it outputs **position + identity** (trajectories), NOT skeleton/features. It's a
*tracking front-end*, not a pose/feature extractor.

**Practical (from repo):**
- Input: standard video (**.mp4**) → our **raw mp4 (being transferred to Cheaha) is directly usable**.
- Init: **manual — click each worm in frame 1** via GUI. Scales with density (D30 = ~30 clicks/arena).
- Env: Ubuntu 20.04+, Python 3.8, **PyTorch 2.1.1 (CUDA 11/12), NVIDIA GPU**. `pip install -r
  requirements.txt && -r requirements_custom.txt`; GUI: `python -m udmt.gui.launch_script`.
- **No C. elegans pretrained model** (only 5-/7-mouse demos on Zenodo) → must **train per dataset**
  (unsupervised, no labels, but a GPU compute step).
- Output format not documented → inspect after first run (likely per-animal trajectory coords).

**Proposed integration (high-density front-end):**
```
raw mp4 (Cheaha) → UDMT: click N worms frame1 → train (unsupervised, GPU) → analyze
   → per-worm trajectories (x,y,ID) through crowding/occlusion
   → crop each tracked worm per frame (128px ROI)
   → feature step:  Tierpsy feature-extraction  OR  DeepTangle skeleton  OR  Bozek embedding
   → per-worm behaviour at D10/D30 with correct IDs
```
**Fit:** the D10/D30 ID/occlusion gap DT_C is weakest at (very tight coils / parallel worms /
D30 under-count). **Costs:** manual first-frame init per video (scales with density), per-dataset
training, output format TBD, and it still needs a pose step for behaviour. Research investment,
not a drop-in.

## 2. Bozek pose/behaviour embedding  (Deserno & Bozek, eLife 2025)
`106593-v1` (eLife 106593) · code: check Bozek lab GitHub (not yet fetched)

**What it is:** skeleton-free, label-free. Contrastive net (VICReg/ResNet18) on worm *images* →
64-d pose embeddings; Transformer (masked-sequence) → behaviour embeddings. **Captures coiled
poses inaccessible to skeleton methods.** Input = masked-background video + worm crops (128×128,
gray bg, PCA-rotate). Uses Tierpsy only for metadata.

**Fit:** **low-density (D1/D3)** unbiased behaviour map — reuses worm crops we can already make;
handles the isolated-worm coil. **Limit:** assumes **one cleanly-croppable worm/image** → the
single-worm-isolation wall returns at D10/D30 (same overlap problem). eLife assessment: "valuable"
but "incomplete" (head-tail orientation, interpretability, quantitative comparison underdeveloped).

---

## Recommendation / priority
- **UDMT is the higher-value pursuit** — it targets our biggest unsolved gap (D10/D30 crowding+ID),
  is C. elegans-tested, unsupervised, and runs on the raw mp4 we're already staging on Cheaha.
- **Bozek** = optional low-density behaviour-embedding layer once crops exist.
- Both are **complementary to DT_C**, not replacements. Sensible stack: **UDMT (track, high density)
  → crops → DeepTangle/Tierpsy/Bozek (pose/features)**.
- **Next steps:** (1) stand up UDMT on Cheaha (env + GUI), test on one D10 + one D30 raw arena once
  transferred; (2) inspect its output format; (3) prototype the crop→feature bridge; (4) decide
  whether the manual first-frame init is tractable at our arena count.
