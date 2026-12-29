# Find periodic stalls (refresh) in a flush+reload stream: score event times against a frequency comb.
import numpy as np,sys
def load(f):
    b=open(f,'rb').read();n=int.from_bytes(b[:8],'little')
    return np.frombuffer(b,'<u4',n,8).astype(np.int64),np.frombuffer(b,'u1',n,8+4*n),np.frombuffer(b,'u1',n,8+5*n)
def comb(te,f):  # Rayleigh power of event times at frequency f (ticks^-1)
    return np.abs(np.exp(-2j*np.pi*te[None,:]*f[:,None]).sum(1))**2/len(te)
if __name__=='__main__':
    for fn in sys.argv[1:]:
        T,L,C=load(fn);h=np.bincount(L,minlength=256);med=np.median(L)
        print(fn,'n',len(T),'median ticks',med,'hist',{i:int(h[i]) for i in range(256) if h[i]>len(T)*1e-4})
        sl=(L>=med+4)&(L<60);te=T[sl];te=te[te<24e6*0.25]
        print('  slow frac',sl.mean(),'events used',len(te))
        if len(te)<50: continue
        # coarse search on first 5 ms, periods 0.2..40 us ; then refine
        t1=te[te<24e6*0.005]
        f=np.arange(1/(40*24),1/(0.2*24),1/(24e6*0.005)/3)
        P=np.concatenate([comb(t1,q) for q in np.array_split(f,max(1,len(f)//2000))])
        o=np.argsort(-P)[:400];pk=[]
        for i in o:
            if all(abs(f[i]-f[j])>4/(24e6*0.005) for j in pk): pk.append(i)
            if len(pk)>=8: break
        print('  comb peaks (period us, power; noise~1, n=%d):'%len(t1),[(round(1/f[i]/24,4),round(float(P[i]),1)) for i in pk])
