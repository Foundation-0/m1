# quiet_more.py : (a) preset permutation test for load stretch on d2+d3; (b) direction, size and spacing of the large steps in q1, q2
import numpy as np
P0=125.08443*24;plan=[0,4,0,8,0,4,0,8,0,1,0,2,0]
def load(tag):
    B=open(f'data/heart/{tag}.bin','rb').read();k,n,t0,m0=(int(x) for x in np.frombuffer(B,'<u8',4));E=np.frombuffer(B,'<u8',k,32).astype(np.int64)
    return (E-t0)/24e6,((E-t0)%P0)/P0
def phase(t,ph,W):
    ix=(t/W).astype(int);nw=ix.max();z=np.exp(2j*np.pi*ph);Z=(np.bincount(ix,z.real)+1j*np.bincount(ix,z.imag))[:nw]
    return (np.arange(nw)+.5)*W,np.unwrap(np.angle(Z))/(2*np.pi)*(P0/24)
runs={}
for tag in ('d2','d3'):
    tc,phi=phase(*load(tag),0.25);v=[]
    for i,th in enumerate(plan):
        s=(tc>=1.0+10*i+1.5)&(tc<1.0+10*i+8.5);d=np.diff(phi[s])/0.25;lo,hi=np.percentile(d,[10,90])
        v.append((th>0,np.polyfit(tc[s],phi[s],1)[0],d[(d>=lo)&(d<=hi)].mean()))
    runs[tag]=np.array(v)
rng=np.random.default_rng(11)
for col,nm in ((1,'straight-line fit'),(2,'trimmed steps')):
    def stat(labels):
        return np.mean([runs[r][l,col].mean()-runs[r][~l,col].mean() for r,l in zip(runs,labels)])
    real=stat([runs[r][:,0].astype(bool) for r in runs]);fake=np.array([stat([rng.permutation(runs[r][:,0].astype(bool)) for r in runs]) for _ in range(100000)])
    per={r:runs[r][runs[r][:,0]==1,col].mean()-runs[r][runs[r][:,0]==0,col].mean() for r in runs}
    print(f'load minus quiet ({nm}): {real:+.2f} ppm, d2 {per["d2"]:+.2f}, d3 {per["d3"]:+.2f}, shuffled-label p = {np.mean(np.abs(fake)>=abs(real)):.4f}')
L=6
for tag in ('q1','q2'):
    tc,phi=phase(*load(tag),0.05);n=len(phi);x=np.arange(-L,0);y=np.arange(0,L);S=np.zeros(n)
    for i in range(L,n-L):
        rate=(np.polyfit(x,phi[i-L:i],1)[0]+np.polyfit(y,phi[i:i+L],1)[0])/2
        S[i]=np.median(phi[i:i+L]-rate*y)-np.median(phi[i-L:i]-rate*x)
    found=[]
    for i in np.argsort(-np.abs(S)):
        if abs(S[i])<6:break
        if all(abs(i-j)>L for j in found):found.append(i)
    found=sorted(found);v=S[found];gap=np.diff(tc[found])
    print(f'{tag}: {len(v)} steps of 6 us or more: {(v>0).sum()} forward, {(v<0).sum()} back; median size {np.median(np.abs(v)):.1f} us')
    print('  t:step  ',' '.join(f'{tc[i]:.1f}:{S[i]:+.0f}' for i in found))
    print(f'  spacing s: min {gap.min():.2f}, median {np.median(gap):.2f}, max {gap.max():.1f}, sd/mean {gap.std()/gap.mean():.2f} (random arrivals give about 1)')
    # do the steps persist? compare phase 0.5..1.5 s before and after, with the overall slope removed
    sl=np.median(np.diff(phi))/0.05;flat=phi-sl*tc;keep=[]
    for i in found:
        a=flat[max(0,i-30):i-10];b=flat[i+10:i+30]
        if len(a)==20 and len(b)==20:keep.append((np.median(b)-np.median(a))*np.sign(S[i])/abs(S[i]))
    print(f'  share of each step still there 0.5 to 1.5 s later: median {np.median(keep):.2f} (1 = stays, 0 = springs back)')
