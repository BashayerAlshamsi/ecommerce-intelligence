import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

def metrics(y,p):
    mse=mean_squared_error(y,p)
    return dict(MAE=mean_absolute_error(y,p),MSE=mse,RMSE=np.sqrt(mse),R2=r2_score(y,p))

def subgroup_errors(d,y,p):
    out=[]
    for c in ['product_category','state','sales_channel']:
        t=pd.DataFrame({'group':d[c].fillna('Missing').to_numpy(),'error':np.abs(np.asarray(y)-p)})
        g=t.groupby('group').error.agg(['count','mean']).reset_index(); g['feature']=c; out.append(g)
    return pd.concat(out,ignore_index=True)
