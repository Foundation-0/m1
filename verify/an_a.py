import numpy as np,sys
N=1<<22
def load(f):
    b=open(f,'rb').read(); t0=int(np.frombuffer(b[:8],np.uint64)[0])
    c=np.frombuffer(b,np.uint32,N,8).astype(float); bad=np.frombuffer(b,np.uint8,N,8+4*N).astype(bool).copy()
    bad[0]=bad[-1]=True
    return t0,c,bad
for f in sys.argv[1:]:
    t0,c,bad=load(f); good=~bad; med=np.median(c[good])
    # also drop slow interrupted stretches
    print(f,'t0',t0,'good',good.sum(),'median iters/tick',med,'mean',c[good].mean(),'p1,p99',np.percentile(c[good],[1,99]))
    def profile(P_num,P_den,shift=0,phase=0,label=''):
        # boundaries b_n = n*P_num/P_den + phase (absolute ticks)
        n0=int((t0-phase)*P_den//P_num)+2; n1=int((t0+N-phase)*P_den//P_num)-2
        n=np.arange(n0,n1,dtype=np.int64)
        fl=(n*P_num)//P_den
        long_=(fl-((n-1)*P_num)//P_den)==(P_num//P_den+1)
        if shift: long_=(((n+shift)*P_num)//P_den-((n+shift-1)*P_num)//P_den)==(P_num//P_den+1)
        idx=fl+phase-t0
        res={}
        for name,m in (('carry',long_),('nocarry',~long_)):
            row=[]
            for off in range(-3,4):
                j=idx[m]+off; j=j[(j>=0)&(j<N)]; j=j[good[j]]
                row.append(np.median(c[j])/med if len(j) else np.nan)
            res[name]=(m.sum(),row)
        print(' ',label,' '.join(f'{k}[{v[0]}] '+' '.join(f'{x:.2f}' for x in v[1]) for k,v in res.items()))
        return res
    print('  columns: tick offset floor(b)-3..+3, median iterations relative to global median')
    profile(46875,64,label='TRUE')
    profile(46875,64,shift=1,label='carry def n->n+1')
    for s in (7,23,40): profile(46875,64,shift=s,label=f'wrong acc phase {s}')
    for p in (700,740,732,733): profile(p*64+27,64,label=f'wrong period {p}+27/64')
    # per-event fractions and distribution of anomalies
    n=np.arange(t0*64//46875+2,(t0+N)*64//46875-2,dtype=np.int64); fl=n*46875//64-t0
    carry=(n*46875//64-(n-1)*46875//64)==733
    for off in (-1,0):
        for name,m in (('carry',carry),('nocarry',~carry)):
            j=fl[m]+off; j=j[good[j]]; r=c[j]/med
            print(f'  off{off} {name}: N={len(j)} mean={r.mean():.3f} median={np.median(r):.3f} frac<0.7={np.mean(r<0.7):.3f} frac>1.2={np.mean(r>1.2):.3f}')
    far=np.ones(N,bool)
    for off in range(-2,3): far[np.clip(fl+off,0,N-1)]=False
    r=c[far&good]/med
    print(f'  elsewhere: frac<0.7={np.mean(r<0.7):.5f} frac>1.2={np.mean(r>1.2):.5f} std={r.std():.3f}')
    # blind: spacing of anomalous ticks, exact-fraction fold
    an=np.flatnonzero(good&((c<0.65*med)|(c>1.3*med)))
    d=np.diff(an); h=np.bincount(d[d<2000]); top=np.argsort(h)[::-1][:6]
    print('  anomalous ticks',len(an),'common spacings',[(int(t),int(h[t])) for t in top])
    T=(an+t0).astype(float)
    per=np.arange(700,765,0.0005)
    # coarse periodogram on first 4000 anomalies
    a=T[:1500]-T[0]
    R=np.array([abs(np.exp(2j*np.pi*a/p).sum()) for p in per])/len(a)
    print('  blind best period in 700-765: %.4f R=%.3f (46875/64=%.4f)'%(per[R.argmax()],R.max(),46875/64))
