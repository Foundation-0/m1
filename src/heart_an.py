# Which crystal times the 125.084 us pause? phase drift of the pause (ppm) against the clock gap (ppm), both over time.
# If the pause is timed from the 24 MHz crystal the slope is -1 with nothing to tune. If timed from the 32,768 Hz crystal it is 0.
import numpy as np,glob,sys
exec(open('src/lagscore.py').read().split('def key(')[0].split("KEY,TAU='TVV0',6.0")[1])   # gap()
P0=125.08443*24
for tag in sys.argv[1:]:
    B=open(f'data/heart/{tag}.bin','rb').read();k,n,t0,m0=(int(x) for x in np.frombuffer(B,'<u8',4));E=np.frombuffer(B,'<u8',k,32).astype(np.int64)
    t=(E-t0)/24e6;z=np.exp(2j*np.pi*((E-t0)%P0)/P0);W=0.5;nw=int(t[-1]/W);ix=np.minimum((t/W).astype(int),nw)
    Z=(np.bincount(ix,z.real,nw+1)+1j*np.bincount(ix,z.imag,nw+1))[:nw];N=np.bincount(ix,minlength=nw+1)[:nw];R=np.abs(Z)/N;tc=(np.arange(nw)+.5)*W
    phi=np.unwrap(np.angle(Z))/(2*np.pi)*(P0/24);step=np.diff(phi)
    G=np.array([gap(f) for f in sorted(glob.glob(f'data/heart/{tag}_b*.bin'))]);tg=(G[:,0]-m0)/24e6;r=G[:,1]/24
    L=int(8/W);rows=[]
    for a in range(0,nw-L+1,L//2):
        s=slice(a,a+L);w=R[s]**2*N[s];slope=np.polyfit(tc[s],phi[s],1,w=np.sqrt(w))[0]
        fine=np.arange(tc[a],tc[a+L-1],.1);rows.append((tc[s].mean(),slope,np.interp(fine,tg,r).mean()))
    A=np.array(rows);b,c=np.polyfit(A[:,2],A[:,1],1);res=A[:,1]-b*A[:,2]-c
    cov=np.sqrt((res**2).sum()/(len(A)-2)/(((A[:,2]-A[:,2].mean())**2).sum()))*np.sqrt(2)   # windows overlap by half
    rms=lambda beta:np.std(A[:,1]-beta*A[:,2])
    print(f'{tag}: slow loads {k}, pulse strength R median {np.median(R):.3f} (pure noise ~{1/np.sqrt(np.median(N)):.3f}), largest phase step {np.abs(step).max():.2f} us')
    print(f'  clock gap ran {r.min():.3f}..{r.max():.3f} ppm; pause drift ran {A[:,1].min():+.3f}..{A[:,1].max():+.3f} ppm ({len(A)} windows of 8 s)')
    print(f'  slope of drift on gap: {b:+.3f} +- {cov:.3f} | leftover scatter if slope=-1: {rms(-1):.3f} ppm, if 0: {rms(0):.3f}, if +1: {rms(1):.3f}, best: {res.std():.3f}')
    print(f'  implied period: {(P0/24)*(1+np.median(A[:,1])*1e-6):.5f} us in counter time; times (1+gap) = {(P0/24)*(1+(np.median(A[:,1])+np.median(A[:,2]))*1e-6):.5f}')
    np.save(f'data/heart/{tag}_series.npy',A)
