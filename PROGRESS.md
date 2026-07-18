# Tierpsy 2.0 (DeepTangle-Crawling) — PROGRESS

Source of truth for where we are. Read this first every session.

## Goal
Evaluate **Tierpsy 2.0 / DeepTangle-Crawling (DT_C)** as the worm detector for the
**density × arena-size** study, potentially replacing the classical Tierpsy 1.5 pipeline
(+ CNN/stitch/merge-coil patches) for the crowded/overlapping/coiling cases it was
designed to handle. See `CLAUDE.md` and `notes/TIERPSY_2.0_OVERVIEW.md`.

## Where things stand (2026-07-18)
- **DT_C validated end-to-end** on our data (detect → track → features). Env + GPU + model
  checkpoint all confirmed working. See Session Log 2026-07-18 (b).
- **Decision (Serhat): use the masked hdf5 as DeepTangle input** (available locally for all
  preps; a raw-vs-masked test showed masked is actually cleaner on a sparse well — see below).
- Code at `~/tierpsy_tracker_2.0/` (`tierpsynn`), env `DT_C`. Params in `params/`.
- **1.5 side, still running:** a CNN (is-worm filter) subset run on 167 balanced arenas
  (`/data/recordings/MAT_validation_cnn/`) for the 5-method extraction comparison. When it
  finishes, the 1.5 project builds the 5-method consensus Excel + figures on that subset.
  (That work belongs to the 1.5 project, not here.)

## NEXT (start here)
1. ~~Verify DT_C env + GPU~~ DONE (2026-07-18 b). ~~Find entrypoint~~ DONE (`ProcessLocal`).
2. Review the two full-length runs in progress: 24-well D3 (raw mp4) and 96-well D3 (masked
   hdf5, no-bg). Check whether a real 3rd worm is tracked in the D3 wells (capped test found
   only 2 persistent worms + 1 raw false-positive).
3. Test the case where masked hdf5 might HURT: a **crowded/coiling** well (D10/D30, 6-well),
   where masking could delete real overlapping worms — this is where raw should win, if ever.
4. Build a Tierpsy-style features_summary aggregation (DT_C only emits per-frame HDF5, no
   summary CSV) → then compare vs 1.5+CNN on the same arenas (`…/analysis/cnn_subset_arenas.csv`).

## How to run DT_C (validated 2026-07-18)
```bash
conda activate DT_C   # or: export PATH=~/miniconda3/envs/DT_C/bin:$PATH  (REQUIRED — ProcessLocal
                      # shells out to tierpsynn_process via os.system; bare full-path invocation fails)
export CUDA_VISIBLE_DEVICES=1                       # GPU 1 = free; GPU 0 = recorder
ProcessLocal --input_vid <DIR>/RawVideos \          # path MUST contain "RawVideos"; each video in
  --params_well params/MAT_NN_singlearena.json \    #   its own subfolder → output → sibling Results_NN/
  --apply_spline True --process_type local \
  --track_detect True --post_process True \
  --file_extension "*.hdf5"                         # GLOB form ("*.hdf5" not ".hdf5") or it finds 0 files
```
- Outputs (per video, in `Results_NN/<name>/`): `skeletonNN.hdf5` (detections+tracks),
  `metadata_featuresN.hdf5` (Tierpsy-compatible: /timeseries_data, /trajectories_data, /skeleton).
  **HDF5 only — no CSV** (aggregate yourself for a features_summary).
- Params: `params/MAT_NN_singlearena.json` (11.12 µm/px, brightfield, single arena, no-bg) works
  for ALL cropped formats (35mm/6w/24w/96w wells). `MAT_NN_96well_nobg.json` = same, explicit.
- **GPU memory:** ~13 GB for a 2 MP well → a full-FOV frame (12 MP) WILL OOM the 16 GB A4000.
  Use cropped wells; for 35mm/6-well full-FOV, downscale/tile (not just recompress).
- **RAM:** 32 GB, no swap → run ONE DT_C session at a time (safe alongside the 1.5 CPU extraction;
  DT_C is GPU-bound so no compute conflict, but watch host RAM).

## Session Log
### 2026-07-18 (b) — DT_C validated end-to-end; masked-vs-raw; decision to use masked hdf5
- **Read the whole 1.5 project + the DT_C code/env/GitHub** (repo `WeheliyeHashi/tierpsy_tracker_2.0`;
  core model = Alonso & Kirkegaard DeepTangle, `deeptangle/`; wrapper = `tierpsynn/`). Confirmed
  env `DT_C` (py3.10, jax 0.4.13 cuda12/cudnn89), JAX runs on GPU 1, model checkpoint loads
  (~47.3M params, in `extras/models/parameters_...` — the empty `models/model/` dir is unused).
- **Entrypoint = `ProcessLocal`** → per-video `tierpsynn_process` → detect → track (memory=15) →
  features. Documented run recipe + gotchas in "How to run DT_C" above (RawVideos-in-path,
  `*.hdf5` glob, env-on-PATH, Results_NN output, HDF5-only no CSV).
- **Raw-data locations** captured by another agent in `notes/RAW_DATA_LOCATIONS.md`: no raw hdf5
  exists (raw = mp4). Complete raw mp4 on NAS (`…/MAT_analysis/Prep<N>/{fullFOV,wells,multiwell_src}`);
  local raw only for Prep3; masked hdf5 local for all preps.
- **Masked-vs-raw test** on the SAME arena (P3-24wD3-01 TM well03, capped 1500 fr): masked hdf5
  (`/mask`) vs raw mp4 (NAS), same params. Result: **both tracked the same 2 persistent worms**;
  the raw run added a 21-frame corner track (id1) that visual check (montage/GIF, Serhat confirmed)
  showed is **BACKGROUND, no worm** — a false positive. Masking suppressed it → masked was cleaner.
  → so masked hdf5 is fine for sparse wells; the naive "raw is always better" is not true here.
  Caveat: still must test a CROWDED/COILING well, where masking could delete real overlaps.
- **Note:** area in `metadata_featuresN.hdf5/blob_features` is a constant placeholder (=100) — use
  `length` from /timeseries_data, not area, for now.
- **In progress (background, GPU 1, sequential):** full-length 24-well D3 (raw) + 96-well D3
  (masked, no-bg, `MAT_NN_96well_nobg.json`). First-test outputs copied to
  `~/Desktop/DT_C_first_test/` (figures, per-worm CSVs, result hdf5).
- **Next:** see NEXT above (check for missed real 3rd worm; crowded/coiling test; features_summary
  aggregation → compare vs 1.5+CNN subset).

### 2026-07-18 — project created
- Spun off Tierpsy 2.0 work into its own project after establishing (in the 1.5 project)
  that DeepTangle targets our exact failure modes (overlap/coiling/high-density/debris).
- Wrote CLAUDE.md + notes/TIERPSY_2.0_OVERVIEW.md capturing what DeepTangle is, why it
  matters for the density study, key locations (code `~/tierpsy_tracker_2.0/`, env `DT_C`,
  GPU/JAX), and the next steps above.
- **Next:** Serhat will continue the 2.0 work in a new chat rooted in this folder.
