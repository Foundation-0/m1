# Held-out test on recordings made by the checker's own probe (verify/a2.c), different code and format. Prediction fixed beforehand: strongest line between +95 and +115 Hz.
import numpy as np
W,NW=8192,512
for f in ('verify/a2.bin','verify/a2b.bin'):
    b=open(f,'rb').read();st=np.frombuffer(b,np.uint64,NW).astype(np.int64);C=np.frombuffer(b,np.uint32,W*NW,8*NW).reshape(NW,W).astype(float);med=np.median(C);n_,x_=[],[]
    for w in range(NW):
        n0=int(st[w]+70)*64//46875+1;n=np.arange(n0,int(st[w]+W-10)*64//46875);bd=n*46875//64-st[w];c=C[w]
        near=np.stack([c[bd+r] for r in (-4,-3,-2,2,3,4)]);ok=((near>.6*med)&(near<1.4*med)).all(0)
        car=((n*46875)//64-((n-1)*46875)//64)==733
        x=np.where(car,c[bd-1]>0,c[bd]>1.5*med);n_.append(n[ok]);x_.append(x[ok])
    n=np.concatenate(n_);x=np.concatenate(x_).astype(float);y=x-x.mean();F=np.arange(-1000,1000,.25);t=(n-n[0])/32768
    def P(y):
        z=y*np.exp(-2j*np.pi*((27*(n%64))%64)/64);return np.concatenate([np.abs(np.exp(-2j*np.pi*F[i:i+500,None]*t[None])@z)**2 for i in range(0,len(F),500)])/(y**2).sum()
    p=P(y);rng=np.random.default_rng(0);nul=max(P(rng.permutation(y)).max() for _ in range(5));k=p.argmax()
    print(f,'beats',len(n),'span %.2f s'%t[-1],'line %+.2f Hz = %+.3f ppm power %.0f null max %.1f power at 0: %.1f'%(F[k],F[k]/24,p[k],nul,p[np.abs(F).argmin()]))
