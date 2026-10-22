#!/bin/bash
#SBATCH --job-name=CODEC_CONV
#SBATCH --partition=short
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=16
#SBATCH --mem=32G
#SBATCH --time=12:00:00
#SBATCH --output=/scratch/turkmen/codec_test/logs/%x_%A_%a.out
# One array task per line of variants.tsv: re-encode the raw reference video.
T=${T:-/scratch/turkmen/codec_test}
SRC=${SRC:-/scratch/turkmen/RawVideos_all/Prep2/fullFOV/S18_P2-35D/session_20260630_084307/P2-35D30-02_20260630_0843_44_TL.mp4}
FF=/home/turkmen/miniforge3/envs/ffenc/bin/ffmpeg
IFS=$'\t' read -r NAME W H SX VF ARGS < <(sed -n "${SLURM_ARRAY_TASK_ID}p" $T/variants.tsv)
D=$T/RawVideos/$NAME; mkdir -p $D; OUT=$D/$NAME.mp4
[ -s "$OUT" ] && { echo "exists: $OUT"; exit 0; }
case "$ARGS" in LINK:*) L=${ARGS#LINK:}; TGT="$T/RawVideos/$L/$L.mp4"; while [ ! -s "$TGT" ]; do sleep 30; done; ln -s "$TGT" "$OUT"; echo "linked $L"; exit 0;; esac
if [ "$ARGS" = "COPY" ]; then ln -s "$SRC" "$OUT"; echo "linked original"; exit 0; fi
echo "$NAME: $VF | $ARGS"; date
if [[ "$VF" == FC:* ]]; then   # masked crop: 2nd input = looped arena mask (infinite) -> MUST bound with -t
  DUR=$(/home/turkmen/miniforge3/envs/ffenc/bin/ffprobe -v error -show_entries format=duration -of csv=p=0 "$SRC")
  $FF -nostdin -y -hide_banner -loglevel warning -i "$SRC" -framerate 25 -loop 1 -i $T/arena_mask.png \
    -filter_complex "${VF#FC:}" -map "[out]" -an $ARGS -r 25 -threads 16 -t "$DUR" "$OUT.part.mp4" \
    && mv "$OUT.part.mp4" "$OUT"
else
  $FF -nostdin -y -hide_banner -loglevel warning -i "$SRC" -an -vf "$VF" $ARGS -r 25 -threads 16 "$OUT.part.mp4" \
    && mv "$OUT.part.mp4" "$OUT"
fi
echo "rc=$?"; date; ls -l "$OUT"
