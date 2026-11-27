"""Chronological development, time-aware tuning, one final holdout evaluation."""
import importlib.metadata
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.dummy import DummyRegressor
from sklearn.linear_model import LinearRegression
from sklearn.tree import DecisionTreeRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import TimeSeriesSplit, GridSearchCV, cross_val_score
from sklearn.inspection import permutation_importance
from .feature_engineering import features, FEATURES, CATEGORICAL, BASE_NUMERIC
from .model_evaluation import metrics, subgroup_errors
from .data_understanding import ROOT, TARGET, save_json

def pipeline(model, engineered=True):
    cats=CATEGORICAL+(['age_group'] if engineered else [])
    nums=BASE_NUMERIC+(['order_month','order_weekday','is_weekend'] if engineered else [])
    prep=ColumnTransformer([('numeric',Pipeline([('impute',SimpleImputer(strategy='median',keep_empty_features=True)),('scale',StandardScaler())]),nums),
        ('categorical',Pipeline([('impute',SimpleImputer(strategy='constant',fill_value='Missing')),('encode',OneHotEncoder(handle_unknown='ignore',sparse_output=False))]),cats)])
    return Pipeline([('preprocess',prep),('model',model)])

def train(d,quick=False):
    eligible=d[TARGET].notna() & d.order_date.notna()
    t=d.loc[eligible].sort_values('order_date').copy()
    # Entire dates stay together; no same-day observations cross split boundaries.
    days=t.order_date.drop_duplicates().sort_values().to_numpy()
    val_day=t.order_date.iloc[int(len(t)*.64)]; test_day=t.order_date.iloc[int(len(t)*.80)]
    tr=t[t.order_date<val_day]; va=t[(t.order_date>=val_day)&(t.order_date<test_day)]; te=t[t.order_date>=test_day]
    if quick:
        tr=tr.iloc[::max(1,len(tr)//12000)]; va=va.iloc[::max(1,len(va)//3000)]; te=te.iloc[::max(1,len(te)//3000)]
    x,y=features(tr),tr[TARGET]; xv,yv=features(va),va[TARGET]
    # CV blocks also respect whole order dates.
    unique_dates=tr.order_date.unique()
    cv=[]
    for a,b in TimeSeriesSplit(n_splits=3).split(unique_dates):
        cv.append((np.flatnonzero(tr.order_date.isin(unique_dates[a])),np.flatnonzero(tr.order_date.isin(unique_dates[b]))))
    models={'Dummy':DummyRegressor(),'Linear Regression':LinearRegression(),
        'Decision Tree':DecisionTreeRegressor(max_depth=10,min_samples_leaf=40,random_state=42),
        'Random Forest':RandomForestRegressor(n_estimators=40,max_depth=12,min_samples_leaf=30,max_features=.8,n_jobs=-1,random_state=42)}
    results=[]; fitted={}; tuning=[]
    for name,m in models.items():
        p=pipeline(m); scores=-cross_val_score(p,x,y,cv=cv,scoring='neg_root_mean_squared_error',n_jobs=1)
        p.fit(x,y); results.append(dict(model=name,**metrics(yv,p.predict(xv)),cv_RMSE_mean=scores.mean(),cv_RMSE_std=scores.std())); fitted[name]=p
        if name in ['Decision Tree','Random Forest']:
            grid={'model__max_depth':[6,14],'model__min_samples_leaf':[30,100]}
            search=GridSearchCV(p,grid,cv=cv,scoring='neg_root_mean_squared_error',n_jobs=1); search.fit(x,y)
            label=name+' tuned'; fitted[label]=search.best_estimator_
            results.append(dict(model=label,**metrics(yv,search.predict(xv)),cv_RMSE_mean=-search.best_score_,cv_RMSE_std=search.cv_results_['std_test_score'][search.best_index_]))
            for i,param in enumerate(search.cv_results_['params']): tuning.append({'model':name,'parameters':str(param),'cv_RMSE':-search.cv_results_['mean_test_score'][i]})
    table=pd.DataFrame(results); selected=table.sort_values('RMSE').iloc[0]['model']
    # Ablation uses development validation only; final model still selected from comparison.
    ablation=[]
    for engineered in [False,True]:
        p=pipeline(LinearRegression(),engineered); p.fit(x,y)
        ablation.append({'engineered':engineered,**metrics(yv,p.predict(xv))})
    best=fitted[selected]
    dev=pd.concat([tr,va]); best.fit(features(dev),dev[TARGET])
    xt,yt=features(te),te[TARGET]; pred=best.predict(xt); test=metrics(yt,pred)
    importance=permutation_importance(best,xt.iloc[:2000],yt.iloc[:2000],n_repeats=3,random_state=42,scoring='neg_mean_absolute_error',n_jobs=1)
    pd.DataFrame({'feature':FEATURES,'importance_MAE_increase':importance.importances_mean}).sort_values('importance_MAE_increase',ascending=False).to_csv(ROOT/'outputs/metrics/feature_importance.csv',index=False)
    pd.DataFrame({'actual':yt.to_numpy(),'predicted':pred,'residual':yt.to_numpy()-pred}).to_csv(ROOT/'outputs/metrics/test_predictions.csv',index=False)
    subgroup_errors(te,yt,pred).to_csv(ROOT/'outputs/metrics/subgroup_errors.csv',index=False)
    table.to_csv(ROOT/'outputs/metrics/validation.csv',index=False)
    pd.DataFrame(tuning).to_csv(ROOT/'outputs/metrics/tuning.csv',index=False)
    pd.DataFrame(ablation).to_csv(ROOT/'outputs/metrics/ablation.csv',index=False)
    categories={c:sorted(dev[c].dropna().unique().tolist()) for c in CATEGORICAL}
    meta={'selected_model':selected,'test_metrics':test,'features':FEATURES,'categories':categories,'parameters':best.get_params()['model'].get_params(),
        'split':{'train':len(tr),'validation':len(va),'test':len(te),'validation_start':str(val_day),'test_start':str(test_day),'strategy':'chronological whole-day 64/16/20; final refit on development'},
        'excluded_missing_target_or_date':int((~eligible).sum()),'quick_test':quick,
        'versions':{p:importlib.metadata.version(p) for p in ['pandas','numpy','scikit-learn','joblib','streamlit']},
        'limitations':['Input availability before pricing requires stakeholder confirmation.','Recorded gross order value is not realized revenue.','Inconsistent totals and positive outliers retained; errors may be large.','Permutation importance is global, not an explanation of a single prediction.']}
    joblib.dump(best,ROOT/'models/best_model.joblib',compress=3); save_json(ROOT/'models/model_metadata.json',meta)
    return meta
