# comb_moves.py (after the fact): predict each round's move from the burst times, with the A and B offsets P10 measured.
import numpy as np
exec(open('src/comb_reset.py').read().split("for f in ('s1'")[0].replace("TOL=float(sys.argv[1]) if len(sys.argv)>1 else 6.0","TOL=12.0"))
for f in ('s1','s2_ui','s3_dram'):
    z=np.load(f'verify3/data/{f}.npz');h=z['h'];t=np.int64(h[4])+np.cumsum(z['delta'].astype(np.int64));d=z['d'].astype(int);k=z['kind']
    m=(k==0)&(d>=30)&(d<600);q=all_quads(t[m],d[m]);c=np.sort(q[:,0].astype(np.int64));L=dict(zip(q[:,0].astype(np.int64),q[:,1]))
    ts=t[(k==0)&(d>=7)&(d<30)];t0=c[0];last=c[np.r_[np.diff(c)>100*24000,True]];rows=[]
    for x in last:
        i,j=np.searchsorted(ts,[x+12000,x+100*24000])
        if j-i<40:rows.append(None);continue
        rows.append((x,mean(((ts[i:j]-t0)%Pf)/24.0)[0],-8.5 if L[x]<=4.75 else -7.35))
    M=[];Pr=[]
    for a,b in zip(rows,rows[1:]):
        if a and b and b[0]-a[0]<201.5*24000:
            M.append(mean(np.array([b[1]-a[1]]))[0]);Pr.append(mean(np.array([((b[0]-a[0])%Pf)/24.0+b[2]-a[2]]))[0])
    M,Pr=np.array(M),np.array(Pr);e=np.abs((M-Pr+us/2)%us-us/2);big=np.abs(M)>=6
    print(f'{f:8s}: {len(M)} rounds; move predicted within 0.3 us {np.mean(e<0.3)*100:.0f}%, within 1.5 us {np.mean(e<1.5)*100:.0f}%;  moves of 6 us or more: {big.sum()}, predicted within 1.5 us: {np.mean(e[big]<1.5)*100:.0f}%, {(M[big]>0).sum()} later {(M[big]<0).sum()} earlier;  correlation {np.corrcoef(M,Pr)[0,1]:+.3f}')
