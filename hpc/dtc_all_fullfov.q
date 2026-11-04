#!/bin/bash
#SBATCH --job-name=DTC_FF
#SBATCH --partition=amperenodes,amperenodes-medium
#SBATCH --gres=gpu:1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=64G
#SBATCH --time=3:00:00
#SBATCH --output=%x_%A_%a.out
#SBATCH --error=%x_%A_%a.err
# Generalized (2026-09-03) for submit_new_recording.sh: LIST/PARAMS come in via
# `sbatch --export=LIST=...,PARAMS=...` from the orchestrator, with the original
# 880-arena production paths kept as defaults so old manual invocations still work.
LIST="${LIST:-/scratch/turkmen/RawVideos_all/video_list_fullfov.txt}"
PARAMS="${PARAMS:-/scratch/turkmen/DT_C_cnn_subset/MAT_NN_raw_bg_sf09.json}"
VID=$(sed -n "${SLURM_ARRAY_TASK_ID}p" "$LIST")
[ -z "$VID" ] && { echo "no video"; exit 1; }
echo "TASK $SLURM_ARRAY_TASK_ID $(hostname): $VID"; date
source /home/turkmen/miniforge3/etc/profile.d/conda.sh
conda activate DT_C
module load CUDA/12.1.1
module load cuDNN/8.9.2.26-CUDA-12.1.1
export XLA_PYTHON_CLIENT_PREALLOCATE=false
export HDF5_USE_FILE_LOCKING=FALSE
python /home/turkmen/tierpsy_tracker_2.0/tierpsynn/processing/main_process_local.py \
  --input_vid "$VID" --params_well "$PARAMS" \
  --track_detect True --apply_spline True --get_features False
echo "done rc=$?"; date
