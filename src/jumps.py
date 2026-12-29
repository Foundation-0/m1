# jumps.py <tag> : track the pause phase in 50 ms bins, find sudden steps, size them, and compare with times the probe processes started
import numpy as np,glob,sys
P0=125.08443*24;tag=sys.argv[1]
B=open(f'data/heart/{tag}.bin','rb').read();k,n,t0,m0=(int(x) for x in np.frombuffer(B,'<u8',4));E=np.frombuffer(B,'<u8',k,32).astype(np.int64);t=(E-t0)/24e6
W=0.05;ix=(t/W).astype(int);nw=ix.max();z=np.exp(2j*np.pi*((E-t0)%P0)/P0);Z=(np.bincount(ix,z.real)+1j*np.bincount(ix,z.imag))[:nw];phi=np.unwrap(np.angle(Z))/(2*np.pi)*(P0/24)
jumps=[];L=6
for i in range(L,nw-L):
    x=np.arange(-L,0);y=np.arange(0,L);a=np.polyfit(x,phi[i-L:i],1);b=np.polyfit(y,phi[i:i+L],1);rate=(a[0]+b[0])/2
    # step = difference of the two sides after removing a common slope
    s=np.median(phi[i:i+L]-rate*y)-np.median(phi[i-L:i]-rate*x);jumps.append(s)
s=np.array(jumps);ab=np.abs(s);found=[]
for i in np.argsort(-ab):
    if ab[i]<3:break
    if all(abs(i-j)>L for j,_ in found):found.append((i,s[i]))
found=sorted(found);noise=np.median(ab)
print(f'{tag}: {nw*W:.0f} s, typical step noise {noise:.2f} us, jumps over 3 us: {len(found)}')
print('  t_s  step_us :',' '.join(f'{(i+L)*W:.2f}:{v:+.1f}' for i,v in found))
if found:
    v=np.array([v for _,v in found]);print('  positive %d, negative %d; sizes median %.1f us'%((v>0).sum(),(v<0).sum(),np.median(np.abs(v))))
    h,edges=np.histogram(v,bins=np.arange(-30,31,2));print('  size histogram (2 us bins):',{int(edges[j]):int(h[j]) for j in range(len(h)) if h[j]})
    bs=np.array([(int(np.frombuffer(open(f,'rb').read(24),'<u8',3)[2])-m0)/24e6 for f in sorted(glob.glob(f'data/heart/{tag}_b*.bin'))])
    tj=np.array([(i+L)*W for i,_ in found]);near=lambda x:np.mean([np.min(np.abs(bs-a))<0.2 for a in x]) if len(bs) else 0
    rng=np.random.default_rng(1);nul=[near(rng.uniform(tj.min(),tj.max(),len(tj))) for _ in range(2000)]
    print('  fraction of jumps within 0.2 s of a probe process start: %.2f (random times give %.2f, 99th pct %.2f)'%(near(tj),np.mean(nul),np.percentile(nul,99)))
