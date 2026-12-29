# which_train.py: once trains A and B are a few ms apart, where is the pause pulse between them? Who pushes it?
import numpy as np
exec(open('src/trains.py').read().split("def report(")[0])
P0=125.08443*24.0;us=125.08443
for f in ('s1','s2_ui','s3_dram'):
    z=np.load(f'verify3/data/{f}.npz');h=z['h'];t=np.int64(h[4])+np.cumsum(z['delta'].astype(np.int64));d=z['d'].astype(int);k=z['kind']
    m=(k==0)&(d>=30)&(d<600);q=all_quads(t[m],d[m]);T=trains(q,0.06)[:2]
    fit=[]
    for tr in T:
        x=np.array([v[0] for v in tr]);n=np.round(np.r_[0,np.cumsum(np.round(np.diff(x)/P))]);fit.append((np.median([v[1] for v in tr]),x,n))
    fit.sort(key=lambda v:v[0]);(la,xa,na),(lb,xb,nb)=fit          # A has the shorter stalls
    pul=(k==0)&(d>=7)&(d<30);tp=t[pul];X=(((tp-np.int64(h[4]))%P0)/24.0+13.4*(tp-np.int64(h[4]))/24e6)%us
    def win(a,b):
        i,j=np.searchsorted(tp,[a,b]);return X[i:j]
    acc={'between':[],'after':[]};gaps=[];ab=[]
    for a in xa:
        j=np.searchsorted(xb,a);cand=[xb[i] for i in (j-1,j) if 0<=i<len(xb)];b=min(cand,key=lambda v:abs(v-a));gap=(b-a)/24e3
        if not (2.5<abs(gap)<60):continue
        first,last=min(a,b),max(a,b)
        v0=win(first-24*60000,first-24*300);v1=win(first+24*1200,last-24*300);v2=win(last+24*1200,last+24*60000)
        if len(v0)<50 or len(v2)<50:continue
        hh=np.bincount((v0/us*250).astype(int)%250,minlength=250);c=(sum(np.roll(hh,o) for o in range(-2,3)).argmax()+0.5)*us/250
        for _ in range(3):
            w=(v0-c+us/2)%us-us/2;c+=w[np.abs(w)<2.5].mean()
        for name,v in (('between',v1),('after',v2)):
            w=(v-c+us/2)%us-us/2;acc[name]+=list(w[np.abs(w-0.8)<2.5])
        gaps.append(gap);ab.append(a<b)
    med=lambda v:np.mean(v) if len(v) else np.nan
    bt,af=med(acc['between']),med(acc['after']);se=lambda v:np.std(v)/np.sqrt(len(v))
    print(f'{f}: {len(gaps)} rounds with the trains 2.5 to 60 ms apart (median {np.median(np.abs(gaps)):.1f} ms, A first in {np.mean(ab)*100:.0f}%)')
    print(f'   pulse moved, from before both: between them {bt:+.2f} +/- {se(acc["between"]):.2f} us ({len(acc["between"])} loads);  after both {af:+.2f} +/- {se(acc["after"]):.2f} us ({len(acc["after"])} loads)')
