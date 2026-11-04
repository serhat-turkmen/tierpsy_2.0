# Tierpsy 2.0 (DeepTangle-Crawling) — Project

Work on / with **Tierpsy 2.0** = the deep-learning worm detector `tierpsynn` /
**DeepTangle-Crawling (DT_C)**. Owner: Serhat Turkmen, Sun Lab, UAB.

This project is the **DL-detection successor** to the classical Tierpsy 1.5 work in
`~/projects/tierpsy-tracker-1.5/`. It was spun off (2026-07-18) because DeepTangle is
designed to solve — at the source — the exact failure modes we spent the 1.5 project
patching: coiling worms, overlapping worms at high density, debris, and track
fragmentation.

## Session protocol (do this every session)
1. **START:** read `PROGRESS.md` first — source of truth for where we left off.
2. **DURING:** keep `PROGRESS.md` accurate if direction changes.
3. **END / "save"/"checkpoint":** append a dated entry to `## Session Log` in `PROGRESS.md`
   (what was done, decisions + why, what's next), then remind Serhat to `git add -A && git commit`.

## Conventions
- Obsidian pages for work streams → `/obsidian-page` (`.claude/commands/obsidian-page.md`); vault `~/Documents/obsidian`, folder `Tierpsy 2.0/`.
- Reusable procedures → `.claude/commands/`. Multi-step jobs → `.claude/workflows/`.
- Design notes, references → `notes/`. Keep everything in this repo so it syncs via git.
- Cross-reference the 1.5 project for the canonical data, the method comparison, and the
  CNN-filter results we're comparing against.

## Machine, compute & env (this PC)
- Same box as the 1.5 project: Intel i9-10900X (10 cores/20 threads), 32 GB RAM **no swap**,
  **2× RTX A4000 (16 GB each)**, NVMe. Shared acquisition + analysis box.
- **DeepTangle is GPU/JAX** — this is the big difference from 1.5 (CPU-bound). Pin to the
  free card with `CUDA_VISIBLE_DEVICES=1` (GPU 0 = MAT recorder, GPU 1 = free for analysis).
- **Conda env: `DT_C`** (`~/miniconda3/envs/DT_C`, python 3.10, JAX+CUDA 11.4/cuDNN 8.6).
  Also `deep-pose-tracker`. (1.5 used the `tierpsy` env.)
- **Code:** `~/tierpsy_tracker_2.0/` (package `tierpsynn`). Runs on `*.yaml`, `*.mp4`, `*.hdf5`.

## What Tierpsy 2.0 / DeepTangle is (vs 1.5 + CNN)
- **1.5:** classical contrast segmentation → skeletonization; optional 80×80 **CNN is-worm
  filter** removes debris *after* tracking (doesn't improve detection).
- **2.0 / DeepTangle (DT_C):** a **YOLO-style NN that directly predicts worm skeletons as
  splines** from the video — replaces segmentation+skeletonization. Trained on 50k clips +
  1000+ hand-annotated coiled-worm clips. Outputs Tierpsy-compatible features/viewer files.
- **Designed for the hard cases 1.5 fails on:** overlapping worms, coiling/omega postures,
  high density — i.e. exactly our density study.

## Why this project exists (the strategic bet)
Our whole study is a **density × arena-size** experiment. Crowding = overlapping worms =
what classical Tierpsy handles worst (merges, coils, fragmentation). In 1.5 we patched
these post-hoc (`merge_coil_flag`, stitching, CNN filter, coverage/size filters).
DeepTangle may solve them **at detection time** — the cleaner path for a density study.

See `notes/TIERPSY_2.0_OVERVIEW.md` for the full technical summary + next steps.

## Raw data (DeepTangle input) — see `notes/RAW_DATA_LOCATIONS.md`
DeepTangle wants **raw `.mp4`** (it does its own mean-background subtraction), NOT the
1.5 masked hdf5. Where the raw lives:
- **NAS = complete raw for all preps:** `/mnt/nas/Serhat Turkmen/MAT_analysis/Prep{1,2,3}/`
  (`fullFOV/` = 35mm+6-well, `wells/` = cropped 24/96-well, `multiwell_src/` = uncropped plates).
- **Local:** only **Prep3** has raw mp4 (`/data/recordings/MAT_validation/Prep3/raw/{fullFOV,multiwell}/`,
  853 GB). **Prep1/Prep2 local raw were deleted** — pull those from the NAS.
- Matched-subset comparison vs 1.5+CNN: arena list at
  `~/projects/tierpsy-tracker-1.5/experiments/mat_validation/analysis/cnn_subset_arenas.csv`.
