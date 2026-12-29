# timer_chain.py                  : the round as a 200 ms wait plus work, on the third and fourth checks' recordings (notes/timer_chain.txt)
# timer_chain.py score <prefix>   : score a fresh recording made with verify4/rec.c against T1 to T5 of notes/chain_prereg.txt
# timer_chain.py pair <chain1> <chain2> : score T6 from the quiet run and the run under graphics load
# Needs verify3/data and verify4/data from the round5 and round7 releases. Times in us.
import numpy as np,sys,lzma
from pathlib import Path
US=24.0;P=125.0826;ROUND=200504.0
W=200013.23                         # end of B's last tooth -> restart of the pulse one round later. Fitted on s1 only, then frozen
SHAPE=np.array([[0,119.9,239.9,359.9],[0,120.4,241.0,361.7]])
rng=np.random.default_rng(3)
wrap=lambda v:(np.asarray(v)+P/2)%P-P/2
def load3(n):
    z=np.load(f'verify3/data/{n}.npz');k=z['kind']==0;return np.cumsum(z['delta'].astype(np.int64))[k]/US,z['d'][k]/US
def load4(p,k=0):
    f=Path(f'{p}.t{k}.ev');b=f.read_bytes() if f.exists() else lzma.decompress(Path(f'{f}.xz').read_bytes())
    r=np.frombuffer(b,'<u8');d=(r&np.uint64(0xffffff)).astype(np.int64);return ((r>>np.uint64(24)).astype(np.int64)-d)/US,d/US
def bursts(t,d,tol=2.5):
    # four held loads at the known spacing, the last one shorter. Returns tooth starts, tooth lengths, is-train-A
    m=(d>=1.25)&(d<=20);S,D=t[m],d[m];out=[];last=-1e9
    for i in range(len(S)):
        if S[i]<last+360 or not 3<D[i]<7:continue
        best=None
        for b in SHAPE:
            j=np.searchsorted(S,S[i]+b[1:]);idx=[i]
            for q,x in zip(j,S[i]+b[1:]):
                a=min((a for a in(q-1,q) if a<len(S)),key=lambda a:abs(S[a]-x))
                if abs(S[a]-x)>tol:break
                idx.append(a)
            if len(idx)==4 and D[idx[3]]<0.8*D[idx[:3]].mean():
                e=np.abs(S[idx]-S[i]-b).sum()
                if best is None or e<best[0]:best=(e,idx)
        if best:out.append(best[1]);last=S[i]
    o=np.array(out,int).reshape(-1,4);return S[o],D[o],D[o][:,:3].mean(1)<4.8
def phase(v,nb=1000,w=1.5):
    # position of the pulse by its sharpest 1.5 us window, not by a mean (a mean is dragged about by unrelated slow loads)
    h=np.bincount((v/P*nb).astype(int)%nb,minlength=nb).astype(float);kn=int(round(w/P*nb))
    c=np.real(np.fft.ifft(np.fft.fft(h)*np.conj(np.fft.fft(np.ones(kn),nb))));i=c.argmax();p=(i+kn/2)/nb*P;r=wrap(v-p);return p+np.median(r[abs(r)<w]),c[i]/len(v)
cut=lambda s,a,b:s[slice(*np.searchsorted(s,[a,b]))]
def schedule(x,isA):
    # every burst, with rounds the finder missed filled in, so that no window runs across an unseen one
    out=[]
    for m in(isA,~isA):
        y=x[m]
        if len(y)>1:k=np.r_[0,np.cumsum(np.rint(np.diff(y)/ROUND))];out.append(np.interp(np.arange(k[-1]+1),k,y))
    return np.sort(np.concatenate(out))
def after(ss,sch,a):
    nx=cut(sch,a+600,1e18);hi=min(100e3,(nx[0] if len(nx) else a+6e4)-a-1200);w=cut(ss,a+500,a+hi)-a if hi>5000 else []
    return phase(w) if len(w)>=15 else (np.nan,0)
def rounds(x):
    g=np.diff(x);ok=abs(g-ROUND)<200;med=np.median(g[ok]);return g,ok,med,ok&(abs(g-med)<2)
