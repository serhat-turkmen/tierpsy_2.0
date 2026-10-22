#!/bin/bash
# Run on Cheaha: tight per-worm crops (lossless PNG) of the SAME frame (t=150 s = frame 3750) from each variant.
# usage: bash extract_worm.sh <test_dir> <tag> <cx> <cy> <size> variant1 variant2 ...
# region is given in RECORDED px (centre cx,cy, square `size`); scaled by each variant's s from variants.tsv.
T=$1; TAG=$2; CX=$3; CY=$4; SZ=$5; shift 5
FF=/home/turkmen/miniforge3/envs/ffenc/bin/ffmpeg; O=$T/worm_$TAG; mkdir -p $O
for v in "$@"; do
  S=$(awk -F'\t' -v v=$v '$1==v{print $4}' $T/variants.tsv)
  x0=$(( CX - SZ/2 )); y0=$(( CY - SZ/2 ))
  CROP=$(python3 -c "s=$S;print(f'crop={round($SZ*s)}:{round($SZ*s)}:{round($x0*s)}:{round($y0*s)}')")
  $FF -nostdin -y -loglevel error -ss 150 -i $T/RawVideos/$v/$v.mp4 -frames:v 1 -vf "$CROP,format=gray" $O/$v.png && echo "$v $S $x0 $y0 $SZ" >> $O/regions.tsv
done; ls $O | wc -l
