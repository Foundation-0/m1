# push_events.py <npz>: the long loads around each push, one push at a time.
import numpy as np,sys
exec(open('src/push_stall.py').read().split("for path in sys.argv[1:]:")[0])
src=open('src/push_stall.py').read().split("for path in sys.argv[1:]:")[1].split("    print(f'{path")[0]
for path in sys.argv[1:]:
    exec('\n'.join(l[4:] for l in src.split('\n')))
    lng=(k==0)&(d>=36)&~np.isnan(phase);cyc=np.floor(t/T0-np.nan_to_num((t/T0-phase)%1.0)+0.5).astype(np.int64)
    off=((np.nan_to_num(phase)+0.5)%1.0-0.5)*200.502          # ms from the push
    near=lng&(np.abs(off)<6);far=lng&(np.abs(off)>20)
    q=lambda v:' '.join(f'{p}%:{np.percentile(v,p)/24:.2f}' for p in (10,50,90,99))
    print(f'{path.split("/")[-1]}: long-load time in us, near the push: {q(d[near])} | far from any push: {q(d[far])}')
    h,edges=np.histogram(off[lng&(np.abs(off)<8)],bins=np.arange(-8,8.01,0.5))
    print('   count by ms from the fitted push: '+' '.join(f'{e:+.1f}:{c}' for e,c in zip(edges[:-1],h)))
    gid=np.round((t-off*24000)/T0).astype(np.int64)
    n=[];span=[];tot=[];ex=[]
    for g in np.unique(gid[near]):
        j=np.where(near&(gid==g))[0];n.append(len(j));span.append((t[j[-1]]-t[j[0]])/24);tot.append(d[j].sum()/24)
        if len(ex)<6 and len(j)>=3:ex.append(' '.join(f'+{(t[i]-t[j[0]])/24:.0f}us({d[i]/24:.2f})' for i in j[:14]))
    n=np.array(n);print(f'   pushes with any long load: {len(n)} of {int(te.max()/0.200502)};  long loads per push: median {np.median(n):.0f} (10-90%: {np.percentile(n,10):.0f}-{np.percentile(n,90):.0f});  spread from first to last: median {np.median(span):.0f} us;  total long-load time per push: median {np.median(tot):.1f} us')
    for e in ex:print('     e.g. '+e)
