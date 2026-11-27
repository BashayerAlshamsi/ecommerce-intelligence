"""Regression checks for navigation, scope, dependent inputs and real inference."""
import datetime
import hashlib
import json
import joblib
import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest
from src.data_understanding import ROOT
from app.logic import FILTER_FIELDS, filter_orders, validate_order, input_warnings

META=json.loads((ROOT/'models/model_metadata.json').read_text())
CONTEXT=json.loads((ROOT/'outputs/metrics/ui_context.json').read_text())


def app_at(page):
    at=AppTest.from_file(str(ROOT/'app/app.py'),default_timeout=45).run()
    at.sidebar.radio[0].set_value(page).run()
    assert not at.exception,str(at.exception)
    return at


def metric(at,label): return next(x.value for x in at.metric if x.label==label)


def row():
    category=next(iter(CONTEXT['product_category_mapping']))
    return dict(product_category=category,product_name=CONTEXT['product_category_mapping'][category][0],quantity=2,customer_age=35,state=META['categories']['state'][0],sales_channel=META['categories']['sales_channel'][0],order_date='2025-01-01')


def test_mapping_has_measured_support():
    evidence=pd.read_csv(ROOT/'outputs/data_quality/product_category_mapping.csv')
    assert evidence.accepted.all() and (evidence.share>=.90).all() and (evidence.supporting_rows>=500).all()
    mapping=CONTEXT['product_category_mapping']
    assert len({x for names in mapping.values() for x in names})==len(META['categories']['product_name'])==28
    assert CONTEXT['training_period']['rows']==META['split']['train']+META['split']['validation']
    assert pd.Timestamp(CONTEXT['training_period']['end'])<pd.Timestamp(META['split']['test_start'])


@pytest.mark.parametrize('field,value',[('quantity',0),('quantity',-1),('quantity',1.5),('quantity',10001),('quantity',np.inf),('quantity',np.nan),('customer_age',-1),('customer_age',121),('customer_age',np.nan),('customer_age','unknown'),('order_date','not-a-date'),('state','XX')])
def test_invalid_input_rejected(field,value):
    order=row(); order[field]=value
    with pytest.raises((ValueError,TypeError)): validate_order(order,META,CONTEXT)


def test_inconsistent_product_category_rejected():
    order=row(); other=next(c for c in CONTEXT['product_category_mapping'] if c!=order['product_category'])
    order['product_name']=CONTEXT['product_category_mapping'][other][0]
    with pytest.raises(ValueError,match='selected category'): validate_order(order,META,CONTEXT)


def test_training_coverage_warnings():
    order=row(); assert input_warnings(order,CONTEXT)==[]
    for date in ['2023-01-01','2030-01-01']:
        order['order_date']=date
        assert any('outside the model training period' in w for w in input_warnings(order,CONTEXT))
    order['quantity']=100
    assert any('observed training range' in w for w in input_warnings(order,CONTEXT))


def test_every_dashboard_filter_matches_computation():
    sample=pd.read_csv(ROOT/'data/sample_data.csv',parse_dates=['order_date','ship_date'])
    at=app_at('Business Dashboard')
    assert metric(at,'Sample orders')==f'{len(sample):,}'
    full_orders=metric(at,'Full cleaned orders'); full_value=metric(at,'Full recorded gross value')
    for field in FILTER_FIELDS:
        chosen=sorted(sample[field].dropna().unique())[0]
        at.multiselect(key='dashboard_'+field).set_value([chosen]).run()
        expected=sample[sample[field]==chosen]
        assert metric(at,'Sample orders')==f'{len(expected):,}'
        assert metric(at,'Sample recorded value')==f'${expected.order_total_usd.sum():,.2f}'
        assert metric(at,'Full cleaned orders')==full_orders and metric(at,'Full recorded gross value')==full_value
        next(b for b in at.button if b.label=='Reset filters').click().run()
        assert metric(at,'Sample orders')==f'{len(sample):,}'
    span=(datetime.date(2025,1,1),datetime.date(2025,1,31))
    at.date_input(key='dashboard_dates').set_value(span).run()
    at.checkbox(key='dashboard_undated').uncheck().run()
    expected=sample[sample.order_date.between(pd.Timestamp(span[0]),pd.Timestamp(span[1]))]
    assert metric(at,'Sample orders')==f'{len(expected):,}' and not at.exception
    at.date_input(key='dashboard_dates').set_value((datetime.date(2030,1,1),datetime.date(2030,1,31))).run()
    assert metric(at,'Sample orders')=='0' and any('No orders match' in w.value for w in at.warning)
    next(b for b in at.button if b.label=='Reset filters').click().run()
    assert metric(at,'Sample orders')==f'{len(sample):,}'


