#!/bin/sh
# wait for a quiet machine (no process at 30% of a core or more for a minute), then the two confirmation runs
busiest(){ ps -Ao pcpu=,comm= -r | grep -v '/bin/ps$' | head -1; }
: > notes/quiet2_env.txt
calm=0; n=0
while [ $calm -lt 6 ]; do
  c=$(busiest | awk '{print int($1)}'); if [ "$c" -lt 30 ]; then calm=$((calm+1)); else calm=0; fi
  n=$((n+1)); [ $n -gt 2160 ] && { echo "gave up waiting"; exit 1; }
  sleep 10
done
for t in q3 q4; do
  echo "== before $t $(date '+%H:%M:%S') load: $(uptime | sed 's/.*averages: //') busiest: $(busiest)" >> notes/quiet2_env.txt
  caffeinate -i bin/heart 100 data/heart/$t.bin > notes/quiet_$t.txt
  echo "== after $t $(date '+%H:%M:%S') load: $(uptime | sed 's/.*averages: //') busiest: $(busiest)" >> notes/quiet2_env.txt
  sleep 5
done
python3 -I -B src/stair2.py q3 q4 > notes/stair_q34.txt
cat notes/quiet2_env.txt notes/stair_q34.txt
