# If a free-running fast clock is being forced into step with the watch-rate beat, then "edges per beat" x_n (0 = 732, 1 = 733)
# is a hard-edged periodic function of phase n*27/64 + f*t, so x has one sharp line at 13824 Hz + f. f/24 = mismatch in ppm.
# Same-crystal clocks would give f = 0 exactly. Null: same x values in shuffled order. Search is blind over +-1000 Hz (+-42 ppm).
import numpy as np,sys
def beats(fn):
    B=open(fn,'rb').read();k,t0=(int(x) for x in np.frombuffer(B,'<u8',2));T=np.frombuffer(B,'<u4',k,16).astype(np.int64);N=np.frombuffer(B,'u1',k,16+4*k)
    it=np.zeros(int(T[-1])+20,np.int16);it[T]=N;i0=(t0*64)//46875+2;i1=((t0+int(T[-1]))*64)//46875-2;I=np.arange(i0,i1);bd=(I*46875)//64-t0
    carry=((27*(I-1)+27)%64)<27;nb=np.stack([it[bd+r] for r in (-5,-4,-3,-2,2,3,4,5)]);ok=((nb>=3)&(nb<=5)).all(0)
    return I,np.where(carry,it[bd-1]!=0,(it[bd]>=6)).astype(float),ok
def spec(I,y,F):
    n=(I-I[0]);base=y*np.exp(-2j*np.pi*((27*(I%64))%64)/64);L=1<<20;z=np.zeros(L,complex);z[n]=base;S=np.fft.fft(z);fr=np.fft.fftfreq(L,1/32768);m=np.abs(fr)<=F;o=np.argsort(fr[m]);return fr[m][o],(np.abs(S[m])**2)[o]
for fn in sys.argv[1:]:
    I,x,ok=beats(fn);y=np.where(ok,x-x[ok].mean(),0);v=(y**2).sum();fr,P=spec(I,y,1000);P/=v;f=fr[P.argmax()]
    rng=np.random.default_rng(0);nul=[]
    for q in range(20):
        yy=y.copy();yy[ok]=rng.permutation(y[ok]);nul.append((spec(I,yy,1000)[1]/v).max())
    n=I-I[0];h=len(n)//2;hf=[]
    for s in (slice(0,h),slice(h,None)):
        a,b=spec(I[s],y[s],1000);hf.append(a[b.argmax()])
    ph=((27*(I%64)%64)/64+f*n/32768)%1;prof=np.array([x[ok&(ph>=j/16)&(ph<(j+1)/16)].mean() for j in range(16)])
    amp=np.sqrt(P.max()/ok.sum());ideal=np.sin(np.pi*27/64)/np.pi/np.sqrt(27/64*37/64)
    print(fn,'line at f=%+.2f Hz = %+.3f ppm, power %.0f (null max %.1f, power at f=0: %.1f), halves %+.2f %+.2f, coherence %.2f of ideal'%(f,f/24,P.max(),max(nul),P[np.abs(fr).argmin()],*hf,amp/ideal))
    print('   P(733 edges) by phase:',' '.join('%.2f'%p for p in prof))
    c=np.cumsum(np.where(ok,x-27/64,0));print('   direct count: surplus edges %.0f over %.3f s = %+.2f ppm'%(c[-1],ok.sum()/32768,c[-1]/(ok.sum()/32768)/24))
