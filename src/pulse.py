# fold DRAM latency at the ~125.09 us period: period from run b, shape checked on run c (held out)
import numpy as np,sys
sys.path.insert(0,'src');from dram_an import load
P=24e6/32768
def get(fn):
    T,L,C=load(fn);T=T.astype(np.int64);L=L.astype(float);med=np.median(L);ph=T%P;e=(L>=med+2)&(L<60);h,_=np.histogram(ph[e],bins=733,range=(0,P));s=h.argmax()/733*P;k=(np.abs((ph-s+P/2)%P-P/2)>6)&(L<60);return T[k]-L[k],L[k]
def H(t,p,n=30): return np.mean([np.abs(np.exp(-2j*np.pi*k*t/p).sum())**2/len(t) for k in range(1,n+1)])
Tb,Lb=get('data/dram2_b.bin');Tc,Lc=get('data/dram2_c.bin');p0=125.0874*24
def best(T,L,c,w,n):
    t=T[L>=np.median(L)+4];ps=np.linspace(c-w,c+w,n);h=[H(t,p) for p in ps];return ps[int(np.argmax(h))],max(h)
def refine(T,L):
    p,h=best(T,L,p0,.6,241);p,h=best(T,L,p,.01,201);return p,h
pb,hb=refine(Tb,Lb);pc,hc=refine(Tc,Lc);print('period run b %.5f us (H=%.0f)  run c %.5f us (H=%.0f)  -> %.3f Hz'%(pb/24,hb,pc/24,hc,24e6/pb));print('sub-harmonic check (would be stronger if true period were longer): H(2p)=%.1f H(4p)=%.1f  H(8p)=%.1f'%tuple(H(Tb[Lb>=np.median(Lb)+4],pb*k,30*k) for k in (2,4,8)))
print('in units of nominal LPDDR tREFI 3.90625 us:',pb/24/3.90625)
for nm,T,L,p in (('b',Tb,Lb,pb),('c',Tc,Lc,pb)):
    q=T%p;t=q[L>=np.median(L)+4];h,e=np.histogram(t,bins=int(p),range=(0,p));c=e[h.argmax()];r=(q-c+p/2)%p-p/2;base=L[np.abs(r)>100].mean();print('run',nm,'baseline latency %.1f ns; mean EXTRA latency (ns) by issue time relative to pulse, 41.7 ns steps:'%(base/24e-3))
    print('   ',' '.join('%+d:%.0f'%(k*41.667,(L[(r>=k-.5)&(r<k+.5)].mean()-base)/24e-3) for k in range(-10,8)));m=(np.abs(r)<12);print('    share of all >=+4 tick stalls inside +-0.5 us of pulse: %.1f%% (window is %.2f%% of the time)'%(100*((L>=np.median(L)+4)&m).sum()/(L>=np.median(L)+4).sum(),100*24/p))
r=Tb%pb
t=Tb[(Lb>=np.median(Lb)+2)&(Lb<np.median(Lb)+4)]
print('small (+2..3 tick) stalls, power at harmonics of the pulse:',{k:round(float(np.abs(np.exp(-2j*np.pi*k*t/pb).sum())**2/len(t)),1) for k in (1,2,3,8,16,31,32,33,64,128,256,512)})
