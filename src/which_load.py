# which_load.py <npz> : for rounds where the predicted comb does not set the stall's phase, which held load does?
import numpy as np,sys
exec(open('src/comb_reset.py').read().split("for f in ('s1'")[0].replace("TOL=float(sys.argv[1]) if len(sys.argv)>1 else 6.0","TOL=12.0"))
z=np.load(sys.argv[1]);h=z['h'];t=np.int64(h[4])+np.cumsum(z['delta'].astype(np.int64));d=z['d'].astype(int);k=z['kind']
m=(k==0)&(d>=30);held=t[m];hd=d[m]/24.0
q=all_quads(t[m&(d<600)],d[m&(d<600)]);c=np.sort(q[:,0].astype(np.int64))
ts=t[(k==0)&(d>=7)&(d<30)];t0=c[0]
last=c[np.r_[np.diff(c)>100*24000,True]]
rows=[]
for x in last:
    i,j=np.searchsorted(ts,[x+12000,x+100*24000])
    if j-i<40:continue
    v=((ts[i:j]-t0)%Pf)/24.0;rho,R=mean(v)
    rows.append((x,rho,R))
match=lambda e,rho:((((e-t0)%Pf)/24.0-7.8-rho+us/2)%us)-us/2       # 0 when a reset at e would give this phase
bad=[(x,rho,R) for x,rho,R in rows if abs(match(x,rho))>2]
print(f'{len(rows)} rounds; the last comb explains the phase within 2 us in {len(rows)-len(bad)}; {len(bad)} do not (of those, window phase sharp, R>0.9: {sum(R>0.9 for _,_,R in bad)})')
who=[];lens=[]
for x,rho,R in bad:
    a,b=np.searchsorted(held,[x-24*2000,x+24*100000]);r=match(held[a:b],rho);hit=np.where(np.abs(r)<0.7)[0]
    # latest matching held load before the window's middle
    hit=[n for n in hit if held[a+n]<x+24*50000]
    if len(hit):
        n=hit[-1];who.append((held[a+n]-x)/24.0);lens.append(hd[a+n])
print(f'   a held load matches in {len(who)} of them; its place after the comb, ms, quartiles: '+', '.join(f'{v/1000:.2f}' for v in np.percentile(who,[10,25,50,75,90]))+';  its length, us, quartiles: '+', '.join(f'{v:.1f}' for v in np.percentile(lens,[10,25,50,75,90])))
# chance: the same search with a scrambled phase
rng=np.random.default_rng(1);cnt=0
for x,rho,R in bad:
    a,b=np.searchsorted(held,[x-24*2000,x+24*50000]);r=match(held[a:b],rng.uniform(0,us));cnt+=np.any(np.abs(r)<0.7)
print(f'   with a random phase a held load matches in {cnt} of {len(bad)}')
for x,rho,R in bad[:6]:
    a,b=np.searchsorted(held,[x-24*1000,x+24*60000])
    print(f'   round at {(x-t0)/24e6:6.1f} s, window sharpness {R:.2f}: '+' '.join(f'{(held[n]-x)/24000:.2f}ms({hd[n]:.0f}{"*" if abs(match(held[n],rho))<0.7 else ""})' for n in range(a,b) if hd[n]>=1.5)[:420])