def parts(ss,S,D,isA):
    r={}
    for nm,m in(('A',isA),('B',~isA)):
        s,L=S[m],D[m];x=s[:,0];g,ok,med,core=rounds(x)
        early=np.array([q[0]-a for a in x for q in [cut(ss,a-135,a-129.5)] if len(q)==1]);e=np.median(early) if len(early)>5 else np.nan
        r[nm]=dict(period=g[core].mean(),work=(s[:,3]+L[:,3]-x)[:-1][core].mean()-e,wait=(x[1:]-s[:-1,3]-L[:-1,3])[core].mean()+e,early=e,n=int(ok.sum()),late=int((ok&(g-med>2)).sum()),ahead=int((ok&(g-med<-2)).sum()))
    return r
def spike(ss,x,at):
    f=lambda sh:sum(len(cut(ss,a+at-.5+sh,a+at+.5+sh)) for a in x)/len(x);return f(0),f(50000.)
def forecast(ss,S,D,isA,gate=.4):
    sch=schedule(S[:,0],isA);s,L=S[~isA],D[~isA];ph=[after(ss,sch,a) for a in s[:,0]];p=np.array([q+a if f>=gate else np.nan for (q,f),a in zip(ph,s[:,0])]);end=s[:,3]+L[:,3]
    adj=abs(np.diff(s[:,0])-ROUND)<200;ok=adj&np.isfinite(p[1:])&np.isfinite(p[:-1]);e=wrap(p[1:]-end[:-1]-W)[ok];mv=wrap(p[1:]-p[:-1])[ok];base=wrap(mv-np.median(mv));sh=wrap(p[1:][ok]-rng.permutation(end[:-1][ok])-W)
    return dict(n=int(ok.sum()),of=int(adj.sum()),hit=np.mean(abs(e)<.5),base=np.mean(abs(base)<.5),shuf=np.mean(abs(sh)<.5),e=e,mv=mv,b=base)
def big(f,k):
    m=abs(f['b'])>=k;return f"{m.sum()} jumps of {k} us or more beyond the usual move ({(f['b'][m]>0).sum()} later), forecast within 1.5 us: {(abs(f['e'][m])<1.5).sum()}"
short=lambda t,d:t[(d>=7/US)&(d<1.25)]
say=lambda k,ok,msg:print(f"{k} {'PASS' if ok else 'FAIL'}  {msg}")
def score(p):
    t,d=load4(p);ss=short(t,d);S,D,isA=bursts(t,d);r=parts(ss,S,D,isA);f=forecast(ss,S,D,isA,0);sp,sham=spike(ss,S[~isA,0],-132.7);m=abs(f['b'])>=3;n3=int(m.sum());x3=int((abs(f['e'][m])<1.5).sum());a,b=r['A'],r['B'];tot=a['n']+b['n']
    say('T1',200003.4<a['wait']<200004.0 and 200012.9<b['wait']<200013.5,f"wait A {a['wait']:.2f}, B {b['wait']:.2f};  work A {a['work']:.2f}, B {b['work']:.2f};  period A {a['period']:.2f}, B {b['period']:.2f}")
    if f['n']<100:print(f"T2 CANNOT JUDGE  only {f['n']} rounds readable")
    else:say('T2',f['hit']>=.95 and f['hit']-f['base']>=.10 and f['shuf']<.10,f"forecast within 0.5 us {f['hit']:.3f}, same-move guess {f['base']:.3f}, shuffled {f['shuf']:.3f}, {f['n']} of {f['of']} rounds readable")
    if n3<10:print(f'T3 CANNOT JUDGE  only {n3} jumps of 3 us or more')
    else:say('T3',x3>=.9*n3,f'{x3} of {n3} jumps of 3 us or more forecast within 1.5 us')
    say('T4',sp>=5*sham and sp>.1,f'early stall {sp:.2f} per burst, 50 ms later {sham:.3f}')
    say('T5',a['ahead']+b['ahead']<=.005*tot and a['late']+b['late']>=5*max(1,a['ahead']+b['ahead']),f"{a['late']+b['late']} rounds late, {a['ahead']+b['ahead']} ahead, of {tot}")
