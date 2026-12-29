# stair2.py <tag...> : phase(t) = s*t + flat levels with jumps of EITHER sign; each extra level costs 3*ln(n). Exact best split
# (dynamic programming) for each s; s is the one with the lowest total cost. The jump directions are a result, not an assumption.
# "made" tags are fake recordings with a known answer, to check what the method reports when the truth is something else.
import numpy as np,sys
exec(open('src/stair.py').read().split("def iso")[0])
MIN=4
def split(r,w,lam):
    n=len(r);S0=np.r_[0,np.cumsum(w)];S1=np.r_[0,np.cumsum(w*r)];S2=np.r_[0,np.cumsum(w*r*r)];F=np.full(n+1,np.inf);F[0]=-lam;P=np.zeros(n+1,int)
    for j in range(MIN,n+1):
        i=np.arange(0,j-MIN+1);c=S2[j]-S2[i]-(S1[j]-S1[i])**2/(S0[j]-S0[i])+F[i]+lam;k=c.argmin();F[j]=c[k];P[j]=i[k]
    cuts=[n]
    while cuts[-1]>0:cuts.append(P[cuts[-1]])
    cuts=cuts[::-1];lv=np.array([(S1[b]-S1[a])/(S0[b]-S0[a]) for a,b in zip(cuts[:-1],cuts[1:])]);return F[n],np.array(cuts),lv
def made(kind,n=2000,seed=3):
    rng=np.random.default_rng(seed);t=(np.arange(n)+.5)*0.05;at=np.sort(rng.uniform(0,t[-1],40));sz=rng.uniform(5,12,40)
    if kind=='steady':return t,-3.0*t+rng.normal(0,1.1,n),np.ones(n)
    if kind=='eitherway':sz=sz*rng.choice([-1,1],40)
    if kind=='backonly':sz=-sz
    s={'forward':-4.0,'eitherway':-4.0,'backonly':+4.0}[kind]
    return t,s*t+np.array([sz[at<x].sum() for x in t])+rng.normal(0,1.1,n),np.ones(n)
for tag in sys.argv[1:]:
    t,phi,w=made(tag[5:]) if tag.startswith('made:') else phases(tag);w=w/w.mean()
    sig=1.4826*np.median(np.abs(np.diff(phi)-np.median(np.diff(phi))))/np.sqrt(2);lam=3*np.log(len(t));res={}
    for s in np.arange(-10,8.01,0.2):
        res[round(float(s),2)]=split((phi-s*t)/sig,w,lam)[0]
    s0=min(res,key=res.get)
    for s in np.arange(s0-0.2,s0+0.21,0.04):res[round(float(s),2)]=split((phi-s*t)/sig,w,lam)[0]
    s0=min(res,key=res.get);F,cuts,lv=split((phi-s0*t)/sig,w,lam);J=np.diff(lv)*sig;big=J[np.abs(J)>=3]
    rms=np.sqrt(np.mean([((((phi-s0*t)[a:b]/sig-l)*sig)**2*w[a:b]).mean() for a,b,l in zip(cuts[:-1],cuts[1:],lv)]))
    print(f'{tag:15s} slide between jumps {s0:+.2f} ppm | jumps of 3 us or more: {(big>0).sum():3d} forward {(big<0).sum():3d} back | forward median {np.median(big[big>0]) if (big>0).any() else 0:4.1f} us | {(big>0).sum()/t[-1]:.2f}/s | leftover {rms:.2f} us, bin noise {sig:.2f}')
