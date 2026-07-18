# Tierpsy 2.0 / DeepTangle-Crawling (DT_C) — overview & next steps

Captured 2026-07-18 from the `~/tierpsy_tracker_2.0/README.md` and the 1.5-project
discussion that spawned this project.

## What it is
`tierpsynn` implements **DeepTangle-Crawling (DT_C)** — a deep-learning worm-skeleton
detector that **replaces** Tierpsy 1.5's classical contrast-segmentation + skeletonization.

- **Architecture:** YOLO-style network (DeepTangle, adapted from Alonso & Kirkegaard,
  "Fast spline detection in high-density microscopy data"). ResNet backbone, JAX, Adam,
  lr 1e-3. Predicts **splines (skeletons)** + confidence + latent, on a 32×32 grid
  (16×16 px cells), 8 splines/cell, 36 PCA components → real-space via PCA matrix.
- **Training data:** ~50,000 clips (11×512×512 px, 6-8 worms each) + **1,000+
  hand-annotated coiled-worm clips** (in-house GUI: github.com/WeheliyeHashi/Worm_annotation).
  Dark backgrounds simulate overlap by stacking images.
- **Inference:** pad image to multiple of 16; **brightfield → subtract mean-of-all-frames
  background**; skips 3 frames at 25 fps for speed then **3D spline interpolation** (x,y,t)
  to recover skipped frames (chunks of 10, max gap 6 fr). Features extracted match Tierpsy
  1.5 → **compatible with the Tierpsy viewer**.
- **Low fps caveat:** at low fps, detect every frame (skipping raises head RMSE).
- **Inputs:** `*.yaml`, `*.mp4`, `*.hdf5`. **GPU/JAX** (CUDA 11.4, cuDNN 8.6).

## Why it matters for OUR study (density × arena size)
Everything we patched post-hoc in 1.5 is DeepTangle's design target:
| 1.5 problem | 1.5 patch | DeepTangle |
|---|---|---|
| debris / non-worm objects | 80px CNN is-worm filter (breaks on fullFOV/empty stage) | detects worms directly → less junk by construction |
| coiling worms → length_90th spikes | `merge_coil_flag` (post-hoc) | **explicitly trained** on coiled worms |
| overlapping worms at high density | merges (the core density failure) | **designed** for high density / overlap |
| track fragmentation | post-hoc stitching | fewer breaks (direct spline detection) |

Since crowding = overlap, DeepTangle is potentially the right detector for the whole
density experiment, rather than accumulating patches on classical Tierpsy.

## Key locations
- Code: `~/tierpsy_tracker_2.0/` (package `tierpsynn`; modules: processing, analysis,
  train, helper, extras/configs, debugging).
- Env: conda `DT_C` (python 3.10, JAX+CUDA). Also `deep-pose-tracker`.
- README: `~/tierpsy_tracker_2.0/README.md` (model + inference details, install).
- Model weights / configs: check `tierpsynn/extras/` and `extras/configs/` (a DT_C crawling
  checkpoint is required — locate before running).

## Data to compare against (from the 1.5 project)
- Canonical masks/results: `/data/recordings/MAT_validation/Prep{1,2,3}/{masked,results}/`.
- 1.5 + CNN subset run: `/data/recordings/MAT_validation_cnn/` (167-arena balanced subset,
  D1/D3/D10/D30; arena list `…/analysis/cnn_subset_arenas.csv`).
- The 4/5-method comparison + consensus Excel live in the 1.5 project's
  `experiments/mat_validation/` and `Feature_extraction/`.

## Next steps (proposed)
1. **Verify the DT_C setup** — `conda activate DT_C`, confirm JAX sees GPU 1
   (`CUDA_VISIBLE_DEVICES=1`), and that the crawling model checkpoint + config exist.
2. **Read `tierpsynn/processing`** to find the run entrypoint (how to point it at an mp4/hdf5
   and get skeletons/features out).
3. **Run DT_C on a few D3 plates** — especially the **crowded (D10/D30)** and **coiling**
   cases where 1.5 fails — reading the same arenas as the 1.5+CNN subset for a direct compare.
4. **Compare** DeepTangle vs 1.5+CNN on: worm count, length/merge-coil behavior, fragmentation,
   and the Tierpsy-16 features — does it fix the density/overlap failures?
5. If promising, decide whether to move the density analysis onto DeepTangle.

## Cross-refs
- 1.5 project: `~/projects/tierpsy-tracker-1.5/` (PROGRESS.md, CLAUDE.md, method comparison,
  CNN discovery, merge_coil/stitch/coverage/size-filter reasoning).
- Papers: Alonso & Kirkegaard (spline detection); Tierpsy Tracker paper (features);
  Barlow et al. 2022 Comms Bio (the 1.5 CNN is-worm classifier); O'Brien et al. 2025 eLife
  (well-level bad-marking + size filter + CNN).
