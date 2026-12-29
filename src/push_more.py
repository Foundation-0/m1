# push_more.py: (1) do two recorders on different cores stall at the same instants? (2) time from one burst to the next.
import numpy as np
def long_loads(path):
    z=np.load(path);h=z['h'];t=np.int64(h[4])+np.cumsum(z['delta'].astype(np.int64));d=z['d'].astype(int);k=z['kind'];m=(k==0)&(d>=36)&(d<600)
    return t[m],d[m],z
def quads(t,d,tol=8.0):
    # start times of the four stalls 120 us apart seen in push_events.py
    u=(t-t[0])/24.0;out=[];last=-1e9
    for i in range(len(u)):
        if u[i]-last<50000:continue
        ok=all(np.any(np.abs(u[i+1:i+40]-u[i]-o)<tol) for o in (120,240,360))
        if ok:out.append(t[i]);last=u[i]
    return np.array(out)
a,da,_=long_loads('verify3/data/s2_ui.npz');b,db,_=long_loads('verify3/data/s2_bg.npz')
lo,hi=max(a[0],b[0]),min(a[-1],b[-1]);a=a[(a>=lo)&(a<=hi)];b=b[(b>=lo)&(b<=hi)]
def share(x,y,win):                      # share of x with a y start within win us
    i=np.searchsorted(y,x);best=np.full(len(x),1e18)
    for j in (i-1,i):best=np.minimum(best,np.abs(y[np.clip(j,0,len(y)-1)]-x))
    return np.mean(best<=win*24)
qa,qb=quads(a,da[:len(a)]),quads(b,db[:len(b)])
print(f's2, {(hi-lo)/24e6:.0f} s with both running: long loads {len(a)} on one core, {len(b)} on the other')
for win in (2,5,10):print(f'   share of one with a long load on the other within {win:2d} us: {share(a,b,win)*100:4.1f}%   same after shifting by 7 ms: {share(a,b+7*24000,win)*100:4.1f}%')
print(f'   bursts found: {len(qa)} and {len(qb)};  share of bursts starting within 5 us of each other: {share(qa,qb,5)*100:.1f}%')
for path in ('verify3/data/s1.npz','verify3/data/s2_ui.npz','verify3/data/s3_dram.npz'):
    t,d,_=long_loads(path);q=quads(t,d);iv=np.diff(q)/24e3;one=iv[np.abs(iv-200.5)<3]
    print(f'{path.split("/")[-1]}: {len(q)} bursts; {len(one)} of {len(iv)} gaps are one period: median {np.median(one):.4f} ms, middle 80% from {np.percentile(one,10):.4f} to {np.percentile(one,90):.4f}, sd {one.std()*1000:.0f} us')
    n=np.round(iv/np.median(one));r=(iv-n*np.median(one))*1000
    print(f'        all gaps as whole periods: miss in us, median of size {np.median(np.abs(r)):.1f}, 90th {np.percentile(np.abs(r),90):.1f};  first 24 gaps in ms: '+' '.join(f'{v:.3f}' for v in iv[:24]))
