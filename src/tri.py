import sys;sys.path.insert(0,'src')
import numpy as np
from atlas_an import load,COND
D={s:load(s) for s in (1,2,3)}
def cat(k): return np.concatenate([D[s][0]['S:'+k] for s in (1,2,3)])
print('per-sensor constant between raw (…0) and offset (…1) reading, and spread over 192 s:')
ks=sorted(k[2:] for k in D[1][0] if k[0]=='S' and k[2]=='T' and len(k)==6)
import itertools
pairs=[]
for a,b in zip(ks,ks[1:]):
    if a[:2]==b[:2] and a[1] in 'peghsmdaE':
        d=cat(b)-cat(a); m=(cat(a)>1)
        if m.sum()>50 and d[m].std()<0.05: pairs.append((a,b,round(float(np.median(d[m])),3),round(float(d[m].std()),4)))
for p in pairs: print(' ',p)
print('\nAMX test: response(amx2)/response(int8) and (fp8) per triplet, each seed')
from atlas_an import response
R={s:response(s)[0] for s in (1,2,3)}
for k in [k for k in ks if k[:2] in('Tp','Te','Tg','Th','Ts','Tm','Td')]:
    r=np.array([R[s]['S:'+k][2] for s in (1,2,3)]); print(k,' '.join(f'{c}:'+'/'.join(f'{q:.1f}' for q in r[:,i]) for i,c in enumerate(COND) if c in('int8','fp8','amx2','ecore','gpu','ane','memr4')))
g=np.fromfile('data/gaps1.bin',dtype=[('t','<u8'),('d','<u4'),('c','<u4')])
print('\ngaps',len(g),'total stolen %.3f%%'%(g['d'].sum()/24e6/8*100),'duration us pct',np.percentile(g['d']/24,[5,25,50,75,95,99.9]).round(2))
dt=np.diff(g['t'])/24.;h,e=np.histogram(dt,bins=np.arange(0,10001,50));o=np.argsort(-h)[:12];print('inter-gap us bins',[(int(e[i]),int(h[i])) for i in o])
for c in np.unique(g['c']): print(' cpu',c,(g['c']==c).sum(),end='')
