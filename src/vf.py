import re,struct
t=open('data/ioreg_dt.txt',errors='replace').read()
tab={}
for m in re.finditer(r'"((?:voltage-states|perf-states)[\w-]*)" = <([0-9a-f]+)>',t):
    b=bytes.fromhex(m[2]); tab.setdefault(m[1],[struct.unpack('<II',b[i:i+8]) for i in range(0,len(b)-7,8)])
def mhz(x): return 0 if x==0 else (x/1e6 if x>1e7 else 65536e6/x/1e6*1e0 if False else 65536e3/x)
names={'voltage-states1':'E-cluster','voltage-states5':'P-cluster 0','voltage-states13':'P-cluster 1'}
for k,n in names.items(): print(n,' '.join(f'{mhz(f):.0f}MHz@{v}mV' for f,v in tab[k]))
a,b=tab['voltage-states5'],tab['voltage-states13']
print('P1-P0 mV by state:',[(round(mhz(f)),w-v) for (f,v),(g,w) in zip(a,b)])
for k in ('perf-states','perf-states1','perf-states2','perf-states3','perf-states-sram'):
    if k in tab: print('GPU',k,len(tab[k]),' '.join(f'{f/1e6:.0f}@{v}' for f,v in tab[k]))
for k in ('voltage-states8','voltage-states31','voltage-states30','voltage-states11'): print(k,' '.join(f'{f/1e6:.0f}@{v}' for f,v in tab[k]))
