import numpy as np,sys
for fn in sys.argv[1:]:
    b=open(fn,'rb').read();k,t0=(int(x) for x in np.frombuffer(b,'<u8',2));T=np.frombuffer(b,'<u4',k,16).astype(np.int64);Q=np.frombuffer(b,'<u4',k,16+4*k).astype(np.int64)
    A=T+t0;ph=((A*64)%46875)/64
    dT=np.diff(T);dQ=np.diff(Q);p=ph[:-1]
    g=(dT<8)&(dQ>=0)&(dQ<60)
    rate=dQ[g].sum()/dT[g].sum()
    j=g&(dT>=2)&(p>=728)&(p<732); r=g&(dT>=2)&((p<727)|(p>=733.1)); n1=g&(dT==1);n0=g&(dT==0)
    print(fn,'sw-clock rate per tick %.3f'%rate)
    for nm,m in (('dT=0',n0),('dT=1',n1),('dT>=2 at RTC phase',j),('dT>=2 elsewhere (true stalls)',r)):
        if m.sum(): print('   %-32s n=%7d  mean dT %.3f  mean software-clock progress %.2f +- %.2f  (if real time passed we would see %.2f)'%(nm,m.sum(),dT[m].mean(),dQ[m].mean(),dQ[m].std()/np.sqrt(m.sum()),dT[m].mean()*rate))
    # window test: software-clock progress across a 20-tick window containing the RTC phase vs not
    cyc=np.floor((A*64)/46875).astype(np.int64)
    def win(lo,hi):
        a=np.searchsorted(A*64-cyc[0]*46875,(np.arange(1,int(cyc[-1]-cyc[0])-1))*46875+lo*64);z=np.searchsorted(A*64-cyc[0]*46875,(np.arange(1,int(cyc[-1]-cyc[0])-1))*46875+hi*64)
        q=Q[z]-Q[a];d=(A[z]-A[a]);ok=(np.abs(d-(hi-lo))<3);x=q[ok]/d[ok]*(hi-lo);x=x[np.abs(x-np.median(x))<6*1.4826*np.median(np.abs(x-np.median(x)))+1];return x.mean(),x.std()/np.sqrt(len(x)),len(x)
    for lo,hi in ((100,120),(300,320),(500,520),(680,700),(720,740)): print('   window ticks %d-%d: software progress %.3f +- %.3f (n=%d)'%((lo,hi)+win(lo,hi)))
