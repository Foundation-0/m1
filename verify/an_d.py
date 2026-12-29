import numpy as np
K="Tp08 Tp0S Tp00 Tp04 Tp0C Tp0G Tp0K Tp0O Tp0W Tp0a".split()
R={}
for f in ('d1.txt','d2.txt','d3.txt'):
    for l in open(f):
        s=l.split(); R.setdefault(s[1],[]).append([float(x) for x in s[3:13]])
print('mean delta C   '+' '.join(f'{k:>6}' for k in K))
for c,v in R.items(): print(f'{c:8s}      '+' '.join(f'{x:6.2f}' for x in np.mean(v,0)))
d=np.array(R['dgemm2']);
for o in ('fma8','fma2'):
    x=d-np.array(R[o]); print(f'dgemm2-{o} per repeat (positive => hotter under dgemm):')
    for r in x: print('             '+' '.join(f'{v:6.2f}' for v in r))
