#!/bin/bash
#SBATCH --job-name=DTC_FEAT
#SBATCH --partition=short
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=2:00:00
#SBATCH --output=%x_%A_%a.out
#SBATCH --error=%x_%A_%a.err
# Generalized (2026-09-03) for submit_new_recording.sh: LIST/PARAMS come in via
# `sbatch --export=LIST=...,PARAMS=...` from the orchestrator, with the original
# 880-arena production paths kept as defaults so old manual invocations still work.
# RawVideos->Results_NN is a literal substring replace (matches tierpsynn's own
# pre_processing._initialise_parameters), not hardcoded to "_all" like the old version.
LIST="${LIST:-/scratch/turkmen/RawVideos_all/video_list_all.txt}"
PARAMS="${PARAMS:-/scratch/turkmen/DT_C_cnn_subset/MAT_NN_raw_bg_sf09.json}"
VID=$(sed -n "${SLURM_ARRAY_TASK_ID}p" "$LIST")
[ -z "$VID" ] && { echo "no video"; exit 1; }
SKDIR=$(dirname "$(echo "$VID" | sed 's#RawVideos#Results_NN#')")
SK="$SKDIR/skeletonNN.hdf5"
[ -f "$SKDIR/metadata_featuresN.hdf5" ] && { echo "already done"; exit 0; }
source /home/turkmen/miniforge3/etc/profile.d/conda.sh
conda activate DT_C
export HDF5_USE_FILE_LOCKING=FALSE
python -c "import h5py,sys; h5py.File('$SK','r')['splines_list']" 2>/dev/null || { echo "skeleton not ready -> skip"; exit 0; }
python /home/turkmen/tierpsy_tracker_2.0/tierpsynn/processing/main_process_local.py \
  --input_vid "$VID" --params_well "$PARAMS" \
  --track_detect False --get_features True --apply_spline True
echo "FEAT rc=$?"
