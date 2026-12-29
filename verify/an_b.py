import numpy as np,sys
def run(f,thr_ns=170,excl=True):
    b=open(f,'rb').read(); m=int(np.frombuffer(b,np.uint64,1)[0])
    T=np.frombuffer(b,np.uint64,m,8).astype(np.int64); D=np.frombuffer(b,np.uint32,m,8+8*m).astype(np.int64)
    med=np.median(D); meanD=D.mean()
    if excl:
        r=(T*64)%46875/64.0; P=46875/64   # ticks since last boundary
        keep=(r>3)&(r<P-12)
    else: keep=np.ones(m,bool)
    keep&=D<2400   # drop preemptions >100us
    T,D=T[keep],D[keep]
    slow=(D-med)*1000/24>=thr_ns; p=slow.mean()
    print(f'{f} excl={excl} thr={thr_ns}: n={m} kept={len(D)} median={med*1000/24:.0f}ns mean={meanD*1000/24:.0f}ns slow={slow.sum()} ({p:.4%})')
    if slow.sum()<200: print('  too few slow events'); 
    us=(T-T[0])//24; L=1<<int(np.ceil(np.log2(us[-1]+1)))
    x=np.bincount(us,weights=slow-p,minlength=L)
    X=np.fft.rfft(x,4*L); P_=np.abs(X)**2/np.sum((slow-p)**2)
    f_=np.arange(len(X))/(4*L*1e-6)
    sel=np.flatnonzero((f_>=1000)&(f_<=50000))
    o=sel[np.argsort(P_[sel])[::-1]]
    shown=[]
    for i in o:
        if all(abs(f_[i]-f_[j])>20 for j in shown): shown.append(i)
        if len(shown)==6: break
    print('  blind top peaks (period us, power/null-mean):',[(round(1e6/f_[i],3),round(float(P_[i]),1)) for i in shown])
    # fold at best
    per=1e6/f_[o[0]]; t=(T-T[0])/24.0
    fine=per*(1+np.linspace(-2e-5,2e-5,81))
    ts=t[slow]; R=[abs(np.exp(2j*np.pi*ts/q).sum()) for q in fine]; q=fine[int(np.argmax(R))]
    ph=((t%q)/q*50).astype(int); frac=np.bincount(ph,weights=slow,minlength=50)/np.bincount(ph,minlength=50)
    print(f'  refined period {q:.4f}us; slow fraction by phase (50 bins): min {frac.min():.4%} max {frac.max():.4%} mean {p:.4%}; bins>2x mean {int((frac>2*p).sum())}')
for f in ('b_big.bin','b_small.bin'):
    run(f); 
run('b_big.bin',excl=False); run('b_big.bin',thr_ns=100); run('b_big.bin',thr_ns=300)
run('b_small.bin',thr_ns=40)
