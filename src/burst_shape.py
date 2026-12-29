# burst_shape.py (exploratory): every slow load, by time from the start of a burst. 1 us bins, A and B apart.
import numpy as np
exec(open('src/comb_reset.py').read().split("for f in ('s1'")[0].replace("TOL=float(sys.argv[1]) if len(sys.argv)>1 else 6.0","TOL=12.0"))
lo,hi=-600,900
H={n:np.zeros(hi-lo) for n in 'AB'};D={n:[[] for _ in range(hi-lo)] for n in 'AB'};C={'A':0,'B':0};sets={}
for f in ('s1','s2_ui','s2_bg','s3_dram'):
    z=np.load(f'verify3/data/{f}.npz');h=z['h'];t=np.int64(h[4])+np.cumsum(z['delta'].astype(np.int64));d=z['d'].astype(int);k=z['kind']
    m=(k==0)&(d>=30)&(d<600);q=all_quads(t[m],d[m]);s=t[(k==0)&(d>=7)];sd=d[(k==0)&(d>=7)]
    for x,first in zip(q[:,0].astype(np.int64),q[:,1]):
        n='A' if first<=4.75 else 'B';C[n]+=1
        i,j=np.searchsorted(s,[x+lo*24,x+hi*24])
        for a in range(i,j):
            b=int((s[a]-x)//24)-lo;H[n][b]+=1;D[n][b].append(sd[a]/24.0)
for n in 'AB':
    r=H[n]/C[n];base=np.median(r)
    print(f'train {n}: {C[n]} bursts; typical 1 us bin has a slow load in {base*100:.2f}% of bursts. Bins with 8% or more (us from start: share of bursts, median length us):')
    out=[f'{b+lo}: {r[b]*100:.0f}%, {np.median(D[n][b]):.2f}' for b in np.where(r>=0.08)[0]]
    print('   '+' | '.join(out))
np.savez('data/heart/burst_shape.npz',A=H['A']/C['A'],B=H['B']/C['B'],lo=lo)
