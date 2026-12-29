# push_profile.py <npz>...: the burst's schedule, and whether a large jump of the pause comes with more stalling.
import numpy as np,sys
exec(open('src/push_more.py').read().split("a,da,_=")[0])
P0=125.08443*24.0;us=125.08443
for path in sys.argv[1:]:
    t,d,z=long_loads(path);q=quads(t,d)
    step=np.diff(q)/24e3;i=1
    q=list(q)
    for j in range(1,len(q)):                                  # move starts that locked onto the second group back
        if abs((q[j]-q[j-1])/24e3-201.061)<0.01:q[j]-=int(0.564*24000)
    q=np.array(q)
    h=z['h'];tt=np.int64(h[4])+np.cumsum(z['delta'].astype(np.int64));dd=z['d'].astype(int);kk=z['kind']
    pul=(kk==0)&(dd>=7)&(dd<47);tp=tt[pul];x=(((tp-np.int64(h[4]))%P0)/24.0-(-13.4)*(tp-np.int64(h[4]))/24e6)%us
    rel=[];dur=[];S=[];C=[];N=[]
    for j,g in enumerate(q):
        a,b=np.searchsorted(t,[g-24000,g+240000]);rel+=list((t[a:b]-g)/24.0);dur+=list(d[a:b]/24.0);S.append(d[a:b].sum()/24.0);N.append(b-a)
        end=q[j+1]-48000 if j+1<len(q) and q[j+1]-g<250*24000 else g+190*24000
        a,b=np.searchsorted(tp,[g+240000,end]);v=x[a:b]
        if len(v)<50:C.append(np.nan);continue
        hh=np.bincount((v/us*250).astype(int)%250,minlength=250);c=(sum(np.roll(hh,o) for o in range(-2,3)).argmax()+0.5)*us/250
        for _ in range(3):
            w=(v-c+us/2)%us-us/2;c+=w[np.abs(w)<2.5].mean()
        C.append(c)
    rel,dur=np.array(rel),np.array(dur);S=np.array(S);C=np.array(C);N=np.array(N)
    J=np.full(len(q),np.nan)
    for j in range(1,len(q)):
        if q[j]-q[j-1]<201.5*24000:J[j]=(C[j]-C[j-1]+us/2)%us-us/2
    ok=~np.isnan(J);usual=ok&(J>0.8)&(J<2.8);big=ok&(J>=3);back=ok&(J<=-1)
    print(f'{path.split("/")[-1]}: {len(q)} bursts, {ok.sum()} with a measured push: median {np.median(J[ok]):+.2f} us; {usual.sum()} between 0.8 and 2.8, {big.sum()} of 3 or more, {back.sum()} backward by 1 or more')
    for name,m in (('usual push',usual),('push of 3 us or more',big)):
        if m.sum():print(f'   {name:22s} stall in the next 10 ms: median {np.median(S[m]):5.1f} us, {np.median(N[m]):.0f} long loads (n={m.sum()})')
    if big.sum()>10:
        ex=S-np.median(S[usual]);print(f'   for large pushes: extra stall / extra push, median {np.median(ex[big]/(J[big]-np.median(J[usual]))):.2f};  correlation of push with stall over all bursts {np.corrcoef(J[ok],S[ok])[0,1]:+.2f}')
    hh,e=np.histogram(rel,bins=np.arange(-1000,10000,6));pk=[]
    for k in range(1,len(hh)-1):
        if hh[k]+hh[k-1]+hh[k+1]>0.4*len(q) and hh[k]>=hh[k-1] and hh[k]>hh[k+1]:
            m=np.abs(rel-(e[k]+3))<9;pk.append(f'{e[k]+3:.0f}us({np.median(dur[m]):.1f}us,{100*min(1,m.sum()/len(q)):.0f}%)')
    print('   schedule, time after the first stall (length, share of bursts): '+' '.join(pk[:24]))
