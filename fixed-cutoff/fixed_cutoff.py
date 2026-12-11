from pathlib import Path
import sys,json
import numpy as np,pandas as pd
from scipy.optimize import least_squares
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
w=Path(__file__).resolve().parent
sys.path.insert(0,str(w/'sensitivity_resume/corpus_work/three_hour'))
import train_kphaffii as m
data=m.measured_batches()
sim=m.library()
cut=24.; delay=.5; threshold=5.
dest=w/'fermentation-dashboard-github/fixed-cutoff'
dest.mkdir(exist_ok=True)

def inputs(b):
    t=np.array(b['elapsed'])
    j=int(np.flatnonzero(t<=cut-delay)[-1])
    assert j>0
    a=t[j]; dt=t[j]-t[j-1]
    future=a+np.arange(193)*.25
    future=np.unique(np.r_[future,cut,np.arange(cut,cut+48.01,.25)])
    feed=max(0,(b['added'][j]-b['added'][j-1])/dt)
    draw=max(0,b['withdrawn'][j]/dt)
    growth=(b['V'][j]-b['V'][j-1])/dt
    state=dict(elapsed=future,V=b['V'][j]+growth*(future-a),added=feed*(future-a),
               withdrawn=np.r_[0,draw*np.diff(future)],X=[b['X'][j]],M=[b['M'][j]])
    assert np.all(state['V']>0)
    return j,state,feed,growth

def forecast(b,theta,correct):
    j,state,_,_=inputs(b)
    q,y=theta[:2]
    if correct:
        # Concentration-dependent uptake correction: nonnegative inhibition.
        pred=sim(state,[q,y,theta[2]])
    else:
        pred=sim(state,[q,y])
    return state['elapsed'],pred

def scored(b):
    t=b['elapsed']
    idx=np.flatnonzero((t>cut)&(t<=cut+48))
    return idx,t[idx],m.data(b)[idx]

def fit(train,correct):
    def objective(theta):
        errors=[]
        for b in train:
            _,t,y=scored(b)
            grid,p=forecast(b,theta,correct)
            pred=np.column_stack([np.interp(t,grid,p[:,i]) for i in range(2)])
            errors.extend(((pred-y)/m.SCALE/np.sqrt(len(t))).ravel())
        return errors
    start,lo,hi=m.MODELS['balance_inhibition' if correct else 'balance_monod']
    f=least_squares(objective,start,bounds=(lo,hi),loss='soft_l1',max_nfev=200)
    assert f.success,f.message
    return f.x,f.nfev

rows=[]; trajectories={}; folds=[]
for held,b in sorted(data.items()):
    train=[v for k,v in data.items() if k!=held]
    idx,t,truth=scored(b)
    j,state,feed,growth=inputs(b)
    # Perturb all post-cutoff inputs and ensure frozen inputs do not change.
    copy={**b,**{k:np.copy(b[k]) for k in ['X','M','V','added','withdrawn']}}
    for k in ['X','M','V','added','withdrawn']:copy[k][j+1:]+=999
    assert all(np.array_equal(state[k],inputs(copy)[1][k]) for k in state)
    models={'last':(state['elapsed'],np.tile([b['X'][j],b['M'][j]],(len(state['elapsed']),1)))}
    for label,correct in [('balance',False),('rate',True)]:
        theta,n=fit(train,correct)
        folds.append(dict(batch=held,train='|'.join(sorted(set(data)-{held})),model=label,uptake=theta[0],yield_x=theta[1],inhibition=theta[2] if correct else 0,nfev=n,last_assay_h=b['elapsed'][j],feed_rate=feed,volume_rate=growth))
        models[label]=forecast(b,theta,correct)
    trajectories[held]=models
    for label,(grid,p) in models.items():
        pred=np.column_stack([np.interp(t,grid,p[:,i]) for i in range(2)])
        for k,i in enumerate(idx):
            rows.append(dict(batch=held,model=label,cutoff_h=cut,last_assay_h=b['elapsed'][j],target_h=t[k],dcw=truth[k,0],methanol=truth[k,1],dcw_pred=pred[k,0],methanol_pred=pred[k,1],rising=bool(b['M'][i]>b['M'][i-1]),above_5=bool(truth[k,1]>=threshold),pred_above_5=bool(pred[k,1]>=threshold)))
d=pd.DataFrame(rows)
assert not d.duplicated(['batch','model','target_h']).any()
assert d.groupby(['batch','target_h']).model.nunique().eq(3).all()
d.to_csv(dest/'predictions.csv',index=False);pd.DataFrame(folds).to_csv(dest/'folds.csv',index=False)
d['methanol_ae']=abs(d.methanol-d.methanol_pred);d['dcw_ae']=abs(d.dcw-d.dcw_pred)
res=[]
for subset,frame in [('all',d),('rising',d[d.rising]),('above_5',d[d.above_5])]:
    for (model,batch),g in frame.groupby(['model','batch']):
        res.append(dict(subset=subset,model=model,batch=batch,n=len(g),dcw_mae=g.dcw_ae.mean(),methanol_mae=g.methanol_ae.mean(),above_5_hits=int((g.above_5&g.pred_above_5).sum()),above_5_false=int((~g.above_5&g.pred_above_5).sum())))
q=pd.DataFrame(res);q.to_csv(dest/'batch_scores.csv',index=False)
summary=q.groupby(['subset','model']).agg(batches=('batch','size'),points=('n','sum'),dcw_mae=('dcw_mae','mean'),methanol_mae=('methanol_mae','mean'),hits=('above_5_hits','sum'),false=('above_5_false','sum'))
summary.to_csv(dest/'summary.csv')
print(summary.to_string())
fig,axes=plt.subplots(2,2,figsize=(10,6),layout='constrained')
for col,batch in enumerate(['F2','F5']):
    b=data[batch]
    for i,(field,name) in enumerate([('X','Dry biomass'),('M','Residual methanol')]):
        ax=axes[i,col]
        t=b['elapsed']
        j=inputs(b)[0]
        ax.scatter(t[:j+1],b[field][:j+1],color='black',s=20,label='Observed at issue')
        ax.scatter(t[j+1:],b[field][j+1:],facecolors='white',edgecolors='black',s=25,label='Held-out assay')
        ax.axvline(cut,color='grey',ls=':',label='24 h cutoff')
        for (label,(grid,p)),ls,clr in zip(trajectories[batch].items(),['--','-','-.'],['#777','#276453','#752950']):
            mask=(grid>=cut)&(grid<=t[-1])
            ax.plot(grid[mask],p[mask,i],ls=ls,color=clr,label={'last':'Last assay','balance':'Mass balance','rate':'Rate correction'}[label])
        ax.set(title=f'{batch} | {name}',xlabel='Fed-batch time (h)',ylabel='g/L')
axes[0,0].legend(fontsize=7,ncol=2)
fig.savefig(dest/'cutoff.png',dpi=170)
