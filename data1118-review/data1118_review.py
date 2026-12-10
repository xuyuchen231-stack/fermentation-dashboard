from pathlib import Path
import hashlib
import pandas as pd
import numpy as np
import openpyxl
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
r=Path('work/fermentation_handoff/Fermentation_Codex_Handoff/project')
p=next(r.rglob('20240206*.xlsx'))
w=openpyxl.load_workbook(p,read_only=True,data_only=True)
dest=Path('work/fermentation-dashboard-github/data1118-review')
dest.mkdir(exist_ok=True)
mapping=[
 ('pair1_left','0.03 HPX',None,'Offline fermentation clock absent'),
 ('pair1_right',None,None,'No online sheet'),
 ('pair2_left','0.065 HPX',None,'Offline fermentation clock absent'),
 ('pair2_right','0.065 NMX',None,'Offline fermentation and fed-batch columns imply inconsistent origins'),
 ('pair3_left','0.1 HPX',23,''),
 ('pair3_right','0.1 NMX',None,'Multiple log IDs; offline origin not independently verified'),
 ('pair4_left','0.12 HPX',17+56/60,''),
 ('pair4_right','0.12 NMX',20.18,''),
 ('pair5_left','proROL NMX',None,'ProcessTime starts near zero without independent phase anchor'),
 ('pair5_right','proROL HPX',29,''),
 ('pair6_left','CalB NMX',None,'Multiple log IDs and competing process origins'),
 ('pair6_right','CalB HPX',19.67,'26 h assay excluded: clock discrepancy 1.80 h')]
audit=[]; cache={}
offline=list(w.worksheets[0].values)
for run,sheet,anchor,reason in mapping:
 rec=dict(run=run,sheet=sheet,status='excluded' if anchor is None else 'aligned_relative',reason=reason,offline_anchor_h=anchor,workbook_sha256=hashlib.sha256(p.read_bytes()).hexdigest())
 if anchor is not None:
  pair=int(run[4]); col=0 if run.endswith('left') else 11
  block=offline[(pair-1)*11+3:(pair-1)*11+9]
  assert all(abs((a[col+1]-a[col+2])-anchor)<.0001 for a in block if not (run=='pair6_right' and a[col+2]==26))
  rows=list(w[sheet].values)
  batch=[a for a in rows if a[4]=='Batch' and isinstance(a[3],(int,float))]
  first=next(a for a in rows if a[4]=='Fed-Batch' and isinstance(a[3],(int,float)))
  inoc=batch[0][0]-pd.Timedelta(seconds=batch[0][3])
  fb=pd.Timestamp(first[0])-pd.Timedelta(seconds=first[5])
  offset=(fb-inoc).total_seconds()/3600
  assert abs(offset-anchor)<.06,(run,offset,anchor)
  sensors=pd.DataFrame([(pd.Timestamp(a[0]),*a[6:10]) for a in rows if a[4] in ('Batch','Fed-Batch','Fed-Batch OK') and isinstance(a[3],(int,float))],columns=['utc','temp','stirr','ph','po2']).dropna()
  sensors['t']=(sensors.utc-fb).dt.total_seconds()/3600
  assert sensors.t.is_monotonic_increasing and sensors.t.is_unique
  rec.update(online_anchor_h=offset,anchor_diff_minutes=60*(offset-anchor),fed_batch_utc=fb,online_rows=len(sensors))
  cache[run]=sensors
 audit.append(rec)
pd.DataFrame(audit).to_csv(dest/'alignment_audit.csv',index=False)
a=r/'analysis'
pred=pd.read_csv(a/'predictions.csv')
z=pred.query("task=='1118_dcw' and horizon_h==4 and delay_h==0.5 and method=='persistence'").copy()
assert len(z)==41 and z.group.nunique()==6
records=[]
for row in z.itertuples(index=False):
 if row.run not in cache:continue
 if row.run=='pair6_right' and (row.target_h==26 or row.latest_assay_h==26):continue
 # At least four minutes before issuance to cover phase-origin discrepancy
 # and minute aggregation; use an earlier one-hour summary.
 end=row.origin-4/60
 v=cache[row.run]
 q=v[(v.t>end-1)&(v.t<=end)]
 if len(q)<45:continue
 records.append({**row._asdict(),'sensor_rows':len(q),'latest_sensor_h':q.t.max(),**q[['temp','stirr','ph','po2']].mean().to_dict()})
