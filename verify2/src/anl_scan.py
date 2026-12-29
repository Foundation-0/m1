"""Claim 1, structural tests on the full-coverage scans. Events are found with no assumption about position.
Joint offset test: one offset c must place long ticks at B(n)+c AND missing values at B(n)+c-1."""
import numpy as np
EV=np.dtype([('v','<u8'),('kind','<u4'),('ratio','<u4')])
def need(c,msg):
    if not c: raise SystemExit("check failed: "+msg)
B=lambda n:(n*46875)//64
def load(p,i):
    ev=np.fromfile(f"{p}.{i}.ev",dtype=EV); cov=np.fromfile(f"{p}.{i}.cov",dtype='<u8').reshape(-1,2).astype(np.int64)
    return ev,cov
def inside(v,cov):
    k=np.searchsorted(cov[:,0],v,'right')-1
    return (k>=0)&(v<cov[np.maximum(k,0),1]-2)&(v>cov[np.maximum(k,0),0]+2)
S=np.zeros(46875,bool); S[B(np.arange(64))%46875]=True
need(int(S.sum())==64,"64 distinct boundaries")
POS=np.nonzero(S)[0]
def joint(vl,vm):
    hl=np.bincount(vl%46875,minlength=46875); hm=np.bincount(vm%46875,minlength=46875)
    sc=np.array([hl[(POS+c)%46875].sum()+hm[(POS+c-1)%46875].sum() for c in range(46875)])/(len(vl)+len(vm))
    o=np.argsort(sc)[::-1]; sg=lambda c:int(c) if c<23437 else int(c)-46875
    return (sg(o[0]),float(sc[o[0]])),(sg(o[1]),float(sc[o[1]])),float(np.median(sc))
def at(v,c):
    w=v-c; n=(w*64+46874)//46875; return B(n)==w, n
def report(name,vl,vm):
    b,s,med=joint(vl,vm)
    print(f"  [{name}] n_long={len(vl)} n_missing={len(vm)}; best joint offset {b[0]} holds {b[1]:.5f}; runner-up offset {s[0]} holds {s[1]:.5f}; median offset {med:.5f}")
    for v,c,label in ((vl,0,'long tick at B'),(vm,-1,'missing B-1')):
        on,n=at(v,c); n=n[on]; L=B(n)-B(n-1)
        print(f"    {label}: on boundary {int(on.sum())}/{len(v)} ({on.mean():.5f}); ending beat of 732 ticks: {int((L==732).sum())}, of 733: {int((L==733).sum())}")
for p in ["data/scan_pp","data/scan_pe"]:
    obs=[load(p,i) for i in (0,1)]
    for i,(ev,cov) in enumerate(obs):
        ticks=int((cov[:,1]-cov[:,0]).sum())
        v=ev['v'].astype(np.int64); l=ev['kind']==1; m=ev['kind']==2; full=ev['ratio']>=850
        print(f"\n== {p} observer {i}: {ticks/24e6*1000:.0f} ms covered")
        report("all events",v[l],v[m]); report("missing kept only if both neighbour runs are full (>=0.85)",v[l],v[m&full])
    (ea,ca),(eb,cb)=obs
    ka=set(zip(ea['v'].tolist(),ea['kind'].tolist())); kb=set(zip(eb['v'].tolist(),eb['kind'].tolist()))
    both=sorted(ka&kb)
    vv=np.array([x for x,_ in both],np.int64); kk=np.array([k for _,k in both])
    print(f"  -- seen by BOTH observers (different cores, same instant):"); report("intersection",vv[kk==1],vv[kk==2])
    for name,(x,cx),ky,cy in (("0->1",(ea,ca),kb,cb),("1->0",(eb,cb),ka,ca)):
        for kind,lab in ((1,'long'),(2,'missing')):
            sel=(x['kind']==kind)&inside(x['v'].astype(np.int64),cy)
            on,_=at(x['v'][sel].astype(np.int64), 0 if kind==1 else -1)
            seen=np.array([(int(a),kind) in ky for a in x['v'][sel]],bool)
            print(f"    agreement {name} {lab}: on-boundary events confirmed {seen[on].mean():.5f} of {int(on.sum())}; off-boundary events confirmed {(seen[~on].mean() if (~on).any() else float('nan')):.5f} of {int((~on).sum())}")
