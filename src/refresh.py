# periodic stalls after excising the RTC glitch. A line counts only if it appears at the same period in BOTH runs and not in the no-memory control.
import numpy as np,sys
sys.path.insert(0,'src');from dram_an import load
P=24e6/32768
def spec(fn,lo,hi):
    b=open(fn,'rb').read();n=int.from_bytes(b[:8],'little');T,L,C=load(fn);T=T.astype(np.int64);med=np.median(L);ph=(T%P)
    e=(L>=med+2)&(L<60);h,_=np.histogram(ph[e],bins=733,range=(0,P));s=h.argmax()/733*P
    keep=np.abs((ph-s+P/2)%P-P/2)>6
    e=(L>=med+lo)&(L<=med+hi)&keep;N=1<<24;x=np.bincount(T[e&(T<N)],minlength=N).astype(np.float32);y=np.bincount(T[keep&(T<N)],minlength=N).astype(np.float32);x-=y*x.sum()/y.sum()
    p=np.abs(np.fft.rfft(x))**2;p[:N//(24*200)]=0          # periods < 200 us
    k=2001;loc=np.convolve(p,np.ones(k)/k,'same')+1e-9;return p/loc,e.sum(),e.mean(),N
for lo,hi in ((2,3),(2,30),(4,30)):
    A=spec('data/dram2_b.bin',lo,hi);B=spec('data/dram2_c.bin',lo,hi);C=spec('data/tick_long.bin',lo,hi);N=A[3]
    m=np.minimum(A[0],B[0]);o=[]
    for i in np.argsort(-m)[:4000]:
        if all(abs(i-j)>30 for j in o):o.append(i)
        if len(o)>=8:break
    print(f'stall +{lo}..{hi} ticks: rate {A[2]*100:.3f}% / {B[2]*100:.3f}% (no-memory control {C[2]*100:.3f}%)');print('   lines in both runs: period us (powA,powB | control):',[(round(N/i/24,4),round(float(A[0][i]),1),round(float(B[0][i]),1),round(float(C[0][i]),1)) for i in o],' chance level for min of both ~%.1f'%(np.log(N/2)/2))
