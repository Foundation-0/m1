# site_data.py <root> : the numbers behind docs/ (the website). <root> holds the unpacked releases of 27 and 29 December (round 5); notes/ and data/ come from this repo.
# Writes docs/data.js, which holds every number the charts draw. Nothing in it is simulated.
# Two sources come from other scripts: notes/timer_chain.txt (src/timer_chain.py) and verify4/results/main_s1.json (the fourth check).
import numpy as np,json,re,sys,glob
from pathlib import Path
R=Path(sys.argv[1]);sys.path.insert(0,'src');out={}
exec(open('src/trains.py').read().split('def report(')[0])          # all_quads, trains

# 1. clock: chance that beat k of 64 needed a skipped tick, mean of three recordings; and the gap while the graphics chip worked (run g1)
P64=np.array([[float(x) for x in l.split('mod 64: ')[1].split()] for l in open('notes/sub64.txt')]);out['skip']=[round(x,3) for x in P64.mean(0)]
src=open('src/heatplace_an.py').read();exec(src[src.index('def gap('):src.index('def series(')])
g=np.array([gap(f) for f in sorted(glob.glob(str(R/'data/hp/g1_b*.bin')))]);L=[b for b in json.load(open(R/'data/hp/g1.json'))];t0=g[0,0]
out['gap']=[[round((a-t0)/24e6,2),round(b,2)] for a,b,_ in g];out['gapLoad']=[round((L[0][1]-t0)/24e6,1),round((L[-1][2]-t0)/24e6,1)]

# 2. pause: long stalls per 1 us around the pulse (15 bins), main memory and the 6 MB control
for k,n in(('dram','dram2_b'),('l2','slc_6')):
    l=next(x for x in open('notes/pulse2.txt') if x.startswith(n));out.setdefault('pause',{})[k]=json.loads(re.search(r'\[.*?\]',l)[0])

# 3. trains: every load held 1.5 us or more in the third checker's run s1, folded at train A's period
z=np.load(R/'verify3/data/s1.npz');h=z['h'];t=np.int64(h[4])+np.cumsum(z['delta'].astype(np.int64));d=z['d'].astype(int);m=(z['kind']==0)&(d>=36)&(d<600);t,d=t[m],d[m]
T=trains(all_quads(t,d),0.06)[:2];T.sort(key=lambda tr:np.median([v[1] for v in tr]));PA=200.4975;x0=T[0][0][0]
ph=(((t-x0)/(PA*24000)+.3)%1-.3)*PA;k=(ph>-2)&(ph<14)
out['held']=np.c_[np.round((ph[k]+2)*100),np.round((t[k]-t[0])/24e6*10)].astype(int).ravel().tolist()   # x: 10 us units from -2 ms, y: 0.1 s
# offset of B from the latest A, one per round, ms
a=np.array([v[0] for v in T[0]]);b=np.array([v[0] for v in T[1]]);i=np.searchsorted(a,b,'right')-1;o=(b-a[np.maximum(i,0)])/24e3;ok=(i>=0)&(o<20);out['offset']=[round(float(x),3) for x in o[ok]]

# 4. bits: watts (PSVR) for each kind of data, three runs
OFF=3419233526142;W={}                                               # same windows as src/ebits_an.py, so the numbers match LOG.md section 3
for s in('11','12','13'):
    lg=json.load(open(f'data/ebits_{s}.json'));x={};T={};r={}
    for l in open(R/f'data/ebits_{s}.tsv'):
        a,q,k,n,v=l.rstrip('\n').split('\t');a=int(a)
        if k=='S' and n in('PSTR','PZC0','PZC1','PHPC','PSVR','Tp01','TC10') or k=='R' and n.startswith('Energy Model'):
            T.setdefault(a,int(q))
            if n=='PSVR':x[a]=float(v)
    for e in lg:r.setdefault(e['cond'],[]).append(np.mean([x.get(i,0) for i,q in T.items() if e['t0']-OFF+1.6*24e6<=q<=e['t1']-OFF+.1*24e6]))
    for c in r:W.setdefault(c,[]).append(round(float(np.mean(r[c])),2))
out['watts']=W

