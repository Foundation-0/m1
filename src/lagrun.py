# lagrun.py <tag> : 150 s of 1 Hz sensors + clock-gap samples while running loads the model was not fitted on (memory reads, GPU, Neural Engine)
import subprocess as sp,time,sys,os
tag=sys.argv[1];os.makedirs('data/hp2',exist_ok=True);r=sp.Popen(['bin/rec','150',f'data/hp2/{tag}.tsv']);time.sleep(2);T0=time.time()
plan=[(15,['memr','25','8']),(65,['gpu','15','1']),(100,['ane','20','1'])];i=0;nb=0;p=[]
while time.time()-T0<146:
    if i<len(plan) and time.time()-T0>=plan[i][0]:p.append(sp.Popen(['bin/load',*plan[i][1]],stdout=sp.DEVNULL));i+=1
    sp.run(['bin/beat','0.4',f'data/hp2/{tag}_b{nb:02d}.bin'],capture_output=True);nb+=1;time.sleep(1.8)
r.wait();[q.wait() for q in p];print(tag,'beats',nb,'loads started',i)
