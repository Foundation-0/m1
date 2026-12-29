# Reopened after the clean-room check: are the odd ticks shortened/stretched, or whole ticks skipped/doubled?
# Model: a free 24 MHz edge count per watch beat is 732 or 733 (mean 732+27/64 if the clocks are independent), while the counter is forced to floor(n*46875/64).
# Prediction with no free parameter: P(skip | 733 wanted)=37/64=0.578, P(double | 732 wanted)=27/64=0.422.
import numpy as np,sys
for fn in sys.argv[1:]:
    B=open(fn,'rb').read();k,t0=(int(x) for x in np.frombuffer(B,'<u8',2))
    T=np.frombuffer(B,'<u4',k,16).astype(np.int64);N=np.frombuffer(B,'u1',k,16+4*k)
    it=np.zeros(int(T[-1])+20,np.int16);it[T]=N
    i0=(t0*64)//46875+2;i1=((t0+int(T[-1]))*64)//46875-2;I=np.arange(i0,i1);bd=(I*46875)//64-t0
    carry=((27*(I-1)+27)%64)<27
    # keep periods whose neighbourhood is clean (no interrupt)
    nb=np.stack([it[bd+r] for r in (-5,-4,-3,-2,2,3,4,5)]);ok=((nb>=3)&(nb<=5)).all(0)
    s=it[bd-1];d=it[bd]
    print(fn,'clean beats %d of %d'%(ok.sum(),len(I)))
    print('  733-beats, loops in tick b-1:',dict(zip(*[x.tolist() for x in np.unique(np.minimum(s[carry&ok],12),return_counts=True)])))
    print('  732-beats, loops in tick b  :',dict(zip(*[x.tolist() for x in np.unique(np.minimum(d[~carry&ok],12),return_counts=True)])))
    skip=(s==0);dbl=(d>=6)&(d<=10)
    print('  P(skip|733)=%.4f (pred .5781)  P(double|732)=%.4f (pred .4219)'%(skip[carry&ok].mean(),dbl[~carry&ok].mean()))
    # free-running edges in this beat: 733 wanted & skip ->732, not skip ->733; 732 wanted & double ->733, else 732
    x=np.where(carry,~skip,dbl).astype(float);x[~ok]=np.nan
    # phase of the free clock against the beat: slide a comb over phi in windows of W beats
    ph=np.arange(256)/256
    for W in (64,256,1024):
        nW=len(x)//W;best=np.zeros(nW);sc=np.zeros(nW)
        for w in range(nW):
            j=np.arange(w*W,(w+1)*W);y=x[j];g=~np.isnan(y);m=((I[j][g]*27%64)[None]/64+ph[:,None])%1<27/64
            a=(m==(y[g]>0.5)[None]).mean(1);best[w]=ph[a.argmax()];sc[w]=a.max()
        z=np.exp(2j*np.pi*best);u=np.unwrap(np.angle(z))/(2*np.pi);t=(np.arange(nW)+.5)*W/32768
        sl=np.polyfit(t,u,1)[0] if nW>3 else np.nan
        rng=np.random.default_rng(1);nul=[]
        for q in range(60):
            y=rng.permutation(x[:W]);g=~np.isnan(y);m=((I[:W][g]*27%64)[None]/64+ph[:,None])%1<27/64;nul.append((m==(y[g]>0.5)[None]).mean(1).max())
        print('  W=%4d beats: agreement of best phase median %.3f (shuffled null %.3f), phase step sd %.3f cyc, slope %.2f ticks/s = %.3f ppm'%(W,np.median(sc),np.median(nul),np.diff(u).std(),sl,sl/24))
