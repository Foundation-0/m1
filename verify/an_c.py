import numpy as np
d=np.vstack([np.loadtxt('c1.txt'),np.loadtxt('c2.txt')])
names=['zeros','zeros(A/A)','alternating','const-ones']
for k,nm in enumerate(names):
    r=d[d[:,1]==k]
    print(f'{nm:12s} n={len(r)} PSVR {r[:,2].mean():.3f} sd {r[:,2].std(ddof=1):.3f} [{r[:,2].min():.3f},{r[:,2].max():.3f}]  PZC0 {r[:,3].mean():.3f} sd {r[:,3].std(ddof=1):.3f}  Ginstr/s {r[:,4].mean():.2f}')
z=d[d[:,1]<2]
for col,nm in ((2,'PSVR'),(3,'PZC0')):
    for k in (2,3): print(nm,names[k],'/ zeros(pooled) =',round(d[d[:,1]==k][:,col].mean()/z[:,col].mean(),4))
    print(nm,'A/A =',round(d[d[:,1]==1][:,col].mean()/d[d[:,1]==0][:,col].mean(),4))
for f in ('c1.txt','c2.txt'):
    a=np.loadtxt(f); zz=a[a[:,1]<2]
    print(f,'alt/zero PSVR',round(a[a[:,1]==2][:,2].mean()/zz[:,2].mean(),3),'PZC0',round(a[a[:,1]==2][:,3].mean()/zz[:,3].mean(),3))
