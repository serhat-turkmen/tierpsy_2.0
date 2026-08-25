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
### 2026-08-20 — Pipeline scripts recovered from Cheaha; confirmed production run = RAW, not masked
- **Reconstructed the full recording→comparison pipeline** by pulling the actual slurm scripts
  off Cheaha (none of this was previously committed to either repo — see
  `notes/END_TO_END_PIPELINE.md` for the full writeup):
  - `hpc/dtc_all_fullfov.q` / `dtc_all_wells.q` / `dtc_features.q` + `params/
    MAT_NN_raw_bg_sf09.json` — the scripts that actually produced the current 880-arena
    `dtc_scale09_all` export (from `/scratch/turkmen/RawVideos_all/`). These supersede the
    old `hpc/detect_skeletons.q`/`feature_calculations.q`/`HPC_RUNBOOK.md`, which were the
    first-pass 107-arena-subset plan (now marked superseded at the top of `HPC_RUNBOOK.md`).
  - Tierpsy 1.5's own separate Cheaha pipeline (`tierpsy_MAT.q` + `generate_tierpsy_list.sh`,
    raw mp4 → `tierpsy_process` → masked hdf5 + classical results) was also never committed —
    pulled into `tierpsy-tracker-1.5/hpc/`.
- **★ Resolved: the production `dtc_scale09_all` run (all 880 arenas, all densities) used
  RAW mp4 input, not masked hdf5** (`remove_background:true` in `MAT_NN_raw_bg_sf09.json`).
  Masked hdf5 was only ever used for the earlier/smaller batches (167-arena subset, omega-coil
  validation, first ~100-107 arena CNN-comparison batch). This closes the open question from
  the 2026-07-20 entry ("spot-check masked before committing the whole study") — moot, since
  the study committed to raw, not masked; the `scale_factor:0.9` fix is confirmed working on
  raw, which is what's actually used everywhere downstream.
- **Two real gaps flagged (not scripted anywhere), for Serhat to fill in if this pipeline runs
  again:** (1) how raw mp4 gets from the rig onto Cheaha (`~/Desktop/MAT Validation/
  3worms_per_plate/...`) in the first place; (2) how Tierpsy 1.5's masked/classical results
  get pulled back from Cheaha to the local box's canonical `/data/recordings/MAT_validation/`.
  Also flagged: `dtc_features.q` runs features directly on Cheaha and produced correct
  non-empty output for the full run, seemingly contradicting the 2026-07-18(c) finding that
  the Cheaha `DT_C` env produces empty features (numba/scipy/pandas skew) — unresolved whether
  that env got fixed or this run got lucky; verify env pins before relying on it again.
- **Also corrected a mistake this session:** built a physical copy-based "3-way comparison
  bundle" (masked+skeletons+features for manual/cnn/DT_C, 88 GB across 166 arenas) before
  realizing `tierpsy-tracker-1.5/ORGANIZATION.md` §7 mandates single-canonical-copy-per-method
  (no duplicate index folder, to avoid drift — likely the cause of the `.premislabelfix` files
  seen next to the CMP filenames CSVs). Deleted the bundle; the correct approach is a
  manifest/index (extend `experiments/mat_validation/analysis/method_comparison_manifest.csv`
  with DT_C paths) — not yet built, still open.
- **NEXT:** decide whether to commit the recovered scripts (`hpc/dtc_all_*.q`, `dtc_features.q`,
  `params/MAT_NN_raw_bg_sf09.json` here; `tierpsy_MAT.q`/`generate_tierpsy_list.sh` in 1.5) —
  currently untracked in both repos. Build the DT_C-inclusive manifest/index. Script the two
  gap steps above if this pipeline will run again for future preps.

### 2026-08-02 — 1.5-vs-2.0 methods & feature-coverage comparison written up
- **`notes/TIERPSY_1.5_vs_2.0_METHODS_FEATURES.md`** (+ `results/feature_inventory_1.5_vs_2.0.csv`,
  all 3016 features flagged per pipeline): formalizes why the two detectors differ and what that
  costs feature-wise. **1.5** = segment → contour → skeletonise (blobs, scale-tolerant, needs the
  80×80 CNN filter for debris, breaks on coils/overlap). **DT_C** = NN predicts an 8-dim eigenworm
  latent per worm directly → decoded to a 49-pt skeleton, no contour/segmentation step at all —
  natively survives coils and overlapping worms, intrinsic debris rejection, but scale-sensitive
  (`scale_factor:0.9`) and produces no width/area/contour.
