# push_stall.py <verify3 npz>...: is there a long load or a loop hole at the push instant? (third check's recordings keep durations)
import numpy as np,sys
P0=125.08443*24.0;us=125.08443;T0=200.502*24000
exec("def fold"+open('src/saw.py').read().split("def fold")[1].split("if __name__")[0])
for path in sys.argv[1:]:
    z=np.load(path);h=z['h'];t=np.int64(h[4])+np.cumsum(z['delta'].astype(np.int64));d=z['d'].astype(int);k=z['kind']
    te=(t-h[4].astype(np.int64))/24e6;pul=(k==0)&(d>=7)&(d<47);x=((t-np.int64(h[4]))%P0)/24.0
    phase=np.full(len(t),np.nan);Js=[];R2=[]
    for a in np.arange(0,te[-1]-8,10.0):
        w=(te>=a)&(te<a+10);m=w&pul;tt=te[m];y=x[m];best=(0,0)
        for s in np.arange(-20,9.01,0.25):
            hh=np.bincount((((y-s*tt)%us)*2).astype(int),minlength=251)[:250];sm=hh+np.roll(hh,1)+np.roll(hh,-1)+np.roll(hh,2);zz=(sm.max()-np.median(sm))
            if zz>best[0]:best=(zz,s)
        y=(y-best[1]*tt)%us;res=np.full(len(y),np.nan);sec=(tt-a).astype(int)
        for q in np.unique(sec):
            j=np.where(sec==q)[0];hh=np.bincount((y[j]/us*500).astype(int)%500,minlength=500);c=(sum(np.roll(hh,o) for o in range(-3,4)).argmax()+0.5)*us/500
            for _ in range(3):
                v=(y[j]-c+us/2)%us-us/2;kk=np.abs(v)<4;c+=v[kk].mean()
            v=(y[j]-c+us/2)%us-us/2;kk=np.abs(v)<4;res[j[kk]]=v[kk]-v[kk].mean()
        ok=~np.isnan(res);J,u0,r2,_=fit(t[m][ok],res[ok],T0);Js.append(J);R2.append(r2)
        phase[w]=np.mod(t[w]/T0-u0,1.0)
    print(f'{path.split("/")[-1]}: {te[-1]:.0f} s; push fit {np.median(Js):.2f} us, R2 median {np.median(R2):.2f}')
    have=~np.isnan(phase);npush=int(sum(~np.isnan(phase[1:])&(np.diff(np.floor(t/T0-0))>0))) if False else int(te[have].max()*24e6/T0)
    for name,sel in (('loads of 30 ticks (1.25 us) or more',(k==0)&(d>=30)),('loads of 36 ticks or more',(k==0)&(d>=36)),('loop holes of 36 ticks or more',k==2),('pulse loads (control)',pul)):
        c=np.bincount((phase[sel&have]*200).astype(int)%200,minlength=200);typ=np.median(c);near=c[[197,198,199,0,1,2]].sum();exp=6*c.mean()
        j=c.argmax();print(f'   {name:38s} n={c.sum():6d}  within 3 ms of the push: {near:5d} (flat would be {exp:7.1f})  biggest 1 ms bin {c[j]} at phase {j} of 200 (typical {typ:.0f});  excess per push {(near-exp)/npush:+.2f}')
