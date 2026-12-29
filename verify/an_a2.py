import numpy as np,sys
N=1<<22
for f in sys.argv[1:]:
    b=open(f,'rb').read(); t0=int(np.frombuffer(b[:8],np.uint64)[0])
    c=np.frombuffer(b,np.uint32,N,8).astype(float); med=np.median(c)
    z=np.flatnonzero(c[1:-1]==0)+1
    print(f,'median',med,'zero-count ticks (value never observed):',len(z),'of',N)
    n=np.arange(t0*64//46875+2,(t0+N)*64//46875-2,dtype=np.int64)
    fl=n*46875//64-t0; carry=(n*46875//64-(n-1)*46875//64)==733
    s=set(z.tolist())
    for off in range(-3,3):
        for nm,m in (('carry',carry),('nocarry',~carry)):
            j=fl[m]+off; r=c[j]/med
            print(f'  off{off:+d} {nm:7s} N={len(j)} unseen={np.mean(r==0):.3f} <0.7(seen)={np.mean((r>0)&(r<0.7)):.3f} >1.2={np.mean(r>1.2):.3f} mean={r.mean():.3f}')
    # where are unseen ticks relative to boundaries
    allfl=fl[0]; pos=np.searchsorted(fl,z); 
    pos=np.clip(pos,1,len(fl)-1); off=np.where(np.abs(z-fl[pos])<np.abs(z-fl[pos-1]),z-fl[pos],z-fl[pos-1])
    v,ct=np.unique(off,return_counts=True); o=np.argsort(ct)[::-1][:6]
    print('  unseen offsets from floor(b):',[(int(v[i]),int(ct[i])) for i in o])
    # raw example
    for k in range(20,28):
        j=fl[k]; print('  ex carry=%d'%carry[k], c[j-3:j+4].astype(int).tolist())
