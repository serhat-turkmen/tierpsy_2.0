#!/bin/bash
#SBATCH --job-name=CODEC_FEAT
#SBATCH --partition=short
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=2:00:00
#SBATCH --output=/scratch/turkmen/codec_test/logs/%x_%A_%a.out
T=${T:-/scratch/turkmen/codec_test}
NAME=$(cut -f1 $T/variants.tsv | sed -n "${SLURM_ARRAY_TASK_ID}p")
VID=$T/RawVideos/$NAME/$NAME.mp4; PARAMS=$T/params/$NAME.json
source /home/turkmen/miniforge3/etc/profile.d/conda.sh
conda activate DT_C
export HDF5_USE_FILE_LOCKING=FALSE
python /home/turkmen/tierpsy_tracker_2.0/tierpsynn/processing/main_process_local.py \
  --input_vid "$VID" --params_well "$PARAMS" \
  --track_detect False --get_features True --apply_spline True
echo "FEAT rc=$?"
