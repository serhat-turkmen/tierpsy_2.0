#!/bin/bash
#SBATCH --job-name=CODEC_DET
#SBATCH --partition=amperenodes,amperenodes-medium
#SBATCH --gres=gpu:1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=64G
#SBATCH --time=4:00:00
#SBATCH --output=/scratch/turkmen/codec_test/logs/%x_%A_%a.out
# One array task per variant: DT_C detect+track (skeletonNN.hdf5) with that variant's params.
T=${T:-/scratch/turkmen/codec_test}
NAME=$(cut -f1 $T/variants.tsv | sed -n "${SLURM_ARRAY_TASK_ID}p")
VID=$T/RawVideos/$NAME/$NAME.mp4; PARAMS=$T/params/$NAME.json
[ -e "$VID" ] || { echo "missing $VID"; exit 1; }
echo "$NAME $(hostname)"; date
nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -l 15 > $T/logs/gpumem_$(basename $T)_$NAME.csv &   # peak GPU mem
MON=$!
source /home/turkmen/miniforge3/etc/profile.d/conda.sh
conda activate DT_C
module load CUDA/12.1.1
module load cuDNN/8.9.2.26-CUDA-12.1.1
export XLA_PYTHON_CLIENT_PREALLOCATE=false HDF5_USE_FILE_LOCKING=FALSE
python /home/turkmen/tierpsy_tracker_2.0/tierpsynn/processing/main_process_local.py \
  --input_vid "$VID" --params_well "$PARAMS" \
  --track_detect True --apply_spline True --get_features False
echo "done rc=$?"; date
kill $MON 2>/dev/null; echo "peak_gpu_mem_MiB=$(sort -n $T/logs/gpumem_$(basename $T)_$NAME.csv | tail -1)"
