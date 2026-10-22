#!/bin/bash
# Run on Cheaha: 10 s clip of a fixed region from each variant, for the HTML page.
# Re-encoded at CRF 14 (near-transparent) and upscaled with nearest-neighbour to OUT x OUT px so the
# variant's own compression/pixelation stays visible and the clip itself adds no visible artifacts.
# usage: bash extract_clips.sh <test_dir> <tag> <start_s> <dur_s> <x0> <y0> <size> <outpx> variant1 variant2 ...
# region (x0,y0,size) in RECORDED px; scaled by each variant's s from variants.tsv.
T=$1; TAG=$2; SS=$3; DUR=$4; X0=$5; Y0=$6; SZ=$7; OUT=$8; shift 8
FF=/home/turkmen/miniforge3/envs/ffenc/bin/ffmpeg; O=$T/clip_$TAG; mkdir -p $O
for v in "$@"; do
  S=$(awk -F'\t' -v v=$v '$1==v{print $4}' $T/variants.tsv); [ -z "$S" ] && continue
  CROP=$(python3 -c "s=$S;print(f'crop={round($SZ*s)}:{round($SZ*s)}:{round($X0*s)}:{round($Y0*s)}')")
  $FF -nostdin -y -loglevel error -ss $SS -t $DUR -i $T/RawVideos/$v/$v.mp4 -an \
    -vf "$CROP,scale=$OUT:$OUT:flags=neighbor,format=yuv420p" -c:v libx264 -crf 14 -preset medium -r 25 -movflags +faststart $O/$v.mp4 \
    && echo "$v $(stat -c %s $O/$v.mp4)" >> $O/sizes.txt
done; cat $O/sizes.txt
