import numpy as np,sys
P=24e6/32768
for fn in sys.argv[1:]:
    b=open(fn,'rb').read();k,t0=np.frombuffer(b,'<u8',2);k=int(k);t0=int(t0);T=np.frombuffer(b,'<u4',k,16).astype(np.int64);N=np.frombuffer(b,'u1',k,16+4*k).astype(float);J=np.frombuffer(b,'u1',k,16+5*k).astype(int)
    print(fn,'jumps hist',{i:int(n) for i,n in enumerate(np.bincount(J)) if n and i<12},'mean iters/tick',round(N.sum()/J.sum(),4))
    A=(T+t0)  # absolute counter value
    ph=np.floor((A*64%46875)/64).astype(int)              # phase inside the exact 732.421875-tick cycle, absolute counter origin
    ok=J<8; m2=np.bincount(ph[ok],weights=(J[ok]>=2),minlength=733);cyc=(T[-1]-T[0])/P
    top=np.argsort(-m2)[:8];print('  cycles',int(cyc),'multi-tick jumps per cycle at best phases',[(int(i),round(m2[i]/cyc,3)) for i in sorted(top)],'| elsewhere mean',round(np.delete(m2,top).mean()/cyc,5))
    f=np.arange(1,40);z=np.array([abs(np.exp(-2j*np.pi*T[(J>=2)&ok]*q/P).sum())**2/((J>=2)&ok).sum() for q in f]);print('  harmonics power 1..8',z[:8].round(0).tolist())
    ex=(J[ok]-1);sz=np.bincount(ph[ok],weights=ex,minlength=733)/cyc;print('  mean extra ticks per cycle at spike %.3f'%sz[top].sum())
