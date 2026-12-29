# Does the 125.084 us memory pause hit some addresses and not others? Address bits 7..13 are inside one 16 KB page, so they are physical bits.
# dram2 layout: n, T u32[n], latency u8[n], core u8[n], A u32[n] with A=(page<<7)|line128
import numpy as np,sys
P=125.08443*24
for fn in sys.argv[1:]:
    B=open(fn,'rb').read();n=int(np.frombuffer(B,'<u8',1)[0]);T=np.frombuffer(B,'<u4',n,8).astype(np.int64);L=np.frombuffer(B,'u1',n,8+4*n).astype(int);C=np.frombuffer(B,'u1',n,8+5*n);A=np.frombuffer(B,'<u4',n,8+6*n)
    med=np.median(L);slow=(L>=med+4)&(L<60);t=T-L;q=t%P;h,_=np.histogram(q[slow],bins=250,range=(0,P));s=(h.argmax()+.5)/250*P
    d=(q-s+P/2)%P-P/2;inw=np.abs(d)<2.0*24;out=np.abs(d)>8*24
    base=slow[out].mean();excess=slow[inw].mean()-base
    print(f'{fn}: n={n} median {med*1000/24:.0f} ns; slow fraction in pulse window {slow[inw].mean():.4%} vs outside {base:.4%}; cores used {sorted(set(C.tolist()))}')
    rng=np.random.default_rng(0)
    print('  address bit : excess slow fraction (bit=0 | bit=1), z of difference')
    for b in range(7):
        bit=(A>>b)&1;v=[];se=[]
        for k in (0,1):
            a=slow[inw&(bit==k)];o=slow[out&(bit==k)];v.append(a.mean()-o.mean());se.append(np.sqrt(a.mean()*(1-a.mean())/len(a)+o.mean()*(1-o.mean())/len(o)))
        print(f'   phys bit {b+7:2d} : {v[0]:.4%} | {v[1]:.4%}   z={(v[0]-v[1])/np.hypot(*se):+.1f}')
    # finer: all 128 line positions, chi-square of pulse-window hits
    ln=(A&127).astype(int);hit=np.bincount(ln[inw&slow],minlength=128);tot=np.bincount(ln[inw],minlength=128);hit,tot=hit[tot>0],tot[tot>0];p=hit.sum()/tot.sum();chi=(((hit-tot*p)**2)/(tot*p*(1-p))).sum()
    print(f'  over {len(tot)} line positions: chi2={chi:.0f} on {len(tot)-1} dof (sd about 16); max line rate {np.max(hit/tot):.3%} vs mean {p:.3%}')
    # does the pulse centre move with address bits (staggered units)?
    for b in range(7):
        bit=(A>>b)&1;c=[]
        for k in (0,1):
            m=slow&(np.abs(d)<4*24)&(bit==k);c.append(d[m].mean()/24)
        print(f'   bit {b+7:2d} pulse centre us: {c[0]:+.3f} | {c[1]:+.3f}',end='')
    print()