d=pd.DataFrame(records)
assert len(d)>0 and (d.latest_sensor_h<d.origin).all()
assert not d.duplicated(['run','target_h']).any()
d['online_prediction']=np.nan
features=['temp','stirr','ph','po2']
for group,te in d.groupby('group'):
 tr=d[d.group!=group]
 assert not set(tr.run)&set(te.run)
 weights=1/tr.groupby('group').group.transform('size')
 m=make_pipeline(StandardScaler(),Ridge(alpha=1))
 m.fit(tr[features],tr.target-tr.prediction,standardscaler__sample_weight=weights,ridge__sample_weight=weights)
 d.loc[te.index,'online_prediction']=np.maximum(0,te.prediction+m.predict(te[features]))
assert d.online_prediction.notna().all()
d['offline_ae']=abs(d.target-d.prediction);d['online_ae']=abs(d.target-d.online_prediction)
d.to_csv(dest/'paired_predictions.csv',index=False)
q=d.groupby(['group','run']).agg(n=('target','size'),offline=('offline_ae','mean'),online=('online_ae','mean'))
g=q.groupby('group').agg(n=('n','sum'),offline=('offline','mean'),online=('online','mean'))
g.to_csv(dest/'heldout_mae.csv')
print(g.to_string());print('Overall',g.offline.mean(),g.online.mean(),len(d),d.run.nunique())
fig,ax=plt.subplots(figsize=(7,3.5),layout='constrained')
i=np.arange(len(g))
ax.bar(i-.18,g.offline,.36,label='Saved persistence',color='#52736b')
ax.bar(i+.18,g.online,.36,label='+ Online-signal ridge correction',color='#333',hatch='//')
ax.set(xticks=i,xticklabels=[f'{k} (n={n})' for k,n in zip(g.index,g.n)],ylabel='Biomass MAE (g/L)')
ax.legend();fig.savefig(dest/'heldout_mae.png',dpi=160)



old=pd.read_csv(dest.parent/'data1118/paired_predictions.csv')
te=old[old.group=='pair5'].copy()
tr=old[old.group!='pair5'].copy()
weights=1/tr.groupby('group').group.transform('size')
report=[]
def check(label,features,x=te):
 m=make_pipeline(StandardScaler(),Ridge(alpha=1))
 m.fit(tr[features],tr.target-tr.prediction,standardscaler__sample_weight=weights,ridge__sample_weight=weights)
 pp=np.maximum(0,te.prediction+m.predict(x[features]))
 report.append(dict(check=label,mae=np.mean(abs(te.target-pp))))
 return m
m=check('original',features)
assert np.isclose(report[0]['mae'],te.online_ae.mean())
check('without_pH',[f for f in features if f!='ph'])
check('without_pO2',[f for f in features if f!='po2'])
check('without_pH_or_pO2',['temp','stirr'])
for offset in [-15,-5,5,15]:
 other=te.copy()
 v=cache['pair5_right']
 for idx,row in te.iterrows():
  end=row.origin-4/60+offset/60
  other.loc[idx,features]=v.loc[(v.t>end-1)&(v.t<=end),features].mean()
 check(f'posthoc_clock_shift_{offset:+d}_min',features,other)
sc=m.named_steps['standardscaler']
effects=pd.DataFrame(sc.transform(te[features])*m.named_steps['ridge'].coef_,columns=features)
effects['target_h']=te.target_h.to_numpy()
effects.to_csv(dest/'prorol_feature_contributions.csv',index=False)
pd.DataFrame(report).to_csv(dest/'prorol_diagnostics.csv',index=False)
print(pd.DataFrame(report).to_string(index=False));print(effects.to_string(index=False))