def pair(p1,p2):
    # T6, train B only. Period = work + wait, so this asks which of the two took up the change in the period
    r=[]
    for p in(p1,p2):t,d=load4(p);r.append(parts(short(t,d),*bursts(t,d))['B'])
    dp,dw,dt=(r[1][k]-r[0][k] for k in('period','work','wait'));n=min(q['n'] for q in r);msg=f"B's period changed by {dp:+.2f} us, work by {dw:+.2f}, wait by {dt:+.2f};  {r[0]['n']} and {r[1]['n']} rounds"
    if n<100 or not np.isfinite([dp,dw,dt]).all():print(f'T6 CANNOT JUDGE  too few rounds. {msg}')
    elif abs(dp)<.5:print(f'T6 CANNOT JUDGE  the period changed by under 0.5 us. {msg}')
    else:say('T6',abs(dw)>=2*abs(dt),msg)
def main():
    R=[(f'3.{n}',load3(n)) for n in('s1','s2_ui','s3_dram')]+[(f'4.{n}',load4(f'verify4/data/{n}')) for n in('pilot','s1','s2','s4')]
    print('1. THE ROUND IN TWO PARTS. work = early stall to end of last tooth; wait = from there to the next early stall');keep={'A':[],'B':[]};X={}
    for n,(t,d) in R:
        ss=short(t,d);S,D,isA=bursts(t,d);X[n]=(ss,S,D,isA);r=parts(ss,S,D,isA)
        for k in 'AB':
            v=r[k];keep[k].append((v['period'],v['work'],v['wait']));print(f"  {n:9s}{k}  period {v['period']:.2f} = work {v['work']:.2f} + wait {v['wait']:.2f};  early stall at {v['early']:+.2f};  of {v['n']} rounds {v['late']} late by over 2 us, {v['ahead']} ahead")
    for k in 'AB':
        q=np.array(keep[k]);s=np.ptp(q,axis=0);print(f"  {k} spread over recordings: period {s[0]:.2f}, work {s[1]:.2f}, wait {s[2]:.2f};  work takes {np.polyfit(q[:,0],q[:,1],1)[0]*100:.0f}% of a change in period")
    print('2. THE EARLY STALL. Short stalls per burst in a 1 us slot, against the same slot 50 ms later')
    for n in('3.s1','3.s2_ui','3.s3_dram','4.s1'):
        ss,S,D,isA=X[n];print(f'  {n:9s}'+'  '.join(f'{k} at {at}: {a:.2f} against {b:.3f}' for k,m,at in(('A',isA,-131.6),('B',~isA,-132.7),('B',~isA,-112.6)) for a,b in[spike(ss,S[m,0],at)]))
    print('3. WHICH EVENT THE PULSE FOLLOWS AFTERWARDS. Scatter of (pulse - event), bursts with a clear pulse')
    for n in('3.s1','3.s2_ui','3.s3_dram','4.s1','4.s2'):
        ss,S,D,isA=X[n];sch=schedule(S[:,0],isA)
        for k,m in(('A',isA),('B',~isA)):
            q=[]
            for s in S[m]:
                p,f=after(ss,sch,s[0]);e=cut(ss,s[0]-135,s[0]-129.5)
                if f>=.4 and len(e)==1:q.append([wrap(s[0]+p-c) for c in(e[0],s[0],s[3])])
            if len(q)<50:continue
            q=np.array(q);md=np.median(q,0);r=abs(q-md);sd=1.4826*np.median(r,0);far=np.mean(r[:,2 if k=='A' else 0]>2);print(f'  {n:9s}{k} n={len(q):3d}  early stall {md[0]:+.2f} +/- {sd[0]:.3f}   first tooth {md[1]:+.2f} +/- {sd[1]:.3f}   last tooth {md[2]:+.2f} +/- {sd[2]:.3f}   off by over 2 us from the best one: {far*100:.0f}%')
    print('4. DOES THE OLD PULSE STOP AT THE EARLY STALL? Stalls per period on the old beat, by time before or after the first tooth')
    for n in('3.s1','3.s2_ui'):
        ss,S,D,isA=X[n];x=S[:,0];o=np.argsort(x);x,a_=x[o],isA[o];e=np.arange(-757.7,600,125.0826)
        for k in 'AB':
            H=0;c=0
            for i in range(1,len(x)-1):
                if a_[i]!=(k=='A') or min(x[i]-x[i-1],x[i+1]-x[i])<6200:continue
                w=cut(ss,max(x[i]-60000,x[i-1]+1200),x[i]-200)-x[i];z=cut(ss,x[i]+500,min(x[i]+60000,x[i+1]-1200))-x[i]
                if min(len(w),len(z))<12:continue
                (p,f),(q,g)=phase(w),phase(z)
                if min(f,g)<.4 or abs(wrap(p-q))<8:continue
                u=cut(ss,x[i]-760,x[i]+620)-x[i];H=H+np.histogram(u[abs(wrap(u-p))<2.5],e)[0];c+=1
            print(f'  {n:9s}{k} n={c}  '+'  '.join(f'[{a:.0f},{b:.0f}] {h/c:.2f}' for a,b,h in zip(e,e[1:],H)))
    print(f'5. FORECAST ONE ROUND AHEAD, train B: pulse = end of last tooth + {W} us. Constant from 3.s1')
    for n in('3.s1','3.s2_ui','3.s3_dram','4.s1','4.s2'):
        f=forecast(*X[n]);g=forecast(*X[n],gate=0);print(f"  {n:10s}within 0.5 us {f['hit']*100:.1f}%; same move every round {f['base']*100:.1f}%; shuffled {f['shuf']*100:.1f}%  ({f['n']} of {f['of']} rounds with a clear pulse; over all {g['n']}, clear or not, {g['hit']*100:.1f}%)");print(f"            all rounds: {big(g,3)}\n            all rounds: {big(g,6)}")
    print('6. DOES THE PULSE EVER MOVE AWAY FROM A BURST? 30 ms slices with no burst in them, one against the next')
    for n in('3.s1','3.s2_ui','3.s3_dram'):
        ss,S,D,isA=X[n];x=np.sort(S[:,0]);c=0;mv=[]
        for a,b in zip(x,x[1:]):
            if not 150e3<b-a<201e3:continue
            ph=[phase(w) if len(w)>15 else(np.nan,0) for i in range(6) for w in[cut(ss,a+1000+30e3*i,min(a+1000+30e3*(i+1),b-500))-a]]
            s=wrap(np.diff([p if f>.45 else np.nan for p,f in ph]));s=s[np.isfinite(s)];c+=len(s);mv+=list(s[abs(s)>1])
        print(f'  {n:9s}{c} comparisons, {len(mv)} moves over 1 us {np.round(mv,1)}')
    print('7. AFTER A RESTART: from the end of A to the early stall of B, first pair seen in each stretch of loading')
    ss=short(*load4('verify4/data/s3'));S,D,isA=bursts(*load4('verify4/data/s3'));o=np.argsort(S[:,0]);S,D,isA=S[o],D[o],isA[o];c=0;q=[]
    for s in Path('verify4/data/s3_schedule.txt').read_text().strip().split(','):
        L=float(s[1:])*1e6
        if s[0]=='r':
            w=(S[:,0]>c)&(S[:,0]<c+L);A,EA,B=S[w&isA,0],(S+D)[w&isA,3],S[w&~isA,0];pr=[(b-132.7-e) for a,e in zip(A,EA) for b in B if 0<b-a<5000]
            if pr:q.append(pr[0])
        c+=L
    print('  sorted, us: '+' '.join(f'{v:.1f}' for v in np.sort(q)))
    print('8. HELD LOADS THAT ARE NOT IN A BURST, per second, same moment on two cores')
    for n in('pilot','s1'):
        t,d=load4(f'verify4/data/{n}');tc,dc=load4(f'verify4/data/{n}',1);_,S,D,_=X[f'4.{n}'];T=t[-1]/1e6;print(f'  4.{n:6s} memory loop {((d>=1.25).sum()-S.size)/T:.0f}, cache loop {(dc>=1.25).sum()/T:.0f};  of 3 us or more: {((d>=3).sum()-(D>=3).sum())/T:.0f} and {(dc>=3).sum()/T:.0f}')
if __name__=='__main__':
    a=sys.argv[1:]
    if not a:main()
    elif len(a)==2 and a[0]=='score':score(a[1])
    elif len(a)==3 and a[0]=='pair':pair(*a[1:])
    else:sys.exit('usage: timer_chain.py  |  timer_chain.py score <prefix>  |  timer_chain.py pair <chain1> <chain2>')
