"""Development-only experiments. Never access holdout targets or overwrite the deployed model."""
import json
import time
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.ensemble import ExtraTreesRegressor, HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.model_selection import TimeSeriesSplit, cross_val_score
from .data_understanding import ROOT, TARGET, save_json
from .feature_engineering import features
from .model_training import pipeline
from .model_evaluation import metrics


def investigate():
    meta=json.loads((ROOT/'models/model_metadata.json').read_text())
    # Read dates first; skip holdout rows before parsing any predictor or target values.
    path=ROOT/'data/processed/cleaned_anonymized.csv'
    dates=pd.read_csv(path,usecols=['order_date'],parse_dates=['order_date'])
    keep=(dates.order_date < pd.Timestamp(meta['split']['test_start'])).to_numpy()
    dev=pd.read_csv(path,skiprows=lambda row: row > 0 and not keep[row-1],parse_dates=['order_date'])
    dev=dev.dropna(subset=[TARGET,'order_date']).sort_values('order_date')
    tr=dev.loc[dev.order_date < pd.Timestamp(meta['split']['validation_start'])]
    va=dev.loc[dev.order_date >= pd.Timestamp(meta['split']['validation_start'])]
    x,y=features(tr),tr[TARGET]; xv,yv=features(va),va[TARGET]
    candidates={
        'HistGradientBoosting regularized':HistGradientBoostingRegressor(max_iter=160,max_leaf_nodes=15,min_samples_leaf=100,l2_regularization=20,learning_rate=.08,early_stopping=False,random_state=42),
        'HistGradientBoosting flexible':HistGradientBoostingRegressor(max_iter=200,max_leaf_nodes=31,min_samples_leaf=80,l2_regularization=30,learning_rate=.06,early_stopping=False,random_state=42),
        'Extra Trees regularized':ExtraTreesRegressor(n_estimators=70,max_depth=18,min_samples_leaf=40,max_features=.9,n_jobs=-1,random_state=42),
        'Ridge regularized':Ridge(alpha=100)
    }
    rows=[]; fits={}
    for name,model in candidates.items():
        print('Fitting',name,flush=True); start=time.monotonic(); p=pipeline(model); p.fit(x,y)
        scores=metrics(yv,p.predict(xv)); rows.append({'model':name,**scores,'training_seconds':time.monotonic()-start,'parameters':str(model.get_params())}); fits[name]=p
        print(name,scores,flush=True)
    result=pd.DataFrame(rows).sort_values('RMSE'); result.to_csv(ROOT/'outputs/metrics/model_investigation.csv',index=False)
    # CV is confined to the original training interval; preprocessing refits in each fold.
    winner=result.iloc[0]['model']; days=tr.order_date.unique(); folds=[]
    for a,b in TimeSeriesSplit(n_splits=3).split(days):
        folds.append((np.flatnonzero(tr.order_date.isin(days[a])),np.flatnonzero(tr.order_date.isin(days[b]))))
    cv=-cross_val_score(clone(fits[winner]),x,y,cv=folds,scoring='neg_root_mean_squared_error',n_jobs=1)
    original=pd.read_csv(ROOT/'outputs/metrics/validation.csv'); old=original.loc[original.model==meta['selected_model']].iloc[0]
    save_json(ROOT/'outputs/metrics/model_investigation.json',{'scope':'Development validation only; historical holdout not reevaluated. Deployed pipeline and prior test results preserved.',
        'training_rows':len(tr),'validation_rows':len(va),'best_candidate':winner,'best_validation_metrics':{k:float(result.iloc[0][k]) for k in ['MAE','MSE','RMSE','R2']},
        'candidate_cv_RMSE_mean':float(cv.mean()),'candidate_cv_RMSE_std':float(cv.std()),'candidate_cv_RMSE_folds':cv.tolist(),
        'deployed_validation_RMSE':float(old.RMSE),'validation_RMSE_change':float(result.iloc[0].RMSE-old.RMSE),'deployed_model_changed':False,
        'decision':'Retain the existing deployed pipeline. Candidate results are development evidence only; a fresh future holdout is required before claiming improved generalization.',
        'leakage_controls':['Same original chronological boundaries.','Only existing approved pre-pricing predictors.','No target repair, filtering on target magnitude, or target-derived features.','Imputation, encoding and scaling fitted on training rows / within each CV fold.','No candidate fitted on validation rows.','Holdout results not consulted to rank candidates.']})
    print('Completed investigation; deployed artifacts unchanged.',flush=True)

if __name__=='__main__':
    investigate()
