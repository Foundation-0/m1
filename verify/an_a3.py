import numpy as np,sys
W,NW=8192,512
for f in sys.argv[1:]:
    b=open(f,'rb').read(); st=np.frombuffer(b,np.uint64,NW).astype(np.int64); C=np.frombuffer(b,np.uint32,W*NW,8*NW).reshape(NW,W).astype(float)
    med=np.median(C)
    T=(st[:,None]+np.arange(W))[:, 64:-2].ravel(); c=C[:,64:-2].ravel()
    n=T*64//46875  # index of nearest boundary at/below
    def bnd(n): return n*46875//64
    nxt=bnd(n+1); off=np.where(T-bnd(n)<=nxt-T, T-bnd(n), T-nxt); nn=np.where(T-bnd(n)<=nxt-T,n,n+1)
    carry=(bnd(nn)-bnd(nn-1))==733
    print(f,'median iters',med,'unseen overall %.5f'%np.mean(c==0))
    for o in (-2,-1,0,1):
        for nm,m in (('carry',carry),('nocarry',~carry)):
            v=c[(off==o)&m]/med
            h=np.histogram(v,[-.01,.001,.25,.35,.5,.6,.8,1.2,1.3,1.5,1.7,1.9,2.2,9])[0]/len(v)
            print(f'  off{o:+d} {nm:7s} N={len(v)} mean={v.mean():.3f} bins(0,<.25,<.35,<.5,<.6,<.8,<1.2,<1.3,<1.5,<1.7,<1.9,<2.2,more)=',' '.join(f'{x:.3f}' for x in h))
    far=np.abs(off)>2; v=c[far]/med; print('  far: unseen %.5f  <0.7 %.5f >1.3 %.5f'%(np.mean(v==0),np.mean(v<0.7),np.mean(v>1.3)))
    # is skipping deterministic in n? test by n mod 64 and n mod others
    m=(off==-1)&carry; sk=(c[m]==0); k=nn[m]
    for mod in (64,3,8,125,375):
        r=np.array([sk[k%mod==i].mean() for i in range(mod) if (k%mod==i).sum()>5]); print(f'  skip frac by n mod {mod}: min {r.min():.2f} max {r.max():.2f}')
    # frac of n*46875/64 by class
    fr=(k*46875%64)
    r=[(int(i),round(float(sk[fr==i].mean()),2)) for i in np.unique(fr)]
    print('  skip frac by n*46875 mod 64:',r)
    # longest runs of same outcome
    print('  outcome sequence sample', ''.join('S' if s else '.' for s in sk[:120]))
