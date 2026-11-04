#!/usr/bin/env bash
# End-to-end: local raw mp4 (a new recording session) -> Cheaha -> DT_C detect+features
# sbatch jobs, chained. Generalizes the one-off send_raw_to_cheaha.sh + the manual
# "edit the .q files, sbatch by hand" steps in hpc/HPC_RUNBOOK.md into one command,
# for any FUTURE recording session (not tied to Prep1/2/3).
#
# Closes the "Stage 0 gap" flagged in notes/END_TO_END_PIPELINE.md: how raw mp4 gets
# from the rig/local box onto Cheaha, and how detect+features get submitted, chained.
#
# USAGE:
#   ssh cheaha.rc.uab.edu true          # approve Duo first, seats the ControlMaster socket
#   bash hpc/submit_new_recording.sh --local-src /path/to/session/raw --session Prep4_20260903
#
# The local source dir may either:
#   (a) already be split into fullFOV/ and wells/ subdirs (the RAW_DATA_LOCATIONS.md
#       convention), or
#   (b) be flat -- files are then classified by filename: anything matching
#       *_well<NN>.mp4 -> wells (24/96-well crops), everything else -> fullFOV (35mm/6-well).
#
# Remote layout created on Cheaha (the "RawVideos" substring is REQUIRED -- tierpsynn's
# _initialise_parameters() does a literal string-replace RawVideos->Results_NN on the
# path to decide where output goes; see tierpsynn/helper/pre_processing.py:225).
# The script also reorganizes each mp4 into its own <stem>/<stem>.mp4 subfolder (step 3)
# because the output filename is fixed per parent folder (skeletonNN.hdf5, not video-named)
# -- a raw session's multiple cameras/wells sharing one folder would otherwise clobber each
# other's output when array jobs run in parallel (see notes/HOW_TO_RUN_DTC.md #9):
#   /scratch/turkmen/RawVideos_new/<session>/{fullFOV,wells}/*.mp4
#   /scratch/turkmen/RawVideos_new/<session>/params.json           (copy of --params)
#   /scratch/turkmen/RawVideos_new/<session>/video_list_{fullfov,wells,all}.txt
#   -> results land at /scratch/turkmen/Results_NN_new/<session>/... automatically.
set -euo pipefail

HOST="turkmen@cheaha.rc.uab.edu"
REMOTE_ROOT="/scratch/turkmen/RawVideos_new"
PARAMS="params/MAT_NN_raw_bg_sf09.json"   # raw-input params: remove_background + scale_factor:0.9
LOCAL_SRC=""
SESSION=""

while [ $# -gt 0 ]; do
  case "$1" in
    --local-src) LOCAL_SRC="$2"; shift 2 ;;
    --session)   SESSION="$2"; shift 2 ;;
    --params)    PARAMS="$2"; shift 2 ;;
    --host)      HOST="$2"; shift 2 ;;
    --remote-root) REMOTE_ROOT="$2"; shift 2 ;;
    *) echo "unknown arg: $1"; exit 1 ;;
  esac
done

[ -z "$LOCAL_SRC" ] && { echo "ERROR: --local-src DIR required"; exit 1; }
[ -z "$SESSION" ]   && { echo "ERROR: --session NAME required (e.g. Prep4_20260903)"; exit 1; }
[ -d "$LOCAL_SRC" ] || { echo "ERROR: $LOCAL_SRC not a directory"; exit 1; }
[ -f "$PARAMS" ]    || { echo "ERROR: params file not found: $PARAMS"; exit 1; }

REMOTE_SESSION="$REMOTE_ROOT/$SESSION"

echo "=== 0. checking Cheaha connection ==="
if ! ssh -o BatchMode=yes -o ConnectTimeout=10 "$HOST" true 2>/dev/null; then
  echo "ERROR: no live Cheaha connection (Duo not seated for this ControlMaster socket)."
  echo "  Run first (approve Duo):   ssh $HOST true"
  echo "  then re-run this script."
  exit 1
fi

echo "=== 1. transferring raw mp4: $LOCAL_SRC -> $HOST:$REMOTE_SESSION ==="
ssh "$HOST" "mkdir -p '$REMOTE_SESSION'"
rsync -a --partial --info=progress2 --human-readable \
  --include='*/' --include='*.mp4' --exclude='*' --prune-empty-dirs \
  "$LOCAL_SRC/" "$HOST:$REMOTE_SESSION/"

N_MP4=$(ssh "$HOST" "find '$REMOTE_SESSION' -iname '*.mp4' | wc -l")
echo "-> $N_MP4 mp4 on Cheaha at $REMOTE_SESSION"
[ "$N_MP4" -eq 0 ] && { echo "ERROR: no mp4 transferred, aborting."; exit 1; }

echo "=== 2. shipping params + job scripts ==="
scp "$PARAMS" "$HOST:$REMOTE_SESSION/params.json"
scp hpc/dtc_all_fullfov.q hpc/dtc_all_wells.q hpc/dtc_features.q "$HOST:$REMOTE_SESSION/"

