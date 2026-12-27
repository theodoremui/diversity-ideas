"""Render the original ArgKP pilot at 6.3 inches for two-column placement.

Style adapted from Chen Liu's figures4papers, CC BY-NC 4.0
https://github.com/ChenLiu-1996/figures4papers/tree/daa2833f03878454cb9b6ad3f9ecb68acad36ade
ImmunoStruct comparison panels, modified to show horizontal point intervals.
"""
from pathlib import Path
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import PercentFormatter
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "archive/plan/stance_reflection"
CREDIT = ("Style adapted from Chen Liu, figures4papers, "
          "https://github.com/ChenLiu-1996/figures4papers (CC BY-NC 4.0, "
          "https://creativecommons.org/licenses/by-nc/4.0/). "
          "Modified layout, point intervals and ArgKP data.")
INK, GRAY, BLUE = "#272727", "#555555", "#0F4D92"


def apply_publication_style():
    mpl.rcParams.update({
        "font.family":"sans-serif", "font.sans-serif":["Arial","Helvetica","DejaVu Sans"],
        "font.size":8.5, "axes.linewidth":0.8, "text.color":INK,
        "axes.spines.top":False, "axes.spines.right":False, "axes.spines.left":False,
        "xtick.color":GRAY, "xtick.labelsize":8, "axes.edgecolor":GRAY,
        "pdf.fonttype":42, "svg.fonttype":"none", "figure.facecolor":"white",
    })


def summarize():
    records = []
    draws = np.random.default_rng(20261227).integers(0,41,(10000,41))
    for encoder in ["MPNet","MiniLM"]:
        df = pd.read_csv(DATA/f"{encoder.lower()}.csv")
        assert df.n.sum()==5668 and not df.duplicated(["topic","side"]).any()
        assert df.groupby("topic").size().eq(2).all()
        for metric in ["opp5","topic5"]:
            cols = [f"{method}_{metric}" for method in ("raw","reflect")]
            pair = df.groupby("topic")[cols].mean().to_numpy()*100
            assert pair.shape==(41,2) and np.isfinite(pair).all()
            vals = np.column_stack((pair,pair[:,1]-pair[:,0]))
            bounds = np.percentile(vals[draws].mean(1),[2.5,97.5],axis=0)
            for label,mean,(lo,hi) in zip(["Original","Reflected","Change (pp)"],
                                           vals.mean(0),bounds.T):
                records.append([encoder,metric,label,mean,lo,hi])
    table = pd.DataFrame(records,columns=["model","metric","estimate","mean","lower","upper"])
    table.to_csv(HERE/"estimates.csv",index=False,float_format="%.5f")
    return table.set_index(["model","metric","estimate"])


def make_figure(table):
    fig = plt.figure(figsize=(6.3,2.55))
    markers = [("Original","o",GRAY),("Reflected","s",BLUE)]
    handles = [Line2D([],[],ls="",marker=m,ms=5,color=c,mfc="white" if m=="o" else c,
                      mew=1.2,label=label) for label,m,c in markers]
    fig.legend(handles=handles,ncol=2,frameon=False,loc="center",bbox_to_anchor=(.387,.784),
               handlelength=1,handletextpad=.45,columnspacing=1.6)
    fig.text(.57,.784,"Whiskers show 95% bootstrap CIs",ha="left",va="center",
             fontsize=8,color=GRAY)
    for i,(metric,title,ticks,limits) in enumerate([
        ("opp5","Opposing arguments",[10,15,20,25,30,35],(8,36)),
        ("topic5","On-topic arguments",[94,95,96,97,98],(93.8,98.2))]):
        x0 = [.129,.577][i]
        ax = fig.add_axes([x0,.218,.302,.485])
        fig.text(x0-.012,.915,"ab"[i],fontsize=12,weight="bold",va="center")
        fig.text(x0+.031,.915,title,fontsize=10,weight="bold",va="center")
        ax.set(xlim=limits,ylim=(0,4),yticks=[],xticks=ticks)
        ax.xaxis.set_major_formatter(PercentFormatter(100,decimals=0))
        ax.tick_params(length=2.5,width=.7,pad=3)
        ax.grid(axis="x",color="#E3E6E9",lw=.5)
        ax.axhline(2,color="#D4D7DA",lw=.55,xmin=-.02,xmax=1.34,clip_on=False)
        for j,model in enumerate(["MPNet","MiniLM"]):
            mid = 3-j*2
            if i==0:
                ax.text(-.09,mid,model,transform=ax.get_yaxis_transform(),
                        ha="right",va="center",fontsize=9,weight="bold")
            for k,(label,marker,color) in enumerate(markers):
                y = mid+.366*(1-2*k)
                mean,lo,hi = table.loc[(model,metric,label)]
                ax.errorbar(mean,y,xerr=[[mean-lo],[hi-mean]],color=color,fmt=marker,
                            mfc="white" if k==0 else color,markersize=5.2,
                            mew=1.1,elinewidth=1.4,capsize=2.5,zorder=4)
                ax.text(1.32,y,f"{mean:.2f}%",transform=ax.get_yaxis_transform(),
                        ha="right",va="center",color=color,weight="bold" if k else "normal")
    fig.text(.51,.035,"Share of the top five results   ·   5,668 ArgKP queries across 41 debate questions",
             ha="center",fontsize=8,color=GRAY)
    return fig


if __name__=="__main__":
    apply_publication_style()
    fig = make_figure(summarize())
    for ext,field in [("pdf","Subject"),("svg","Description"),("png","Description")]:
        fig.savefig(HERE/f"retrieval_paper.{ext}",dpi=600,metadata={field:CREDIT})
    fig.savefig(HERE/"paper_preview.png",dpi=190)
    plt.close(fig)
