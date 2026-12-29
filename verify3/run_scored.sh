#!/bin/sh
# The four scored recordings of PREREG.md. usage: ./run_scored.sh S1 [S2 ...]
cd "$(dirname "$0")" || exit 1
mkdir -p raw logs
for name in "$@"; do
    python3 -I -B quiet.py --timeout "${QT:-5400}" || exit 3
    python3 -I -B quiet.py --mark raw/mark.json
    echo "=== $name start $(date '+%F %T')"
    case "$name" in
    S1) ./rec 180 1048576 7 ui 6 101 raw/s1.bin ;;
    S2) ./rec 150 1048576 7 ui 6 201 raw/s2_ui.bin &
        ./rec 150 1048576 7 bg 6 202 raw/s2_bg.bin
        wait ;;
    S3) ./rec 90 64 3 ui 10 302 raw/s3_l1.bin &
        ./rec 90 1048576 7 ui 6 301 raw/s3_dram.bin
        wait ;;
    S4) ./gpuload 112 &
        sleep 4
        ./rec 100 1048576 7 ui 6 401 raw/s4_gpu.bin
        wait ;;
    S5) ./burst 150 &
        sleep 1
        ./rec 140 1048576 7 ui 6 501 raw/s5_burst.bin
        wait ;;
    *)  echo "unknown $name"; exit 2 ;;
    esac
    echo "=== $name end $(date '+%F %T')"
    python3 -I -B quiet.py --since raw/mark.json
    python3 -I -B quiet.py --snapshot
done
rm -f raw/mark.json
