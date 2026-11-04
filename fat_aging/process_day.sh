#!/bin/bash
# One age day end-to-end after its Cheaha DT_C run (background off; D04+ scale = 970 / plate median length):  bash process_day.sh D04
# pull -> clean_tracks -> tierpsy_256 summary + group stats (raw) -> per-worm length normalisation + summary + stats (norm)
# -> all cross-day figures -> optimized_report.html. Each step skips work that already exists.
set -e
D=$1; d=$(echo $D | tr A-Z a-z); HERE="$(cd "$(dirname "$0")" && pwd)"; cd "$HERE"
source ~/miniconda3/etc/profile.d/conda.sh; conda activate tierpsy
echo "== $D: pull"; mkdir -p ~/dtc_${d}_nobg
if [ $(find ~/dtc_${d}_nobg -name metadata_featuresN.hdf5 | wc -l) -lt 9 ]; then        # D04 is assembled locally (size rule, see README)
for dir in $(ssh turkmen@cheaha.rc.uab.edu "ls -d /scratch/turkmen/Results_NN_new/FATaging_${D}_*sizerule /scratch/turkmen/Results_NN_new/FATaging_${D}rot_*sizerule 2>/dev/null"); do
  rsync -aqL --include='*/' --include='metadata_featuresN.hdf5' --exclude='*' turkmen@cheaha.rc.uab.edu:$dir/ ~/dtc_${d}_nobg/$(basename $dir)/
done; fi
echo "   $(find ~/dtc_${d}_nobg -name metadata_featuresN.hdf5 | wc -l) videos"
echo "== $D: clean";       rm -rf ~/dtc_${d}_nobg_clean; python clean_tracks.py ~/dtc_${d}_nobg ~/dtc_${d}_nobg_clean 2>&1 | grep -v -i -E "warn|errstate" | grep -o "'video': '[^']*'.*'dropped_still': [0-9]*" | sed "s/'individuals_all.*'dropped_still'/ still/"
echo "== $D: raw summary"; rm -rf tierpsy256_${d}_nobg_clean; DAY=$D TAG=nobg_clean python d01_heatmap.py 2>&1 | grep -v -i warn | tail -n1
echo "== $D: raw stats";   DAY=$D python d01_group_stats.py 2>&1 | grep -v -i warn | head -n1
echo "== $D: normalised";  rm -rf ~/dtc_${d}_norm; bash run_norm_pipeline.sh $D 2>&1 | grep -E "videos ok|path features" | cut -c1-80
echo "== $D: norm stats";  DAY=$D TAG=norm python d01_group_stats.py 2>&1 | grep -v -i warn | head -n1
echo "== figures + report"
for T in nobg_clean norm; do
  TAG=$T python plot_domains.py >/dev/null 2>&1; TAG=$T python plot_volcano_pca.py >/dev/null 2>&1
  for s in FAT-4 FAT-1; do TAG=$T python plot_catchup.py $s 2>&1 | grep -E "^FAT" | sed "s/^/   $T /"; done
done
python build_optimized_report.py 2>&1 | grep -v -i warn | tail -n1
echo "== $D done"
