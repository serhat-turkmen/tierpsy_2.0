#!/bin/bash
# Run DT_C (detect + features) on ONE mp4 on this PC's free GPU (GPU 1).
#   bash run_dtc_local.sh <video.mp4> <params.json> <work_dir>
# Results land in <work_dir>/Results_NN/<stem>/{skeletonNN.hdf5,metadata_featuresN.hdf5}
# (tierpsynn replaces the literal "RawVideos" in the path with "Results_NN", so the video is linked
#  into <work_dir>/RawVideos/<stem>/). Cropped D01 clips fit in 16 GB; full-frame 4024x3036 raw does not.
# Survive a terminal crash:  systemd-run --user --unit=dtc_local bash run_dtc_local.sh ...
set -e
VID=$(readlink -f "$1"); PARAMS=$(readlink -f "$2"); WORK=$3
STEM=$(basename "$VID" .mp4)
mkdir -p "$WORK/RawVideos/$STEM"; ln -sf "$VID" "$WORK/RawVideos/$STEM/$STEM.mp4"
source ~/miniconda3/etc/profile.d/conda.sh; conda activate DT_C
export CUDA_VISIBLE_DEVICES=1 HDF5_USE_FILE_LOCKING=FALSE XLA_PYTHON_CLIENT_PREALLOCATE=false  # 1.05 upscales frames; default 75% prealloc OOMs
python ~/tierpsy_tracker_2.0/tierpsynn/processing/main_process_local.py \
  --input_vid "$WORK/RawVideos/$STEM/$STEM.mp4" --params_well "$PARAMS" \
  --track_detect True --get_features True --apply_spline True
echo "done rc=$? -> $WORK/Results_NN/$STEM"
