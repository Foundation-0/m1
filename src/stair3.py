# stair3.py : (a) do the one-way jumps survive other settings; (b) sizes and spacing; (c) a separate slide for load and no-load
# stretches, labelled from the slow-load count alone. Control for (c): the same labels laid over runs that had no load.
import numpy as np
exec(open('src/stair2.py').read().split("for tag in sys.argv")[0])
def fit(t,phi,w,sig,lam,rate_of_s,grid):
    res={s:split((phi-rate_of_s(s))/sig,w,lam)[0] for s in grid};s0=min(res,key=res.get)
    for s in np.arange(s0-0.3,s0+0.31,0.1):res[round(float(s),2)]=split((phi-rate_of_s(round(float(s),2)))/sig,w,lam)[0]
    return min(res,key=res.get)
def prep(tag,W):
    t,phi,w=phases(tag,W);w=w/w.mean();sig=1.4826*np.median(np.abs(np.diff(phi)-np.median(np.diff(phi))))/np.sqrt(2);return t,phi,w,sig
grid=[round(float(s),2) for s in np.arange(-8,2.01,0.4)]
print('(a) jumps of 3 us or more, forward/back, at other bin widths and prices')
allsz=[];allgap=[]
for tag in ('q1','q2','idle1'):
    out=[]
    for W,k in ((0.05,2),(0.05,3),(0.05,6),(0.1,3),(0.025,3)):
        t,phi,w,sig=prep(tag,W);lam=k*np.log(len(t));s=fit(t,phi,w,sig,lam,lambda s:s*t,grid);F,cuts,lv=split((phi-s*t)/sig,w,lam);J=np.diff(lv)*sig
        out.append(f'bin {int(W*1000)} ms price {k}: {(J>=3).sum()}/{(J<=-3).sum()} slide {s:+.1f}')
        if (W,k)==(0.05,3):allsz+=list(J[np.abs(J)>=1.5]);allgap+=list(np.diff(t[cuts[1:-1]][np.abs(J)>=3]))
    print(f'  {tag}: '+' | '.join(out))
a=np.array(allsz);g=np.array(allgap)
print('(b) all jumps of 1.5 us or more in q1, q2, idle1, counts per 1 us bin:',{int(k):int(v) for k,v in zip(*np.unique(np.floor(a).astype(int),return_counts=True))})
print(f'    gaps between jumps, s: min {g.min():.2f}, quartiles {np.percentile(g,25):.2f} {np.median(g):.2f} {np.percentile(g,75):.2f}, max {g.max():.1f}, sd/mean {g.std()/g.mean():.2f}')
print('(c) separate slides for quiet and busy stretches (ppm)')
def labels(tag,W,n):
    B=open(f'data/heart/{tag}.bin','rb').read();k,_,t0,m0=(int(x) for x in np.frombuffer(B,'<u8',4));E=np.frombuffer(B,'<u8',k,32).astype(np.int64)
    c=np.bincount(((E-t0)/24e6/W).astype(int))[:n]/W;sm=int(1/W)|1
    return np.array([np.median(c[max(0,i-sm//2):i+sm//2+1]) for i in range(len(c))])>4500
def two(tag,lab=None):
    W=0.1;t,phi,w,sig=prep(tag,W);n=len(t);L=labels(tag,W,n) if lab is None else np.resize(lab,n);lam=3*np.log(n)
    tq=np.cumsum(~L)*W;tl=np.cumsum(L)*W;best=None
    res={}
    def ev(q,l):
        if (q,l) not in res:res[(q,l)]=split((phi-q*tq-l*tl)/sig,w,lam)[0]
    for q in range(-8,3):
        for l in range(-6,11):ev(float(q),float(l))
    q0,l0=min(res,key=res.get)
    for q in np.arange(q0-0.8,q0+0.81,0.2):
        for l in np.arange(l0-0.8,l0+0.81,0.2):ev(round(float(q),2),round(float(l),2))
    q0,l0=min(res,key=res.get);F,cuts,lv=split((phi-q0*tq-l0*tl)/sig,w,lam);J=np.diff(lv)*sig
    return q0,l0,(J>=3).sum(),(J<=-3).sum(),L
keep=None
for tag in ('d1','d2','d3'):
    q,l,f,b,L=two(tag);keep=L if keep is None else keep
    print(f'  {tag}: quiet {q:+.1f}, busy {l:+.1f}, difference {l-q:+.1f} | busy share {L.mean():.2f} | jumps {f} forward {b} back')
for tag in ('q1','q2'):
    q,l,f,b,_=two(tag,keep)
    print(f'  control, d1 labels over {tag} (no load): "quiet" {q:+.1f}, "busy" {l:+.1f}, difference {l-q:+.1f}')
