#!/bin/sh
# g3.sh: the fresh test P4b. Waits for a quiet minute (and no other recorder), at most 8 hours.
busiest(){ ps -Ao pcpu=,comm= -r | grep -v '/bin/ps$' | head -1 | awk '{print int($1)}'; }
calm=0; n=0
while [ $calm -lt 6 ]; do
  if [ "$(busiest)" -lt 30 ] && ! pgrep -x rec >/dev/null; then calm=$((calm+1)); else calm=0; fi
  n=$((n+1)); [ $n -gt 2880 ] && { echo "gave up waiting for a quiet machine"; exit 0; }; sleep 10
done
date
tag=g3
ps -Ao pcpu=,comm= -r | head -3 | sed 's|/.*/||' > notes/g3_env.txt
caffeinate -i bin/heart 200 data/heart/$tag.bin > notes/quiet_$tag.txt &
python3 -I -B -c "
import subprocess as sp,time
T0=time.time();n=0;plan=[(25,['bin/load','gpu','30','1']),(115,['bin/load','gpu','30','1'])];p=[]
while time.time()-T0<196:
    if plan and time.time()-T0>=plan[0][0]: p.append(sp.Popen(plan.pop(0)[1],stdout=sp.DEVNULL))
    sp.run(['bin/beat','0.4','data/heart/g3_b%02d.bin'%n],capture_output=True);n+=1;time.sleep(3.6)
[q.wait() for q in p]
"
wait
python3 -I -B src/slide_t.py $tag > notes/slide_$tag.txt
python3 -I -B src/saw2.py $tag >> notes/saw_windows.txt
python3 -I -B src/saw4.py $tag > notes/saw_g3.txt
python3 -I -B src/gap_t.py $tag >> notes/saw_g3.txt
python3 -I -B src/saw5.py $tag >> notes/saw_g3.txt
python3 -I -B - >> notes/saw_g3.txt <<'P'
import numpy as np
o=np.load('data/heart/g3_saw.npy');t,J=o[:,0],o[:,2];G=np.load('data/heart/g3_gap.npy');d=np.load('data/heart/g3_direct.npy')
S=[];P=[]
for tt,s,n,_ in d:
    m=(G[:,0]>=tt-5)&(G[:,0]<tt+5)
    if m.any():S.append(s);P.append(-8.767-G[m,2].mean())
e=np.array(S)-np.array(P);span=np.ptp(P);r=np.corrcoef(S,P)[0,1]
print(f'P4b: mean error {e.mean():+.3f} ppm, sd {e.std():.3f}, gap span {span:.2f} ppm, r {r:+.3f} ->', 'PASS' if -0.25<=e.mean()<=-0.05 and e.std()<0.15 and span>=0.5 and r>0.9 else 'FAIL')
load=((t+5>25)&(t-5<75))|((t+5>115)&(t-5<165));dJ=np.median(J[load])-np.median(J[~load])
print(f'P5b: push {np.median(J[load]):.2f} us around graphics load, {np.median(J[~load]):.2f} us otherwise, difference {dJ:+.2f} ->', 'PASS' if dJ>=0.2 else 'FAIL')
P
cat notes/saw_g3.txt
