# jumplist.py <tag> : every jump of the priced-step model, with its size, how long the level after it lasts,
# and whether the raw pulse really moves (peak of the slide-corrected fold, 0.6 s before and after).
import numpy as np,sys
exec(open('src/stair2.py').read().split("for tag in sys.argv")[0])
NB=250;us=125.08443/NB
for tag in sys.argv[1:]:
    t,phi,w=phases(tag);w=w/w.mean();sig=1.4826*np.median(np.abs(np.diff(phi)-np.median(np.diff(phi))))/np.sqrt(2);lam=3*np.log(len(t))
    res={round(float(s),2):split((phi-s*t)/sig,w,lam)[0] for s in np.arange(-8,3.01,0.4)};s0=min(res,key=res.get)
    for s in np.arange(s0-0.3,s0+0.31,0.1):res[round(float(s),2)]=split((phi-s*t)/sig,w,lam)[0]
    s0=min(res,key=res.get);F,cuts,lv=split((phi-s0*t)/sig,w,lam);J=np.diff(lv)*sig
    B=open(f'data/heart/{tag}.bin','rb').read();k,n,t0,m0=(int(x) for x in np.frombuffer(B,'<u8',4));E=np.frombuffer(B,'<u8',k,32).astype(np.int64)
    te=(E-t0)/24e6;ph=((E-t0)%P0)/P0;ph=(ph-s0*te/125.08443)%1
    def peak(a,b):
        h=np.bincount((ph[(te>=a)&(te<b)]*NB).astype(int)%NB,minlength=NB);sm=sum(np.roll(h,i) for i in range(-4,5));i=sm.argmax()
        o=np.arange(-6,7);v=np.roll(h,-i)[o%NB] if False else h[(i+o)%NB];v=np.maximum(v-np.median(h),0);return (i+(o*v).sum()/v.sum())*us,sm[i]/h.sum()
    print(f'{tag}: slide {s0:+.2f} ppm')
    print('     t_s  step_us  holds_s_before/after  pulse_moved_us  peak_share_before/after')
    conf=[0,0];model=[0,0]
    for c,j,i in zip(cuts[1:-1],J,range(len(J))):
        if abs(j)<3:continue
        tt=t[c]-0.025;hb=t[c]-t[cuts[i]];ha=(t[cuts[i+2]-1]+0.05)-t[c]
        p0,q0=peak(tt-min(0.6,hb),tt-0.02);p1,q1=peak(tt+0.07,tt+min(0.65,ha));mv=(p1-p0+125.08443/2)%125.08443-125.08443/2
        model[int(j<0)]+=1
        if abs(mv)>=3 and np.sign(mv)==np.sign(j):conf[int(j<0)]+=1
        print(f'  {tt:6.2f}  {j:+6.1f}   {hb:6.1f} / {ha:5.1f}            {mv:+6.1f}          {q0:.2f} / {q1:.2f}')
    print(f'  TOTAL {tag}: model {model[0]} forward {model[1]} back | raw pulse also moved 3 us or more the same way: {conf[0]} forward {conf[1]} back | {conf[0]/t[-1]:.2f}/s over {t[-1]:.0f} s')
