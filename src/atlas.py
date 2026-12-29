# atlas.py <seed> <ssdfile> : random-order one-unit-at-a-time stimuli while bin/rec logs everything (1 Hz)
import random,subprocess as sp,sys,time,json
seed=int(sys.argv[1]); C=dict(int1='int 4 1',int8='int 4 8',fp8='fp 4 8',amx2='amx 4 2',memr4='memr 4 4',ecore='int 4 2 bg',gpu='gpu 4 1',gpumem='gpumem 4 1',ane='ane 4 1',ssd='ssd 4 1 ui '+sys.argv[2])
order=list(C); random.Random(seed).shuffle(order)
tick=lambda: time.clock_gettime_ns(time.CLOCK_UPTIME_RAW)*24//1000   # same domain as mach_absolute_time (24 MHz)
r=sp.Popen(['bin/rec','64',f'data/atlas_{seed}.tsv']); time.sleep(2.2); log=[]
for k in order:
    a=tick(); o=sp.run(['bin/load',*C[k].split()],capture_output=True,text=True); log.append((k,a,tick(),o.stdout.strip())); time.sleep(2)
r.wait(); json.dump(log,open(f'data/atlas_{seed}.json','w')); print(order); print('\n'.join(f'{k}: {(b-a)/24e6:.2f}s {o}' for k,a,b,o in log))
