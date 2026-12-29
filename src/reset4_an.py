# reset4_an.py <tag> d<N> c<N> ...: B - A at the start of each memory stretch of a bursts2 schedule, and what it would be with no restart.
import numpy as np,sys
exec(open('src/reset3_an.py').read().split("s,g,t_p=pairs('reset3')")[0])
s,g,_=pairs(sys.argv[1]);at=0.0;prev=None;pause=0.0
for ph in sys.argv[2:]:
    kind,N=ph[0],float(ph[1:])
    if kind=='d':
        co,n,tot=fit(s,g,at,at+N);start=np.polyval(co,at)
        line=f'stretch from {at:6.2f} s after a pause of {pause*1000:5.0f} ms: B - A at start {start:+5.2f} ms, at end {np.polyval(co,at+N):+5.2f} ms  ({n} of {tot} pairs)'
        if prev is not None:line+=f';  with no restart it would start at {np.polyval(prev,at):+5.2f}'
        print(line);prev=co;pause=0.0
    else:pause+=N
    at+=N
