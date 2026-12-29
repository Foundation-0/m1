import json,sys,collections,numpy as np
from math import log
s=sys.argv[1];OFF=3419233526142;log_=json.load(open(f'data/ebits_{s}.json'))
for b in log_: b['t0']-=OFF;b['t1']-=OFF   # CNTVCT -> mach_absolute_time domain
d=collections.defaultdict(dict);T={}
for l in open(f'data/ebits_{s}.tsv'):
    a,t,k,n,v=l.rstrip('\n').split('\t');a=int(a)
    if (k=='S' and n in('PSTR','PZC0','PZC1','PHPC','PSVR','Tp01','TC10')) or (k=='R' and n.startswith('Energy Model')): d[n][a]=float(v);T.setdefault(a,int(t))
C=['zero','ones','flip','rand']
print('throughput Ginstr/s:',{c:[round(b['instr']/((b['t1']-b['t0'])/24e6)/1e9,3) for b in log_ if b['cond']==c] for c in C},'pfrac',min(b['pfrac'] for b in log_))
for n,x in sorted(d.items()):
    r={c:[] for c in C}
    for b in log_:
        y=[x.get(i,0) for i,t in T.items() if b['t0']+1.6*24e6<=t<=b['t1']+0.1*24e6]
        if y: r[b['cond']].append(np.mean(y))
    m={c:np.mean(r[c]) for c in C};se={c:np.std(r[c],ddof=1)/2 for c in C}
    if m['flip']>0 and n.split('/')[-1].split('[')[0] in ('PSTR','PZC0','PZC1','PHPC','PSVR','Tp01','TC10','CPU Energy','PACC0_CPU','PACC1_CPU','PACC0_CPM','PACC1_CPM','EACC_CPU','DRAM0','GPU Energy','AMCC0','DCS0') : print('%-46s'%n,' '.join(f'{c}={m[c]:.4g}±{se[c]:.2g}' for c in C),'| flip/zero %.3f rand/zero %.3f ones/zero %.3f'%(m['flip']/m['zero'],m['rand']/m['zero'],m['ones']/m['zero']))
