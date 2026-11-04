# End-to-end pipeline: recording → final comparison

Reconstructed 2026-08-20 by pulling the actual scripts that ran off Cheaha (they were
never checked into either repo — this doc + the copied `.q`/`.json` files close that gap).
Two separate projects, two separate Cheaha submission pipelines, chained together.

## Stage 0 — Recording
Rig acquisition. Out of scope for both repos.

## Stage 1 — Raw → masked + classical (Tierpsy 1.5, on Cheaha) — **tierpsy 1.5's own pipeline**
Scripts: `tierpsy-tracker-1.5/hpc/tierpsy_MAT.q` + `generate_tierpsy_list.sh`
(pulled from Cheaha `~turkmen/`, dated 2026-06-25/26 — never previously committed).
- `generate_tierpsy_list.sh` walks `~/Desktop/MAT Validation/3worms_per_plate/<format>/`
  for `*.mp4` without a matching `*_featuresN.hdf5`, writes the list, prints the `sbatch` line.
- `tierpsy_MAT.q` (array job, CPU, `partition=medium`, env `tierpsy`): runs `tierpsy_process`
  per video → writes `MaskedVideos/` (COMPRESS masked hdf5) + `Results/` (classical
  skeletons + `_featuresN.hdf5`) as siblings of the plate-format dir.
- **Gap — not scripted, needs Serhat:** (a) how raw mp4 gets from the rig onto Cheaha at
  `~/Desktop/MAT Validation/3worms_per_plate/...` in the first place, and (b) how
  `MaskedVideos/`+`Results/` get pulled back to the local box's
  `/data/recordings/MAT_validation/Prep<N>/{masked,results}/` (the canonical location per
  `tierpsy-tracker-1.5/ORGANIZATION.md`). Both looked like one-off manual steps. If this
  pipeline runs again, script these two transfers before relying on them.
  **(1.5 side still not scripted; the DT_C side below now is.)**

## Stage 2 — CNN is-worm retrack (local, NOT Cheaha)
`tierpsy-tracker-1.5/tools/retrack_cnn_all.sh`: reads `/data/recordings/MAT_validation`
(canonical masks, read-only), re-runs `tierpsy_process` with the CNN is-worm filter enabled,
writes to the **separate** tree `/data/recordings/MAT_validation_cnn/` (mirrors the same
`Prep<N>/masked/{fullFOV,wells}/...` layout, with its own `_skeletons.hdf5`/`_featuresN.hdf5`
per arena — this is a genuine second detector output, not just a filter column).

## Stage 2.5 — NEW recordings: local raw mp4 -> Cheaha -> submitted jobs (scripted 2026-09-03)
For any **future recording session** (not the historical Prep1/2/3 batch), use
`hpc/submit_new_recording.sh --local-src <DIR> --session <NAME>` (or the `/dtc-new-recording`
command) instead of the one-off `send_raw_to_cheaha.sh` + manual `sbatch`. It rsyncs the raw
mp4 to `cheaha:/scratch/turkmen/RawVideos_new/<session>/`, classifies fullFOV vs wells
(by `fullFOV/`/`wells/` subdirs if present, else by `_well<NN>.mp4` filename), builds the
video lists, and submits the generalized `dtc_all_fullfov.q`/`dtc_all_wells.q` detect jobs
followed by `dtc_features.q` chained with `--dependency=afterany`. Pull results back with
`hpc/sync_dtc_results.sh --session <NAME>` -> `/data/recordings/DT_C_new/<session>/Results_NN/`.
This only covers the DT_C slice (Stage 3+4 below); Stage 1 (1.5 raw->masked) is separate
and still has the unscripted gap noted above.

## Stage 3 — DT_C (tierpsy 2.0) detection, on Cheaha — **this project's pipeline**
Scripts: `hpc/dtc_all_fullfov.q`, `hpc/dtc_all_wells.q` (pulled from Cheaha
`/scratch/turkmen/RawVideos_all/`, dated 2026-07-20 — the ones that actually produced the
current 880-arena `dtc_scale09_all` export; **supersede** the older `hpc/detect_skeletons.q`
/`feature_calculations.q`/`HPC_RUNBOOK.md`, which were the first-pass 107-arena-only test).
- Input = **raw mp4** (not masked — see 2026-07-19(b) decision in `PROGRESS.md`), from
  `/scratch/turkmen/RawVideos_all/Prep<N>/{fullFOV,wells}/...`.
