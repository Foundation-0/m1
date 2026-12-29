# gap_t.py <tag>...: gap between the 24 MHz and 32 kHz rates in each beat file taken during a recording.
import numpy as np,sys,glob
def gap(f):
    b=open(f,'rb').read();n0,k,m0=(int(x) for x in np.frombuffer(b,'<u8',3));C=np.frombuffer(b,np.uint8,k*13,24).reshape(k,13).astype(float)
    med=np.median(C);n=n0+np.arange(k);car=(n*46875//64-(n-1)*46875//64)==733
    near=C[:,[2,3,4,8,9,10]];ok=((near>.6*med)&(near<1.4*med)).all(1)
    x=np.where(car,C[:,5]>0,C[:,6]>1.5*med).astype(float)[ok];n=n[ok];y=x-x.mean()
    z=y*np.exp(-2j*np.pi*((27*(n%64))%64)/64);t=(n-n0)/32768.0
    def P(F):return np.concatenate([np.abs(np.exp(-2j*np.pi*F[i:i+200,None]*t[None])@z)**2 for i in range(0,len(F),200)])/(y**2).sum()
    F=np.arange(40,180,0.5);f0=F[P(F).argmax()];F=np.arange(f0-0.6,f0+0.6,0.02);p=P(F);j=p.argmax()
    return n0*46875/64,k/32768,F[j]/24.0,p[j]
if __name__=='__main__':
    for tag in sys.argv[1:]:
        rows=[gap(f) for f in sorted(glob.glob(f'data/heart/{tag}_b*.bin'))];A=np.array(rows)
        t0=int(np.frombuffer(open(f'data/heart/{tag}.bin','rb').read(32),'<u8',4)[2]);A[:,0]=(A[:,0]-t0)/24e6
        np.save(f'data/heart/{tag}_gap.npy',A)
        print(f'{tag}: {len(A)} beat files from {A[0,0]:.0f} to {A[-1,0]:.0f} s after the load recording starts; gap {A[:,2].min():.2f} to {A[:,2].max():.2f} ppm; weakest line power {A[:,3].min():.0f}')
