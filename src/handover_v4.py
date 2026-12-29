# handover_v4.py : P13 (notes/handover_prereg.txt) on the fourth checker's recordings.
import numpy as np,lzma
exec(open('src/comb_reset.py').read().split("for f in ('s1'")[0].replace("TOL=float(sys.argv[1]) if len(sys.argv)>1 else 6.0","TOL=12.0"))
C={'A':0,'B':0};E={'A':0,'B':0};used=0;rate=np.zeros(4);width=np.array([120,420,240,180]);newpre=0
for f in ('s1','s2','s4','s5'):
    r=np.frombuffer(lzma.decompress(open(f'verify4/data/{f}.t0.ev.xz','rb').read()),dtype=np.uint64)
    d=(r&np.uint64(0xFFFFFF)).astype(np.int64);t=(r>>np.uint64(24)).astype(np.int64)-d
    m=(d>=30)&(d<600);q=all_quads(t[m],d[m]);c=np.sort(q[:,0].astype(np.int64));L=dict(zip(q[:,0].astype(np.int64),q[:,1]))
    ts=np.sort(t[(d>=7)&(d<30)])
    for x in c:
        n='A' if L[x]<=4.75 else 'B';C[n]+=1
        i,j=np.searchsorted(ts,[x-int(134.5*24),x-int(131.5*24)]);E[n]+=j>i
    for p,x in zip(c,c[1:]):
        if not (60000<x-p<60*24000 and L[p]<=4.75 and L[x]>4.75):continue
        new=x-int(round(7.35*24));old=p-int(round(8.5*24))
        if abs(mean(np.array([((new-old)%Pf)/24.0]))[0])<=4:continue
        used+=1
        i,j=np.searchsorted(ts,[x-600*24,x]);v=ts[i:j];xs=(v-x)/24.0
        a=np.abs(((v-old+Pf/2)%Pf-Pf/2)/24.0)<1
        for n,(lo,hi) in enumerate(((-120,0),(-600,-180),(-420,-180),(-600,-420))):rate[n]+=((xs[a]>=lo)&(xs[a]<hi)).sum()
    print(f'  after {f}: bursts A {C["A"]}, B {C["B"]}',flush=True)
for n in 'AB':print(f'P13a train {n}: -133 us load in {100*E[n]/C[n]:.0f}% of {C[n]} bursts -> {"PASS" if E[n]/C[n]>=0.2 else "FAIL"}')
width=np.array([120,420,240,180]);per=rate/used/width*30*100
print(f'{used} B bursts for the grid test. Old-grid loads per 100 bursts per 30 us: -120..0 {per[0]:.2f}; -600..-180 {per[1]:.2f}; -420..-180 {per[2]:.2f}; -600..-420 {per[3]:.2f}')
print(f'P13b: ratio {per[0]/per[1]:.2f} -> {"PASS" if per[0]/per[1]<0.25 else "FAIL"}');print(f'P13c: ratio {per[2]/per[3]:.2f} -> {"PASS" if 0.7<=per[2]/per[3]<=1.3 else "FAIL"}')
