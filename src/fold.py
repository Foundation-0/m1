# fold event times at a FIXED pre-stated period (24e6/32768 ticks) + scan nearby periods; null = event times drawn from the same loop's own timestamps
import numpy as np,sys
sys.path.insert(0,'src');from dram_an import load
P0=24e6/32768
def ray(t,p): return np.abs(np.exp(-2j*np.pi*t/p).sum())**2/len(t)
def H(t,p,n=20): return sum(ray(t,p/k) for k in range(1,n+1))/n   # mean power over 20 harmonics; noise ~1
rng=np.random.default_rng(5)
for fn in sys.argv[1:]:
    T,L,C=load(fn);med=np.median(L);ev=T[(L>=med+2)&(L<60)].astype(float)
    ps=P0*(1+np.linspace(-300e-6,300e-6,601));s=np.array([H(ev,p) for p in ps]);b=ps[s.argmax()]
    nul=[H(rng.choice(T,len(ev),replace=False).astype(float),P0) for _ in range(200)]
    off=[H(ev,P0*q) for q in rng.uniform(.8,1.2,200)]
    h,_=np.histogram((ev%b)/b,bins=24);print(fn,'events',len(ev),'H(32768Hz)=%.1f best H=%.1f at offset %.1f ppm | null max %.2f | wrong-period max %.2f'%(H(ev,P0),s.max(),(b/P0-1)*1e6,max(nul),max(off)));print('   phase histogram',h.tolist())
