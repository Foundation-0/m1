#!/bin/sh
# Pilot only (development). Not scored.
cd "$(dirname "$0")" || exit 1
python3 -I quiet.py --timeout 3000 || exit 3
echo "--- pilot A: full trace 5 s"
./rec 5 1048576 7 ui 0 11 raw/pilot_full.bin
echo "--- pilot B: slow+sample 20 s"
./rec 20 1048576 7 ui 6 12 raw/pilot_b.bin
python3 -I quiet.py --snapshot
