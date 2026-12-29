# stepshape.py : at each large step, does the whole pulse move, or do two fixed pulses trade strength?
# Fold 0.6 s before and 0.6 s after each step (skipping 0.1 s each side), with the run's steady slide removed.
import numpy as np
exec(open('src/quiet_more.py').read().split('runs={}')[0])
L=6;NB=250;us=125.08443/NB
def hist(x): return np.bincount((x*NB).astype(int)%NB,minlength=NB)/len(x)
for tag in ('q1','q2'):
    t,ph=load(tag);tc,phi=phase(t,ph,0.05);n=len(phi);x=np.arange(-L,0);y=np.arange(0,L);S=np.zeros(n)
    for i in range(L,n-L):
        rate=(np.polyfit(x,phi[i-L:i],1)[0]+np.polyfit(y,phi[i:i+L],1)[0])/2
        S[i]=np.median(phi[i:i+L]-rate*y)-np.median(phi[i-L:i]-rate*x)
    found=[]
    for i in np.argsort(-np.abs(S)):
        if abs(S[i])<6:break
        if all(abs(i-j)>L for j in found):found.append(i)
    rows=[];st=sorted(found);edges=[0]+st+[n];sl=[]
    for a,b in zip(edges[:-1],edges[1:]):
        if b-a>=30: sl.append((np.polyfit(tc[a+3:b-3],phi[a+3:b-3],1)[0],tc[b-4]-tc[a+3]))
    sl=np.array(sl);o=np.argsort(sl[:,0]);cw=np.cumsum(sl[o,1]);rate=sl[o,0][np.searchsorted(cw,cw[-1]/2)]     # us per s, length-weighted median
    q=lambda f:sl[o,0][np.searchsorted(cw,cw[-1]*f)]
    print(f'{tag}: slide between steps {rate:+.2f} ppm (middle half {q(.25):+.2f} to {q(.75):+.2f}, {len(sl)} stretches of 1.5 s or more, {sl[:,1].sum():.0f} s)')
    ph2=(ph-rate*t/125.08443)%1
    for i in sorted(found):
        a=(t>=tc[i]-0.7)&(t<tc[i]-0.1);b=(t>=tc[i]+0.1)&(t<tc[i]+0.7)
        if a.sum()<500 or b.sum()<500:continue
        ha,hb=hist(ph2[a]),hist(ph2[b]);sm=lambda h:sum(np.roll(h,k) for k in range(-4,5))      # 4.5 us window
        A,B=sm(ha),sm(hb);pa,pb=A.argmax(),B.argmax();mv=((pb-pa+NB//2)%NB-NB//2)*us
        rows.append((S[i],mv,A[pa],B[pb],B[pa]))   # last: what is left at the old place afterwards
    R=np.array(rows)
    print(f'{tag}: {len(R)} steps | share of slow loads in the 4.5 us peak: before {np.median(R[:,2]):.2f}, after {np.median(R[:,3]):.2f} (flat would be {9/NB:.3f})')
    print(f'  share left at the OLD position afterwards: {np.median(R[:,4]):.2f}')
    print(f'  peak move vs detected step: correlation {np.corrcoef(R[:,0],R[:,1])[0,1]:.2f}, median ratio {np.median(R[:,1]/R[:,0]):.2f}')
    print('  step/peak-move us:',' '.join(f'{a:+.0f}/{b:+.0f}' for a,b in R[:,:2]))
    # whole-run pulse shape, aligned on the local phase every 0.25 s
    tc2,p2=phase(t,ph,0.25);al=(ph-np.interp(t,tc2,p2)/125.08443)%1;h=hist(al);o=np.roll(h,NB//2-h.argmax())
    above=o>np.median(h)+(o.max()-np.median(h))/2
    print(f'  aligned pulse: half-height width {above.sum()*us:.1f} us, peak bins {above.sum()}, share in peak {o[above].sum():.2f}, second-highest place >8 us away: {max(o[j] for j in range(NB) if abs(j-NB//2)*us>8)/o.max():.2f} of the peak')
