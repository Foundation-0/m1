# dose_an.py <tag> : phase drift of the pause in each 10 s block (ppm) against the number of memory-reader threads
import numpy as np,sys
P0=125.08443*24;tag=sys.argv[1];plan=[0,4,0,8,0,4,0,8,0,1,0,2,0]
B=open(f'data/heart/{tag}.bin','rb').read();k,n,t0,m0=(int(x) for x in np.frombuffer(B,'<u8',4));E=np.frombuffer(B,'<u8',k,32).astype(np.int64);t=(E-t0)/24e6
W=0.25;ix=(t/W).astype(int);nw=ix.max();z=np.exp(2j*np.pi*((E-t0)%P0)/P0);Z=(np.bincount(ix,z.real)+1j*np.bincount(ix,z.imag))[:nw];N=np.bincount(ix)[:nw];phi=np.unwrap(np.angle(Z))/(2*np.pi)*(P0/24);tc=(np.arange(nw)+.5)*W
rows=[]
print(f'{tag}: block threads drift_ppm strength slow_loads_per_s  (first and last 1.5 s of each block left out)')
for i,th in enumerate(plan):
    s=(tc>=1.0+10*i+1.5)&(tc<1.0+10*i+8.5)
    if s.sum()<20:continue
    d=np.diff(phi[s])/W;   # robust slope: trimmed mean of bin-to-bin steps, so single jumps do not dominate
    lo,hi=np.percentile(d,[10,90]);slope=np.polyfit(tc[s],phi[s],1)[0];trim=d[(d>=lo)&(d<=hi)].mean()
    R=np.median(np.abs(Z[s])/N[s]);rows.append((th,slope,trim));print(f'  {i:2d} {th} fit {slope:+6.2f} trimmed {trim:+6.2f} R {R:.2f} {N[s].mean()/W:.0f}')
A=np.array(rows)
for col,nm in ((1,'fit'),(2,'trimmed')):
    q=A[A[:,0]==0,col];print(f'  {nm}: quiet blocks mean {q.mean():+.2f} sd {q.std():.2f} | '+' | '.join(f'{int(th)} threads mean {A[A[:,0]==th,col].mean():+.2f} (n={(A[:,0]==th).sum()})' for th in (1,2,4,8)))
