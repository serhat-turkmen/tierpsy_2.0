#!/bin/bash
#SBATCH --job-name=DTC_FEAT
#SBATCH --partition=short
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=2:00:00
#SBATCH --output=/scratch/turkmen/RawVideos_all/logs/feat_%A_%a.out
#SBATCH --error=/scratch/turkmen/RawVideos_all/logs/feat_%A_%a.err
LIST=/scratch/turkmen/RawVideos_all/video_list_all.txt
VID=$(sed -n "${SLURM_ARRAY_TASK_ID}p" "$LIST")
SKDIR=$(dirname "$(echo "$VID" | sed 's#RawVideos_all#Results_NN_all#')")
SK="$SKDIR/skeletonNN.hdf5"
[ -f "$SKDIR/metadata_featuresN.hdf5" ] && { echo "already done"; exit 0; }
source /home/turkmen/miniforge3/etc/profile.d/conda.sh
conda activate DT_C
export HDF5_USE_FILE_LOCKING=FALSE
python -c "import h5py,sys; h5py.File('$SK','r')['splines_list']" 2>/dev/null || { echo "skeleton not ready -> skip"; exit 0; }
python /home/turkmen/tierpsy_tracker_2.0/tierpsynn/processing/main_process_local.py \
  --input_vid "$VID" --params_well /scratch/turkmen/DT_C_cnn_subset/MAT_NN_raw_bg_sf09.json \
  --track_detect False --get_features True --apply_spline True
echo "FEAT rc=$?"
