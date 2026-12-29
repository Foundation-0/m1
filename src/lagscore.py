# lagscore.py freeze            : fit a,b for the chosen model (key TVV0, tau 6 s) on p1+p2 and write notes/lag_frozen.txt
# lagscore.py score <tag>       : score the frozen model on a new recording in data/hp2/
import numpy as np,glob,sys
KEY,TAU='TVV0',6.0
def gap(fn):
    B=open(fn,'rb').read();n0,k,m0=(int(x) for x in np.frombuffer(B,'<u8',3));R=np.frombuffer(B,'u1',k*13,24).reshape(k,13).astype(int);n=np.arange(n0,n0+k)
    c=((n*46875)//64-((n-1)*46875)//64)==733;near=R[:,[1,2,3,4,8,9,10,11]];ok=((near>=3)&(near<=5)).all(1)
    x=np.where(c,R[:,5]!=0,R[:,6]>=6).astype(float);y=np.where(ok,x-x[ok].mean(),0);L=1<<20;z=np.zeros(L,complex);z[:k]=y*np.exp(-2j*np.pi*((27*(n%64))%64)/64)
    P=np.abs(np.fft.fft(z))**2;f=np.fft.fftfreq(L,1/32768);m=np.flatnonzero(np.abs(f)<1000);return m0+k/32768*12e6,f[m[P[m].argmax()]]
def key(paths,k):
    a=[]
    for p in paths:
        for l in open(p):
            r=l.rstrip('\n').split('\t')
            if r[2]=='S' and r[3]==k:a.append((int(r[1]),float(r[4])))
    return np.array(sorted(a),float)
def lp(a,tau):
    y=a[:,1].copy()
    if tau:
        al=1-np.exp(-np.diff(a[:,0])/24e6/tau)
        for i in range(1,len(y)):y[i]=y[i-1]+(a[i,1]-y[i-1])*al[i-1]
    return y
beats=lambda pat:np.array([gap(f) for f in sorted(glob.glob(pat))])
if sys.argv[1]=='freeze':
    a=key(['data/hp/%s.tsv'%t for t in ('p1','p2','g1')],KEY);G=np.concatenate([beats('data/hp/%s_b*.bin'%t) for t in ('p1','p2')])
    for tau in (TAU,0.0):
        x=np.interp(G[:,0],a[:,0],lp(a,tau));m,c=np.polyfit(x,G[:,1],1);line='%s tau=%g slope=%.6f intercept=%.6f fit_miss=%.3f fit_mean=%.4f'%(KEY,tau,m,c,np.sqrt(((G[:,1]-m*x-c)**2).mean()),G[:,1].mean())
        print(line);open('notes/lag_frozen.txt','a').write(line+'\n')
else:
    t=sys.argv[2];a=key(['data/hp2/%s.tsv'%t],KEY);G=beats('data/hp2/%s_b*.bin'%t);rms=lambda e:np.sqrt((e**2).mean())
    F=[dict(p.split('=') for p in l.split()[1:]) for l in open('notes/lag_frozen.txt')]
    print('beats',len(G),'gap range %.2f..%.2f Hz, sd %.2f | %s range %.1f..%.1f C'%(G[:,1].min(),G[:,1].max(),G[:,1].std(),KEY,a[:,1].min(),a[:,1].max()))
    for d in F:
        x=np.interp(G[:,0],a[:,0],lp(a,float(d['tau'])));pred=float(d['slope'])*x+float(d['intercept']);e=G[:,1]-pred
        print('  frozen tau=%s: miss %.2f Hz (offset %+.2f, shape-only miss %.2f), r=%.3f'%(d['tau'],rms(e),e.mean(),rms(e-e.mean()),np.corrcoef(x,G[:,1])[0,1]))
    print('  null, always guess the training mean: %.2f | null, always guess this run\'s first value: %.2f Hz'%(rms(G[:,1]-float(F[0]['fit_mean'])),rms(G[:,1]-G[0,1])))