- **Coverage result: DT_C fills 2315/3016 Tierpsy features (77%).** Everything skeleton-derived —
  posture/eigenworms (1016), locomotion (1133), length/path (86) — is populated identically by
  both pipelines (same feature code, `calculate_summaries`, run on each one's skeleton) and is
  directly comparable. The 701 NaN for DT_C are exactly the contour/segmentation-only features:
  448 blob, 120 width, 40 area, 93 food-edge/contour-path.
- **Practical takeaway for the density study:** behaviour readouts (posture, locomotion, length)
  are valid head-to-head; morphology (width/area) is 1.5-only — use skeleton `length` as the DT_C
  size proxy and exclude width-based features from any DT_C-vs-1.5 contrast. Reconfirms the
  eLife-filter asymmetry (needs `width_midbody`, NaN for DT_C → compare DT_C unfiltered).

### 2026-07-29 — DT_C summary builder extended to the full 880-arena, all-density export
- **`tools/build_dtc_summary_xlsx.py`** repointed at `dtc_scale09_all/featuresN` — the complete
  scale-fixed export, **all 880 arenas across all 4 densities (D1/D3/D10/D30)**, closing the gap
  flagged in the 2026-07-21 instructions (D10/D30 hadn't landed yet at that point).
  Full per-worm 3016-feature table split out to a companion CSV, `DTC_scale09_worms_all.csv`,
  so the main xlsx (`results/DTC_scale09_summary.xlsx`: README/Design/Counts/Videos/Worms-key)
  stays small and fast to open.
- **NEXT:** confirm on the 1.5 side that the full-density comparison
  (`compare_plate_auto_cnn_vs_manual.py`-style, DT_C as 7th method) has been re-run against this
  complete 880-arena set; chase the D30 under-detection / duplicate-split cleanup flagged
  2026-07-20; optional raw-vs-masked crowded spot-check.

### 2026-07-21 — INSTRUCTION (from 1.5 side): export landing OK; finish D10/D30 next
**Status seen from the 1.5 project:** the scale-fixed DT_C plate export is landing correctly at
`/data/recordings/MAT_validation_cnn/CMP__dtc_plate_filt__{features,filenames}.csv` (updated 08:03).
**461 arenas, `length_50th=1021µm` (scale_factor=0.9 confirmed working), unfiltered, D1(316)+D3(145)**
(24w 172, 96w 240, 35mm 25, 6w 24). Source `DT_C_cnn_subset/dtc_scale09_d13/`.
- **1.5 comparison already ran** on the available overlap: 235 matched D1/D3 arenas (∩ manual/auto/cnn).
  DT_C ≈ **9% median |%dev| from the manual gold** on the 2315 skeleton features it can compute
  (auto ~2%, CNN ~1.2%) — expected for a different detector; DT_C can't compute 701 (width/blob/area).
  This is NOT DT_C underperforming — its edge is coils + **D10/D30**, which aren't exported yet.
- **★ INSTRUCTIONS for the tierpsy_2.0 / Cheaha session:**
  1. **Finish D10/D30** (the crowded cases) — that's where DT_C is supposed to win and where the 1.5
     comparison most needs it. D1/D3 (sparse) is the least-interesting regime for DT_C.
  2. Keep exporting to the SAME `CMP__dtc_plate_filt` / `CMP__dtc_filt` names (the 1.5 tools read those);
     it will re-fold automatically. Note the run is **scale_factor=0.9** in this log (already done).
  3. Also emit the **per-worm `CMP__dtc_filt`** (trajectory) alongside plate, for the fragmentation /
     per-worm-count comparison (it updated too — 461-ish; good).
  4. Optional: a raw-vs-masked spot check on 1–2 crowded wells once D10/D30 lands (raw is on Cheaha).
- **NEXT (1.5 will do when D10/D30 arrives):** re-run `compare_plate_auto_cnn_vs_manual.py`-style 4-way
  incl. DT_C on the full density range; then the DT_C-specific coil/turn richness view.

### 2026-07-20 — ★★ SCALE FIX: `scale_factor: 0.9` fixes duplicates + length + fragmentation
- **Root cause found (Serhat's hypothesis, confirmed):** the model trained at **12.4 µm/px**; our
  rig is **11.12 µm/px** (finer) → worms appear **~12% bigger** to the net (measured 88 px vs the
  ~79 px it trained on). Our configs had `scale_factor: null` (no correction). The author's own
  debugging script hardcodes `scale_factor = 0.9 ≈ 11.12/12.4` for finer-than-Hydra data.
- **The oversize caused THREE problems at once** (diagnosed from the video Serhat watched —
  "double skeletons + colors changing"):
  1. **Duplicates** — net over-fires on one worm; NMS can't merge (double skeletons).
  2. **Length under-trace** — splines ~10% short.
  3. **Fragmentation** — flickery/duplicated detections break the tracker's identity.
- **Test (raw D30 arena `prep2_35mm_D30_02_TL`, Cheaha A100, job 39417028):** rerun with
  `scale_factor: 0.9`, all else identical. **Result vs baseline vs manual truth (27 worms, 24 max-conc):**
  | metric | manual | baseline(null) | **scale=0.9** |
  |---|---|---|---|
  | duplicate rate | — | 7.1% | **1.2%** |
  | max-concurrent (dedup) | 24 | 26 | **26** |
  | worm length | 1.08 mm | 0.97 mm | **1.06 mm** |
  | distinct track IDs | 27 | 268 | **54** |
- **Fragmentation is fixed at the SOURCE, not by relinking.** A custom dedup+Hungarian relink got
  baseline 268→168, but **scale=0.9 alone → 54** (native tracking). Relink on the *clean* scale-fixed
  output **hurt** (54→68): the native tierpsynn tracker (memory=15, merge window=50) already handles
  clean detections; my relink over-splits them. → **Recommendation: just set `scale_factor: 0.9`,
  keep native tracking.** (To close 54→27 further, tune native memory/merge, not bolt-on relink.)
- **Density study (163 arenas):** duplicates scale with crowding (D1 0% → D30 1.7%) — but that was
  all at scale=null. Fragmentation (ID-inflation) was high even at D1 (~6.8×) → NOT mainly crowding;
  it was the scale mismatch feeding the tracker bad detections. Expect the scale fix to help all densities.
- **DONE:** set `scale_factor: 0.9` in `params/MAT_NN_singlearena.json` + `MAT_NN_96well_nobg.json`.
  Validated on RAW; masked worms are the same px size so it should apply — **spot-check masked before
  committing the whole study.** Manual ground truth for a plate = `/trajectories_data.worm_label==1`
  in the 1.5 `Prep*/results/fullFOV|wells/S*/*_featuresN.hdf5`.
- **NEXT:** re-run the study arenas with `scale_factor: 0.9` (at least crowded/full-FOV); refresh CMP
  vs 1.5; masked spot-check. Figures/GIFs in `~/Desktop/DT_C_HPC_results/` (`DTC_D30_scalefix_compare.gif`).

### 2026-07-19 (b) — Sending ALL raw (fullFOV+wells) to Cheaha for raw-vs-masked test
- **Decision (Serhat):** run the full DT_C analysis on RAW mp4, not just the 167-subset — send
  ALL raw fullFOV + wells for Prep1/2/3 to Cheaha, **excluding the starved Prep1 6-well D30**.
  Motivation: masked hdf5 inherits Tierpsy's under-detection; raw is the independent input (esp.
  for crowded/overlap cases). NOTE the frame-846 coil recovery was proven ON masked, so masked
  isn't disqualified for isolated coils — raw matters mainly at high density/overlap.
- **Scope:** fullFOV + wells only (the analysis videos; NOT multiwell_src). **886 mp4, ~1.6 TB.**
  Sources: NAS for Prep1/2 (+ Prep3 wells), LOCAL for Prep3 fullFOV (faster). Dest:
  `cheaha:/scratch/turkmen/RawVideos_all/Prep<N>/<fullFOV|wells>/`.
- **★ Starved exclusion — naming gotcha:** the starved files are named `P1-6wD30_...` (underscore,
  no plate no.) inside session dir `S15_P1-6wD30-01`. A `P1-6wD30-*` (dash) pattern MISSES them.
  Correct rsync exclude = `*P1-6wD30*` (prep-specific → Prep2/3 fed 6wD30 kept). Verified: 6 starved
  mp4 excluded, P1-35D30 (fed) + Prep2/3 6wD30 (fed) preserved.
- **Transfer script:** `hpc/send_raw_to_cheaha.sh` — rsync, resumable, skips masked/results dirs.
  PREREQ: `ssh cheaha.rc.uab.edu true` (Duo) to seat the ControlMaster socket (currently EXPIRED),
  then run under tmux: `bash hpc/send_raw_to_cheaha.sh 2>&1 | tee ~/xfer_raw_cheaha.log`.
- **Next (on Cheaha):** detect DT_C on the raw; run the raw-vs-masked crowded (D10/D30) sanity
  test — if masked==raw detections, keep masked (convenient); else use raw for high density.

### 2026-07-19 — DT_C exported into 1.5 comparison format; results across 100 arenas
- **Full 107-arena masked batch done** on Cheaha (detect) + local features (60 wells + 47 D10/D30).
  **100 arenas** with features (~6 wells empty). Then submitted the **60 D1/D3 full-FOV** (masked,
  24 GB upload) to complete the 167 — detecting now. Also uploaded ALL **167 raw mp4 (508 GB)** to
  Cheaha `RawVideos_rawmp4/` for a future raw-vs-masked crowded test.
- **★ Exported DT_C → the 1.5 CMP format** per `notes/DTC_TO_TIERPSY_FORMAT.md`. Route: feed DT_C's
  `metadata_featuresN.hdf5` straight into Tierpsy `calculate_summaries` (tierpsynn vendors Tierpsy's
  feature code → identical defs). **Two fixes:** (1) DT_C writes `expected_fps` but not `fps` → add
  `fps=25` attr to `/trajectories_data` or the summary bails (0 worms). (2) eLife size filter is
  hardcoded to `['length','width_midbody']` (`parsers.py:243`); DT_C `width_midbody` is all-NaN
  (skeleton-only) → width filter drops everything → run **UNFILTERED** (§4 route b; width feats n/a).
- **Data files (100 arenas):** `/data/recordings/MAT_validation_cnn/CMP__dtc_filt__{features,filenames}.csv`
  (traj: 4933 worms × 3019 feats) + `CMP__dtc_plate_filt__*` (101 plate rows). Staging tree
  `/data/recordings/DTC_results/` (copies + fps attr). Format verified == CNN's.
- **★ Decision (Serhat): NO filters at all for DT_C** in the comparison. Edited 1.5
  `tools/build_cnn_comparison3.py`: added `traj_dtc`(clean=False)/`plate_dtc` as the 7th method,
  `load(clean=False)` skips merge/coil + coverage. Effect: merge/coil drops **0%** (DT_C coilers
  don't spike length — validates coil handling); coverage<375 would've dropped 72% (short tracks);
  we keep **all 4933**. → DT_C column will show more/shorter worms than coverage-filtered methods.
- **RESULTS (100 arenas, `~/Desktop/DT_C_HPC_results/`):** detection accurate through D10 (maxConc
  9–11 vs 10; 6-well ≥ 35mm), **D30 under-counts** (21–26 vs 30). **Coiling in 85/100** arenas —
  DT_C skeletonizes omega coils (the 1.5-fail case), incl. from masked hdf5. **Genuine 2-worm
  touches handled** (both skeletons kept distinct). Crowded-case artifacts seen: under-detection,
  duplicate (2 IDs/1 worm), split (1 worm/2 IDs). medLen ~1008 µm (matches 1.5). Figures/GIFs:
  fig_DTC_summary_100arenas, fig_touching_real, omega_coil GIFs, crossing/split examples.
- **NEXT:** finish D1/D3 detection → refresh CMP files to full ~160 → run `build_cnn_comparison3.py`
  (DT_C is 7th method). Optional: raw-vs-masked crowded test (raw already on Cheaha); investigate
  D30 under-detection + split/duplicate cleanup.

### 2026-07-18 (c) — CNN-subset comparison launched; Cheaha HPC; **Cheaha features-env bug**; omega WIN
- **Goal:** run DT_C on the SAME 167 arenas as the 1.5+CNN comparison subset
  (`~/projects/tierpsy-tracker-1.5/.../analysis/cnn_subset_arenas.csv`; 60 wells 24/96w +
  107 full-FOV 35mm/6w). Mapping in `hpc/subset_mapping.csv` (all 167 → masked hdf5).
- **Local well batch** (60) started, then MOVED to Cheaha for speed (parallel vs ~17h sequential).
- **Full-FOV (12.2 MP) OOMs the local 16 GB A4000 while the 1.5 job runs** → run on Cheaha.
  GPU *can* do 12 MP with `XLA_PYTHON_CLIENT_PREALLOCATE=false`; the local blocker is host RAM
  (1.5 CNN run uses ~23 GB of 32, no swap).
- **Cheaha setup:** env `DT_C` at `/home/turkmen/miniforge3/envs/DT_C`, code `/home/turkmen/
  tierpsy_tracker_2.0`, model checkpoint present. Data in `/scratch/turkmen/DT_C_cnn_subset/`.
  **JAX needs `module load CUDA/12.1.1` + `cuDNN/8.9.2.26-CUDA-12.1.1`** (local-CUDA jaxlib) or
  detection dies with "DNN library initialization failed". Partitions: amperenodes (A100) /
  pascalnodes (P100). **QOS caps ~4 concurrent GPU jobs** (`QOSMaxGRESPerUser`). SSH: Cheaha
  needs Duo (interactive) + load-balancer host-key quirk → `~/.ssh/config` has
  `UpdateHostKeys no` + ControlMaster (auth once, tools reuse socket). `run_dtc.sh` on Cheaha
  is STALE (dead /data/user paths); the miniforge env above is the working one.
- **★ ROOT-CAUSE BUG:** **the Cheaha DT_C env produces EMPTY features** (0 worms) for every
  arena — detection+tracking are fine (skeletonNN has all tracks), but `_process_skeletons`
  yields nothing. Cause = **dependency skew**: Cheaha has numba 0.65.1 / scipy 1.10.1 /
  pandas 1.5.0 vs the WORKING local env numba 0.64.0 / scipy 1.11.2 / pandas 1.5.3. Confirmed:
  running features LOCALLY on a Cheaha-detected skeleton → real worms (6). This also explains
  why Serhat's PREVIOUS Cheaha DT_C runs looked empty (he saw detections in the viewer).
- **★ WORKAROUND (in use): detect on Cheaha (GPU, parallel), extract features LOCALLY** (CPU-only:
  `CUDA_VISIBLE_DEVICES="" ... main_process_local.py --track_detect False --get_features True`).
  Ongoing loop `/tmp/feat_loop.sh` (log `/data/recordings/DT_C_local_feat/feat_loop.log`) rsyncs
  each skeletonNN back and runs features (-P5). Working tree `/data/recordings/DT_C_local_feat/`.
  FIX-LATER option: pin numba 0.64.0 / scipy 1.11.2 / pandas 1.5.3 in the Cheaha env.
- **★ OMEGA RESULT (the win):** on masked-hdf5 wells DT_C detects & **skeletonizes through omega
  coils** (head-tail/length down to 0.07, ~118-161 coiled frames on single worms) — the exact case
  1.5 fails. Proves the **masked/COMPRESS hdf5 does NOT skip omega bends** for individual coilers.
  Figures/GIF in `~/Desktop/DT_C_HPC_results/` (fig_omega_coil_check.png, omega_coil.gif,
  fig_skeletons_on_worms.png, fig_DTC_hpc_preliminary.png). Preliminary counts: wells give 2-3
  substantial worms, median length ~952 µm (matches 1.5 ~979). One caveat seen: DT_C sometimes
  MISSES a clear worm on masked input (low-contrast/edge). Overlap case (crowded D10/D30) still
  detecting — that's where masking might merge worms (open question).
- **NEXT:** let the feat loop finish all 107 → then (a) coil check on crowded D10/D30 (overlap +
  masking test), (b) full 1.5-vs-DT_C comparison on the shared arenas, (c) investigate missed-worm.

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
- **HOW to export DT_C into the 1.5 comparison format** is now fully specified:
  `notes/DTC_TO_TIERPSY_FORMAT.md` (skeleton→Tierpsy `_featuresN.hdf5` → exact
  `calculate_summaries` → `CMP__dtc_filt__*` / `CMP__dtc_plate_filt__*` in
  `/data/recordings/MAT_validation_cnn/`). This makes DeepTangle the 7th method in the
  1.5 `build_cnn_comparison3.py` comparison. Caveat flagged: skeleton-only DT_C fills the
  motion/curvature/length tierpsy-16 features but not the width ones (need widths/contour).

### 2026-07-18 — project created
- Spun off Tierpsy 2.0 work into its own project after establishing (in the 1.5 project)
  that DeepTangle targets our exact failure modes (overlap/coiling/high-density/debris).
- Wrote CLAUDE.md + notes/TIERPSY_2.0_OVERVIEW.md capturing what DeepTangle is, why it
  matters for the density study, key locations (code `~/tierpsy_tracker_2.0/`, env `DT_C`,
  GPU/JAX), and the next steps above.
- **Next:** Serhat will continue the 2.0 work in a new chat rooted in this folder.
