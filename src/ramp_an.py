import numpy as np,sys
b=np.fromfile(sys.argv[1],'<i4');NB=24000;R=len(b)//(NB+2);b=b.reshape(R,NB+2);out={}
for r in b:
    c0,c1=r[0],r[1];t=r[2:].astype(np.uint32).astype(float)/24
    grid=np.array([5,10,20,30,50,75,100,150,200,300,500,1000,2000,3000,5000,8000,12000,20000,30000,45000]);adds=np.arange(1,NB+1)*10240
    f=np.interp(grid,t,adds);fr=np.diff(np.r_[0,f])/np.diff(np.r_[0,grid]);out.setdefault((c0,c1),[]).append(fr)
print('MHz (window ending at us):',grid.tolist())
for k,v in sorted(out.items()): 
    if k[0]==k[1]: print('cpu',k[0],'n',len(v),np.median(v,0).round(0).astype(int).tolist())
