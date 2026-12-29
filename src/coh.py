# coh.py: do the push times of all recordings, hours apart, fit one period?
import numpy as np
P0=125.08443*24.0;T0=1603*P0
def steps(tag):
    o=np.load(f'data/heart/{tag}_saw.npy');t,k,J,u0,r2=o[:,0],o[:,1],o[:,2],o[:,3],o[:,4]
    return (np.round(k-u0)+u0)*T0          # push instant nearest each window's centre, counter ticks
tags=['idle1','q1','q2','q3','q4','k1','k2','h1','h2','g1']
S={g:steps(g) for g in tags};first={g:S[g][0] for g in tags};order=sorted(tags,key=first.get)
print('order and start in s after the first: '+'  '.join(f'{g}:{(first[g]-first[order[0]])/24e6:.0f}' for g in order))
def R(T,E):
    z=np.exp(2j*np.pi*np.mod(E/T,1.0));return z.mean()
def search(E,c,half,n=4001):
    Ts=np.linspace(c*(1-half),c*(1+half),n);v=np.array([abs(R(T,E)) for T in Ts]);j=v.argmax()
    far=np.abs(Ts-Ts[j])>0.3*c/((E.max()-E.min())/c);return Ts[j],v[j],v[far].max() if far.any() else 0
T=200.502*24000
for upto in (3,5,7,9,len(order)):
    E=np.concatenate([S[g] for g in order[:upto]]);span=(E.max()-E.min())/T
    half=max(min(4e-5,0.4/span*8),3e-6);T1,v,alt=search(E,T,half if upto>3 else 4e-5)
    res=np.angle(np.exp(2j*np.pi*np.mod(E/T1,1.0))/R(T1,E))/(2*np.pi)
    print(f'first {upto} recordings ({span:.0f} pushes): period {T1/24000:.6f} ms  agreement {v:.4f}  (next best peak {alt:.3f})  scatter {res.std()*T1/24000:.2f} ms')
    T=T1
E=np.concatenate([S[g] for g in order]);mean=R(T,E)
for g in order:
    z=R(T,S[g]);d=np.angle(z/mean)/(2*np.pi);print(f'   {g:6s} offset from the common grid {d*T/24000:+7.2f} ms  (within-recording agreement {abs(z):.3f})')
np.save('data/heart/push_grid.npy',np.array([T,np.angle(mean)/(2*np.pi)]))
