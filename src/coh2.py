# coh2.py: extrapolate each recording's push grid to the next one; and test whether it is tied to the recorder's start.
import numpy as np
exec(open('src/coh.py').read().split("tags=")[0])
tags=['g1','idle1','q1','q2','q3','q4','k1','k2','h1','h2'];T=200.502*24000;info={}
for g in tags:
    o=np.load(f'data/heart/{g}_saw.npy');k,u0=o[:,1],o[:,3];u=np.unwrap(u0*2*np.pi)/(2*np.pi)
    E=(np.round(k-u)+u)*T0;n=np.round((E-E[0])/T);A=np.c_[n,np.ones_like(n)];co=np.linalg.lstsq(A,E,rcond=None)[0]
    t0=int(np.frombuffer(open(f'data/heart/{g}.bin','rb').read(32),'<u8',4)[2]);res=E-A@co
    info[g]=(co[0],co[1],n[-1],t0,res.std()/24000)
for g in tags:
    P,b,n,t0,sd=info[g];print(f'{g:6s} own period {P/24000:.5f} ms  scatter {sd:.2f} ms   first push after recorder start: {np.mod(b-t0,P)/24000:6.1f} ms')
for a,b2 in zip(tags[:-1],tags[1:]):
    Pa,ba,na,_,_=info[a];Pb,bb,_,_,_=info[b2];ea=ba+Pa*na            # last push of a
    n=np.round((bb-ea)/T);err=((bb-ea)-n*T)/24000
    print(f'{a}->{b2}: {(bb-ea)/24e6:7.1f} s later, {int(n)} pushes on; miss {err:+7.2f} ms; period needed to join them {(bb-ea)/n/24000:.5f} ms')
