#!/bin/sh
# wait for quiet, then 240 s of the pause recorder with a GPU arithmetic load from 40 s to 100 s and temperatures logged
busiest(){ ps -Ao pcpu=,comm= -r | grep -v '/bin/ps$' | head -1; }
snap(){ echo "== $1 $(date '+%H:%M:%S') load: $(uptime | sed 's/.*averages: //') busiest: $(busiest | sed 's|/.*/||')"; }
tag=$1; calm=0; n=0
while [ $calm -lt 6 ]; do c=$(busiest | awk '{print int($1)}'); if [ "$c" -lt 30 ]; then calm=$((calm+1)); else calm=0; fi
  n=$((n+1)); [ $n -gt 2160 ] && { echo "gave up waiting"; exit 1; }; sleep 10; done
snap "before $tag" > notes/heat_env_$tag.txt
bin/tlog 241 TVV0 TCDX Tm00 Tp01 TRD0 > data/heart/${tag}_temp.csv &
caffeinate -i bin/heart 240 data/heart/$tag.bin > notes/quiet_$tag.txt &
sleep 40; bin/load gpu 60 1 >/dev/null; wait
snap "after $tag" >> notes/heat_env_$tag.txt
python3 -I -B src/jumplist.py $tag > notes/jumps_$tag.txt; cat notes/heat_env_$tag.txt; grep -E 'TOTAL|slide' notes/jumps_$tag.txt
