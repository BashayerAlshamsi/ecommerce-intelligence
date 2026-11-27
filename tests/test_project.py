import json
import joblib
import numpy as np
import pandas as pd
import pytest
from src.data_understanding import ROOT, load_raw
from src.data_preparation import clean, numeric, anonymize
from src.feature_engineering import FEATURES, CATEGORICAL, validate_input

def test_numeric():
    v=numeric(pd.Series(['two','$1,234.50','20%','ten','??']))
    assert v.iloc[:4].tolist()==[2,1234.5,20,10] and pd.isna(v.iloc[4])

def test_cleaning_invariants():
    raw=load_raw(ROOT/'data/sample_data.csv').iloc[:20].copy()
    # Reconstruct the source schema without needing private records in a clone.
    source_columns=pd.read_csv(ROOT/'docs/data_dictionary.csv')['column'].tolist()
    for column in source_columns:
        if column not in raw: raw[column]=''
    raw=raw[source_columns]
    raw['order_id']=['unit-test-'+str(i) for i in range(len(raw))]
    raw.loc[0,'quantity']='-1'; raw.loc[1,'order_total_usd']=''; raw.loc[2,'product_category']='Electronic'
    d,q=clean(raw)
    assert pd.isna(d.loc[0,'quantity']) and pd.isna(d.loc[1,'order_total_usd'])
    assert d.loc[2,'product_category']=='Electronics'
    assert not any(c in anonymize(d) for c in ['customer_email','phone_number','order_id'])

def test_model_and_schema():
    meta=json.loads((ROOT/'models/model_metadata.json').read_text()); model=joblib.load(ROOT/'models/best_model.joblib')
    row={c:meta['categories'][c][0] for c in CATEGORICAL}; row.update(quantity=2,customer_age=35,order_date='2024-06-01')
    d=pd.DataFrame([row]); x=validate_input(d,meta['categories'])
    assert x.columns.tolist()==FEATURES and np.isfinite(model.predict(x)).all()
    d['quantity']=-2
    with pytest.raises(ValueError): validate_input(d,meta['categories'])
    d['quantity']=2; d['state']='INVALID'
    with pytest.raises(ValueError): validate_input(d,meta['categories'])

def test_every_page():
    from streamlit.testing.v1 import AppTest
    at=AppTest.from_file(str(ROOT/'app/app.py'),default_timeout=45).run()
    for page in ['Home','Business Dashboard','Data Quality','EDA','Model Performance','Order Value Prediction','About Project']:
        at.sidebar.radio[0].set_value(page).run()
        assert not at.exception, str(at.exception)
        if page=='Order Value Prediction':
            next(b for b in at.button if b.label=='Predict').click().run()
            assert not at.exception and any(m.label=='Predicted order value' for m in at.metric)
            next(b for b in at.button if b.label=='Reset').click().run(); assert not at.exception
        if page=='Business Dashboard':
            at.multiselect[0].set_value([at.multiselect[0].options[0]]).run(); assert not at.exception

def test_privacy_and_no_pricing_leakage():
    deployed=pd.read_csv(ROOT/'data/sample_data.csv',nrows=2)
    assert not {'customer_email','phone_number','customer_id','order_id','postal_code','city'} & set(deployed)
    assert not {'unit_price_usd','discount_pct','shipping_cost_usd','order_total_usd','order_status','payment_status','delivery_days'} & set(FEATURES)

def test_explicit_date_formats():
    from src.data_preparation import dates
    got=dates(pd.Series(['05-06-2025','06/05/2025','2025/06/05','31/31/2025']))
    assert got.iloc[0]==got.iloc[1]==got.iloc[2]==pd.Timestamp('2025-06-05')
    assert pd.isna(got.iloc[3])
