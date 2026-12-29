# comb_reset.py: does each stall comb restart the 125 us stall? Scores P10 and P11 (notes/comb_reset_prereg.txt).
import numpy as np
import sys
exec(open('src/trains.py').read().split("def trains(")[0])
TOL=float(sys.argv[1]) if len(sys.argv)>1 else 6.0
exec('def all_quads'+open('src/trains.py').read().split('def all_quads')[1].split('def trains(')[0].replace('<6) for o','<TOL) for o'))
Pf=125.0826*24.0;us=125.0826
def mean(v):                       # circular mean in (-P/2, P/2] us, and resultant
    z=np.exp(2j*np.pi*v/us).mean();return np.angle(z)/(2*np.pi)*us,abs(z)
for f in ('s1','s2_ui','s2_bg','s3_dram'):
    z=np.load(f'verify3/data/{f}.npz');h=z['h'];t=np.int64(h[4])+np.cumsum(z['delta'].astype(np.int64));d=z['d'].astype(int);k=z['kind']
    m=(k==0)&(d>=30)&(d<600);q=all_quads(t[m],d[m]);c=np.sort(q[:,0].astype(np.int64));first=dict(zip(q[:,0].astype(np.int64),q[:,1]))
    ts=t[(k==0)&(d>=7)&(d<30)]
    def after(start,end):
        i,j=np.searchsorted(ts,[start,end]);return (((ts[i:j]-start)%Pf)/24.0)
    out=[]
    for name,isA in (('A',True),('B',False)):
        for shift,label in ((0,''),(100*24000,'sham ')):
            off=[]
            for n,x in enumerate(c):
                if (first[x]<=4.75)!=isA:continue
                nxt=c[n+1] if n+1<len(c) else x+60*24000
                v=after(x+shift+12000,x+shift+min(max(nxt-x-7200,0),60*24000))
                if len(v)>=4:off.append(mean(v)[0])
            off=np.array(off);mu,R=mean(off);out.append(f'{label}{name} {mu:+6.2f} us R={R:.2f} (n={len(off)})')
    print(f'P10 {f:8s}: '+';  '.join(out))
    # P11: rounds. A round's last comb is one with no other comb in the following 100 ms
    last=c[np.r_[np.diff(c)>100*24000,True]];meas=[];pred=[]
    t0=c[0];prev=None
    for x in last:
        v=after(x+12000,x+100*24000)
        if len(v)<40:prev=None;continue
        phase=mean((v+((x-t0)%Pf)/24.0)%us)[0]
        if prev is not None and x-prev[0]<201.5*24000:
            meas.append(mean(np.array([phase-prev[1]]))[0]);pred.append(mean(np.array([((x-prev[0])%Pf)/24.0]))[0])
        prev=(x,phase)
    meas,pred=np.array(meas),np.array(pred);e=(meas-pred+us/2)%us-us/2;big=np.abs(meas)>=3
    print(f'P11 {f:8s}: {len(meas)} rounds; median move {np.median(meas):+.2f} us, predicted {np.median(pred):+.2f}; median |error| {np.median(np.abs(e)):.2f} us; {big.sum()} rounds moved 3 us or more, of which predicted to: {np.mean(np.abs(pred[big])>=3)*100 if big.sum() else float("nan"):.0f}%; correlation {np.corrcoef(meas,pred)[0,1]:+.3f}')
