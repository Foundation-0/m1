#!/bin/sh
# Rerun every analysis from the recordings in data/. usage: sh run_analysis.sh ["python flags"]
set -e
cd "$(dirname "$0")"
F=${1:--I -B}
for f in data/*.xz; do
  if [ -e "$f" ] && [ ! -e "${f%.xz}" ]; then xz -dk "$f"; fi
done
python3 $F analyze.py main data/pilot >/dev/null
python3 $F analyze.py main data/s1 >/dev/null
python3 $F analyze.py cores data/s2 >/dev/null
python3 $F analyze.py pauses data/s3 results/main_s1.json >/dev/null
python3 $F analyze.py pauses data/s4 results/main_s1.json >/dev/null
python3 $F anchor.py data/s2 data/s3 data/s4 data/s5 >/dev/null
python3 $F anchor.py --clean data/s3 >/dev/null
python3 $F posthoc.py data/s3 data/s4 data/s5 >/dev/null
python3 $F posthoc.py --skip-ms 0 data/s3 >/dev/null
python3 $F extras.py >/dev/null
python3 $F check2.py >/dev/null
echo "done: results/"
