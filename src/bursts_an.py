# bursts_an.py <memory.bin> <cache.bin>: score P6 (notes/burst_prereg.txt).
import numpy as np,sys
def load(p):
    B=open(p,'rb').read();k=int(np.frombuffer(B,'<u8',1)[0]);hd=np.frombuffer(B,'<u8',4);E=np.frombuffer(B,'<u8',2*k,32).astype(np.int64);return E[0::2],E[1::2],int(hd[2])
def quads(t,d,tol=8.0):
    u=(t-t[0])/24.0;out=[];last=-1e9
    for i in range(len(u)):
        if u[i]-last<50000:continue
        if all(np.any(np.abs(u[i+1:i+60]-u[i]-o)<tol) for o in (120,240,360)):out.append(i);last=u[i]
    return np.array(out)
a,da,t0=load(sys.argv[1]);b,db,_=load(sys.argv[2]);ma=da<600;a,da=a[ma],da[ma]
i=quads(a,da);q=a[i];iv=np.diff(q)/24e3;span=(a[-1]-a[0])/24e3;per=200.497
on=np.abs(iv-per)<=0.002
print(f'memory loop: {len(a)} loads of 1.25 us or more in {span/1000:.1f} s; {len(q)} four-stall patterns; gaps of one period (200.497 +/- 0.002 ms): {on.sum()} of {int(span/per)} periods = {on.sum()/int(span/per)*100:.0f}%; median gap {np.median(iv):.4f} ms')
lens=[np.median([da[j+np.searchsorted(a[j:j+60],a[j]+o*24-200)] for j in i])/24 for o in (0,120,240,360)]
print('   typical lengths at 0, 120, 240, 360 us: '+', '.join(f'{v:.1f}' for v in lens)+' us')
def excess(t):
    near=sum(np.searchsorted(t,g+12000)-np.searchsorted(t,g-2400) for g in q);chance=len(t)*len(q)*14400/(a[-1]-a[0]);return near,chance
na,ca=excess(a);nb,cb=excess(b[db<600])
print(f'   long loads from -0.1 to +0.5 ms of a start: memory loop {na} (chance {ca:.0f}), cache-hit loop {nb} (chance {cb:.0f}); cache-hit excess is {max(0,nb-cb)/(na-ca)*100:.1f}% of the memory excess')
print('P6(a)', 'PASS' if on.sum()/int(span/per)>=0.9 else 'FAIL', ' P6(b)', 'PASS' if max(0,nb-cb)/(na-ca)<0.10 else 'FAIL')
