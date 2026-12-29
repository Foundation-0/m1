import numpy as np,sys
sys.path.insert(0,'src');from dram_an import load
P=24e6/32768;p=125.08443*24
for fn in ('dram2_b','dram2_c','slc_24','slc_6','tick_long'):
    T,L,C=load(f'data/{fn}.bin');T=T.astype(np.int64);med=np.median(L);ph=T%P;e=(L>=med+2)&(L<60);h,_=np.histogram(ph[e],bins=733,range=(0,P));s=h.argmax()/733*P;k=(np.abs((ph-s+P/2)%P-P/2)>6)&(L<60)
    t=(T-L)[k&(L>=med+4)];H=lambda q:np.mean([np.abs(np.exp(-2j*np.pi*j*t/q).sum())**2/len(t) for j in range(1,21)])
    rng=np.random.default_rng(3);off=max(H(p*q) for q in rng.uniform(.7,1.3,300));q=t%p;h,_=np.histogram(q,bins=125,range=(0,p));c=h.argmax();w=np.roll(h,62-c);bg=np.median(h)
    print('%-9s mean %.0f ns, long stalls %d, H(125.084us)=%.1f, max over 300 wrong periods %.1f'%(fn,L[k].mean()/24e-3,len(t),H(p),off),'| 1-us bins around pulse:',w[55:70].tolist(),'background/bin',bg)
