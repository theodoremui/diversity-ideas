"""Run with .venv/bin/python figures/stance_reflection/plot_retrieval.py."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import pandas as pd
import numpy as np

OUT = Path(__file__).resolve().parent
DATA = OUT.parents[1] / "archive/plan/stance_reflection"
plt.rcParams.update({"font.family":"DejaVu Sans","pdf.fonttype":42,"font.size":11})
navy, teal, blue, grey, muted = "#162D44","#00796E","#C2D7E9","#E5E6E8","#43596B"
fig = plt.figure(figsize=(12,5.9), facecolor="white")
ax = fig.add_axes([.225,.245,.635,.488])
fig.text(.035,.913,"More opposing arguments, almost no change in topic relevance",
         weight="bold",fontsize=18,color=navy)
fig.text(.035,.848,"Composition of the top five search results   ·   ArgKP   ·   5,668 queries across 41 debate questions",
         fontsize=12,color=muted)
colors = [teal,blue,grey]
labels = ["Same topic, opposite side","Same topic, same side","Different topic"]
fig.legend([Patch(color=c) for c in colors],labels,loc="center left",bbox_to_anchor=(.025,.778),
           frameon=False,ncol=3,handlelength=1.1,handleheight=1,labelcolor=navy)
fig.text(.92,.748,"On topic",ha="center",color=navy,weight="bold")
for i,model in enumerate(["MPNet","MiniLM"]):
    d = pd.read_csv(DATA/(model.lower()+".csv"))
    assert d.n.sum()==5668 and d.groupby("topic").side.nunique().eq(2).all()
    t = 100*d.groupby("topic").mean(numeric_only=True)
    assert len(t)==41
    for key in ["opp5","topic5"]:
        change = (t["reflect_"+key]-t["raw_"+key]).values
        ci = np.quantile(np.random.default_rng(20261227).choice(change,(10000,len(t))).mean(1),[.025,.975])
        print(model,key,change.mean(),ci)
    for j,(method,name) in enumerate([("raw","Original"),("reflect","Reflected")]):
        y=3.65-2.23*i-.86*j
        opp,rel = t[method+"_opp5"].mean(),t[method+"_topic5"].mean()
        print(model,method,opp,rel)
        left = 0
        for k,width in enumerate([opp,rel-opp,100-rel]):
            ax.barh(y,width,left=left,height=.68,color=colors[k],edgecolor="white",linewidth=1)
            if k<2:
                ax.text(left+width/2,y,f"{width:.2f}%",ha="center",va="center",
                        color="white" if k==0 else navy,weight="bold" if k==0 else "normal")
            left+=width
        ax.text(-1.8,y,name,ha="right",va="center",color=muted)
        ax.text(109.45,y,f"{rel:.2f}%",ha="center",va="center",color=navy,weight="bold")
    ax.text(-30,3.22-2.23*i,model,va="center",color=navy,weight="bold",fontsize=12)
ax.axhline(2.105,xmin=-.30,xmax=1.15,clip_on=False,color="#DDE4E9",lw=1)
ax.set(xlim=(0,100),ylim=(-.05,4.27),yticks=[])
ax.set_xticks(range(0,101,20),[f"{v}%" for v in range(0,101,20)])
ax.tick_params(axis="x",colors=muted,length=3,labelsize=10)
ax.spines[:].set_visible(False)
fig.text(.035,.105,"Only the indexed documents were reflected. Queries stayed fixed. All document-to-document cosine similarities were preserved.",
         color=navy,fontsize=10)
fig.text(.035,.052,"Each side and debate question receives equal weight. Opposite sides are defined by existing stance labels.",color=muted,fontsize=10)
for ext in ("png","pdf","svg"):
    fig.savefig(OUT/f"retrieval.{ext}",dpi=200)
fig.savefig(OUT/"preview.png",dpi=95)
