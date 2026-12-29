# saw.py <tag>...: is the slow-load pulse a sawtooth? FFT of the residual, then the folded shape.
import numpy as np,sys
P0=125.08443*24.0            # pulse period in ticks of 24 MHz
def load(tag):
    B=open(f'data/heart/{tag}.bin','rb').read();k=int(np.frombuffer(B,'<u8',1)[0]);t0=int(np.frombuffer(B,'<u8',4)[2])
    return np.frombuffer(B,'<u8',k,32).astype(np.int64),t0
def resid(tag,W=1.0,keep=4.0):
    E,t0=load(tag);te=(E-t0)/24e6;z=np.load(f'data/heart/{tag}_slide.npz')
    g=np.linspace(0,te[-1],20000);s=np.interp(g,z['tc'],z['slide']);D=np.r_[0,np.cumsum((s[1:]+s[:-1])/2*np.diff(g))]   # us
    us=125.08443;x=(((E-t0)%P0)/24.0-np.interp(te,g,D))%us
    w=(te/W).astype(int);d=np.full(len(E),np.nan)
    for i in range(w.max()+1):
        j=np.where(w==i)[0]
        if len(j)<200:continue
        h=np.bincount((x[j]/us*500).astype(int)%500,minlength=500);sm=sum(np.roll(h,o) for o in range(-3,4));c=(sm.argmax()+0.5)*us/500
        for _ in range(3):
            y=(x[j]-c+us/2)%us-us/2;m=np.abs(y)<keep;c=c+y[m].mean()
        y=(x[j]-c+us/2)%us-us/2;m=np.abs(y)<keep;d[j[m]]=y[m]-y[m].mean()
    ok=~np.isnan(d)
    return E[ok],te[ok],d[ok],w[ok],np.interp(te[ok],z['tc'],z['slide'])
def spectrum(te,d,dt=0.005,pad=8):
    n=int(te[-1]/dt)+1;i=(te/dt).astype(int);s=np.bincount(i,d,n);c=np.bincount(i,minlength=n)
    y=np.where(c>0,s/np.maximum(c,1),0.0);m=int(2**np.ceil(np.log2(n*pad)))
    A=np.abs(np.fft.rfft(y,m))*2/n;f=np.fft.rfftfreq(m,dt);return f,A
def fold(E,d,Tt,nb=40):
    u=(E%Tt)/Tt if isinstance(Tt,int) else np.mod(E/Tt,1.0)
    b=(u*nb).astype(int)%nb;s=np.bincount(b,d,nb);c=np.bincount(b,minlength=nb);return s/np.maximum(c,1),c
def fit(E,d,Tt,nb=40):
    y,c=fold(E,d,Tt,nb);u=(np.arange(nb)+0.5)/nb;best=None
    for u0 in np.arange(0,1,1/400):
        f=0.5-np.mod(u-u0,1.0);J=(c*f*y).sum()/(c*f*f).sum();r=(c*(y-J*f)**2).sum()
        if best is None or r<best[0]:best=(r,J,u0)
    r,J,u0=best;r2=1-r/(c*(y-(c*y).sum()/c.sum())**2).sum();return J,u0,r2,y
if __name__=='__main__':
    rng=np.random.default_rng(1)
    for tag in sys.argv[1:]:
        E,te,d,w,r=resid(tag);f,A=spectrum(te,d);m=(f>=1)&(f<=16);pk=f[m][A[m].argmax()];Apk=A[m].max()
        order=np.lexsort((np.arange(len(w)),w));null=[]
        for q in range(200):
            perm=np.lexsort((rng.random(len(w)),w));ds=np.empty_like(d);ds[order]=d[perm]
            fn,An=spectrum(te,ds,pad=2);null.append(An[(fn>=1)&(fn<=16)].max())
        J,u0,r2,y=fit(E,d,24e6/pk)
        print(f'{tag}: {te[-1]:.0f} s, {len(d)} loads  peak {pk:.4f} Hz ({1000/pk:.2f} ms) amp {Apk:.3f} us, largest shuffled {max(null):.3f}, ratio {Apk/max(null):.1f};  sawtooth fit push {J:+.2f} us, R2 {r2:.3f}')
