#!/bin/bash
for s in "score_new.py r5 r6" "repair.py"; do
  set -- $s; f=$1; shift; i=0; h=()
  for mode in "-I -B" "-I -O -B" "-I -B -W error"; do
    python3 $mode src/$f "$@" > out/parity/${f%.py}.$i.txt 2>&1; rc=$?
    h+=("$rc:$(shasum out/parity/${f%.py}.$i.txt | cut -c1-12)"); i=$((i+1))
  done
  if [ "${h[0]}" = "${h[1]}" ] && [ "${h[0]}" = "${h[2]}" ] && [[ "${h[0]}" == 0:* ]]; then echo "$f SAME ${h[0]}"; else echo "$f DIFFERENT ${h[*]}"; fi
done
