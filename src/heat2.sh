#!/bin/sh
busiest(){ ps -Ao pcpu=,comm= -r | grep -v '/bin/ps$' | head -1; }
snap(){ echo "== $1 $(date '+%H:%M:%S') load: $(uptime | sed 's/.*averages: //') busiest: $(busiest | sed 's|/.*/||')"; }
tag=h2; calm=0; n=0
while [ $calm -lt 6 ]; do c=$(busiest | awk '{print int($1)}'); if [ "$c" -lt 30 ]; then calm=$((calm+1)); else calm=0; fi
  n=$((n+1)); [ $n -gt 2160 ] && { echo "gave up waiting"; exit 1; }; sleep 10; done
snap "before $tag" > notes/heat_env_$tag.txt
bin/tlog 241 TVV0 TCDX Tm00 Tp01 TRD0 > data/heart/${tag}_temp.csv &
caffeinate -i bin/heart 240 data/heart/$tag.bin > notes/quiet_$tag.txt &
python3 -I -B -c "
import subprocess as sp,time
T0=time.time();n=0;plan=[(30,['bin/load','gpu','30','1']),(130,['bin/load','int','45','4'])];p=[]
while time.time()-T0<236:
    if plan and time.time()-T0>=plan[0][0]: p.append(sp.Popen(plan.pop(0)[1],stdout=sp.DEVNULL))
    sp.run(['bin/beat','0.4','data/heart/h2_b%02d.bin'%n],capture_output=True);n+=1;time.sleep(3.6)
[q.wait() for q in p]
"
wait
snap "after $tag" >> notes/heat_env_$tag.txt
python3 -I -B src/slide_t.py $tag > notes/slide_$tag.txt; python3 -I -B src/heat_score.py $tag > notes/heat2_score.txt
cat notes/heat_env_$tag.txt notes/slide_$tag.txt notes/heat2_score.txt
