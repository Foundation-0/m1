# which thermometer sits on which core? least squares of single-thread rises on core occupancy, p1 and p2 separately (from notes/heatplace.txt)
import numpy as np,re
K='Tp08 Tp0S Tp00 Tp04 Tp0C Tp0G Tp0K Tp0O Tp0W Tp0a'.split();D={}
for l in open('notes/heatplace.txt'):
    m=re.match(r'(p[12]) (fp1|amx1)\s+\S+ / \S+\s+(.*?)\s+cpus (.*)',l)
    if m:D.setdefault(m[1],[]).append((m[2],[float(v) for v in m[3].split()],[float(v) for v in m[4].split()]))
D['both']=D['p1']+D['p2']
for t,r in D.items():
    Y=np.array([x[1] for x in r])[:,2:6];X=np.array([x[2] for x in r])[:,2:6];a=np.array([[x[0]=='amx1'] for x in r],float);A=np.hstack([X,a]);w,_,rk,_=np.linalg.lstsq(A,Y,rcond=None);print(t,'blocks',len(r),'rank',rk)
    for i in range(4):print('  core',i+2,' '.join('%s %5.1f'%z for z in zip(K[2:6],w[i])),' hottest:',K[2:6][w[i].argmax()],'| for this sensor the top core is',2+w[:4,i].argmax())
