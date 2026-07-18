# Tierpsy 2.0 (DeepTangle-Crawling) — PROGRESS

Source of truth for where we are. Read this first every session.

## Goal
Evaluate **Tierpsy 2.0 / DeepTangle-Crawling (DT_C)** as the worm detector for the
**density × arena-size** study, potentially replacing the classical Tierpsy 1.5 pipeline
(+ CNN/stitch/merge-coil patches) for the crowded/overlapping/coiling cases it was
designed to handle. See `CLAUDE.md` and `notes/TIERPSY_2.0_OVERVIEW.md`.

## Where things stand (2026-07-18)
- Project just created (spun off from `~/projects/tierpsy-tracker-1.5/`).
- Nothing run yet in DeepTangle. Code at `~/tierpsy_tracker_2.0/` (`tierpsynn`), env `DT_C`.
- **1.5 side, still running:** a CNN (is-worm filter) subset run on 167 balanced arenas
  (`/data/recordings/MAT_validation_cnn/`) for the 5-method extraction comparison. When it
  finishes, the 1.5 project builds the 5-method consensus Excel + figures on that subset.
  (That work belongs to the 1.5 project, not here.)

## NEXT (start here)
1. Verify DT_C env + GPU (`conda activate DT_C`; JAX on `CUDA_VISIBLE_DEVICES=1`); confirm
   the crawling model checkpoint + config exist (`tierpsynn/extras/`, `extras/configs/`).
2. Find the run entrypoint in `tierpsynn/processing`; learn how to run one mp4/hdf5 → features.
3. Run DT_C on a few D3 plates (esp. crowded D10/D30 + coiling) reading the same arenas as
   the 1.5+CNN subset (`…/analysis/cnn_subset_arenas.csv`); compare worm count / length /
   merge-coil / fragmentation / Tierpsy-16 vs 1.5+CNN.

## Session Log
### 2026-07-18 — project created
- Spun off Tierpsy 2.0 work into its own project after establishing (in the 1.5 project)
  that DeepTangle targets our exact failure modes (overlap/coiling/high-density/debris).
- Wrote CLAUDE.md + notes/TIERPSY_2.0_OVERVIEW.md capturing what DeepTangle is, why it
  matters for the density study, key locations (code `~/tierpsy_tracker_2.0/`, env `DT_C`,
  GPU/JAX), and the next steps above.
- **Next:** Serhat will continue the 2.0 work in a new chat rooted in this folder.