def test_pure_filter_missing_dates():
    sample=pd.read_csv(ROOT/'data/sample_data.csv',parse_dates=['order_date'])
    assert len(filter_orders(sample,{}))==len(sample)
    expected=int(sample.order_date.isna().sum())
    span=(datetime.date(2030,1,1),datetime.date(2030,1,2))
    assert len(filter_orders(sample,{},span,True))==expected
    assert filter_orders(sample,{},span,False).empty
    with pytest.raises(ValueError): filter_orders(sample,{},span[::-1])


def test_home_navigation_and_readable_metrics():
    at=app_at('Home')
    assert any(x.value=='E-Commerce Intelligence and Order Value Prediction' for x in at.title)
    next(b for b in at.button if b.label=='Open dashboard').click().run()
    assert at.sidebar.radio[0].value=='Business Dashboard'
    at.sidebar.radio[0].set_value('Home').run()
    next(b for b in at.button if b.label=='Estimate an order').click().run()
    assert at.sidebar.radio[0].value=='Order Value Prediction' and not at.exception
    at.sidebar.radio[0].set_value('Model Performance').run()
    assert len(at.json)==0 and len(at.get('plotly_chart'))>=5
    assert metric(at,'Mean absolute error')==f"${META['test_metrics']['MAE']:,.2f}"
    at.sidebar.radio[0].set_value('About Project').run()
    assert len(at.json)==0
    at.text_area[0].set_value('Student-owned review note').run()
    assert at.text_area[0].value=='Student-owned review note'


def test_all_categories_products_predictions_and_reset():
    at=app_at('Order Value Prediction'); model=joblib.load(ROOT/'models/best_model.joblib')
    for category,products in CONTEXT['product_category_mapping'].items():
        at.selectbox(key='input_product_category').set_value(category).run()
        assert at.selectbox(key='input_product_name').options==products
        for product in products:
            at.selectbox(key='input_product_name').set_value(product).run()
            at.number_input(key='input_quantity').set_value(2).run()
            at.date_input(key='input_date').set_value(datetime.date(2025,1,1)).run()
            next(b for b in at.button if b.label=='Predict').click().run()
            order=dict(product_category=category,product_name=product,quantity=2,customer_age=at.number_input(key='input_age').value,state=at.selectbox(key='input_state').value,sales_channel=at.selectbox(key='input_sales_channel').value,order_date=at.date_input(key='input_date').value)
            expected=float(model.predict(validate_order(order,META,CONTEXT))[0])
            assert metric(at,'Predicted order value')==f'${expected:,.2f}' and not at.exception
    at.date_input(key='input_date').set_value(datetime.date(2030,1,1)).run()
    assert any('outside the model training period' in w.value for w in at.warning)
    assert not any(m.label=='Predicted order value' for m in at.metric)  # stale result cleared
    at.number_input(key='input_quantity').set_value(100).run()
    assert any('observed training range' in w.value for w in at.warning)
    next(b for b in at.button if b.label=='Reset').click().run()
    assert at.number_input(key='input_quantity').value==1 and at.number_input(key='input_age').value==35
    assert not any(m.label=='Predicted order value' for m in at.metric)


def test_all_eda_figures_and_subgroups():
    at=app_at('EDA')
    for option in at.selectbox[0].options:
        # selectbox options are formatted labels; underlying values are the static figure names.
        labels={'Order value distribution':'order_value_distribution','Customer age':'age','Numerical correlation heatmap':'correlation','Quantity versus order value':'quantity_versus_value','Discount versus order value':'discount_pct_versus_value','Missingness before and after':'missing_before_after'}
        at.selectbox[0].set_value(labels[option]).run(); assert not at.exception
    for stem in at.selectbox[1].options:
        at.selectbox[1].set_value(stem).run(); assert not at.exception
    at.sidebar.radio[0].set_value('Model Performance').run()
    for value in ['product_category','state','sales_channel']:
        at.selectbox[0].set_value(value).run(); assert not at.exception


def test_original_artifacts_preserved():
    original=json.loads((ROOT/'outputs/ui_review/preserved_hashes.json').read_text())
    for path,digest in original.items():
        if not (ROOT/path).exists() and path.startswith('data/raw/'):
            continue  # Private source data is intentionally absent from a clean clone.
        assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==digest,path

def test_about_page_has_confirmed_public_links():
    from app.project_info import GITHUB_URL, LIVE_APP_URL
    at=app_at('About Project')
    content='\n'.join(item.value for item in at.markdown)
    assert f'[GitHub repository]({GITHUB_URL})' in content
    assert f'[Live Streamlit application]({LIVE_APP_URL})' in content
    assert GITHUB_URL in at.text_area[0].value and LIVE_APP_URL in at.text_area[0].value
    assert not any(item.value=='Not performed' for item in at.caption)
