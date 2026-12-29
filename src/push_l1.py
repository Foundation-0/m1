# push_l1.py: the control. A cache-hit loop ran beside the memory loop (third check, run s3). Does it see the stall bursts?
import numpy as np
exec(open('src/push_more.py').read().split("a,da,_=")[0])
def every(path):
    z=np.load(path);h=z['h'];return np.int64(h[4])+np.cumsum(z['delta'].astype(np.int64)),z['d'].astype(int),z['kind']
a,da,ka=every('verify3/data/s3_dram.npz');b,db,kb=every('verify3/data/s3_l1.npz')
m=(ka==0)&(da>=36)&(da<600);q=quads(a[m],da[m])
for name,t,d,k in (('memory loop',a,da,ka),('cache-hit loop',b,db,kb)):
    for label,sel in (('loads of 1.25 us or more',(k==0)&(d>=30)),('loop holes of 1.5 us or more',k==2)):
        x=t[sel];near=sum(np.searchsorted(x,g+12000)-np.searchsorted(x,g-2400) for g in q);flat=sel.sum()*len(q)*(14400/(a[-1]-a[0]))
        print(f'{name:15s} {label:30s}: {sel.sum():6d} in all;  from 0.1 ms before to 0.5 ms after a burst: {near:5d} (chance {flat:7.1f})')
print(f'bursts in the memory loop: {len(q)}')
