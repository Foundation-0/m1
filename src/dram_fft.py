import numpy as np,sys
sys.path.insert(0,'src');from dram_an import load
for fn in sys.argv[1:]:
    T,L,C=load(fn);h=np.bincount(L,minlength=256);med=np.median(L);print(fn,'n',len(T),'mean lat ns %.1f'%(L[L<60].mean()/24e-3),'hist',{i:int(h[i]) for i in range(256) if h[i]>len(T)*2e-5})
    for th in (2,4):
        te=T[(L>=med+th)&(L<60)]
        if len(te)<100: print('  few events',len(te));continue
        N=1<<23;te=te[te<N];x=np.zeros(N,np.float32);np.add.at(x,te,1);base=np.zeros(N,np.float32);np.add.at(base,T[T<N],1);
        x-=base*len(te)/base.sum()                       # remove the sampling loop's own comb
        P=np.abs(np.fft.rfft(x))**2/len(te);P[:N//24000]=0;o=[]   # ignore periods >1 ms
        for i in np.argsort(-P)[:3000]:
            if all(abs(i-j)>60 for j in o):o.append(i)
            if len(o)>=10:break
        print('  >=+%d ticks: events %d (%.3f%%); strongest periods us (power, noise~1):'%(th,len(te),100*len(te)/base.sum()),[(round(N/i/24,4),round(float(P[i]),1)) for i in o])
