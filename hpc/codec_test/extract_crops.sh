#!/bin/bash
# Run on Cheaha: for every variant, pull the SAME frame (t=150 s) and the SAME physical
# crop (640x480 at full-res coords x=1680,y=1640, scaled by each variant's s) as lossless PNG,
# and write sizes.tsv (variant, bytes). Output: /scratch/turkmen/codec_test/crops/
T=/scratch/turkmen/codec_test; FF=/home/turkmen/miniforge3/envs/ffenc/bin/ffmpeg
O=$T/crops; mkdir -p $O; : > $O/sizes.tsv
while IFS=$'\t' read -r NAME W H SX VF ARGS; do
  V=$T/RawVideos/$NAME/$NAME.mp4; [ -s "$V" ] || { echo "skip $NAME"; continue; }
  S=$(python3 -c "print($W/4024)")
  CROP=$(python3 -c "s=$S;print(f'crop={round(640*s)}:{round(480*s)}:{round(1680*s)}:{round(1640*s)}')")
  $FF -nostdin -y -loglevel error -ss 150 -i "$V" -frames:v 1 -vf "$CROP,format=gray" $O/$NAME.png
  printf "%s\t%s\n" "$NAME" "$(stat -L -c %s "$V")" >> $O/sizes.tsv
done < $T/variants.tsv
ls $O | wc -l
