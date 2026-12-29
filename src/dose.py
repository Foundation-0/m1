# dose.py <tag> : one 130 s heart recording with alternating quiet and memory-load blocks (within-run control)
import subprocess as sp,time,sys
tag=sys.argv[1];plan=[0,4,0,8,0,4,0,8,0,1,0,2,0]   # memory-reader threads per 10 s block
h=sp.Popen(['bin/heart','132',f'data/heart/{tag}.bin']);T0=time.time();log=[]
for i,n in enumerate(plan):
    while time.time()-T0<1.0+10*i:time.sleep(.02)
    if n:log.append(sp.Popen(['bin/load','memr','9.6',str(n)],stdout=sp.DEVNULL))
h.wait();[p.wait() for p in log]
