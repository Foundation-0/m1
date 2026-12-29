# Repair of the failed clock-gap thermometer: the crystal should lag the sensors. gap = a*lowpass(key, tau) + b.
# Key and tau are chosen on p1+p2 only, then scored on g1 (GPU heat). g1 was already looked at once, so a fresh run is still needed.
import numpy as np,glob,collections
D='data/hp/';TAGS=('p1','p2','g1')
def gap(fn):
    B=open(fn,'rb').read();n0,k,m0=(int(x) for x in np.frombuffer(B,'<u8',3));R=np.frombuffer(B,'u1',k*13,24).reshape(k,13).astype(int);n=np.arange(n0,n0+k)
    c=((n*46875)//64-((n-1)*46875)//64)==733;near=R[:,[1,2,3,4,8,9,10,11]];ok=((near>=3)&(near<=5)).all(1)
    x=np.where(c,R[:,5]!=0,R[:,6]>=6).astype(float);y=np.where(ok,x-x[ok].mean(),0);L=1<<20;z=np.zeros(L,complex);z[:k]=y*np.exp(-2j*np.pi*((27*(n%64))%64)/64)
    P=np.abs(np.fft.fft(z))**2;f=np.fft.fftfreq(L,1/32768);m=np.flatnonzero(np.abs(f)<1000);return m0+k/32768*12e6,f[m[P[m].argmax()]]
S=collections.defaultdict(list)
for t in TAGS:
    for l in open(D+t+'.tsv'):
        p=l.rstrip('\n').split('\t')
        if p[2]=='S' and p[3][0] in 'TP':S[p[3]].append((int(p[1]),float(p[4])))
G={t:np.array([gap(f) for f in sorted(glob.glob(D+t+'_b*.bin'))]) for t in TAGS}
fit=np.concatenate([G['p1'],G['p2']]);test=G['g1'];TAU=[0,2,4,6,8,12,16,20,25,30,40,50,70,100,150,250]
res=[]
for k,v in S.items():
    a=np.array(sorted(v),float);
    if len(a)<200 or np.ptp(a[:,1])<.3:continue
    dt=np.diff(a[:,0])/24e6
    for tau in TAU:
        y=a[:,1].copy()
        if tau:
            al=1-np.exp(-dt/tau)
            for i in range(1,len(y)):y[i]=y[i-1]+(a[i,1]-y[i-1])*al[i-1]
        xf=np.interp(fit[:,0],a[:,0],y)
        if np.ptp(xf)<1e-6:continue
        m,c=np.polyfit(xf,fit[:,1],1);ef=np.sqrt(((fit[:,1]-m*xf-c)**2).mean());xt=np.interp(test[:,0],a[:,0],y);et=fit[:,1];e=test[:,1]-m*xt-c
        res.append((ef,k,tau,m,c,np.sqrt((e**2).mean()),np.corrcoef(xt,test[:,1])[0,1]))
res.sort()
print('candidates',len(res),'| fit-set gap sd %.2f Hz | g1 miss if always guessing the fit mean: %.2f Hz'%(fit[:,1].std(),np.sqrt(((test[:,1]-fit[:,1].mean())**2).mean())))
print('chosen on p1+p2 (rank by fit miss):   key tau_s slope(Hz/unit) fit_miss -> g1_miss g1_r')
for r in res[:8]:print('  %s %5.0f %+.3f  %.2f -> %.2f %+.3f'%(r[1],r[2],r[3],r[0],r[5],r[6]))
best=min(res,key=lambda r:r[5]);print('for reference only, best possible on g1 (chosen by peeking): %s tau %d miss %.2f'%(best[1],best[2],best[5]))
