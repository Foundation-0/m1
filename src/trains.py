# trains.py: every four-stall pattern, wherever it is. Do they fall into one or several periodic trains?
import numpy as np
P=200.497*24000
def all_quads(a,da):
    u=(a-a[0])/24.0;out=[];last=-1e9
    for i in range(len(u)):
        if u[i]-last<400 or not (3.0<da[i]/24<7.0):continue
        v=u[i+1:i+80]-u[i];l=da[i+1:i+80]/24
        if all(np.any(np.abs(v-o)<6) for o in (120,240,360)):
            third=l[np.argmin(np.abs(v-360))]
            if third<0.8*da[i]/24:out.append((a[i],da[i]/24));last=u[i]        # fourth one is shorter: fixes which is first
    return np.array(out)
def trains(q,tol=0.35):
    # greedy: a train is a run whose next member is one period (+/- tol ms) after the last, allowing gaps of up to 5 periods
    T=[]
    for t,l in q:
        best=None
        for tr in T:
            n=np.round((t-tr[-1][0])/P)
            if 1<=n<=5:
                e=abs((t-tr[-1][0])/n-P)/24e3
                if e<tol and (best is None or e<best[0]):best=(e,tr)
        if best:best[1].append((t,l))
        else:T.append([(t,l)])
    return sorted([tr for tr in T if len(tr)>=8],key=len,reverse=True)
def report(name,a,da):
    q=all_quads(a,da);T=trains(q,0.06);t0=a[0];dur=(a[-1]-t0)/24e6
    print(f'{name}: {len(q)} patterns in {dur:.0f} s ({dur/0.200497:.0f} periods); trains of 8 or more: {len(T)}, holding {sum(map(len,T))} patterns')
    for tr in T[:8]:
        x=np.array([v[0] for v in tr]);l=np.array([v[1] for v in tr]);n=np.round(np.r_[0,np.cumsum(np.round(np.diff(x)/P))]);co=np.polyfit(n,x,1);r=(x-np.polyval(co,n))/24
        ph=((x[0]-t0)/24e3)%200.497
        print(f'   {len(tr):4d} patterns from {(x[0]-t0)/24e6:6.1f} to {(x[-1]-t0)/24e6:6.1f} s  period {co[0]/24e3:.5f} ms  length of first stall {np.median(l):.1f} us  miss sd {r.std():.1f} us  phase at start {ph:6.1f} ms')
def from_npz(f):
    z=np.load(f);h=z['h'];t=np.int64(h[4])+np.cumsum(z['delta'].astype(np.int64));d=z['d'].astype(int);m=(z['kind']==0)&(d>=30)&(d<600);return t[m],d[m]
for f in ('s1','s2_ui','s3_dram'):report(f'third check {f}',*from_npz(f'verify3/data/{f}.npz'))
exec(open('src/bursts_an.py').read().split("def quads(")[0].replace("import numpy as np,sys",""))
a,da,_=load('data/heart/burst_mem.bin');m=da<600;report('my recorder',a[m],da[m])
