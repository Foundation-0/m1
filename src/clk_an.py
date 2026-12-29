import numpy as np,sys
for fn in sys.argv[1:]:
    a=np.loadtxt(fn,dtype=np.int64);k=a[:,0];t0=a[0,1]
    for w,rate,n in ((0,32768.,'CLKM 32.768k'),(1,1e6,'CLKU us')):
        d=a[k==w];rt=(d[:,2]-d[:,1]);g=rt<np.percentile(rt,30);d=d[g];t=(d[:,1]+d[:,2])/2-t0;t/=24e6;y=(d[:,3]-d[0,3])/rate
        p=np.polyfit(t,y,1);r=y-np.polyval(p,t);se=r.std()/t.std()/np.sqrt(len(t))
        print(fn,n,'n',len(t),'offset vs 24MHz XO: %.4f ppm +- %.4f'%((p[0]-1)*1e6,se*1e6),'resid us',round(r.std()*1e6,2),'median read ticks',np.median(rt))
    w=(a[:,4]-a[0,4])/1e9;t=(a[:,1]+a[:,2])/2;t=(t-t[0])/24e6;p=np.polyfit(t,w,1);print('   wall(NTP-steered) vs XO: %.4f ppm'%((p[0]-1)*1e6))
