# saw3.py: score P3 (drift between pushes follows the clock gap) and P2 (push grows under load).
import numpy as np,sys
for tag in ('h2','g1'):
    o=np.load(f'data/heart/{tag}_saw.npy');G=np.load(f'data/heart/{tag}_gap.npy');S=[];Pd=[];T=[]
    for t,k,J,u0,r2,R,s in o:
        m=(G[:,0]>=t-5)&(G[:,0]<t+5)
        if m.any():S.append(s);Pd.append(-8.767-G[m,2].mean());T.append(t)
    S,Pd=np.array(S),np.array(Pd);e=S-Pd
    print(f'P3 {tag}: {len(S)} windows, predicted {Pd.min():.2f} to {Pd.max():.2f}, measured {S.min():.2f} to {S.max():.2f};  within 0.5 ppm: {np.mean(np.abs(e)<0.5)*100:.0f}%  mean |err| {np.abs(e).mean():.3f}  (guessing the mean: {np.abs(S-S.mean()).mean():.3f})  mean err {e.mean():+.3f}  r={np.corrcoef(S,Pd)[0,1]:+.3f}')
    print('   t:meas/pred  '+' '.join(f'{t:.0f}:{a:.2f}/{b:.2f}' for t,a,b in zip(T,S,Pd)))
for tag in ('h1','h2','g1'):
    o=np.load(f'data/heart/{tag}_saw.npy');t,k,J,u0,r2,R,s=o.T;T=0.2005;lo=R>-2;idle=R<-4
    if lo.sum() and idle.sum():
        dr=R[lo].mean()-R[idle].mean();dJ=J[lo].mean()-J[idle].mean();ds=s[lo].mean()-s[idle].mean()
        print(f'P2 {tag}: loaded {lo.sum()} idle {idle.sum()} windows; mean slide +{dr:.2f} ppm under load, push +{dJ:.2f} us (all from pushes would be +{dr*T:.2f}), drift between pushes {ds:+.2f} ppm')
    else:print(f'P2 {tag}: loaded {lo.sum()} idle {idle.sum()} windows; cannot be judged')
    A=np.c_[R,np.ones_like(R)];print(f'    across all {len(R)} windows: push = {np.linalg.lstsq(A,J,rcond=None)[0][0]:.3f} us per ppm of slide (0.2005 if the push carries it all), r={np.corrcoef(R,J)[0,1]:+.3f}')
