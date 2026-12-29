# timer_chain_check.py <scratch folder> : does `timer_chain.py pair` (T6) put a change in the right place? (notes/timer_chain_check.txt)
# Takes the fourth check's s1, adds a known amount per round to train B's wait, to its work, or to both, and scores it against the untouched s1.
# These are altered old recordings. They test the scorer, not the claim.
import numpy as np,sys,subprocess
from pathlib import Path
sys.path.insert(0,'src');import timer_chain as tc
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
t,d=tc.load4('verify4/data/s1');S,D,isA=tc.bursts(t,d);B=S[~isA];k=np.rint((B[:,0]-B[0,0])/tc.ROUND)
def save(name,t,d):
    # rec.c's format: end time in ticks above 24 bits of length
    a=np.rint(t*tc.US).astype(np.int64);n=np.rint(d*tc.US).astype(np.int64);e=a+n;o=np.argsort(e,kind='stable');((e[o].astype(np.uint64)<<np.uint64(24))|n[o].astype(np.uint64)).astype('<u8').tofile(out/f'{name}.t0.ev')
def altered(wait,work):
    # Round k of train B moves by k*(wait+work). The added work goes in between the early stall and the first long stall.
    u=t.copy()
    for q,b in zip(k,B):
        i=slice(*np.searchsorted(t,[b[0]-135,b[0]+480]));x=t[i];u[i]=x+q*(wait+work)+np.where(x>b[0]-60,work,0)
    return u
save('same',t,d)
for name,wait,work,want in(('nothing added',0,0,'CANNOT JUDGE'),('0.3 us to the work',0,.3,'CANNOT JUDGE'),('1 us to the work',0,1,'PASS'),('1 us to the wait',1,0,'FAIL'),('0.5 us to each',.5,.5,'FAIL'),('0.9 to the work, 0.3 to the wait',.3,.9,'PASS'),('1 us off the work',0,-1,'PASS'),('1 us off the wait',-1,0,'FAIL')):
    save('new',altered(wait,work),d);r=subprocess.run([sys.executable,'-I','-B','src/timer_chain.py','pair',str(out/'same'),str(out/'new')],capture_output=True,text=True).stdout.strip()
    print(f"{'ok ' if r.startswith('T6 '+want) else 'BAD'} {name:34s}{r}")
