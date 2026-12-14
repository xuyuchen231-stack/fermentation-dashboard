"""Render six monochrome dashboard panels from the published score tables."""
import pandas as pd
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
mpl.rcParams.update({'svg.fonttype':'none','svg.hashsalt':'forecast','font.family':'DejaVu Serif','font.size':10,'pdf.fonttype':42})
u=pd.read_csv('summary.csv').query('min_target==0')
a=pd.read_csv('matched.csv',keep_default_na=False).query("target=='Methanol'")
l=pd.read_csv('long.csv')
m=['Ridge','persistence','ML','0D','0D + residual']
names=['Ridge','Hold','Kernel ridge','0D','Hybrid']
with PdfPages('horizons.pdf',metadata={'CreationDate':None}) as out:
 for id,frame,title,keys,labels in [
 ('matched',a.query("excluded_from_scoring=='none'"),'Methanol   /   25 matched targets',m,names),
 ('methanol',u.query("target=='Methanol'"),'Methanol   /   all eligible targets',m,names),
 ('dcw',u.query("target=='DCW'"),'Dry cell weight   /   all eligible targets',m,names),
 ('influence',a.query('horizon_h in [1,24]').pivot(index='excluded_from_scoring',columns='horizon_h',values=['Ridge','persistence']).loc[['none','F1','F2','F3','F4','F5']],'Methanol   /   scoring sensitivity',[1,24],['1 h','24 h']),
 ('long',l.query('floor_h==336'),'Dry weight   /   24 matched targets',['trend_paired','hold_paired'],['Linear trend','Hold']),
 ('paired',l.query('floor_h==0'),'Dry weight   /   all paired targets',['trend_paired','hold_paired'],['Linear trend','Hold'])]:
    fig,ax=plt.subplots(figsize=(6.6,3.85))
    fig.subplots_adjust(left=.115,right=.96,bottom=.19,top=.76)
    influence=id=='influence'
    if influence:
        frame=frame['Ridge']-frame['persistence']
        ax.axhline(0,c='black',lw=.8)
        for j,k in enumerate(keys):
            ax.bar([i+.34*(j-.5) for i in range(6)],frame[k],width=.34,label=labels[j],color=['black','0.73'][j])
        ax.set_xticks(range(6),['None','F1','F2','F3','F4','F5'])
        ax.set(xlabel='Batch excluded from scoring',ylabel='Ridge − hold MAE (g/L)')
    else:
        h=frame.horizon_h
        for k,name,s,c in zip(keys,labels,['-o','--s','-.^',':D','-v'],['black','0.45','0.17','0.25','0.56']):
            ax.plot(h,frame[k],s,color=c,label=name,ms=5,lw=1.55,mfc='white' if k!='Ridge' else c)
        ax.set_xticks(h)
        ax.set(xlabel='Forecast horizon (h)',ylabel='MAE (g/L)',ylim=(0,None))
    ax.spines[['right','top']].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis='y',color='.88',lw=.65)
    fig.text(.115,.922,title,fontsize=13,weight='bold')
    ax.legend(loc='lower left',bbox_to_anchor=(0,1.02),borderaxespad=0,ncol=len(keys),columnspacing=1.2,handlelength=2.2,frameon=False,fontsize=9)
    fig.savefig(id+'.svg',metadata={'Date':None})
    out.savefig(fig)
    plt.close(fig)
