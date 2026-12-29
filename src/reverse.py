# reverse.py <tag...> : control. Play a recording backwards: a real forward jump must then come out as a backward one.
import numpy as np,sys
exec(open('src/stair2.py').read().split("for tag in sys.argv")[0])
def fit(t,phi,w):
    sig=1.4826*np.median(np.abs(np.diff(phi)-np.median(np.diff(phi))))/np.sqrt(2);lam=3*np.log(len(t))
    res={round(float(s),2):split((phi-s*t)/sig,w,lam)[0] for s in np.arange(-10,10.01,0.4)};s0=min(res,key=res.get)
    for s in np.arange(s0-0.3,s0+0.31,0.1):res[round(float(s),2)]=split((phi-s*t)/sig,w,lam)[0]
    s0=min(res,key=res.get);J=np.diff(split((phi-s0*t)/sig,w,lam)[2])*sig;return s0,(J>=3).sum(),(J<=-3).sum()
for tag in sys.argv[1:]:
    t,phi,w=phases(tag);w=w/w.mean()
    a=fit(t,phi,w);b=fit(t,phi[::-1],w[::-1])
    print(f'{tag}: as recorded  slide {a[0]:+.2f} ppm, {a[1]} forward {a[2]} back | backwards  slide {b[0]:+.2f} ppm, {b[1]} forward {b[2]} back')