- Params = `params/MAT_NN_raw_bg_sf09.json` (pulled from Cheaha; **not** the two
  masked-input params already in git) — `remove_background: true` (DT_C does its own
  mean-bg subtraction on raw) + `scale_factor: 0.9` (the rig-vs-model µm/px fix).
- Full-FOV (35mm/6-well, 12.2 MP): `amperenodes`/`amperenodes-medium`, GPU, 64G mem, 3h cap.
- Wells (24/96-well crops): `pascalnodes`, GPU, 32G mem, 1.5h cap.
- Video lists: no generator script was saved — they were built with a plain `find`:
  ```bash
  find /scratch/turkmen/RawVideos_all/Prep*/fullFOV -name "*.mp4" | sort > video_list_fullfov.txt
  find /scratch/turkmen/RawVideos_all/Prep*/wells    -name "*.mp4" | sort > video_list_wells.txt
  cat video_list_fullfov.txt video_list_wells.txt > video_list_all.txt
  ```
- Submit: `sbatch --array=1-$(wc -l < video_list_fullfov.txt) dtc_all_fullfov.q`
  (same pattern for wells). Output → `Results_NN_all/<same relative path>/skeletonNN.hdf5`.

## Stage 4 — DT_C features, on Cheaha
Script: `hpc/dtc_features.q` (CPU, `partition=short`, env `DT_C`). Runs per-video AFTER
detection: checks `skeletonNN.hdf5` has a `splines_list` (skips if detection isn't done yet
or already has `metadata_featuresN.hdf5`), then `main_process_local.py --get_features True`.
**Open question, flag before reusing:** the 2026-07-18 session log documented the Cheaha
`DT_C` conda env as producing **empty features** (numba/scipy/pandas version skew vs the
working local env) and used a local-CPU-extraction workaround instead. This script runs
features directly on Cheaha and the resulting `dtc_scale09_all/featuresN/*.hdf5` are
confirmed non-empty/correct locally — so either that env got fixed since, or this script
got lucky on a subset. Verify the Cheaha `DT_C` env versions (numba 0.64.0/scipy
1.11.2/pandas 1.5.3 were the known-good local pins) before trusting a from-scratch rerun.

## Stage 5 — sync results back to the local box
```bash
rsync -avL cheaha:/scratch/turkmen/Results_NN_all/ \
  /data/recordings/DT_C_cnn_subset/dtc_scale09_all/skeletonNN/
# featuresN already lands via dtc_all_feat.tar.gz -> dtc_scale09_all/featuresN/
```

## Stage 6 — export to the comparison format
- DT_C → Tierpsy CMP format: `notes/DTC_TO_TIERPSY_FORMAT.md` (fps attr fix, unfiltered route)
  → `CMP__dtc_filt__*` / `CMP__dtc_plate_filt__*` in `/data/recordings/MAT_validation_cnn/`.
- Summary workbook: `tools/build_dtc_summary_xlsx.py` → `results/DTC_scale09_summary.xlsx`.
- 4/5-way comparison (manual/auto/cnn/DT_C): `tierpsy-tracker-1.5/tools/build_cnn_comparison3.py`,
  `compare_4way_with_dtc.py`.
- **Do not** build a copy-based per-arena bundle across methods — `tierpsy-tracker-1.5/
  ORGANIZATION.md` §7 mandates single-canonical-copy-per-method (no duplicate index folder);
  use/extend `experiments/mat_validation/analysis/method_comparison_manifest.csv` instead.

## Summary: what's actually in git now vs. what's still cluster-only
| stage | script | now in git? |
|---|---|---|
| 1 (1.5 raw→masked, Cheaha) | `tierpsy_MAT.q`, `generate_tierpsy_list.sh` | ✅ now, `tierpsy-tracker-1.5/hpc/` |
| 2 (CNN retrack, local) | `retrack_cnn_all.sh` | already was, `tierpsy-tracker-1.5/tools/` |
| 3 (DT_C detect, Cheaha) | `dtc_all_fullfov.q`, `dtc_all_wells.q` | ✅ now, `tierpsy_2.0/hpc/` |
| 4 (DT_C features, Cheaha) | `dtc_features.q` | ✅ now, `tierpsy_2.0/hpc/` |
| params (DT_C raw input) | `MAT_NN_raw_bg_sf09.json` | ✅ now, `tierpsy_2.0/params/` |
