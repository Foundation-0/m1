# restart_when.py: when in a burst does the short stall move to its new phase? (notes/restart_when_prereg.txt)
import numpy as np
exec(open('src/comb_reset.py').read().split("for f in ('s1'")[0].replace("TOL=float(sys.argv[1]) if len(sys.argv)>1 else 6.0","TOL=12.0"))
edges=[-3000,-2000,-1000,-500,-240,-120,0,120,240,360,480,1000,2000,4000]
N=np.zeros(len(edges)-1);O=N.copy();W=N.copy();used=0
for f in ('s1','s2_ui','s2_bg','s3_dram'):
    z=np.load(f'verify3/data/{f}.npz');h=z['h'];t=np.int64(h[4])+np.cumsum(z['delta'].astype(np.int64));d=z['d'].astype(int);k=z['kind']
    m=(k==0)&(d>=30)&(d<600);q=all_quads(t[m],d[m]);c=np.sort(q[:,0].astype(np.int64));L=dict(zip(q[:,0].astype(np.int64),q[:,1]))
    ts=t[(k==0)&(d>=7)&(d<30)]
    for p,x in zip(c,c[1:]):
        if not (60000<x-p<60*24000 and L[p]<=4.75 and L[x]>4.75):continue
        new=x-int(round(7.35*24));old=p-int(round(8.5*24))
        if abs(mean(np.array([((new-old)%Pf)/24.0]))[0])<=4:continue
        used+=1
        i,j=np.searchsorted(ts,[max(x-3000*24,p+400*24),x+4000*24]);v=ts[i:j]
        xs=(v-x)/24.0;on=lambda g:np.abs(((v-g+Pf/2)%Pf-Pf/2)/24.0)<1
        a,b=on(old),on(new)
        for n in range(len(N)):
            s=(xs>=edges[n])&(xs<edges[n+1]);N[n]+=s.sum();O[n]+=(a&s).sum();W[n]+=(b&s).sum()
print(f'{used} B bursts used')
for n in range(len(N)):print(f'  {edges[n]:6d} to {edges[n+1]:5d} us from burst start: {int(N[n]):7d} slow loads; on old grid {100*O[n]/N[n]:5.1f}%, on new grid {100*W[n]/N[n]:5.1f}%')
pre=2;aft=[10,11]
ra=O[pre]/max(W[pre],1);rb=W[aft].sum()/max(O[aft].sum(),1)
print(f'P12a (1000 to 500 us before): old/new = {ra:.1f} -> {"PASS" if ra>=5 else "FAIL"}');print(f'P12b (480 to 2000 us after): new/old = {rb:.1f} -> {"PASS" if rb>=5 else "FAIL"}')
