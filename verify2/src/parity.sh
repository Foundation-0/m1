#!/bin/bash
# identical output under the three interpreter modes (run from verify2/)
mkdir -p out/parity
for s in "controls.py" "anl_claim1.py" "anl_claim2.py" "score_new.py r5 r6" "anl_scan.py" "anl_full.py"; do
  set -- $s; f=$1; shift; i=0; h=()
  for mode in "-I -B" "-I -O -B" "-I -B -W error"; do
    python3 $mode src/$f "$@" > out/parity/${f%.py}.$i.txt 2>&1; rc=$?
    h+=("$rc:$(shasum out/parity/${f%.py}.$i.txt | cut -c1-12)"); i=$((i+1))
  done
  if [ "${h[0]}" = "${h[1]}" ] && [ "${h[0]}" = "${h[2]}" ] && [[ "${h[0]}" == 0:* ]]; then echo "$f SAME ${h[0]}"; else echo "$f DIFFERENT ${h[*]}"; fi
done
