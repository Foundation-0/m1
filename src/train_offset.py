# train_offset.py: B minus A, extrapolated back to the moment each recording's loop began, and its growth per round.
import numpy as np
exec(open('src/trains.py').read().split("def report(")[0])
def from_npz(f):
    z=np.load(f);h=z['h'];t=np.int64(h[4])+np.cumsum(z['delta'].astype(np.int64));d=z['d'].astype(int);m=(z['kind']==0)&(d>=30)&(d<600);return t[m],d[m],int(h[4])
exec(open('src/bursts_an.py').read().split("def quads(")[0].replace("import numpy as np,sys",""))
def mine(p):
    a,d,t0=load(p);m=d<600;return a[m],d[m],t0
for name,(t,d,t0) in [(f,from_npz(f'verify3/data/{f}.npz')) for f in ('s1','s2_ui','s2_bg','s3_dram')]+[('mine',mine('data/heart/burst_mem.bin'))]:
    T=trains(all_quads(t,d),0.06)[:2];fit=[]
    for tr in T:
        x=np.array([v[0] for v in tr]);n=np.round(np.r_[0,np.cumsum(np.round(np.diff(x)/P))]);fit.append((np.median([v[1] for v in tr]),x,n))
    fit.sort(key=lambda v:v[0]);(_,xa,na),(_,xb,nb)=fit
    G=[];X=[]
    for a,k in zip(xa,na):
        b=xb[np.argmin(np.abs(xb-a))]
        if abs(b-a)<24*90000:G.append((b-a)/24.0);X.append(k+(xa[0]-t0)/P)
    G,X=np.array(G),np.array(X);co=np.polyfit(X,G,1)
    for _ in range(3):
        r=G-np.polyval(co,X);ok=np.abs(r)<60;co=np.polyfit(X[ok],G[ok],1)
    print(f'{name:8s}: loop began {t0/24e6:11.1f} s on the counter;  B - A back then {co[1]:+7.0f} us;  grows {co[0]:.2f} us per round;  rounds fitted {ok.sum()}')
