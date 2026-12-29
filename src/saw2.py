# saw2.py <tag>...: push size J, its timing and the drift between pushes, in 10 s windows.
import numpy as np,sys
exec(open('src/saw.py').read().split("if __name__")[0])
T0=1603*P0                                   # trial period, ticks
def windows(tag,L=10.0):
    E,te,d,w,r=resid(tag);out=[]
    for a in np.arange(0,te[-1]-L*0.8,L):
        m=(te>=a)&(te<a+L)
        if m.sum()<3000:continue
        J,u0,r2,_=fit(E[m],d[m],T0);R=r[m].mean()
        out.append((te[m].mean(),E[m].mean()/T0,J,u0,r2,R,R-J/(T0/24e6)))
    return np.array(out)
if __name__=='__main__':
    for tag in sys.argv[1:]:
        o=windows(tag);np.save(f'data/heart/{tag}_saw.npy',o);t,k,J,u0,r2,R,s=o.T
        u=np.unwrap(u0*2*np.pi)/(2*np.pi);good=r2>0.8;p=np.polyfit(k[good],u[good],1);res=u[good]-np.polyval(p,k[good])
        T=T0*(1+p[0]);print(f'{tag}: {len(o)} windows ({good.sum()} with R2>0.8)  push {np.median(J):.2f} us [{J.min():.2f},{J.max():.2f}]  drift between pushes {np.median(s):+.2f} ppm [{s.min():+.1f},{s.max():+.1f}]  period {T/24e3:.5f} ms = {T/P0:.3f} pulses = {T*32768/24e6:.3f} beats, timing scatter {res.std()*T/24e3:.2f} ms')
