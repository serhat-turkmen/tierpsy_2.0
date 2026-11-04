#!/bin/bash
# size-normalised feature set for the given days: normalise -> tierpsy_256 summary -> path features from the body-length grid
source ~/miniconda3/etc/profile.d/conda.sh; conda activate tierpsy; cd "$(dirname "$0")"
for D in "$@"; do
  d=$(echo $D | tr A-Z a-z)
  [ -d ~/dtc_${d}_norm ] && [ $(find ~/dtc_${d}_norm -name metadata_featuresN.hdf5 | wc -l) -ge 9 ] || python normalize_features.py $D
  rm -rf tierpsy256_${d}_norm; DAY=$D TAG=norm python d01_heatmap.py
  python summaries_all.py $D           # full summary (body-length path features) needed by fix_norm_path
  python fix_norm_path.py $D
done
