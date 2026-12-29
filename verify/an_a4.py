import numpy as np
W,NW=8192,512
for f in ('a2.bin','a2b.bin'):
    b=open(f,'rb').read(); st=np.frombuffer(b,np.uint64,NW).astype(np.int64); C=np.frombuffer(b,np.uint32,W*NW,8*NW).reshape(NW,W).astype(float)
    med=np.median(C); T=(st[:,None]+np.arange(W))[:,64:-2].ravel(); c=C[:,64:-2].ravel()
    ev=(c>1.8*med)&(c<2.2*med); a=(T[ev]-T[0]).astype(float)
    per=np.arange(600,900,0.0002); R=np.zeros(len(per))
    for i in range(0,len(per),2000):
        R[i:i+2000]=abs(np.exp(2j*np.pi*a[None,:]/per[i:i+2000,None]).sum(1))/len(a)
    print(f,'events',ev.sum(),'blind period in 600-900: %.4f R=%.3f; expected %.4f'%(per[R.argmax()],R.max(),46875/64))
    n=np.arange(T[0]*64//46875+2,T[-1]*64//46875-2)
    idx=np.searchsorted(T,n*46875//64); ok=(T[np.clip(idx,1,len(T)-1)]==n*46875//64); n,idx=n[ok],idx[ok]
    for s in (0,1,7,23,32,40):
        car=((n+s)*46875//64-(n+s-1)*46875//64)==733
        print(f'   phase shift {s:2d}: skip@-1 carry {np.mean(c[idx-1][car]==0):.3f} nocarry {np.mean(c[idx-1][~car]==0):.3f} | double@0 carry {np.mean(c[idx][car]>1.8*med):.3f} nocarry {np.mean(c[idx][~car]>1.8*med):.3f}')
