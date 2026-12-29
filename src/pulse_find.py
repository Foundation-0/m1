# pulse_find.py <tag>...: no model. For each 4 s window, which steady slide makes the sharpest pulse, and how strong is it?
import numpy as np,sys
P0=125.08443*24.0;us=125.08443
for tag in sys.argv[1:]:
    B=open(f'data/heart/{tag}.bin','rb').read();k=int(np.frombuffer(B,'<u8',1)[0]);t0=int(np.frombuffer(B,'<u8',4)[2])
    E=np.frombuffer(B,'<u8',k,32).astype(np.int64);te=(E-t0)/24e6;x=((E-t0)%P0)/24.0;out=[]
    for a in np.arange(0,te[-1]-3,4.0):
        m=(te>=a)&(te<a+4);t=te[m];y=x[m];best=(0,0,0)
        for s in np.arange(-30,15.01,0.25):
            h=np.bincount((((y-s*t)%us)*2).astype(int),minlength=251)[:250];sm=h+np.roll(h,1)+np.roll(h,-1)+np.roll(h,2);bg=np.median(sm)
            z=(sm.max()-bg)/np.sqrt(bg+1)
            if z>best[0]:best=(z,s,(sm.max()-bg)/len(y))
        out.append((a,best[1],best[0],best[2],m.sum()/4))
    o=np.array(out)
    print(f'{tag}: slow loads/s median {np.median(o[:,4]):.0f}; share in the pulse median {np.median(o[:,3])*100:.0f}%; strength median {np.median(o[:,2]):.0f}')
    print('   t:slide(strength) '+' '.join(f'{a:.0f}:{s:+.1f}({z:.0f})' for a,s,z,_,_ in o[::2]))
