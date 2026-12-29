# burst_follow.py: after P6(a) failed. Follow the grid burst to burst; a moved grid is the control; then the second set of four.
import numpy as np
exec(open('src/bursts_an.py').read().split("a,da,t0=")[0])
P=200.497*24000
def has(a,start,tol):                     # four long loads at 0,120,240,360 us from a start within tol ticks
    lo,hi=np.searchsorted(a,[start-tol,start+tol])
    for j in range(lo,hi):
        u=(a[j:j+60]-a[j])/24.0
        if all(np.any(np.abs(u-o)<8) for o in (120,240,360)):return a[j]
    return None
def seed(a,da):
    q=a[quads(a,da)];iv=np.diff(q)/24e3;return q[:-1][np.abs(iv-200.497)<=0.002][0]
def follow(a,s0):
    starts=[];miss=[];n=0
    for direction in (1,-1):
        pred=s0
        while True:
            pred+=direction*P
            if pred<a[0] or pred>a[-1]:break
            n+=1;g=has(a,pred,24*50)
            if g is not None:starts.append(g);miss.append((g-pred)/24.0);pred=g
    return n,np.array(starts),np.array(miss)
def second(a,da,starts):                  # a second set of four starting 0.45 to 0.75 ms after the first
    got=[];L=[]
    for s in starts:
        g=has(a,s+24*600,24*150)
        if g is not None:
            got.append((g-s)/24.0);j=np.searchsorted(a,g)
            L.append([da[j+np.searchsorted(a[j:j+60],g+o*24-200)]/24 for o in (0,120,240,360)])
    return np.array(got),np.array(L)
def show(name,a,da,control):
    s0=seed(a,da);n,st,miss=follow(a,s0)
    print(f'{name}: first set in {len(st)} of {n} periods ({len(st)/n*100:.0f}%); miss from predicted time: median size {np.median(np.abs(miss)):.2f} us, 90th {np.percentile(np.abs(miss),90):.2f} us')
    off,L=second(a,da,st)
    print(f'   second set of four in {len(off)} of {len(st)} of those bursts; starts {np.percentile(off,10):.0f} to {np.percentile(off,90):.0f} us after the first; typical lengths '+', '.join(f'{v:.1f}' for v in np.median(L,0))+' us')
    if control:
        for shift in (37.0,91.0,143.0):
            c=m=0
            for k in range(-150,150):
                p=s0+shift*24000+k*P
                if a[0]<p<a[-1]:m+=1;c+=has(a,p,24*50) is not None
            print(f'   control, grid moved {shift:.0f} ms: {c} of {m} periods')
a,da,_=load('data/heart/burst_mem.bin');m=da<600;show('my recorder, 60 s',a[m],da[m],True)
for f in ('s1','s2_ui','s3_dram'):
    z=np.load(f'verify3/data/{f}.npz');h=z['h'];t=np.int64(h[4])+np.cumsum(z['delta'].astype(np.int64));d=z['d'].astype(int);m=(z['kind']==0)&(d>=30)&(d<600)
    show(f'third check {f}',t[m],d[m],False)
