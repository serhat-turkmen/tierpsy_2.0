> **SUPERSEDED (2026-08-20):** this was the first-pass 107-arena-subset plan. The scripts
> that actually ran the full 880-arena, all-density production job are
> `dtc_all_fullfov.q` / `dtc_all_wells.q` / `dtc_features.q` (this dir) + `params/
> MAT_NN_raw_bg_sf09.json` (raw-video input, not masked) — see `notes/END_TO_END_PIPELINE.md`
> for the current full pipeline. Kept below for history / the HPC-basics explanation.

# DT_C on UAB Cheaha — full-FOV (35mm + 6-well) runbook

Goal: run DeepTangle (DT_C) on the **107 full-FOV arenas** (35mm + 6-well, 12.2 MP each)
of the CNN comparison subset. These are too big for the local 16 GB A4000 while the 1.5
extraction is running, so they run on Cheaha (GPU array jobs). The 60 well-crops
(24/96-well) are run locally (see main PROGRESS.md).

D10/D30 (the crowded/coiling cases — the whole point of DT_C) are 47 of these 107.

## What travels HOW
- **Via git (this repo):** this runbook, `params/MAT_NN_singlearena.json`, file lists
  (`fullfov_files.txt`, `d10_d30_files.txt`), `subset_mapping.csv`, the `.q` job scripts.
- **NOT via git (transfer separately):**
  - **Data:** 52.4 GB of masked hdf5 (107 files) — rsync/Globus to Cheaha scratch.
  - **Model checkpoint:** `tierpsynn/extras/models/parameters_Final_mixed_train_data_wt_hand_ann_pca_92_epochs_250_2024-04-19_96_cutoff/`
    (arrays.npy 189 MB + tree.pkl + eigenworms_transform.npy). CONFIRM it exists on Cheaha
    (it's a Zenodo download, not in the code repo). If missing: Zenodo record 14517883, DT_C_data_model.zip.

## Prereqs on Cheaha (you said these exist)
- Account + GPU partition access.
- `DT_C` conda env (py3.10, jax 0.4.13 cuda12/cudnn89) with `tierpsynn` installed (`ProcessLocal --help` works).
- The model checkpoint in place (see above).

## Step 1 — transfer data (run FROM the local analysis box)
The local staging tree already has each arena as `RawVideos/<arena_id>/<arena_id>.hdf5`
(symlinks). rsync with `-L` to copy the real file content into the tree on Cheaha:
```bash
# EDIT these:
CHEAHA=BLAZERID@cheaha.rc.uab.edu
DEST=/scratch/$USER/DT_C_cnn_subset            # or /data/user/$USER/...
rsync -avL --progress \
  /data/recordings/DT_C_cnn_subset/fullFOV_RawVideos/ \
  $CHEAHA:$DEST/RawVideos/
```
(For D10/D30 only first, transfer just those 47 — filter fullFOV_RawVideos to the ids in
`d10_d30_files.txt`, or transfer all 107 and submit a subset array.)

## Step 2 — generate command lists (ON Cheaha, in the DT_C env)
`ProcessLocal --process_type HPC` writes per-video command lists instead of running them:
```bash
conda activate DT_C
cd $DEST
ProcessLocal \
  --input_vid "$DEST/RawVideos" \
  --params_well "<path>/params/MAT_NN_singlearena.json" \
  --apply_spline True --process_type HPC \
  --track_detect True --post_process True \
  --file_extension "*.hdf5"
# -> writes $DEST/log/detect_track_<date>.txt and features_<date>.txt
#    (each line is one `tierpsynn_process ...` command; also creates Results_NN/)
```
IMPORTANT: `--input_vid` path must contain `RawVideos`; output goes to sibling `Results_NN/`.

## Step 3 — submit the array jobs (ON Cheaha)
Detection = GPU array; features = CPU array. Adapt the two `.q` files first:
- **Partition names:** the shipped files use `--partition=gpu` / `cpu`. Cheaha GPU partitions
  are typically `pascalnodes` / `amperenodes`; CPU `express`/`short`/`medium`. EDIT to match.
- Add `#SBATCH --account=<your_account>` if your cluster requires it.
- `--mem=32G` is set; full-FOV should fit (big-mem nodes fine).

```bash
N=$(wc -l < $DEST/log/detect_track_<date>.txt)
sbatch --array=1-$N detect_skeletons.q   $DEST/log/detect_track_<date>.txt
# after detection finishes:
M=$(wc -l < $DEST/log/features_<date>.txt)
sbatch --array=1-$M feature_calculations.q $DEST/log/features_<date>.txt
```

## Step 4 — bring results back
Outputs: `$DEST/Results_NN/<arena>/{skeletonNN.hdf5, metadata_featuresN.hdf5}`.
rsync `Results_NN/` back to `/data/recordings/DT_C_cnn_subset/Results_NN/` on the local box
so the 1.5-vs-DT_C comparison can run on the full 167 in one place.

## Params note
`MAT_NN_singlearena.json`: 11.12 µm/px, brightfield, single arena (MWP_mapping=""),
remove_background=false (masked input already bg-removed), expected_fps=25. Works for all
cropped/single-arena MAT inputs incl. 35mm & 6-well full-FOV.

## Continuing with Claude on Cheaha
`git clone <repo> && cd tierpsy_2.0 && claude` → it reads CLAUDE.md + PROGRESS.md + this
runbook. Point it at `$DEST` (the transferred data) and it can drive steps 2–4.