# 5. heat: rise in C, median of the three heat-map runs; one matrix thread from the placement runs
K=['Tp00','Tp04','Tp0C','Tp0G','Tp0K','Tp0O','Tp0W','Tp0a','Tp08','Tp0S','Tg04','Tg0C','Tg0K','Tg0S','Ta00','Ta02'];C='int1 int8 fp8 amx2 memr4 ecore gpu gpumem ane ssd'.split()
M={r[0][2:]:r for r in json.load(open('data/atlas_matrix.json')) if r[0].startswith('S:')};out['sensors']=K
out['heat']={c:[round(M[q][3][C.index(c)],1) for q in K] for c in('fp8','amx2','gpu','ane')};out['idle']=[round(M[q][4],1) for q in K]
rows=[l.split() for l in open('notes/heatplace.txt') if re.match(r'p\d amx1',l)];H='Tp08 Tp0S Tp00 Tp04 Tp0C Tp0G Tp0K Tp0O Tp0W Tp0a'.split();v=np.array([[float(x) for x in r[5:15]] for r in rows]).mean(0)
out['heat']['amx1']=[round(float(v[H.index(q)]),1) if q in H else None for q in K]

# 6. latency staircase and wake-up ramp
out['lat']=[[int(p[0]),float(p[2])] for p in(l.split() for l in open('notes/lat.txt')) if len(p)==4]
r=open('notes/ramp.txt').read().split('\n');out['ramp']=[json.loads(r[0][r[0].index('['):]),json.loads(next(x for x in r if x.startswith('cpu 5')).split(' ',4)[4])]

# 7. the early change: slow loads per 100 bursts, old timing and new timing, 30 us bins before a train B burst
out['early']=[[int(q[0]),float(q[2]),float(q[3])] for q in re.findall(r'(-?\d+)\.\.\s+(-?\d+): old\s+([\d.]+)\s+new\s+([\d.]+)',open('notes/handover.txt').read())]
# 8. figures the notes already hold: five trips to memory, the four stalls of a burst, periods, forecasts, the voltage table, energy
note=lambda f:Path(f).read_text()
def one(pat,text):
    q=re.findall(pat,text,re.M);assert len(q)==1,(pat,len(q));return q[0]
at=dict(out['lat']);ssd=float(one(r'^ *4096 B:.* median ([\d.]+) ',note('notes/ssdlat.txt')))
out['trip']=[['Nearest cache','128 KB in use',at[128]],['Cluster cache','1 MB in use',at[1024]],['Shared cache','24 MB in use',at[24576]],['Main memory','512 MB in use',at[524288]],['SSD','4 KB, middle value',round(ssd*1000)]]   # ns
t1=json.loads(note('verify4/results/main_s1.json'))['test1'];out['burst']={k:[round(x,1) for x in t1[k]['len_median_us']] for k in 'AB'};out['period']={k:round(t1[k]['adjacent']['P_us']/1000,3) for k in 'AB'}   # us, ms
tc=note('notes/timer_chain.txt');out['forecast']=[]
for k,label in(('3.s1','Third check, run 1'),('3.s2_ui','Third check, run 2'),('3.s3_dram','Third check, run 3'),('4.s1','Fourth check, run 1'),('4.s2','Fourth check, run 2')):
    same,hit=one(r'^  '+re.escape(k)+r' +within 0\.5 us [\d.]+%; same move every round ([\d.]+)%.*over all \d+, clear or not, ([\d.]+)%',tc);out['forecast'].append([label,float(hit),float(same)])
vf=note('notes/vf_tables.txt');cl=[[(int(a),int(b)) for a,b in re.findall(r'(\d+)MHz@(\d+)mV',one(rf'^P-cluster {i} (.*)$',vf))] for i in(0,1)];assert [a for a,_ in cl[0]]==[a for a,_ in cl[1]]
out['volts']={'mhz':[a for a,_ in cl[0]],'mv':[[b for _,b in c] for c in cl]}
kj=one(r"^energy since boot \(kJ\): (.*)$",note('notes/biography.txt'));out['energy']=[[n,round(float(one(rf"'{k}': ([\d.]+)",kj))/1000,2)] for n,k in(('Processor cores','CPU Energy'),('Memory chips','DRAM0'),('Graphics','GPU Energy'),('Neural Engine','ANE0'))]   # MJ
gi=[b['instr']/((b['t1']-b['t0'])/24e6) for s in('11','12','13') for b in json.load(open(f'data/ebits_{s}.json'))];out['perBit']=round(float((np.mean(W['flip'])-np.mean(W['zero']))/np.mean(gi)/128*1e12),2)   # pJ: extra watts over 128-bit operations a second, per bit

