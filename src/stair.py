# stair.py <tag...> : is the pause a steady timer that is only ever pushed LATER?
# Model: phase(t) = s*t + a staircase that never goes down. One free number, s. Mirror control: never goes up. Also a straight line.
import numpy as np,sys
P0=125.08443*24;US=125.08443
def phases(tag,W=0.05):
    B=open(f'data/heart/{tag}.bin','rb').read();k,n,t0,m0=(int(x) for x in np.frombuffer(B,'<u8',4));E=np.frombuffer(B,'<u8',k,32).astype(np.int64);t=(E-t0)/24e6
    ix=(t/W).astype(int);nw=ix.max();z=np.exp(2j*np.pi*((E-t0)%P0)/P0);Z=(np.bincount(ix,z.real)+1j*np.bincount(ix,z.imag))[:nw];N=np.bincount(ix)[:nw]
    phi=np.unwrap(np.angle(Z))/(2*np.pi)*US;R=np.abs(Z)/np.maximum(N,1);return (np.arange(nw)+.5)*W,phi,R*R*N
def iso(y,w):                       # weighted non-decreasing fit (pool adjacent violators)
    v=[];ww=[];c=[]
    for a,b in zip(y.tolist(),w.tolist()):
        v.append(a);ww.append(b);c.append(1)
        while len(v)>1 and v[-2]>v[-1]:
            a2,b2,c2=v.pop(),ww.pop(),c.pop();v[-1]=(v[-1]*ww[-1]+a2*b2)/(ww[-1]+b2);ww[-1]+=b2;c[-1]+=c2
    return np.repeat(v,c)
def miss(t,phi,w,s,sign):
    r=(phi-s*t)*sign;d=r-iso(r,w)
    d=np.clip(d,-6,6)               # one-bin glitches cannot dominate
    return np.sqrt((w*d*d).sum()/w.sum())
if __name__=='__main__':
    grid=np.arange(-12,8.01,0.05)
    for tag in sys.argv[1:]:
        t,phi,w=phases(tag);noise=1.4826*np.median(np.abs(np.diff(phi)-np.median(np.diff(phi))))/np.sqrt(2)
        up=np.array([miss(t,phi,w,s,1) for s in grid]);dn=np.array([miss(t,phi,w,s,-1) for s in grid])
        A=np.vstack([t,np.ones_like(t)]).T*np.sqrt(w)[:,None];co=np.linalg.lstsq(A,phi*np.sqrt(w),rcond=None)[0];ln=np.clip(phi-co[0]*t-co[1],-60,60);ln=np.sqrt((w*ln*ln).sum()/w.sum())
        s=grid[up.argmin()];fit=iso(phi-s*t,w);J=np.diff(fit);big=J[J>=3]
        print(f'{tag}: {t[-1]:.0f} s | bin noise {noise:.2f} us | miss: forward-only {up.min():.2f} at s={s:+.2f} ppm, backward-only {dn.min():.2f} at s={grid[dn.argmin()]:+.2f}, straight line {ln:.2f} at {co[0]:+.2f}')
        print(f'     pushes of 3 us or more: {len(big)}, total {big.sum():.0f} us of {J.sum():.0f}; median {np.median(big) if len(big) else 0:.1f} us')
