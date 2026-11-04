#!/usr/bin/env bash
# Status of a submit_new_recording.sh session on Cheaha: jobs by stage, files produced, failures.
#
# USAGE:
#   ssh cheaha.rc.uab.edu true                     # approve Duo first
#   bash hpc/status_session.sh --session Prep4_20260903 [--days 7] [--user turkmen]
#
# Reads only (squeue / sacct / ls).  Job states come from sacct filtered on the session folder (the jobs are
# submitted from inside it), so other jobs of the same account are not mixed in.
set -euo pipefail
USER_NAME="turkmen"; HOST=""; REMOTE_ROOT="/scratch/turkmen/RawVideos_new"; SESSION=""; DAYS=7
while [ $# -gt 0 ]; do
  case "$1" in
    --session) SESSION="$2"; shift 2 ;;
    --user) USER_NAME="$2"; shift 2 ;;
    --host) HOST="$2"; shift 2 ;;
    --remote-root) REMOTE_ROOT="$2"; shift 2 ;;
    --days) DAYS="$2"; shift 2 ;;
    *) echo "unknown arg: $1"; exit 1 ;;
  esac
done
[ -z "$SESSION" ] && { echo "ERROR: --session NAME required"; exit 1; }
HOST="${HOST:-$USER_NAME@cheaha.rc.uab.edu}"
if ! ssh -o BatchMode=yes -o ConnectTimeout=10 "$HOST" true 2>/dev/null; then
  echo "ERROR: no live Cheaha connection. Run (approve Duo):  ssh $HOST true"; exit 1
fi
ssh "$HOST" bash -s -- "$REMOTE_ROOT/$SESSION" "$USER_NAME" "$DAYS" <<'REMOTE_EOF'
SESS="$1"; U="$2"; DAYS="$3"
RES="${SESS/RawVideos/Results_NN}"
[ -d "$SESS" ] || { echo "no such session folder: $SESS"; exit 1; }
cd "$SESS"
n() { [ -f "$1" ] && wc -l < "$1" || echo 0; }
TOT=$(n video_list_all.txt)
SK=$(find "$RES" -name skeletonNN.hdf5 2>/dev/null | wc -l)
FE=$(find "$RES" -name metadata_featuresN.hdf5 2>/dev/null | wc -l)
echo "session  $SESS"
echo "videos   $TOT   (fullFOV $(n video_list_fullfov.txt), wells $(n video_list_wells.txt))"
echo
echo "files    detection done (skeletonNN.hdf5)   $SK / $TOT"
echo "         features done (metadata_featuresN.hdf5) $FE / $TOT"
echo
echo "jobs (sacct, last $DAYS days, this session folder):"
sacct -u "$U" -S "now-${DAYS}days" -X -n -P -o JobID,JobName,State,Elapsed,WorkDir 2>/dev/null \
  | awk -F'|' -v wd="$SESS" '$5==wd' > /tmp/.status_$$ || true
if [ -s /tmp/.status_$$ ]; then
  awk -F'|' '{split($3,s," "); c[$2" "s[1]]++} END{for(k in c) printf "  %-28s %d\n", k, c[k]}' /tmp/.status_$$ | sort
  echo
  BAD=$(awk -F'|' '$3 ~ /FAILED|TIMEOUT|OUT_OF_MEMORY|NODE_FAIL|CANCELLED/' /tmp/.status_$$)
  if [ -n "$BAD" ]; then
    echo "problems:"
    echo "$BAD" | while IFS='|' read -r jid name state el wd; do
      task="${jid#*_}"; job="${jid%%_*}"
      case "$name" in DTC_FF) L=video_list_fullfov.txt ;; DTC_FEAT) L=video_list_all.txt ;; *) L=video_list_wells.txt ;; esac
      vid=$(sed -n "${task}p" "$L" 2>/dev/null | xargs -r basename)
      last=$(tail -n 1 "${name}_${job}_${task}.err" 2>/dev/null | cut -c1-150)
      printf "  %s  %-10s %-14s %s\n      %s\n" "$jid" "$name" "$state" "$vid" "$last"
    done
  else echo "no failed jobs"; fi
else
  echo "  (no jobs found for this folder; showing the queue)"; squeue -u "$U" -o "%.12i %.10P %.10j %.8T %.10M" 2>/dev/null | head -n 15
fi
rm -f /tmp/.status_$$
echo
if [ "$FE" -ge "$TOT" ] && [ "$TOT" -gt 0 ]; then echo "VERDICT  complete -> bash hpc/sync_dtc_results.sh --session $(basename "$SESS")"
elif [ "$SK" -ge "$TOT" ] && [ "$TOT" -gt 0 ]; then echo "VERDICT  detection complete, features still running or failed"
else echo "VERDICT  in progress or not started"; fi
REMOTE_EOF
