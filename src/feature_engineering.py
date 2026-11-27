"""Pre-pricing inputs only. Availability must be confirmed by students."""
import pandas as pd
CATEGORICAL = ['product_category','product_name','state','sales_channel']
BASE_NUMERIC = ['quantity','customer_age']
ENGINEERED = ['order_month','order_weekday','is_weekend','age_group']
FEATURES = CATEGORICAL + BASE_NUMERIC + ENGINEERED

def features(d):
    x=d[CATEGORICAL+BASE_NUMERIC].copy()
    dt=pd.to_datetime(d.order_date,errors='coerce')
    x['order_month']=dt.dt.month; x['order_weekday']=dt.dt.day_of_week
    x['is_weekend']=x.order_weekday.ge(5).astype(float).where(dt.notna())
    x['age_group']=pd.cut(x.customer_age,[-1,17,34,54,120],labels=['under18','18–34','35–54','55+']).astype(object)
    return x.astype(object).where(x.notna(), float('nan'))

def validate_input(d, categories):
    if len(d)!=1: raise ValueError('Supply exactly one order.')
    for c in CATEGORICAL:
        if d.iloc[0][c] not in categories[c]: raise ValueError('Choose a listed '+c)
    q=float(d.iloc[0]['quantity']); age=float(d.iloc[0]['customer_age'])
    if not 1<=q<=10000 or not q.is_integer(): raise ValueError('Quantity must be a whole number from 1 to 10,000.')
    if not 0<=age<=120: raise ValueError('Age must be between 0 and 120.')
    if pd.isna(pd.to_datetime(d.iloc[0]['order_date'],errors='coerce')): raise ValueError('Provide a valid order date.')
    return features(d)
