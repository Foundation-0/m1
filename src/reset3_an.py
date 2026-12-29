# reset3_an.py: P9. B - A in each memory stretch, fitted so that stray pairs cannot pull the line.
import numpy as np
exec(open('src/trains.py').read().split("def trains(")[0])
exec(open('src/bursts_an.py').read().split("def quads(")[0].replace("import numpy as np,sys",""))
def pairs(tag):
    a,da,t0=load(f'data/heart/{tag}.bin');m=da<600;a,da=a[m],da[m];q=all_quads(a,da)
    B=q[q[:,1]>4.75,0];A=q[q[:,1]<=4.75,0]
    return (A-t0)/24e6,np.array([(B[np.argmin(np.abs(B-v))]-v)/24e3 for v in A]),t0
def fit(s,g,lo,hi):
    k=(s>=lo+0.2)&(s<hi-0.2);s,g=s[k],g[k];sl=0.013/0.2004975        # ms of B - A per second
    C=np.arange(-95,95,0.02);n=[np.sum(np.abs(g-c-sl*(s-lo))<0.15) for c in C];c=C[int(np.argmax(n))]
    ok=np.abs(g-c-sl*(s-lo))<0.2;co=np.polyfit(s[ok],g[ok],1);ok=np.abs(g-np.polyval(co,s))<0.15;co=np.polyfit(s[ok],g[ok],1)
    return co,int(ok.sum()),len(g)
s,g,t_p=pairs('reset3');c1,n1,N1=fit(s,g,0,20);c2,n2,N2=fit(s,g,30,50)
print(f'paused recorder:   first stretch, B - A at its start {np.polyval(c1,0):+.2f} ms ({n1} of {N1} pairs on the line, {c1[0]*200.4975:.1f} us a round)')
print(f'                   second stretch, at 30 s: {np.polyval(c2,30):+.2f} ms ({n2} of {N2} pairs);  carried on from the first it would be {np.polyval(c1,30):+.2f} ms')
s,g,t_o=pairs('reset3_other');lead=(t_p-t_o)/24e6
print(f'unpaused recorder (its clock started {lead:.1f} s earlier):')
for lo,hi in ((0,20),(23,33),(34,62)):
    co,n,N=fit(s,g,lo,hi);print(f'                   {lo:2d} to {hi} s: B - A {np.polyval(co,lo):+.2f} -> {np.polyval(co,hi):+.2f} ms  ({n} of {N} pairs)')
