# kick_an.py <tag> : which trigger is followed by a forward jump of the pause beat? (pass mark in notes/kick_prereg.txt)
import numpy as np,sys
exec(open('src/stair2.py').read().split("for tag in sys.argv")[0])
tag=sys.argv[1];t,phi,w=phases(tag);w=w/w.mean();sig=1.4826*np.median(np.abs(np.diff(phi)-np.median(np.diff(phi))))/np.sqrt(2);lam=3*np.log(len(t))
res={round(float(s),2):split((phi-s*t)/sig,w,lam)[0] for s in np.arange(-8,3.01,0.4)};s0=min(res,key=res.get)
for s in np.arange(s0-0.3,s0+0.31,0.1):res[round(float(s),2)]=split((phi-s*t)/sig,w,lam)[0]
s0=min(res,key=res.get);F,cuts,lv=split((phi-s0*t)/sig,w,lam);J=np.diff(lv)*sig;tj=t[cuts[1:-1]]-0.025
fw=tj[J>=3];sz=J[J>=3];t0=int(np.frombuffer(open(f'data/heart/{tag}.bin','rb').read(32),'<u8',4)[2])
rows=[l.split(',') for l in open(f'data/heart/{tag}_kicks.csv').read().split()[1:]];K=np.array([r[0] for r in rows]);A=(np.array([int(r[1]) for r in rows])-t0)/24e6;D=(np.array([int(r[2]) for r in rows])-np.array([int(r[1]) for r in rows]))/24e3
inrun=(A>0.5)&(A<t[-1]-0.6);K,A,D=K[inrun],A[inrun],D[inrun]
hit=np.array([((fw>=a-0.1)&(fw<a+0.5)).any() for a in A]);us=np.array([sz[(fw>=a-0.1)&(fw<a+0.5)].sum() for a in A])
rate=len(fw)/t[-1];print(f'{tag}: {t[-1]:.0f} s, slide {s0:+.2f} ppm, {len(fw)} forward and {(J<=-3).sum()} back jumps, {rate:.2f}/s; a random 0.6 s window would hold one {1-np.exp(-rate*0.6):.2f} of the time')
rng=np.random.default_rng(5);sham=K=='sham'
print('  kind  triggers  lasts_ms  hit_share  mean_us  p_vs_sham   jumps per 0.1 s bin from -0.5 to +1.0 s')
for k in ['sham']+sorted(set(K.tolist())-{'sham'}):
    m=K==k;pool=np.r_[hit[m],hit[sham]];n=m.sum();real=hit[m].mean()-hit[sham].mean()
    if k=='sham':p=float('nan')
    else:
        perm=np.array([rng.permutation(pool) for _ in range(20000)]);p=((perm[:,:n].mean(1)-perm[:,n:].mean(1))>=real-1e-9).mean()
    h=np.histogram(np.concatenate([fw-a for a in A[m]]) if n else [],bins=np.linspace(-0.5,1.0,16))[0]
    print(f'  {k:5s} {n:8d} {np.median(D[m]):9.1f} {hit[m].mean():10.2f} {us[m].mean():8.2f} {p:10.4f}   '+' '.join(f'{x:2d}' for x in h))
