# which of the 64 RTC ticks inside each exact 46875-count super-cycle produce a jump? (absolute counter origin)
import numpy as np,sys
for fn in sys.argv[1:]:
    b=open(fn,'rb').read();k,t0=(int(x) for x in np.frombuffer(b,'<u8',2));T=np.frombuffer(b,'<u4',k,16).astype(np.int64);J=np.frombuffer(b,'u1',k,16+5*k).astype(int)
    A=T+t0;ph=(A*64%46875)/64;m=(J>=2)&(J<8)&(ph>=728)&(ph<732.5);idx=(A[m]*64//46875)%64;h=np.bincount(idx,minlength=64);n=(T[-1]-T[0])/46875
    print(fn,'P(jump) by RTC tick index mod 64:',' '.join('%.2f'%(x/n) for x in h))
    fr=(np.arange(1,65)*46875%4096)/4096.  # fractional position of the boundary in 24 MHz ticks
