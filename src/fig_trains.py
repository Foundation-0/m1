# fig_trains.py: the two stall trains. Left: the four stalls of each. Right: every long load of the recording, folded at train A's period.
import numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
exec(open('src/trains.py').read().split("def report(")[0])
z=np.load('verify3/data/s1.npz');h=z['h'];t=np.int64(h[4])+np.cumsum(z['delta'].astype(np.int64));d=z['d'].astype(int);m=(z['kind']==0)&(d>=36)&(d<600);t,d=t[m],d[m]
T=trains(all_quads(t,d),0.06)[:2];T.sort(key=lambda tr:np.median([v[1] for v in tr]))
fig,ax=plt.subplots(1,2,figsize=(11,4.6),gridspec_kw={'width_ratios':[1,1.5]})
BLUE,ORANGE='#2a78d6','#eb6834'
for tr,col,name in zip(T,(BLUE,ORANGE),('train A','train B')):
    rel=[];ln=[]
    for s,_ in tr:
        i,j=np.searchsorted(t,[s-24*20,s+24*420]);rel+=list((t[i:j]-s)/24.0);ln+=list(d[i:j]/24.0)
    ax[0].plot(rel[::3],ln[::3],'.',ms=2,color=col,label=name)
ax[0].set_xlim(-20,420);ax[0].set_ylim(1,7);ax[0].set_xlabel('time after the first stall (µs)');ax[0].set_ylabel('how long the load was held (µs)');ax[0].set_title('One train: four stalls, 120 µs apart',fontsize=10);ax[0].legend(frameon=False,markerscale=4)
x0=T[0][0][0];P_A=200.4975*24000
ph=(((t-x0)/P_A+0.3)%1-0.3)*200.4975;sec=(t-t[0])/24e6
k=(ph>-5)&(ph<20)
ax[1].plot(ph[k],sec[k],'.',ms=0.6,color='#3d3d3a',alpha=0.5)
ax[1].set_xlim(-5,20);ax[1].set_ylim(180,0);ax[1].set_xlabel("time within train A's round (ms)");ax[1].set_ylabel('seconds into the recording');ax[1].set_title('Over three minutes train B slides away from train A',fontsize=10)
ax[1].annotate('A',(0,170),xytext=(-2.5,170),color=BLUE,fontweight='bold');ax[1].annotate('B',(12,170),xytext=(13,170),color=ORANGE,fontweight='bold')
for a in ax:
    for sp_ in ('top','right'):a.spines[sp_].set_visible(False)
plt.tight_layout();plt.savefig('fig/stall_trains.png',dpi=150);print('wrote fig/stall_trains.png')
