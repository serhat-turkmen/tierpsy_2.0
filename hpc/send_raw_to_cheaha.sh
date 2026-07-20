#!/usr/bin/env bash
# Send ALL raw analysis videos (fullFOV + wells) for Prep1/2/3 to Cheaha, for the
# raw-vs-masked DeepTangle test. ~1.6 TB. EXCLUDES the starved Prep1 6-well D30
# (P1-6wD30-*); keeps P1-35D30-* (fed/good). fullFOV+wells only (no multiwell_src).
#
# SOURCES: NAS for Prep1/2 (raw deleted locally) + Prep3 wells; LOCAL for Prep3 fullFOV (faster).
# DEST:    cheaha.rc.uab.edu:/scratch/turkmen/RawVideos_all/Prep<N>/<fullFOV|wells>/
#
# PREREQ — authenticate to Cheaha FIRST (Duo), which creates the ControlMaster socket
# this script reuses (no re-auth per file):
#     ssh cheaha.rc.uab.edu true         # approve the Duo push, then it returns
# Then run THIS under tmux/screen (it's long; survives disconnect). It's RESUMABLE —
# rerun to continue where it left off (rsync skips complete files, resumes partials).
#     tmux new -s xfer
#     bash ~/projects/tierpsy_2.0/hpc/send_raw_to_cheaha.sh 2>&1 | tee ~/xfer_raw_cheaha.log
set -uo pipefail

NAS="/mnt/nas/Serhat Turkmen/MAT_analysis"
LOCAL="/data/recordings/MAT_validation"
HOST="turkmen@cheaha.rc.uab.edu"   # user 'turkmen' (config lacks a User line -> must be explicit)
DEST="/scratch/turkmen/RawVideos_all"

# rsync rules: exclude starved Prep1 6wD30 FIRST (first match wins). NOTE the real names are
# 'P1-6wD30_...' (underscore) in session dir 'S15_P1-6wD30-01' -> match with *P1-6wD30* (the
# P1- prefix keeps Prep2/Prep3 fed 6wD30 safe). Also skip mixed-in masked/results dirs on NAS.
RULES=( --exclude='*P1-6wD30*' --exclude='MaskedVideos/' --exclude='Results/'
        --include='*/' --include='*.mp4' --exclude='*' --prune-empty-dirs )
OPTS=( -a --partial --info=progress2 --human-readable )

# resolve source dir per (prep, sub): Prep3 fullFOV from LOCAL, everything else from NAS.
src_for() {
  local prep="$1" sub="$2"
  if [ "$prep" = "Prep3" ] && [ "$sub" = "fullFOV" ] && [ -d "$LOCAL/Prep3/raw/fullFOV" ]; then
    echo "$LOCAL/Prep3/raw/fullFOV"
  else
    echo "$NAS/$prep/$sub"
  fi
}

# fail fast if not authenticated (BatchMode => no interactive prompt)
if ! ssh -o BatchMode=yes -o ConnectTimeout=10 "$HOST" true 2>/dev/null; then
  echo "ERROR: no live Cheaha connection."
  echo "  Run first (approve Duo):   ssh $HOST true"
  echo "  then re-run this script."
  exit 1
fi

echo "Transfer start: $(hostname) -> $HOST:$DEST   (fullFOV+wells, excl P1-6wD30-*)"
for P in Prep1 Prep2 Prep3; do
  for SUB in fullFOV wells; do
    SRC="$(src_for "$P" "$SUB")"
    if [ ! -d "$SRC" ]; then echo "SKIP (missing): $SRC"; continue; fi
    N=$(find "$SRC" -type f -iname '*.mp4' ! -iname 'P1-6wD30-*' | wc -l)
    echo "=== $P/$SUB : $N mp4  ($SRC)  ->  $HOST:$DEST/$P/$SUB/ ==="
    ssh "$HOST" "mkdir -p '$DEST/$P/$SUB'" || { echo "mkdir failed"; exit 1; }
    rsync "${OPTS[@]}" "${RULES[@]}" "$SRC/" "$HOST:$DEST/$P/$SUB/"
  done
done
echo "DONE. Verify counts on Cheaha:  ssh $HOST \"find $DEST -name '*.mp4' | wc -l\""
