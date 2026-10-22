#!/bin/bash
# Run on Cheaha: tight crops (lossless PNG) of the SAME frame from each variant, for a collision event.
# usage: bash extract_collision.sh <test_dir> <tag> <seconds> <cx> <cy> <size> variant1 variant2 ...
# region in RECORDED px (centre cx,cy, square `size`); scaled by each variant's s from variants.tsv.
T=$1; TAG=$2; SS=$3; CX=$4; CY=$5; SZ=$6; shift 6
FF=/home/turkmen/miniforge3/envs/ffenc/bin/ffmpeg; O=$T/coll_$TAG; mkdir -p $O
for v in "$@"; do
  S=$(awk -F'\t' -v v=$v '$1==v{print $4}' $T/variants.tsv); [ -z "$S" ] && continue
  x0=$(( CX - SZ/2 )); y0=$(( CY - SZ/2 ))
  CROP=$(python3 -c "s=$S;print(f'crop={round($SZ*s)}:{round($SZ*s)}:{round($x0*s)}:{round($y0*s)}')")
  $FF -nostdin -y -loglevel error -ss $SS -i $T/RawVideos/$v/$v.mp4 -frames:v 1 -vf "$CROP,format=gray" $O/$v.png && echo "$v $S $x0 $y0 $SZ" >> $O/regions.tsv
done; ls $O | wc -l