# 9. the Neural Engine: the fresh runs of src/ane_*.py (LOG section 12)
aj=lambda n:json.load(open(f'data/ane_{n}.json'));mid=lambda v:float(np.median(v));A={'table':[300,540,780,1020,1260,1500],'bin':20}
pk=[one(r'^each layer adds .* us, ([\d.]+) trillion',q) for q in note('notes/ane_clock.txt').split('$ python3')[1:] if 'ane_clock.py peak' in q];pace=aj('clock_pace_101')['rows'];near=aj('clock_near_101')['rows'];pw=aj('power_201');use={k:aj(f'use_{k}_101') for k in('ops','detour','share','load','nets')};pack=aj('memory_size_402')['rows'];wd=aj('clock_width_201')
A['pace']=[[int(k),round(v)] for k,v in sorted(pace.items(),key=lambda q:int(q[0]))]                              # ms between requests, us each
G=[(y/(np.array(t['gap_us'])-t['fixed'])) for f in('clock_steps_201_64x48x80','clock_steps_201_32x112x136') for t in aj(f)['tests'].values() for y in[t['cycles']]];h,e=np.histogram(np.concatenate(G),bins=np.arange(260,1601,20));A['gears']=[[int(a),int(b)] for a,b in zip(e,h) if b]
A['wake']=[['First after 3 seconds of rest',round(mid(pw['wake_ms']['after 3 s, still on']),1)],['First after it switched off',round(mid(pw['wake_ms']['after it switched off']),1)]]
ex=aj('examples');A['tiny']=ex['tiny'];A['hand']=ex['hand'];A['blocks']=[[c,round(t,1)] for c,t in zip(wd['channels'],wd['us'])]
sq={r['kind']:(mid(r['read']),mid(r['us'])) for r in pack if (r['channels'],r['layers'])==(1024,8)};A['squeeze']=[[t,*(round(a/b,2) for a,b in zip(sq[k],sq['16 bit']))] for t,k in(('16 bit','16 bit'),('8 bit','8 bit'),('4 bit','4 bit'),('16 values','table of 16 values'),('Half zeros','half zeros'))]
A['nets']=[[t,[[u,round(min(use['nets']['rows'][k][q]['hot']),2),round(use['nets']['rows'][k][q]['paced'][0],2)] for u,q in(('Neural Engine','ne'),('Graphics','gpu'),('Processor','cpu'))]] for t,k in(('ResNet-50, one picture','ResNet-50, one 224x224 picture'),('Text network, 128 words','text, 128 words, linear'),('Text network, 512 words','text, 512 words, linear'))]
no=[k for k,v in use['ops']['rows'].items() if v.startswith('processor')];assert all(k in no for k in('sin','cos','cumsum','topk','argsort','gather','mod','conv 14x14')) and 'conv 13x13' not in no   # the list in the page's text
A['text']={'peak':f"{max(map(float,pk)):.1f}",'off':f"{mid(pw['off_s']):.1f}",'near':f"{mid(near['graphics busy'])/1e3:.1f}",'alone':f"{mid(near['nothing'])/1e3:.1f}",'trip':f"{mid([r['each'] for r in use['detour']['rows']]):.0f}"}
tot=[tuple(map(int,q)) for q in re.findall(r'TOTAL: rule wrong on (\d+) of (\d+)',note('notes/ane_arith.txt').split('=== Second set')[1])];assert len(tot)==3 and not sum(a for a,_ in tot);A['text']['outputs']=f"{sum(int(n) for n in re.findall(r'^(?!plain ).{34}\s+(\d+) outputs,',note('notes/ane_arith.txt').split('=== Second set')[1],re.M)):,}";   # layers that multiply and add, without the plain sums
assert len(use['ops']['rows'])==67 and len(no)==20;A['text']['slow']=f"{aj('clock_ends_201')['ratio']:.1f}"
E=aj('energy_201');A['text']['cheap']=f"{100*E['background']['pJ']/E['normal']['pJ']:.0f}";out['ane']=A

Path('docs/data.js').write_text('// written by src/site_data.py from this repo\'s recordings\nconst DATA='+json.dumps(out,separators=(',',':'))+';\n')
for q,v in out.items():print(q,str(v)[:300])
