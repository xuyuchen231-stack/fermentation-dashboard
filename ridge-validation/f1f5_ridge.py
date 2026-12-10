import sys, json, time, itertools, argparse
from pathlib import Path
from functools import lru_cache
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root/'sensitivity_resume/corpus_work/three_hour'))
import train_kphaffii as mech

out = root.parent/'outputs/f1f5_ridge'
out.mkdir(exist_ok=True)
data = mech.measured_batches()
predict = mech.library()
ids = tuple(sorted(data))
assert len(ids) == 5

@lru_cache(None)
def baseline(train, test, model='balance_monod', loss='soft_l1'):
    assert test not in train
    theta, _, status = mech.fit_balance(predict,data,train,model,loss=loss,max_nfev=200)
    assert status > 0, (train,test,model,loss,status)
    batch=data[test]
    pred=predict(batch,theta)[1:]
    elapsed=batch['elapsed'][1:]
    features=np.column_stack([elapsed,pred,batch['V'][1:],batch['added'][1:]])
    truth=mech.data(batch)[1:]
    return pred,features,truth

def comparison(train,test,alpha,model,loss):
    parts=[baseline(tuple(k for k in train if k!=b),b,model,loss) for b in train]
    x=np.concatenate([v[1] for v in parts])
    y=np.concatenate([v[2]-v[0] for v in parts])
    weights=np.concatenate([np.full(len(v[0]),1/len(v[0])) for v in parts])
    fit=make_pipeline(StandardScaler(),Ridge(alpha=alpha))
    fit.fit(x,y,standardscaler__sample_weight=weights,ridge__sample_weight=weights)
    raw,features,truth=baseline(train,test,model,loss)
    return raw,np.maximum(raw+fit.predict(features),0),truth

def run(grid,model,loss):
    predictions=[]
    for test in ids:
        train=tuple(b for b in ids if b!=test)
        def inner(alpha):
            errors=[]
            for v in train:
                _,corrected,truth=comparison(tuple(b for b in train if b!=v),v,alpha,model,loss)
                errors.append(np.mean(abs(corrected-truth),axis=0)/mech.SCALE)
            return np.mean(errors)
        alpha=min(grid,key=inner)
        raw,corrected,truth=comparison(train,test,alpha,model,loss)
        t=data[test]['elapsed'][1:]
        rising=np.diff(data[test]['M'])>0
        for i,h in enumerate(t):
            predictions.append([test,h,alpha,rising[i],*truth[i],*raw[i],*corrected[i]])
    columns=['batch','time_h','alpha','methanol_rising','dcw','methanol','dcw_base','methanol_base','dcw_ridge','methanol_ridge']
    frame=pd.DataFrame(predictions,columns=columns)
    assert np.isfinite(frame.select_dtypes('number')).all().all()
    return frame

def scores(frame):
    rows=[]
    for batch,v in frame.groupby('batch'):
        for segment,g,targets in [('all',v,['dcw','methanol']),('rising',v[v.methanol_rising],['methanol'])]:
            for target in targets:
                rows.append(dict(batch=batch,segment=segment,target=target,n=len(g),
                    base=np.mean(abs(g[target]-g[target+'_base'])),
                    ridge=np.mean(abs(g[target]-g[target+'_ridge']))))
    return pd.DataFrame(rows)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--hours',type=float,default=0)
    args=parser.parse_args()
    main=run(tuple(np.logspace(-2,3,11)),'balance_monod','soft_l1')
    main.to_csv(out/'predictions.csv',index=False)
    scores(main).to_csv(out/'batch_mae.csv',index=False)
    print(scores(main).to_string(index=False),flush=True)
    if args.hours:
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
        deadline=time.monotonic()+args.hours*3600
        # Prespecified primary stays frozen. The wall-clock sweep tests sensitivity
        # to ridge grid range and spacing, using inner validation in every fold.
        rng=np.random.default_rng(2945)
        path=out/'overnight_sensitivity.jsonl'
        with path.open('a',encoding='utf8',buffering=1) as sink:
            while time.monotonic()<deadline:
                low,high=rng.uniform(-4,0),rng.uniform(1,5)
                grid=tuple(np.logspace(low,high,9))
                result=scores(run(grid,'balance_monod','soft_l1'))
                sink.write(json.dumps(dict(low=low,high=high,results=result.to_dict('records')))+'\n')
        (out/'overnight_complete.json').write_text(json.dumps(dict(hours=args.hours,status='complete')))
