"""Run after run.py and checks.py."""
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import numpy as np,pandas as pd
mpl.rcParams.update({'font.family':'DejaVu Serif','font.size':10,'svg.fonttype':'none','svg.hashsalt':'multi','pdf.fonttype':42})
s=pd.read_csv('summary.csv')
a=s.query('stride==1 and lag_h==0 and period_min==1 and guard_min==0')
b=pd.read_csv('robust.csv').query('clock=="nominal_h" and lead==1 and folds==5 and target=="Methanol"')
rows=[]
def chart(id,d,title,labels,xlabel,caption):
 fig,ax=plt.subplots(figsize=(6.6,3.95))
 fig.subplots_adjust(left=.12,right=.97,top=.765,bottom=.21)
 x=np.arange(len(d))
 for i,(col,label) in enumerate(zip(d.columns,labels)):
  w=.78/len(labels)
  ax.bar(x+w*(i-(len(labels)-1)/2),d[col],width=w*.91,label=label,color=['.12','.57','white'][i],edgecolor='.12',lw=.75,hatch='///' if i==2 else '')
  for tick,y in d[col].items():rows.append([id,tick,label,y])
 ax.set_xticks(x,d.index)
 ax.set(xlabel=xlabel,ylabel='Batch MAE (g/L)' if id=='batch' else 'Mean MAE (g/L)')
 ax.set_axisbelow(True);ax.grid(axis='y',color='.87',lw=.7)
 ax.spines[['right','top']].set_visible(False)
 ax.legend(ncol=3,frameon=False,loc='lower left',bbox_to_anchor=(0,1),borderaxespad=0,fontsize=9)
 fig.text(.12,.922,title,weight='bold',fontsize=12)
 fig.text(.12,.029,caption,fontsize=8.5)
 fig.savefig(id+'.svg',metadata={'Date':None});pdf.savefig(fig);plt.close(fig)
with PdfPages('multirate.pdf',metadata={'CreationDate':None}) as pdf:
 chart('batch',b.pivot(index='held',columns='model',values='mae')[['Ridge','Fusion','Clip']],'Residual methanol   /   1 h ahead',['Ridge','Six channels','Six channels, clipped'],'Held-out batch','40 targets. Clipping uses training-fold statistics only.')
 z=a.query('target=="Methanol" and folds==4').pivot(index='lead_min',columns='model',values='mae')[['Ridge','mV']]
 z.index=z.index//60
 chart('probe',z,'Probe voltage   /   methanol',['Ridge','Ridge + voltage'],'Forecast horizon (h)','F2–F5 only. Targets per horizon: 33, 33, 30 and 21. Voltage is an input.')
 z=s.query('stride==1 and lag_h==0 and lead_min==60 and guard_min==0 and folds==5 and target=="Methanol"').pivot(index='period_min',columns='model',values='mae')[['Ridge','Fusion']]
 chart('frequency',z,'Sensor sampling   /   methanol at 1 h',['Ridge','Six channels'],'Online sampling interval (min)','Five held-out batches. Each view uses the same 40 targets.')
 z=s.query('period_min==1 and lag_h==0 and lead_min==60 and guard_min==0 and folds==5 and model=="Ridge"').pivot(index='stride',columns='target',values='mae')[['Methanol','DCW']]
 z.index=['All','Every second','Every third']
 chart('sparse',z,'Offline history   /   1 h ahead',['Methanol','Dry cell weight'],'Assays retained as inputs','Only prior assays are masked. All 40 scoring targets are retained.')
 z=a.query('lead_min==1 and folds==5').pivot(index='target',columns='model',values='mae')[['0D','0D+Ridge','0D+Fusion']]
 chart('state',z,'State estimates   /   1 min before sampling',['0D','0D + ridge','0D + six-channel correction'],'Measured target','Only the 40 assay times are scored. Intermediate estimates have no labels.')
pd.DataFrame(rows,columns=['figure','category','model','mae_g_L']).to_csv('figures.csv',index=False)
