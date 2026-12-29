# push_grid2.py: one grid for the stall bursts? Fit each of the third check's recordings, then carry each grid to the others.
import numpy as np
exec(open('src/push_more.py').read().split("a,da,_=")[0])
def fit_one(path):
    t,d,_=long_loads(path);q=quads(t,d);T=np.median(np.diff(q)[np.abs(np.diff(q)/24e3-200.497)<0.02])
    for _ in range(4):
        n=np.round((q-q[len(q)//2])/T);r=q-q[len(q)//2]-n*T;r-=np.median(r)
        ok=np.abs(r)<24*30                                    # 30 us: the first group of four
        A=np.c_[n[ok],np.ones(ok.sum())];co=np.linalg.lstsq(A,q[ok].astype(float),rcond=None)[0];T=co[0]
    res=(q[ok]-A@co)/24.0
    return T,co[1],res,q,ok
G={f:fit_one(f'verify3/data/{f}.npz') for f in ('s1','s2_ui','s2_bg','s3_dram')}
for f,(T,c,res,q,ok) in G.items():
    print(f'{f:8s}: {ok.sum():4d} of {len(q)} bursts on the grid; period {T/24e3:.7f} ms; miss: median size {np.median(np.abs(res)):.2f} us, 95th {np.percentile(np.abs(res),95):.2f} us; starts {q[0]/24e6:.0f} s after boot-counter zero')
T1,c1=G['s1'][0],G['s1'][1]
for f,(T,c,res,q,ok) in G.items():
    if f=='s1':continue
    qq=q[ok];r=np.angle(np.exp(2j*np.pi*np.mod((qq-c1)/T1,1.0)))/(2*np.pi)*T1/24.0
    print(f'   s1 grid carried to {f:8s} ({(qq[0]-c1)/24e6:6.0f} s on): lands {np.median(r):+9.1f} us off, spread {np.percentile(r,90)-np.percentile(r,10):6.1f} us')
