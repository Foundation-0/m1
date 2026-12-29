# rigid.py <tag...> : are the phase steps of the memory pause more than a perfectly steady signal would show?
# Same step detector as jumps.py. Control: same event times, steady phase, scatter drawn from the run's own scatter.
import numpy as np,sys
P0=125.08443*24;W=0.05;L=6
def steps(t,ph,thr):
    ix=(t/W).astype(int);nw=ix.max();z=np.exp(2j*np.pi*ph)
    Z=(np.bincount(ix,z.real)+1j*np.bincount(ix,z.imag))[:nw];phi=np.unwrap(np.angle(Z))/(2*np.pi)*(P0/24)
    V=np.lib.stride_tricks.sliding_window_view(phi,L)          # V[i] = phi[i:i+L]
    x=np.arange(-L,0);y=np.arange(0,L);A=V[:nw-2*L];B=V[L:nw-L]
    sl=lambda M,a:((M-M.mean(1,keepdims=True))*(a-a.mean())).sum(1)/((a-a.mean())**2).sum()
    rate=((sl(A,x)+sl(B,y))/2)[:,None];s=np.median(B-rate*y,1)-np.median(A-rate*x,1)
    ab=np.abs(s);out={}
    for th in thr:
        taken=np.zeros(len(s),bool);n=0;big=0.0
        for i in np.argsort(-ab):
            if ab[i]<th:break
            if not taken[i]:n+=1;taken[max(0,i-L):i+L+1]=True
        out[th]=n
    return out,ab.max(),np.median(ab)
for tag in sys.argv[1:]:
    Bf=open(f'data/heart/{tag}.bin','rb').read();k,n,t0,m0=(int(x) for x in np.frombuffer(Bf,'<u8',4));E=np.frombuffer(Bf,'<u8',k,32).astype(np.int64)
    t=(E-t0)/24e6;ph=((E-t0)%P0)/P0;z=np.exp(2j*np.pi*ph)
    # local phase over 1 s, linearly interpolated; what is left is the pulse shape plus background
    ix=t.astype(int);Z=np.bincount(ix,z.real)+1j*np.bincount(ix,z.imag);u=np.unwrap(np.angle(Z))/(2*np.pi);res=(ph-np.interp(t,np.arange(len(u))+.5,u))%1
    thr=(3,6,10);real,mx,noise=steps(t,ph,thr)
    rng=np.random.default_rng(7);fake=[steps(t,rng.permutation(res),thr) for _ in range(200)]
    print(f'{tag}: {t[-1]:.0f} s, slow loads {k} ({k/t[-1]:.0f}/s), strength R raw 50 ms {np.abs(np.bincount((t/W).astype(int),z.real)+1j*np.bincount((t/W).astype(int),z.imag)).sum()/k:.2f}')
    for th in thr:
        f=np.array([x[0][th] for x in fake]);print(f'  steps >= {th:2d} us: real {real[th]:3d} | steady fakes mean {f.mean():6.1f} max {f.max():3d}')
    print(f'  largest step: real {mx:.1f} us | fakes median {np.median([x[1] for x in fake]):.1f}, max {max(x[1] for x in fake):.1f} us')
    print(f'  typical step noise: real {noise:.2f} | fakes {np.mean([x[2] for x in fake]):.2f} us')
    d=[]
    for a in range(0,int(t[-1])-19,20):
        s=(ix>=a)&(ix<a+20);uu=u[a:a+20]*(P0/24);d.append(np.polyfit(np.arange(20),uu,1)[0])
    print('  drift in 20 s blocks, ppm:',' '.join(f'{v:+.2f}' for v in d),f'| spread {max(d)-min(d):.2f}')
