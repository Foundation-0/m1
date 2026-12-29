# exact test: is the glitch set {i : counter's 27/64 fractional accumulator carries on RTC tick i}? absolute counter origin, integers only
import numpy as np,sys
from fractions import Fraction
assert_ok=(Fraction(24_000_000,32768)==732+Fraction(27,64)); print('24e6/32768 == 732+27/64 :',assert_ok)
b=lambda i:(i*46875)//64
for fn in sys.argv[1:]:
    B=open(fn,'rb').read();k,t0=(int(x) for x in np.frombuffer(B,'<u8',2));T=np.frombuffer(B,'<u4',k,16).astype(np.int64);N=np.frombuffer(B,'u1',k,16+4*k).astype(int);J=np.frombuffer(B,'u1',k,16+5*k).astype(int);A=T+t0
    ph64=(A*64)%46875; m=(J>=2)&(J<8)&(ph64>=728*64)&(ph64<int(732.5*64)); idx=((A[m]*64)//46875)%64
    h=np.bincount(idx,minlength=64); n=(int(T[-1])//46875); hit=set(np.flatnonzero(h>0.25*n).tolist())
    match=[c for c in range(64) if {i for i in range(64) if (27*i+c)%64<27}==hit]
    gap=(min(h[i] for i in hit)/n, max(h[i] for i in range(64) if i not in hit)/n)
    print(fn,'glitching steps:',len(hit),'of 64; min P(inside)=%.3f max P(outside)=%.3f; accumulator phases c that reproduce the set exactly:'%gap,match)
    # shape: mean loop iterations spent on each tick value around the RTC boundary, carry vs no-carry periods
    i0=(t0*64)//46875+2;i1=((t0+int(T[-1]))*64)//46875-2;it=np.zeros(int(T[-1])+10,int);it[T]=N
    I=np.arange(i0,i1);bd=(I*46875)//64-t0; carry=np.isin((I-1)%64,list(hit))
    for nm,s in (('carry',carry),('no-carry',~carry)):
        rel=np.arange(-6,7);prof=[it[bd[s]+r] for r in rel];print('   %-9s'%nm,'tick offset:iters',' '.join('%+d:%.2f'%(r,x[x<40].mean()) for r,x in zip(rel,prof)),' sum',round(sum(x[x<40].mean() for x in prof),2))
