#!/usr/bin/env bash
# Scale-factor test: upload a few videos ONCE, then run DT_C detection+features at several scale factors
# (one Cheaha session per scale, videos shared by symlink, as in the FoodSourcesAging scale tests).
#   ssh turkmen@cheaha.rc.uab.edu true         # approve Duo first
#   bash hpc/submit_scaletest.sh
# Edit the two blocks below for another test.  Results: /scratch/turkmen/Results_NN_new/<PREFIX>_<day>_sf<NNN>/
set -euo pipefail
HOST="turkmen@cheaha.rc.uab.edu"; RR="/scratch/turkmen/RawVideos_new"; PREFIX="FADaging_scaletest"; MEDIA="$RR/${PREFIX}_media"
BASE="params/MAT_NN_raw_nobg_sf110.json"      # background off; only scale_factor is changed
D01=/mnt/mat-nas/20261205_152525_Serhat_Fatty_acid_desaturase_mutants_aging_study_D01_r1
D03=/data/recordings/20261207_112031_Serhat_Fatty_acid_desaturase_mutants_aging_study_D03_r1
declare -A VIDS=(
  [D01]="$D01/20261205_1525_44_TL_N2_D01_r1.mp4 $D01/20261205_1525_42_BR_fat3_D01_r1.mp4"
  [D03]="$D03/20261207_1120_83_BM_N2_D03_r1.mp4 $D03/20261207_1120_21_BL_fat3_D03_r1.mp4" )
declare -A SCALES=( [D01]="0.9 1.0 1.1 1.2" [D03]="0.7 0.8 0.9 1.0" )

ssh -o BatchMode=yes -o ConnectTimeout=10 "$HOST" true || { echo "no live Cheaha connection: run ssh $HOST true"; exit 1; }
TMP=$(mktemp -d)
echo "=== 1. upload videos once -> $MEDIA ==="
for day in D01 D03; do for v in ${VIDS[$day]}; do
  stem=$(basename "$v" .mp4); ssh "$HOST" "mkdir -p '$MEDIA/$stem'"
  rsync -a --partial --info=stats0,progress2 --human-readable "$v" "$HOST:$MEDIA/$stem/$stem.mp4"
done; done
echo "=== 2. one session per scale ==="
for day in D01 D03; do for sc in ${SCALES[$day]}; do
  tag=$(printf 'sf%03d' "$(python3 -c "print(round($sc*100))")"); sess="${PREFIX}_${day}_${tag}"; S="$RR/$sess"
  python3 - "$BASE" "$sc" "$TMP/$sess.json" <<'PY'
import json,sys; p=json.load(open(sys.argv[1])); p["scale_factor"]=float(sys.argv[2]); p["remove_background"]=False; json.dump(p,open(sys.argv[3],"w"),indent=4)
PY
  ssh "$HOST" "mkdir -p '$S'"; scp -q "$TMP/$sess.json" "$HOST:$S/params.json"; scp -q hpc/dtc_all_fullfov.q hpc/dtc_features.q "$HOST:$S/"
  ssh "$HOST" bash -s -- "$S" "$MEDIA" "$(for v in ${VIDS[$day]}; do basename "$v" .mp4; done | tr '\n' ' ')" <<'REMOTE'
set -euo pipefail; S="$1"; MEDIA="$2"; shift 2; cd "$S"; mkdir -p logs; : > video_list_fullfov.txt
for stem in "$@"; do mkdir -p "$stem"; ln -sfn "$MEDIA/$stem/$stem.mp4" "$stem/$stem.mp4"; echo "$S/$stem/$stem.mp4" >> video_list_fullfov.txt; done
cp video_list_fullfov.txt video_list_all.txt; : > video_list_wells.txt
REMOTE
  n=$(ssh "$HOST" "wc -l < '$S/video_list_fullfov.txt'")
  jd=$(ssh "$HOST" "cd '$S' && sbatch --parsable --array=1-$n --export=ALL,LIST=$S/video_list_fullfov.txt,PARAMS=$S/params.json dtc_all_fullfov.q")
  jf=$(ssh "$HOST" "cd '$S' && sbatch --parsable --array=1-$n --dependency=afterany:$jd --export=ALL,LIST=$S/video_list_all.txt,PARAMS=$S/params.json dtc_features.q")
  echo "  $sess  scale $sc  detect $jd  features $jf"
done; done
echo "=== DONE ==="
