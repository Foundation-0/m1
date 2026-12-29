# saw4.py <tag>...: drift of the pulse read directly inside each stretch between pushes (no slide estimate used).
import numpy as np,sys
P0=125.08443*24.0;us=125.08443
def load(tag):
    B=open(f'data/heart/{tag}.bin','rb').read();k=int(np.frombuffer(B,'<u8',1)[0]);t0=int(np.frombuffer(B,'<u8',4)[2])
    return np.frombuffer(B,'<u8',k,32).astype(np.int64),t0
def direct(E,t0,G,L=10.0,margin=0.03,nom=-13.2):
    te=(E-t0)/24e6;x=((E-t0)%P0)/24.0;T0=4812000*(24e6/24e6);out=[]
    for a in np.arange(0,te[-1]-0.8*L,L):
        m=(te>=a)&(te<a+L)
        if m.sum()<3000:continue
        t=te[m];e=E[m];y=(x[m]-nom*t)%us                  # nom ppm = us per s
        # push grid from the template fit of saw2.py (step where E/T0 - u0 is a whole number)
        row=G[np.argmin(np.abs(G[:,0]-t.mean()))];u0=row[3];T=1603*P0
        c=np.floor(e/T-u0).astype(np.int64);f=e/T-u0-c;c-=c.min()
        ok=(f>margin)&(f<1-margin);num=den=0.0;n=0
        for q in np.unique(c[ok]):
            i=np.where((c==q)&ok)[0]
            if len(i)<100:continue
            h=np.bincount((y[i]/us*250).astype(int)%250,minlength=250);cen=(sum(np.roll(h,o) for o in range(-2,3)).argmax()+0.5)*us/250
            d=(y[i]-cen+us/2)%us-us/2
            for _ in range(2):
                k=np.abs(d)<2.5;A=np.c_[t[i][k]-t[i][k].mean(),np.ones(k.sum())];co=np.linalg.lstsq(A,d[k],rcond=None)[0]
                d2=d-(co[0]*(t[i]-t[i][k].mean())+co[1]);k=np.abs(d2)<2.0
            tt=t[i][k]-t[i][k].mean();num+=(tt*(d[k]-d[k].mean())).sum();den+=(tt*tt).sum();n+=1
        res=nom+num/den
        out.append((t.mean(),res,n,T/24000))
    return np.array(out)
if __name__=='__main__':
    for tag in sys.argv[1:]:
        E,t0=load(tag);o=direct(E,t0,np.load(f'data/heart/{tag}_saw.npy'));np.save(f'data/heart/{tag}_direct.npy',o);s=o[:,1]
        print(f'{tag}: {len(o)} windows, drift between pushes {np.median(s):+.3f} ppm  [{s.min():+.2f},{s.max():+.2f}]  sd {s.std():.3f};  as a period: {us*(1+np.median(s)*1e-6):.6f} us')
