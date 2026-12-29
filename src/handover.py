# handover.py (exploratory): where does the old grid stop and the new one start? B bursts, grids >4 us apart.
# Also the -133 and -113 us loads: how often together, and are later rounds any different?
import numpy as np
exec(open('src/comb_reset.py').read().split("for f in ('s1'")[0].replace("TOL=float(sys.argv[1]) if len(sys.argv)>1 else 6.0","TOL=12.0"))
edges=np.arange(-600,1,30);N=len(edges)-1;O=np.zeros(N);W=np.zeros(N);used=0;tab=np.zeros((2,2),int);gapdiff=[];lastold=[]
for f in ('s1','s2_ui','s2_bg','s3_dram'):
    z=np.load(f'verify3/data/{f}.npz');h=z['h'];t=np.int64(h[4])+np.cumsum(z['delta'].astype(np.int64));d=z['d'].astype(int);k=z['kind']
    m=(k==0)&(d>=30)&(d<600);q=all_quads(t[m],d[m]);c=np.sort(q[:,0].astype(np.int64));L=dict(zip(q[:,0].astype(np.int64),q[:,1]))
    ts=t[(k==0)&(d>=7)&(d<30)]
    for p,x in zip(c,c[1:]):
        if not (60000<x-p<60*24000 and L[p]<=4.75 and L[x]>4.75):continue
        new=x-int(round(7.35*24));old=p-int(round(8.5*24))
        delta=mean(np.array([((new-old)%Pf)/24.0]))[0]
        if abs(delta)<=4:continue
        used+=1
        i,j=np.searchsorted(ts,[x-600*24,x]);v=ts[i:j];xs=(v-x)/24.0
        on=lambda g:np.abs(((v-g+Pf/2)%Pf-Pf/2)/24.0)<1
        a,b=on(old),on(new)
        O+=np.histogram(xs[a],edges)[0];W+=np.histogram(xs[b],edges)[0]
        e1=np.any(np.abs(xs+133)<1.5);e2=np.any(np.abs(xs+113)<1.5);tab[int(e1),int(e2)]+=1
        if a.any():lastold.append((xs[a].max(),delta))
print(f'{used} B bursts; per 100 bursts, slow loads on each grid by 30 us bin before the burst start')
for n in range(N):print(f'  {edges[n]:5d}..{edges[n+1]:5d}: old {100*O[n]/used:5.1f}   new {100*W[n]/used:5.1f}')
print(f'-133 us load and -113 us load in the same burst: neither {tab[0,0]}, only -113 {tab[0,1]}, only -133 {tab[1,0]}, both {tab[1,1]}')