echo "=== 3. one-video-per-folder reorg + classifying fullFOV vs wells + video lists (on Cheaha) ==="
# shellcheck disable=SC2087
ssh "$HOST" bash -s -- "$REMOTE_SESSION" <<'REMOTE_EOF'
set -euo pipefail
SESSION_DIR="$1"
cd "$SESSION_DIR"
mkdir -p logs

# tierpsynn's output dir/filename is fixed per PARENT folder of the input video
# (skeletonNN.hdf5, metadata_featuresN.hdf5 -- not named after the video), so any
# two mp4 sharing a folder clobber each other's output when run in parallel. A raw
# recording session packs multiple cameras (fullFOV: BL/BR/TL/TR/TM/BM) or many
# wells directly in one folder, so reorg each mp4 into its own <stem>/<stem>.mp4
# subfolder first (idempotent -- skips files already correctly nested).
find . -iname '*.mp4' | while IFS= read -r f; do
  d=$(dirname "$f"); b=$(basename "$f"); stem="${b%.*}"
  if [ "$(basename "$d")" != "$stem" ]; then
    mkdir -p "$d/$stem"
    mv "$f" "$d/$stem/$b"
  fi
done

if [ -d fullFOV ] || [ -d wells ]; then
  find fullFOV -iname '*.mp4' 2>/dev/null | sort > video_list_fullfov.txt || true
  find wells    -iname '*.mp4' 2>/dev/null | sort > video_list_wells.txt   || true
else
  find . -iname '*.mp4' | { grep -iE '_well[0-9]+\.mp4$' || true; } | sort > video_list_wells.txt
  find . -iname '*.mp4' | { grep -ivE '_well[0-9]+\.mp4$' || true; } | sort > video_list_fullfov.txt
fi
# absolute paths (sbatch jobs cd elsewhere)
sed -i "s#^\./#$SESSION_DIR/#; s#^fullFOV#$SESSION_DIR/fullFOV#; s#^wells#$SESSION_DIR/wells#" \
  video_list_fullfov.txt video_list_wells.txt
cat video_list_fullfov.txt video_list_wells.txt > video_list_all.txt
echo "fullFOV: $(wc -l < video_list_fullfov.txt)   wells: $(wc -l < video_list_wells.txt)   total: $(wc -l < video_list_all.txt)"
REMOTE_EOF

echo "=== 4. submitting sbatch array jobs (on Cheaha) ==="
JOB_IDS=""
N_FF=$(ssh "$HOST" "wc -l < '$REMOTE_SESSION/video_list_fullfov.txt'")
N_WELL=$(ssh "$HOST" "wc -l < '$REMOTE_SESSION/video_list_wells.txt'")

if [ "$N_FF" -gt 0 ]; then
  JID_FF=$(ssh "$HOST" "cd '$REMOTE_SESSION' && sbatch --parsable --array=1-$N_FF \
    --export=ALL,LIST=$REMOTE_SESSION/video_list_fullfov.txt,PARAMS=$REMOTE_SESSION/params.json \
    dtc_all_fullfov.q")
  echo "  fullFOV detect job: $JID_FF ($N_FF videos)"
  JOB_IDS="$JOB_IDS:$JID_FF"
fi
if [ "$N_WELL" -gt 0 ]; then
  JID_WELL=$(ssh "$HOST" "cd '$REMOTE_SESSION' && sbatch --parsable --array=1-$N_WELL \
    --export=ALL,LIST=$REMOTE_SESSION/video_list_wells.txt,PARAMS=$REMOTE_SESSION/params.json \
    dtc_all_wells.q")
  echo "  wells detect job:   $JID_WELL ($N_WELL videos)"
  JOB_IDS="$JOB_IDS:$JID_WELL"
fi

N_ALL=$((N_FF + N_WELL))
if [ "$N_ALL" -gt 0 ] && [ -n "$JOB_IDS" ]; then
  DEP="${JOB_IDS#:}"
  JID_FEAT=$(ssh "$HOST" "cd '$REMOTE_SESSION' && sbatch --parsable --array=1-$N_ALL \
    --dependency=afterany:$DEP \
    --export=ALL,LIST=$REMOTE_SESSION/video_list_all.txt,PARAMS=$REMOTE_SESSION/params.json \
    dtc_features.q")
  echo "  features job:       $JID_FEAT (depends on: $DEP)"
fi

echo "=== DONE ==="
echo "Session dir on Cheaha: $HOST:$REMOTE_SESSION"
echo "Results will land at:  $HOST:$(echo "$REMOTE_SESSION" | sed 's#RawVideos#Results_NN#')"
echo "Monitor:  ssh $HOST squeue -u turkmen"
echo "When done, pull results back with:  bash hpc/sync_dtc_results.sh --session $SESSION"
