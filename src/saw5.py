# saw5.py <tag>...: compare the direct drift with -8.767 - gap (gap from the beat files).
import numpy as np,sys
for tag in sys.argv[1:]:
    o=np.load(f'data/heart/{tag}_direct.npy');G=np.load(f'data/heart/{tag}_gap.npy');S=[];Pd=[];T=[]
    for t,s,n,_ in o:
        m=(G[:,0]>=t-5)&(G[:,0]<t+5)
        if m.any():S.append(s);Pd.append(-8.767-G[m,2].mean());T.append(t)
    S,Pd=np.array(S),np.array(Pd);e=S-Pd
    print(f'{tag}: {len(S)} windows, predicted {Pd.min():.2f} to {Pd.max():.2f}, measured {S.min():.2f} to {S.max():.2f};  within 0.5 ppm: {np.mean(np.abs(e)<0.5)*100:.0f}%  mean |err| {np.abs(e).mean():.3f}  (guessing the mean: {np.abs(S-S.mean()).mean():.3f})  mean err {e.mean():+.3f}  r={np.corrcoef(S,Pd)[0,1]:+.3f}')
