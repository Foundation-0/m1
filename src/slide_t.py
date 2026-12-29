# slide_t.py <tag> : the slide between jumps as a function of time (16 s windows every 8 s), then the jumps once that is removed.
# Each window picks its own slide under the priced-step model, so real jumps do not count as slide.
import numpy as np,sys
exec(open('src/stair2.py').read().split("for tag in sys.argv")[0])
tag=sys.argv[1];t,phi,w=phases(tag);w=w/w.mean();sig=1.4826*np.median(np.abs(np.diff(phi)-np.median(np.diff(phi))))/np.sqrt(2);lam=3*np.log(2000)
def best(a,b):
    res={round(float(s),2):split((phi[a:b]-s*t[a:b])/sig,w[a:b],lam)[0] for s in np.arange(-24,9.01,0.5)};s0=min(res,key=res.get)
    for s in np.arange(s0-0.4,s0+0.41,0.1):res[round(float(s),2)]=split((phi[a:b]-s*t[a:b])/sig,w[a:b],lam)[0]
    return min(res,key=res.get)
L=320;H=160;tc=[];sl=[]
for a in range(0,len(t)-L+1,H):
    tc.append(t[a:a+L].mean());sl.append(best(a,a+L))
tc=np.array(tc);sl=np.array(sl);st=np.interp(t,tc,sl);D=np.r_[0,np.cumsum((st[1:]+st[:-1])/2*np.diff(t))]
F,cuts,lv=split((phi-D)/sig,w,lam);J=np.diff(lv)*sig
print(f'{tag}: slide over time, ppm   (16 s windows)');print('  '+'  '.join(f'{a:.0f}:{v:+.1f}' for a,v in zip(tc,sl)))
print(f'  jumps of 3 us or more after removing it: {(J>=3).sum()} forward {(J<=-3).sum()} back')
print('  forward jump t:size  '+' '.join(f'{t[c]:.0f}:{j:.0f}' for c,j in zip(cuts[1:-1],J) if j>=3))
np.savez(f'data/heart/{tag}_slide.npz',tc=tc,slide=sl)
# raw check, as in jumplist.py: does the folded pulse itself move 3 us or more the same way across the jump?
B=open(f'data/heart/{tag}.bin','rb').read();k,n,t0,m0=(int(x) for x in np.frombuffer(B,'<u8',4));E=np.frombuffer(B,'<u8',k,32).astype(np.int64)
te=(E-t0)/24e6;ph=(((E-t0)%P0)/P0-np.interp(te,t,D)/125.08443)%1;NB=250;us=125.08443/NB
def peak(a,b):
    h=np.bincount((ph[(te>=a)&(te<b)]*NB).astype(int)%NB,minlength=NB);i=sum(np.roll(h,j) for j in range(-4,5)).argmax();o=np.arange(-6,7)
    v=np.maximum(h[(i+o)%NB]-np.median(h),0);return (i+(o*v).sum()/v.sum())*us
conf=[0,0];ends=list(cuts)
for q,(c,j) in enumerate(zip(cuts[1:-1],J)):
    if abs(j)<3:continue
    tt=t[c]-0.025;hb=t[c]-t[ends[q]];ha=(t[ends[q+2]-1]+0.05)-t[c]
    mv=(peak(tt+0.07,tt+min(0.65,ha))-peak(tt-min(0.6,hb),tt-0.02)+125.08443/2)%125.08443-125.08443/2
    if abs(mv)>=3 and np.sign(mv)==np.sign(j):conf[int(j<0)]+=1
print(f'  RAW {tag}: the pulse also moved 3 us or more the same way: {conf[0]} forward {conf[1]} back, over {t[-1]:.0f} s')
