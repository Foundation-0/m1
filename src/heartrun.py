# heartrun.py <tag> <load...> : heart sampler for 100 s, clock-gap samples every 2 s, one heat load from 20 s to 55 s
import subprocess as sp,time,sys
tag=sys.argv[1];h=sp.Popen(['bin/heart','100',f'data/heart/{tag}.bin']);time.sleep(3);T0=time.time();nb=0;p=None
while time.time()-T0<96:
    if p is None and time.time()-T0>=18:p=sp.Popen(['bin/load',*sys.argv[2:]],stdout=sp.DEVNULL)
    sp.run(['bin/beat','0.4',f'data/heart/{tag}_b{nb:02d}.bin'],capture_output=True);nb+=1;time.sleep(1.5)
h.wait();p.wait();print(tag,'beats',nb)
