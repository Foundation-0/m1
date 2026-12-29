# heatplace_an.py : (1) clock gap versus temperature, key chosen on p1+p2, tested on g1 (different heat source). (2) which thermometers follow matrix maths, by cluster.
import numpy as np,json,glob,collections
D='data/hp/'
def gap(fn):
    B=open(fn,'rb').read();n0,k,m0=(int(x) for x in np.frombuffer(B,'<u8',3));R=np.frombuffer(B,'u1',k*13,24).reshape(k,13).astype(int);n=np.arange(n0,n0+k)
    c=((n*46875)//64-((n-1)*46875)//64)==733;near=R[:,[1,2,3,4,8,9,10,11]];ok=((near>=3)&(near<=5)).all(1)
    x=np.where(c,R[:,5]!=0,R[:,6]>=6).astype(float);y=np.where(ok,x-x[ok].mean(),0);L=1<<20;z=np.zeros(L,complex);z[:k]=y*np.exp(-2j*np.pi*((27*(n%64))%64)/64)
    P=np.abs(np.fft.fft(z))**2/(y**2).sum();f=np.fft.fftfreq(L,1/32768);m=np.abs(f)<1000;j=np.flatnonzero(m)[P[m].argmax()];return m0+k/32768*12e6,f[j],P[j]
def series(tag):
    S=collections.defaultdict(list)
    for l in open(D+tag+'.tsv'):
        p=l.rstrip('\n').split('\t')
        if p[2]=='S' and p[3][0]=='T':S[p[3]].append((int(p[1]),float(p[4])))
    return {k:np.array(v,float) for k,v in S.items()}
TS={t:series(t) for t in ('p1','p2','g1')};G={t:np.array([gap(f) for f in sorted(glob.glob(D+t+'_b*.bin'))]) for t in TS}
for t,g in G.items():print(t,'gap Hz:',' '.join('%.2f'%x for x in g[:,1]),'| min power %.0f'%g[:,2].min())
at=lambda t,k,tm:np.interp(tm,TS[t][k][:,0],TS[t][k][:,1])
keys=[k for k in TS['p1'] if all(k in TS[t] and len(TS[t][k])>60 and np.ptp(TS[t][k][:,1])>.3 and TS[t][k][:,1].min()>5 for t in TS)]
y=np.concatenate([G['p1'][:,1],G['p2'][:,1]]);res=[]
for k in keys:
    x=np.concatenate([at(t,k,G[t][:,0]) for t in ('p1','p2')]);a,b=np.polyfit(x,y,1);r=np.corrcoef(x,y)[0,1];xg=at('g1',k,G['g1'][:,0]);e=G['g1'][:,1]-(a*xg+b);res.append((abs(r),k,r,a,b,np.corrcoef(xg,G['g1'][:,1])[0,1],np.sqrt((e**2).mean()),x.min(),x.max(),xg.min(),xg.max()))
res.sort(reverse=True);print('keys tested',len(keys),'| gap spread in g1: sd %.3f Hz, range %.2f'%(G['g1'][:,1].std(),np.ptp(G['g1'][:,1])))
print('best on p1+p2 -> held-out g1:  key r_fit slope(Hz/C) r_heldout rms_miss(Hz) fit-range heldout-range')
for q in res[:12]:print('  %s r=%.3f slope=%.3f | r=%.3f miss=%.3f | %.1f-%.1f  %.1f-%.1f'%(q[1],q[2],q[3],q[5],q[6],*q[7:]))
print('slowest-moving keys that also track g1 best:');[print('  %s r_fit=%.3f slope=%.3f r_heldout=%.3f miss=%.3f'%(q[1],q[2],q[3],q[5],q[6])) for q in sorted(res,key=lambda q:-abs(q[5]))[:8]]
# (2) placement
K=['Tp08','Tp0S','Tp00','Tp04','Tp0C','Tp0G','Tp0K','Tp0O','Tp0W','Tp0a'];X=[];Y=[];lab=[]
print('\nload      share c0 / c1   rise in C:',' '.join(K))
for t in ('p1','p2'):
    for nm,s,e,o in json.load(open(D+t+'.json')):
        occ=np.array([int(v) for v in o.split('cores:')[1].split()],float);occ/=occ.sum();n=int(nm[-1]);r=[]
        for k in K:
            a=TS[t][k];pre=a[(a[:,0]>s-1.6*24e6)&(a[:,0]<=s+.2*24e6),1];post=a[(a[:,0]>e-1.2*24e6)&(a[:,0]<=e+.9*24e6),1];r.append(post.max()-pre[-1] if len(pre) and len(post) else np.nan)
        print('%s %-5s %.2f / %.2f  '%(t,nm,occ[2:6].sum(),occ[6:10].sum()),' '.join('%5.1f'%v for v in r),'  cpus',' '.join('%.2f'%v for v in occ));lab.append((t,nm));X.append(occ*n);Y.append(r)
X=np.array(X);Y=np.array(Y);one=np.array([l[1] in('fp1','amx1') for l in lab]);fp=np.array([l[1]=='fp1' for l in lab]);amx=np.array([l[1].startswith('amx') for l in lab])
for nm,m in (('fp1',fp),('amx1+2',amx)):
    c0=X[m][:,2:6].sum(1);c1=X[m][:,6:10].sum(1);A=np.stack([c0,c1],1);w=np.linalg.lstsq(A,Y[m],rcond=None)[0];print(nm,'rise per busy thread in cluster 0:',' '.join('%s %.1f'%z for z in zip(K,w[0])));print(nm,'rise per busy thread in cluster 1:',' '.join('%s %.1f'%z for z in zip(K,w[1])))
