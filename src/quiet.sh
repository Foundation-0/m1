#!/bin/sh
# quiet repeat of the memory-pause recordings; run from the project folder
env_snap(){ { echo "== $1 $(date '+%H:%M:%S')"; uptime; ps -Ao pcpu,comm -r | head -7; } >> notes/quiet_env.txt; }
: > notes/quiet_env.txt
for t in q1 q2; do env_snap "before $t"; bin/heart 100 data/heart/$t.bin > notes/quiet_$t.txt; env_snap "after $t"; sleep 5; done
for t in d2 d3; do env_snap "before $t"; python3 -I -B src/dose.py $t >> notes/quiet_dose_rec.txt; env_snap "after $t"; sleep 5; done
echo done
