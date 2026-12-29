#!/bin/bash
# usage: run.sh name "phase:sec,..."   (run from verify2/)
set -e
name=$1; sched=$2; d=data/$name; mkdir -p $d
{ date; uptime; ps -Ao pid,pcpu,comm -r | head -8; } > $d/env.txt
./out/smc log 158 $d/smc.csv & S=$!
sleep 35
./out/load "$sched" $d/phases.csv & L=$!
./out/probe 120 $d/beats.bin $d/other.csv > $d/probe.txt
wait $L; wait $S
{ date; uptime; ps -Ao pid,pcpu,comm -r | head -8; } >> $d/env.txt
echo "$name done: $(cat $d/probe.txt)"
