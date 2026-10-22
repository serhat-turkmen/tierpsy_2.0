#!/bin/bash
# Run on Cheaha: per-variant cost metadata for a test dir -> <T>/meta.tsv
#   variant  file_bytes  peak_gpu_mem_MiB  detect_seconds
# usage: bash collect_meta.sh /scratch/turkmen/codec_test[_B|_C]
T=${1:-/scratch/turkmen/codec_test}; B=$(basename $T)
printf "variant\tfile_bytes\tpeak_gpu_mem_MiB\tdetect_seconds\n" > $T/meta.tsv
for v in $(cut -f1 $T/variants.tsv); do
  bytes=$(stat -L -c %s $T/RawVideos/$v/$v.mp4 2>/dev/null || echo NA)
  mem=$(sort -n $T/logs/gpumem_${B}_$v.csv 2>/dev/null | tail -1); [ -z "$mem" ] && mem=NA
  # detect log = the CODEC_DET out whose first line starts with the variant name (latest wins)
  f=$(grep -l "^$v " /scratch/turkmen/codec_test/logs/CODEC_DET_*.out 2>/dev/null | xargs -r ls -t 2>/dev/null | head -1)
  sec=NA
  if [ -n "$f" ]; then
    s=$(grep -m1 -E "^[A-Z][a-z]{2} [A-Z][a-z]{2} " $f); e=$(grep -E "^[A-Z][a-z]{2} [A-Z][a-z]{2} " $f | tail -1)
    [ "$s" != "$e" ] && sec=$(( $(date -d "$e" +%s) - $(date -d "$s" +%s) ))
  fi
  printf "%s\t%s\t%s\t%s\n" $v $bytes $mem $sec >> $T/meta.tsv
done; cat $T/meta.tsv
