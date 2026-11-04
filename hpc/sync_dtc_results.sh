#!/usr/bin/env bash
# Pull a submit_new_recording.sh session's DT_C results back from Cheaha to the local box.
# Stage 5 of notes/END_TO_END_PIPELINE.md, generalized for a named session instead of the
# one-off dtc_scale09_all batch.
#
# USAGE:
#   bash hpc/sync_dtc_results.sh --session Prep4_20260903
set -euo pipefail

HOST="turkmen@cheaha.rc.uab.edu"
REMOTE_ROOT="/scratch/turkmen/RawVideos_new"
LOCAL_DEST_ROOT="/data/recordings/DT_C_new"
SESSION=""

while [ $# -gt 0 ]; do
  case "$1" in
    --session) SESSION="$2"; shift 2 ;;
    --host) HOST="$2"; shift 2 ;;
    --remote-root) REMOTE_ROOT="$2"; shift 2 ;;
    --local-dest-root) LOCAL_DEST_ROOT="$2"; shift 2 ;;
    *) echo "unknown arg: $1"; exit 1 ;;
  esac
done

[ -z "$SESSION" ] && { echo "ERROR: --session NAME required"; exit 1; }

REMOTE_SESSION="$REMOTE_ROOT/$SESSION"
REMOTE_RESULTS="$(echo "$REMOTE_SESSION" | sed 's#RawVideos#Results_NN#')"
LOCAL_DEST="$LOCAL_DEST_ROOT/$SESSION"

mkdir -p "$LOCAL_DEST"
echo "=== pulling $HOST:$REMOTE_RESULTS -> $LOCAL_DEST ==="
rsync -avL --partial --info=progress2 "$HOST:$REMOTE_RESULTS/" "$LOCAL_DEST/Results_NN/"

N_SK=$(find "$LOCAL_DEST/Results_NN" -iname "skeletonNN.hdf5" | wc -l)
N_FEAT=$(find "$LOCAL_DEST/Results_NN" -iname "metadata_featuresN.hdf5" | wc -l)
echo "DONE. $N_SK skeletonNN.hdf5, $N_FEAT metadata_featuresN.hdf5 at $LOCAL_DEST/Results_NN"
echo "Next: build/refresh a features_summary (tools/) for the DT_C pipeline output, per PROGRESS.md."
