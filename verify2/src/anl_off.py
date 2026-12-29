import numpy as np
exec(open('src/anl_scan.py').read().split("for p in")[0])
for p in ["data/scan_pp","data/scan_pe"]:
    (ea,ca),(eb,cb)=load(p,0),load(p,1)
    ka={(int(v),int(k)) for v,k in zip(ea['v'],ea['kind'])}; kb={(int(v),int(k)) for v,k in zip(eb['v'],eb['kind'])}
    for v,k in sorted(ka&kb):
        n=(v*64+23437)//46875; d=v-B(n)
        if not ((k==1 and d==0) or (k==2 and d==-1)):
            print(p,'kind',k,'v',v,'n',n,'dist to nearest boundary',d,'len ending there',B(n)-B(n-1),'len next',B(n+1)-B(n))
    # skips in 732-beats seen by both: what happens at the previous and next boundary
    both=sorted(ka&kb); s=set(both)
    c={}
    for v,k in both:
        if k==2:
            n=(v*64+46874)//46875
            if B(n)-1==v and B(n)-B(n-1)==732:
                key=('prev_missing' if (B(n-1)-1,2) in s else 'prev_long' if (B(n-1),1) in s else 'prev_none', 'next_missing' if (B(n+1)-1,2) in s else 'next_long' if (B(n+1),1) in s else 'next_none')
                c[key]=c.get(key,0)+1
    print(p,'neighbours of skips in 732-beats:',c)
