# reset_an.py <tag>: follow B - A and A's phase through the run.
import numpy as np,sys
exec(open('src/trains.py').read().split("def trains(")[0])
exec(open('src/bursts_an.py').read().split("def quads(")[0].replace("import numpy as np,sys",""))
a,da,t0=load(f'data/heart/{sys.argv[1]}.bin');m=da<600;a,da=a[m],da[m];q=all_quads(a,da)
isB=q[:,1]>4.75;A=q[~isB,0];B=q[isB,0]
print(f'{len(q)} patterns: {len(A)} of type A (first stall {np.median(q[~isB,1]):.1f} us), {len(B)} of type B ({np.median(q[isB,1]):.1f} us)')
rows=[]
for x in A:
    s=(x-t0)/24e6;j=np.searchsorted(B,x);c=[B[i] for i in (j-1,j) if 0<=i<len(B)];b=min(c,key=lambda v:abs(v-x))
    rows.append((s,(b-x)/24.0,((x-t0)%P)/24e3))
r=np.array(rows)
print('  second   B-A us (median of 2 s)   B-A minus 12.45 us a round    A phase ms (median of 2 s)')
for lo in np.arange(0,134,3.0):
    k=(r[:,0]>=lo)&(r[:,0]<lo+3)
    if not k.sum():print(f'  {lo:5.0f}   no A found');continue
    near=r[k][np.abs(r[k,1])<60000]
    g=np.median(near[:,1]) if len(near) else np.nan
    print(f'  {lo:5.0f}   {g:9.0f}   {g-12.45*np.median(r[k,0])/0.2004975:9.0f}   {np.median(r[k,2]):10.3f}   (A patterns {k.sum()})')
