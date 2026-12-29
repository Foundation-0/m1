# heat_score.py <tag> : score the two locked formulas of notes/heat2_prereg.txt
import numpy as np,csv,sys
tag=sys.argv[1];z=np.load(f'data/heart/{tag}_slide.npz');t0=int(np.frombuffer(open(f'data/heart/{tag}.bin','rb').read(32),'<u8',4)[2])
r=list(csv.reader(open(f'data/heart/{tag}_temp.csv')));names=r[0][1:];A=np.array(r[1:],float);t=(A[:,0]-t0)/24e6
h=np.load('data/heart/h1_slide.npz');h1mean=h['slide'].mean();m=z['tc']>=20
tc,sl=z['tc'][m],z['slide'][m]
print(f'{tag}: {len(sl)} windows, slide ran {sl.min():+.1f} to {sl.max():+.1f} ppm, sd {sl.std():.2f}')
for label,key,tau,a,b in (('main  ','TVV0',20,-14.32,0.232),('second','Tm00',8,-15.31,0.284)):
    x=A[:,1+names.index(key)];y=x.copy();al=1-np.exp(-np.diff(t)/tau)
    for j in range(1,len(y)):y[j]=y[j-1]+(x[j]-y[j-1])*al[j-1]
    p=np.array([a+b*y[(t>=c-8)&(t<c+8)].mean() for c in tc]);e=sl-p
    print(f'  {label} {key} lag {tau:2d} s: typical miss {np.sqrt(np.mean(e**2)):.2f} ppm (offset {e.mean():+.2f}), correlation {np.corrcoef(p,sl)[0,1]:+.3f}, temperature ran {y[t>=12].min():.1f} to {y.max():.1f} C')
print(f'  always guessing h1 mean slide {h1mean:+.2f}: typical miss {np.sqrt(np.mean((sl-h1mean)**2)):.2f} ppm')
