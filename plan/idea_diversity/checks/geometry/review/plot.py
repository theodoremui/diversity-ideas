from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
d=Path(__file__).parent
rows=[]
for s in (d/'verify.txt').read_text().splitlines():
    if '20-topic' in s: take=' full ' in s
    if s.split()[0] in ['raw','ref'] and take: rows.append(np.fromstring(s.split('[')[1].split(']')[0],sep=' ')[:2])
for s in (d/'transport.txt').read_text().splitlines():
    if s.split()[0] in ['raw','ref']:rows.append(np.fromstring(s.split('[')[1].split(']')[0],sep=' ')[2:4])
rows=np.array(rows).reshape(6,2,2)
ink='#162c3e';teal='#007a79';rust='#b14417'
plt.rcParams.update({'font.size':10,'text.color':ink,'axes.labelcolor':ink,'xtick.color':ink,'ytick.color':ink,'pdf.fonttype':42})
fig,axs=plt.subplots(1,2,figsize=(10,5.35),sharey=True)
fig.subplots_adjust(left=.255,right=.98,bottom=.225,top=.71,wspace=.14)
fig.text(.025,.927,'The same loss of balance can be easier to detect in one direction',weight='bold',size=15)
fig.text(.025,.866,'Each debate starts with two arguments per side. One argument is replaced, creating a 3–1 split.',size=11)
names=['ArgKP   ·   MiniLM','ArgKP   ·   MPNet','PERSPECTRUM   ·   MiniLM','PERSPECTRUM   ·   MPNet','Additional claims   ·   MiniLM','Additional claims   ·   MPNet']
ys=[6,5,3.6,2.6,1.2,.2]
for k,ax in enumerate(axs):
    ax.set_title(['Mean cosine distance','Balanced reference pair'][k],weight='bold',fontsize=12,pad=10)
    ax.spines[:].set_visible(False)
    ax.set_xlim(17,98);ax.set_ylim(-.4,6.6)
    ax.set_xticks([20,35,50,65,80,95],labels=['20%','35%','50%','65%','80%','95%'])
    ax.set_yticks(ys,labels=names)
    ax.tick_params(length=0,pad=6)
    ax.axvline(50,c='#8b97a3',ls='--',lw=1)
    for y in [4.3,1.9]:ax.axhline(y,c='#e3e9ed',lw=.9)
    for y,(a,b) in zip(ys,rows[:,k]):
        ax.plot([a,b],[y,y],lw=2,color='#a4b0ba',zorder=1)
        for j,(x,c,m) in enumerate([(a,teal,'o'),(b,rust,'D')]):
            right=(a>b) ^ bool(j)
            ax.plot(x,y,m,c=c,ms=7,markeredgecolor='white',mew=.7)
            ax.text(x+(1.9 if right else -1.9),y,f'{x:.1f}',ha='left' if right else 'right',va='center',color=c,fontsize=9.5)
fig.legend([Line2D([],[],marker=m,color=c,ls='') for m,c in [('o',teal),('D',rust)]],['Support becomes the majority','Opposition becomes the majority'],frameon=False,ncol=2,loc='upper left',bbox_to_anchor=(.01,.847))
fig.text(.025,.101,'Share of 5,000 simulated collections where the score correctly fell, averaging over 20 debates per collection.',size=10)
fig.text(.025,.045,'Dashed line = chance. Simulations reuse 29 ArgKP, 30 PERSPECTRUM test and 47 additional PERSPECTRUM questions.',size=9,color='#475c6b')
for ext in ['png','pdf']:fig.savefig(d/f'balance.{ext}',dpi=200)
