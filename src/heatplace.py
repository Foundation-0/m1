# heatplace.py <tag> <seed|gpu> : 1 Hz recorder + clock-gap samples + known loads. CPU version: random blocks of 1/2-thread matrix maths and 1/8-thread vector maths. GPU version: idle, 28 s GPU heat, cool.
import subprocess as sp,random,sys,time,json,os
tag,mode=sys.argv[1:3];env=dict(os.environ,VECLIB_MAXIMUM_THREADS='1');os.makedirs('data/hp',exist_ok=True)
tick=lambda:time.clock_gettime_ns(time.CLOCK_UPTIME_RAW)*24//1000
DUR=72;r=sp.Popen(['bin/rec',str(DUR),f'data/hp/{tag}.tsv']);time.sleep(2);T0=time.time();log=[];nb=0
def beat():
    global nb;sp.run(['bin/beat','0.4',f'data/hp/{tag}_b{nb:02d}.bin'],capture_output=True);nb+=1
def load(*a):
    s=tick();o=sp.run(['bin/load',*a],capture_output=True,text=True,env=env).stdout.strip();log.append((a[0]+a[2],s,tick(),o))
if mode=='gpu':
    while time.time()-T0<69:
        t=time.time()-T0
        if 8<t<36:load('gpu','2','1')
        else:time.sleep(1.8)
        beat()
else:
    B=[('amx','3','1')]*3+[('amx','3','2')]*2+[('fp','3','1')]*3+[('fp','3','8')]*2;random.Random(int(mode)).shuffle(B);beat()
    for i,b in enumerate(B):
        load(*b);beat();time.sleep(max(0,T0+1+6.8*(i+1)-time.time()))
    beat()
r.wait();json.dump(log,open(f'data/hp/{tag}.json','w'));print(tag,'blocks',[(l[0],l[3][-60:]) for l in log],'beats',nb)
