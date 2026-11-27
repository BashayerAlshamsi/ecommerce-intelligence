"""Published business intelligence application. Loads artifacts; never trains on startup."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import datetime
import hashlib
import json
from html import escape
from zoneinfo import ZoneInfo
import joblib
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
from src.data_understanding import ROOT
from app.logic import FILTER_FIELDS, filter_orders, validate_order, input_warnings
from app.project_info import GITHUB_URL, LIVE_APP_URL
from app.ui import (TITLE,NAV,COLORS,apply_style,header,scope,kpis,metrics_cards,chart,
                    importance_chart,model_banner,model_label,quality_missing)

st.set_page_config(page_title='Commerce Intelligence | E-Commerce BI',page_icon='🛒',layout='wide',initial_sidebar_state='expanded')
apply_style()

@st.cache_data
def load_data():
    return pd.read_csv(ROOT/'data/sample_data.csv',parse_dates=['order_date','ship_date'])

@st.cache_data
def load_reports():
    paths=['models/model_metadata.json','outputs/data_quality/quality_report.json','outputs/metrics/ui_context.json']
    return tuple(json.loads((ROOT/p).read_text()) for p in paths)

@st.cache_data
def _read_table(name, modified_ns):
    # The file timestamp invalidates cached reports after privacy/quality repairs.
    return pd.read_csv(ROOT/f'outputs/metrics/{name}.csv')


def table(name):
    return _read_table(name, (ROOT/f'outputs/metrics/{name}.csv').stat().st_mtime_ns)

@st.cache_resource
def load_model():
    return joblib.load(ROOT/'models/best_model.joblib')


def navigate(destination): st.session_state['navigation']=destination


def clear_prediction(): st.session_state.pop('prediction_result',None)


def reset_prediction():
    # Explicit assignments tell the browser to replace edited widget values.
    # Deleting keys can reset Python state while leaving stale frontend values.
    category = meta['categories']['product_category'][0]
    st.session_state.update({
        'input_product_category': category,
        'input_product_name': context['product_category_mapping'][category][0],
        'input_state': meta['categories']['state'][0],
        'input_sales_channel': meta['categories']['sales_channel'][0],
        'input_quantity': 1,
        'input_age': 35,
        'input_date': datetime.datetime.now(ZoneInfo('Asia/Dubai')).date(),
    })
    clear_prediction()


def reset_filters():
    for key in list(st.session_state):
        if key.startswith('dashboard_'): del st.session_state[key]


def count_frame(data,column):
    return data[column].fillna('Missing').value_counts().rename_axis(column).reset_index(name='Orders')


def metric_table(data):
    rename={'model':'Model','MAE':'MAE · USD','MSE':'MSE · USD²','RMSE':'RMSE · USD','R2':'R²','cv_RMSE_mean':'CV RMSE · USD','cv_RMSE_std':'CV RMSE SD · USD'}
    view=data.rename(columns=rename)
    config={c:st.column_config.NumberColumn(c,format='%.2f') for c in view if c!='Model' and pd.api.types.is_numeric_dtype(view[c])}
    st.dataframe(view,hide_index=True,width='stretch',column_config=config)


st.sidebar.markdown('<div class="brand"><div class="brand-mark">C</div><div><div class="brand-name">Commerce<br>Intelligence</div><div class="brand-sub">BUSINESS ANALYTICS</div></div></div>',unsafe_allow_html=True)
page=st.sidebar.radio('Workspace',list(NAV),format_func=lambda name:f'{NAV[name]}   {name}',key='navigation')
st.sidebar.divider()
st.sidebar.caption('CDS 4003 · E-commerce analytics')
st.sidebar.markdown('<span class="pill">PUBLIC APP AVAILABLE</span>',unsafe_allow_html=True)
st.sidebar.caption('USD · Recorded gross order value\n\nData and model are loaded from saved project artifacts.')
try:
    d=load_data(); meta,q,context=load_reports()
except FileNotFoundError:
    st.error('Required artifacts are missing. Run the full workflow, then python -m src.ui_data.'); st.stop()
if context['metadata_sha256'] != hashlib.sha256((ROOT/'models/model_metadata.json').read_bytes()).hexdigest():
    st.error('Model metadata changed. Refresh the UI artifacts with python -m src.ui_data before using predictions.'); st.stop()
full=context['full_dataset']; period=context['training_period']
SUBTITLES={
    'Home':'Your workspace for order analytics, data trust and preliminary value planning.',
    'Business Dashboard':'Explore order activity with transparent data scope and interactive filters.',
    'Data Quality':'Understand what changed, what was retained and what still needs review.',
    'EDA':'Explore distributions, product mix, geographic patterns and relationships.',
    'Model Performance':'Compare development results and understand the deployed model’s test errors.',
    'Order Value Prediction':'Estimate an order’s recorded value using information available before final pricing.',
    'About Project':'Project facts, reproducibility and student review requirements.'}
header(page,SUBTITLES[page])

if page=='Home':
    st.markdown('<section class="hero"><span class="pill">E-COMMERCE BUSINESS INTELLIGENCE</span><h2>From order data to<br>clearer business decisions.</h2><p>Understand your product mix, inspect data quality and explore model-backed estimates — with the source and limits of every number kept in view.</p><div class="eyebrow">ANALYZE · UNDERSTAND · PLAN</div></section>',unsafe_allow_html=True)
    a,b,_=st.columns([1.15,1.15,2.4])
    a.button('Open dashboard',type='primary',on_click=navigate,args=('Business Dashboard',),width='stretch')
    b.button('Estimate an order',on_click=navigate,args=('Order Value Prediction',),width='stretch')
    st.write('')
    kpis([('Original dataset',f"{q['before']['rows']:,}",f"{q['before']['columns']} source columns"),('Cleaned orders',f"{full['orders']:,}",'Full dataset · after deduplication'),('Recorded gross value',f"${full['recorded_value']:,.0f}",'Full cleaned dataset · not realized revenue'),('Distinct customers',f"{q['distinct_customers_cleaned']:,}",'Full cleaned dataset · unfiltered')])
    left,right=st.columns([1.6,1])
    with left,st.container(border=True):
        monthly=table('ui_monthly_full')
        fig=px.area(monthly,x='order_date',y='sum',title='Monthly recorded order value',labels={'order_date':'Order month','sum':'Recorded gross value (USD)'},color_discrete_sequence=[COLORS[0]])
        chart(fig,'home_monthly'); st.caption('Full cleaned dataset · valid dated records only; missing order values omitted from sums.')
    with right,st.container(border=True):
        st.subheader('Prediction workspace'); model_banner(meta)
        st.write('Pre-pricing estimates from the saved, fitted model.')
        st.metric('Held-out test MAE',f"${meta['test_metrics']['MAE']:,.2f}")
        st.caption(f"Fitted data: {period['start']} – {period['end']}. Individual estimates have substantial error and require review.")
    st.subheader('One workspace. Every stage of the analysis.')
    for col,symbol,title,text in zip(st.columns(3),['▦','◇','↗'],['Business visibility','Data you can inspect','Planning with context'],['Filter the anonymized order sample and compare it with full-dataset reference totals.','Review missing values, rule counts, category evidence and retained anomalies.','Make a real prediction and see the model’s measured errors and limitations.']):
        col.markdown(f'<article class="feature-card"><div class="symbol">{symbol}</div><h3>{title}</h3><p>{text}</p></article>',unsafe_allow_html=True)
    scope(f"Full-dataset reference cards above use {full['orders']:,} cleaned orders. The interactive dashboard uses a separate {len(d):,}-row anonymized sample; it is not scaled to represent the full dataset.")

elif page=='Business Dashboard':
    scope(f"SAMPLE EXPLORER · {len(d):,} anonymized sampled orders before filtering. Every KPI and chart in the explorer responds to the filters. Full-dataset reference statistics below remain unfiltered.")
    with st.container(border=True):
        title_col,reset_col=st.columns([4,1]); title_col.subheader('Explore your orders')
        reset_col.button('Reset filters',on_click=reset_filters,width='stretch')
        selections={}
        for col,field in zip(st.columns(4),FILTER_FIELDS):
            selections[field]=col.multiselect(field.replace('_',' ').title(),sorted(d[field].fillna('Missing').unique()),key='dashboard_'+field)
        date_col,missing_col=st.columns([2,1])
        valid=d.order_date.dropna(); default=(valid.min().date(),valid.max().date())
        span=date_col.date_input('Order date range',value=default,key='dashboard_dates')
        include_undated=missing_col.checkbox('Include undated orders',value=True,key='dashboard_undated',help='Records with missing or invalid dates are kept only when enabled.')
        if len(span)!=2: st.info('Select an end date to apply the date range. Other filters still apply.')
    filtered=filter_orders(d,selections,span,include_undated)
    st.subheader('Filtered sample overview')
    valid_values=filtered.order_total_usd.count()
    kpis([('Sample orders',f'{len(filtered):,}',f'{len(filtered)/len(d):.1%} of the deployed sample'),('Sample recorded value',f'${filtered.order_total_usd.sum():,.2f}',f'{valid_values:,} orders with valid recorded values'),('Sample average order value',f'${filtered.order_total_usd.mean():,.2f}' if valid_values else '—','Mean of valid recorded values'),('Sample delivered orders',f"{filtered.order_status.eq('Delivered').sum():,}",'Recorded fulfillment status')])
    if filtered.empty: st.warning('No orders match these filters. Adjust your selections or reset the filters.')
    else:
        left,right=st.columns([1.5,1])
        with left,st.container(border=True):
            monthly=filtered.groupby(filtered.order_date.dt.to_period('M')).order_total_usd.sum().reset_index(); monthly['Month']=monthly.order_date.astype(str)
            chart(px.area(monthly,x='Month',y='order_total_usd',title='Sample order value over time',labels={'order_total_usd':'Recorded gross value (USD)'},color_discrete_sequence=COLORS),'dashboard_monthly')
        with right,st.container(border=True):
            g=filtered.groupby('product_category',dropna=False).order_total_usd.sum().reset_index().sort_values('order_total_usd'); g.product_category=g.product_category.fillna('Missing')
            chart(px.bar(g,x='order_total_usd',y='product_category',orientation='h',title='Sample value by category',labels={'product_category':'','order_total_usd':'Recorded gross value (USD)'},color_discrete_sequence=[COLORS[0]]),'dashboard_categories')
        for col,field,title in zip(st.columns(2),['sales_channel','order_status'],['Sample sales channels','Sample fulfillment status']):
            with col,st.container(border=True): chart(px.bar(count_frame(filtered,field),x=field,y='Orders',title=title,labels={field:''},color_discrete_sequence=[COLORS[1]]),'dashboard_'+field+'_chart')
    st.download_button('Download filtered sample CSV',filtered.to_csv(index=False),file_name='filtered_anonymized_sample.csv',mime='text/csv')
    st.divider(); st.subheader('Full-dataset reference · unfiltered')
    st.caption('These aggregate reference values do not respond to sample filters. Customer IDs are never included in deployment records.')
    kpis([('Full cleaned orders',f"{full['orders']:,}",'Unfiltered · full dataset'),('Full recorded gross value',f"${full['recorded_value']:,.2f}",'Unfiltered · valid recorded values'),('Full average order value',f"${full['average_value']:,.2f}",'Unfiltered · valid recorded values'),('Full distinct customers',f"{q['distinct_customers_cleaned']:,}",'Unfiltered · full dataset')])

elif page=='Data Quality':
    scope('FULL DATASET · Original 250,000 rows compared with the cleaned data. Missing values after cleaning are reported before model-only imputation.')
    kpis([('Original records',f"{q['before']['rows']:,}",'Before cleaning'),('Duplicate rows removed',f"{q['before']['exact_duplicates']:,}",'Exact duplicates only'),('Cleaned records',f"{q['after']['rows']:,}",'After cleaning and quarantine rules'),('Total-consistency flags',f"{next(r['affected_rows'] for r in q['rules'] if r['rule']=='flag_total_inconsistent'):,}",'Flagged for review · target retained')])
    missing_tab,rules_tab,evidence_tab=st.tabs(['Missingness','Rules & corrections','Product mapping evidence'])
    with missing_tab,st.container(border=True):
        missing=quality_missing(q); melted=missing.melt(id_vars='Field',var_name='Stage',value_name='Missing records')
        chart(px.bar(melted,x='Field',y='Missing records',color='Stage',barmode='group',title='Missing values before and after cleaning',color_discrete_sequence=[COLORS[1],COLORS[2]]),'quality_missing')
        st.caption('Invalid values become missing during cleaning, so some missing counts increase. Targets are never imputed. Learned feature imputation occurs within the training pipeline.')
        st.dataframe(missing,hide_index=True,width='stretch')
    with rules_tab:
        rules=pd.DataFrame(q['rules']); active=rules[rules.affected_rows>0].rename(columns={'rule':'Cleaning / review rule','affected_rows':'Affected rows'})
        st.dataframe(active,hide_index=True,width='stretch')
        st.subheader('Anonymized correction examples')
        st.dataframe(pd.DataFrame({'Observed value':['Electronic','two','$4.99','Negative quantity','Inconsistent recorded total'],'Action':['Electronics','2','4.99','Set to missing; no invented value','Flag for review; retain target']}),hide_index=True,width='stretch')
        for item in q['notes']: st.caption('• '+item)
        with st.expander('View every rule, including zero affected rows'): st.dataframe(rules,hide_index=True,width='stretch')
    with evidence_tab:
        st.write('Product dropdowns use dominant product–category associations supported by the deployed model’s development period. The source contains conflicting category labels.')
        st.info(context['mapping_evidence']['rule']+' '+context['mapping_evidence']['note'])
        evidence=pd.read_csv(ROOT/'outputs/data_quality/product_category_mapping.csv')
        st.dataframe(evidence.rename(columns={'product_name':'Product','dominant_category':'Supported category','supporting_rows':'Supporting records','observed_rows':'Observed records','share':'Agreement','conflicting_rows':'Conflicting records','accepted':'Accepted'}),hide_index=True,width='stretch',column_config={'Agreement':st.column_config.NumberColumn(format='percent')})
    st.download_button('Download quality report',json.dumps(q,indent=2),file_name='quality_report.json',mime='application/json')
    st.download_button('Download product mapping evidence',pd.read_csv(ROOT/'outputs/data_quality/product_category_mapping.csv').to_csv(index=False),file_name='product_category_mapping.csv',mime='text/csv')

elif page=='EDA':
    scope(f"FULL-DATA AGGREGATES & EXPORTED FIGURES · {full['orders']:,} cleaned orders. Missing values are excluded where a valid value is needed; no gross-to-realized-revenue conversion is applied.")
    kpis([('Product categories',str(full['categories']),'Observed · excluding missing'),('Sales channels',str(full['channels']),'Observed · excluding missing'),('Recorded date coverage',f"{full['date_start'][:4]}–{full['date_end'][:4]}",f"{full['date_start']} to {full['date_end']}")])
    overview,geography,relationships,summaries=st.tabs(['Product & channel mix','Time & geography','Distributions & relationships','Numerical summaries'])
    with overview:
        for col,field,title in zip(st.columns(2),['product_category','sales_channel'],['Average value by category','Orders by sales channel']):
            with col,st.container(border=True):
                g=table('ui_full_'+field); measure='average_value' if field=='product_category' else 'orders'
                chart(px.bar(g,x=field,y=measure,title=title,labels={field:'',measure:'Average order value (USD)' if measure=='average_value' else 'Orders'},color_discrete_sequence=[COLORS[0]]),'eda_'+field)
        for col,field,title in zip(st.columns(2),['payment_method','order_status'],['Orders by payment method','Orders by status']):
            with col,st.container(border=True):
                g=table('ui_full_'+field); chart(px.bar(g,x=field,y='orders',title=title,labels={field:'','orders':'Orders'},color_discrete_sequence=[COLORS[1]]),'eda_'+field)
    with geography:
        with st.container(border=True):
            g=table('ui_monthly_full'); chart(px.area(g,x='order_date',y='sum',title='Monthly recorded gross value',labels={'order_date':'Order month','sum':'Recorded value (USD)'},color_discrete_sequence=COLORS),'eda_monthly')
        with st.container(border=True):
            g=table('ui_full_state'); chart(px.bar(g,x='state',y='average_value',title='Average order value by state',labels={'state':'State','average_value':'Average value (USD)'},color_discrete_sequence=[COLORS[0]]),'eda_state')
    with relationships:
        labels={'order_value_distribution':'Order value distribution','age':'Customer age','correlation':'Numerical correlation heatmap','quantity_versus_value':'Quantity versus order value','discount_pct_versus_value':'Discount versus order value','missing_before_after':'Missingness before and after'}
        chosen=st.selectbox('Explore a full-data analysis',list(labels),format_func=labels.get)
        with st.container(border=True):
            st.subheader(labels[chosen]); st.image(str(ROOT/f'outputs/figures/{chosen}.png'),width='stretch')
            if chosen in ['quantity_versus_value','discount_pct_versus_value']: st.caption('This exported scatter plot uses a reproducible 10,000-point plotting sample from the full cleaned dataset to keep the figure readable.')
        with st.expander('All original exported EDA figures'):
            figures=sorted(p for p in (ROOT/'outputs/figures').glob('*.png') if p.stem not in ['actual_predicted','residuals','feature_importance'])
            selected=st.selectbox('Original figure',[p.stem for p in figures]); st.image(str(ROOT/f'outputs/figures/{selected}.png'),width='stretch')
    with summaries:
        st.dataframe(table('descriptive_statistics'),width='stretch')
        st.download_button('Download full-data descriptive statistics',table('descriptive_statistics').to_csv(index=False),file_name='descriptive_statistics.csv',mime='text/csv')
    st.warning('Recorded order value includes cancelled, returned and unpaid orders. It must not be presented as realized revenue.')

elif page=='Model Performance':
    scope('MODEL EVALUATION · Development validation selects the deployed model. Historical test metrics below belong only to the saved deployed pipeline; new experiments are labeled development-only.')
    model_banner(meta); metrics_cards(meta['test_metrics'])
    st.info('Interpretation: test MAE is the average absolute error per order. Large errors and modest R² limit the reliability of individual estimates; there is no prediction certainty guarantee.')
    comparison,diagnostics,tuning,investigation=st.tabs(['Model comparison','Error diagnostics','Tuning & features','Improvement investigation'])
    with comparison:
        validation=table('validation')
        with st.container(border=True):
            fig=px.bar(validation.sort_values('RMSE',ascending=False),x='RMSE',y='model',orientation='h',title='Development validation RMSE · lower is better',labels={'model':'','RMSE':'Validation RMSE (USD)'},color_discrete_sequence=[COLORS[0]])
            chart(fig,'model_validation')
        st.caption('All candidates use the same original chronological training and validation windows. Cross-validation is time-aware and preprocessing is fitted inside each fold.')
        metric_table(validation)
        st.subheader('Chronological evaluation protocol')
        split=meta['split']
        kpis([('Original training',f"{split['train']:,}",f"Before {pd.Timestamp(split['validation_start']).date()}"),('Development validation',f"{split['validation']:,}",f"{pd.Timestamp(split['validation_start']).date()} to {pd.Timestamp(split['test_start']).date() - datetime.timedelta(days=1)}"),('Historical test',f"{split['test']:,}",f"From {pd.Timestamp(split['test_start']).date()}")])
        st.caption(f"Final model refit: {period['start']} to {period['end']} on {period['rows']:,} training + validation rows. Test data is excluded from fitting and original model selection.")
    with diagnostics:
        p=table('test_predictions'); plotted=p.sample(min(6000,len(p)),random_state=42)
        for col,kind in zip(st.columns(2),['actual','residual']):
            with col,st.container(border=True):
                if kind=='actual':
                    fig=px.scatter(plotted,x='actual',y='predicted',opacity=.3,title='Actual versus predicted',labels={'actual':'Actual value (USD)','predicted':'Predicted value (USD)'},color_discrete_sequence=COLORS)
                    lower=min(plotted.actual.min(),plotted.predicted.min()); upper=max(plotted.actual.max(),plotted.predicted.max()); fig.add_shape(type='line',x0=lower,y0=lower,x1=upper,y1=upper,line=dict(color='#90a4ba',dash='dash'))
                else:
                    fig=px.scatter(plotted,x='predicted',y='residual',opacity=.3,title='Residual pattern',labels={'predicted':'Predicted value (USD)','residual':'Actual − predicted (USD)'},color_discrete_sequence=COLORS); fig.add_hline(y=0,line_color='#90a4ba',line_dash='dash')
                chart(fig,'diagnostic_'+kind)
        st.caption('Plots use a reproducible subset of up to 6,000 test points for readability. Metric cards use the entire historical test set.')
        st.subheader('Subgroup error analysis')
        errors=table('subgroup_errors'); field=st.selectbox('Compare subgroup errors',['product_category','state','sales_channel'],format_func=lambda x:x.replace('_',' ').title())
        g=errors[errors.feature==field].sort_values('mean')
        chart(px.bar(g,x='mean',y='group',orientation='h',custom_data=['count'],title='Test mean absolute error by subgroup',labels={'mean':'MAE (USD)','group':''},color_discrete_sequence=[COLORS[1]]),'subgroups')
        st.dataframe(g.rename(columns={'group':'Group','count':'Test orders','mean':'MAE · USD','feature':'Grouping field'}),hide_index=True,width='stretch')
    with tuning:
        st.subheader('Systematic tree and forest tuning'); st.dataframe(table('tuning').rename(columns={'model':'Model','parameters':'Search parameters','cv_RMSE':'Time-aware CV RMSE · USD'}),hide_index=True,width='stretch')
        st.subheader('Engineered feature comparison'); st.caption('Linear Regression · development validation only'); metric_table(table('ablation'))
        importance_chart(table('feature_importance'),'performance_importance')
        with st.expander('Deployed hyperparameters'):
            st.dataframe(pd.DataFrame([{'Parameter':k,'Value':str(v)} for k,v in meta['parameters'].items()]),hide_index=True,width='stretch')
    with investigation:
        path=ROOT/'outputs/metrics/model_investigation.json'
        if path.exists():
            inv=json.loads(path.read_text()); st.subheader('Additional models · development evidence only')
            st.write(inv['scope']); metric_table(table('model_investigation').drop(columns=['parameters','training_seconds']))
            kpis([('Best candidate validation RMSE',f"${inv['best_validation_metrics']['RMSE']:,.2f}",inv['best_candidate']),('Deployed model validation RMSE',f"${inv['deployed_validation_RMSE']:,.2f}",'Same validation window'),('Candidate training CV RMSE',f"${inv['candidate_cv_RMSE_mean']:,.2f}",'Three chronological folds')])
            st.info(inv['decision'])
            with st.expander('Leakage controls'):
                for text in inv['leakage_controls']: st.write('• '+text)
        else: st.info('The development-only investigation has not yet completed. The deployed model remains unchanged.')
    with st.expander('Model limitations',expanded=True):
        for text in meta['limitations']: st.write('• '+text)

elif page=='Order Value Prediction':
    form_col,result_col=st.columns([1.25,1],gap='large')
    with form_col,st.container(border=True):
        st.subheader('Build an order'); st.caption('Pre-pricing inputs only. Product choices update when you change category.')
        left,right=st.columns(2)
        category=left.selectbox('Product Category',meta['categories']['product_category'],key='input_product_category',on_change=clear_prediction)
        choices=context['product_category_mapping'][category]
        if st.session_state.get('input_product_name') not in choices: st.session_state['input_product_name']=choices[0]
        product=right.selectbox('Product Name',choices,key='input_product_name',on_change=clear_prediction)
        left,right=st.columns(2)
        state=left.selectbox('State',meta['categories']['state'],key='input_state',on_change=clear_prediction)
        channel=right.selectbox('Sales Channel',meta['categories']['sales_channel'],key='input_sales_channel',on_change=clear_prediction)
        left,right=st.columns(2)
        quantity=left.number_input('Quantity',min_value=1,max_value=10000,value=1,step=1,key='input_quantity',on_change=clear_prediction,help=f"Whole items only. The training data contains quantities {period['quantity_min']:g}–{period['quantity_max']:g}; higher values require caution.")
        age=right.number_input('Customer age',min_value=0,max_value=120,value=35,step=1,key='input_age',on_change=clear_prediction,help='Recorded age in years. Use only where relevant and lawful.')
        order_date=st.date_input('Order date',value=datetime.datetime.now(ZoneInfo('Asia/Dubai')).date(),min_value=datetime.date(1900,1,1),max_value=datetime.date(2100,12,31),key='input_date',on_change=clear_prediction)
        row={'product_category':category,'product_name':product,'state':state,'sales_channel':channel,'quantity':quantity,'customer_age':age,'order_date':order_date}
        for message in input_warnings(row,context): st.warning(message)
        first,second=st.columns([2,1]); submit=first.button('Predict',type='primary',width='stretch'); second.button('Reset',on_click=reset_prediction,width='stretch')
        if submit:
            try:
                x=validate_order(row,meta,context); value=float(load_model().predict(x)[0])
                if not np.isfinite(value): raise ValueError('The model returned a non-finite value. Review the inputs.')
                st.session_state['prediction_result']={'value':value,'category':category,'product':product,'quantity':quantity}
            except (ValueError,TypeError) as error: st.error(str(error))
        st.caption('Category suggestions are inferred from dominant training-period associations. Conflicting source labels are documented on the Data Quality page.')
    with result_col:
        result=st.session_state.get('prediction_result')
        if result:
            with st.container(border=True,key='prediction_hero'):
                st.markdown('<div class="eyebrow">PRELIMINARY ORDER ESTIMATE</div>',unsafe_allow_html=True)
                st.metric('Predicted order value',f"${result['value']:,.2f}")
                st.caption(f"USD · {result['product']} · {result['quantity']} item(s)")
                st.caption('An estimate of recorded gross value, not a finalized quote or realized revenue.')
            if result['value']<0: st.warning('The model returned a negative estimate. Do not use this estimate for pricing.')
        else:
            st.markdown('<div class="result-card"><div class="eyebrow">YOUR ORDER ESTIMATE</div><div class="amount">Ready when you are.</div><p class="small-copy">Choose a product and enter the order details. Your saved model will calculate the estimate when you select Predict.</p></div>',unsafe_allow_html=True)
        with st.container(border=True):
            model_banner(meta)
            kpis([('Test MAE',f"${meta['test_metrics']['MAE']:,.2f}",'Average absolute error'),('Test R²',f"{meta['test_metrics']['R2']:.3f}",'Historical held-out evaluation')])
            st.caption(f"Trained on dated orders from {period['start']} through {period['end']}. This model does not guarantee an accurate estimate for any individual order.")
        st.info('Use estimates for preliminary planning with human review. No confidence percentage or individual certainty is implied.')
    with st.container(border=True): importance_chart(table('feature_importance'),'prediction_importance')
    with st.expander('All historical test metrics'): metrics_cards(meta['test_metrics'])

elif page=='About Project':
    left,right=st.columns([1.4,1])
    with left,st.container(border=True):
        st.subheader('A reproducible analytics project')
        st.write('An end-to-end technical workflow for inspecting e-commerce records, comparing regression models and presenting preliminary order value estimates.')
        st.markdown('**Course:** CDS 4003 · Data Science for Business Application')
        st.markdown(f'[GitHub repository]({GITHUB_URL}) · [Live Streamlit application]({LIVE_APP_URL})')
        st.markdown('**Workflow:** inspect → clean → explore → engineer → compare → tune → serve')
        st.write('The Streamlit application reads anonymized data and a saved preprocessing/model pipeline. Fitting happens offline; no training occurs at app startup.')
        model_banner(meta)
    with right,st.container(border=True):
        st.subheader('Project status')
        for title,status in [('Technical workflow','Implemented and published'),('Model evaluation','Computed from supplied synthetic dataset'),('GitHub publication','Published public repository'),('Public deployment','Published on Streamlit Community Cloud'),('Source / licence / approvals','Synthetic source documented; written use approval team-confirmed; formal licence not selected')]:
            st.markdown('**'+title+'**'); st.caption(status)
    setup,review,disclosure=st.tabs(['Technical facts','Student review','AI coding disclosure'])
    with setup:
        st.dataframe(pd.DataFrame([{'Package':p,'Tested version':v} for p,v in meta['versions'].items()]),hide_index=True,width='stretch')
        st.code('streamlit run app/app.py --server.port 8502 --server.address 127.0.0.1',language='bash')
        st.caption('This command runs a local copy. The published application is linked above.')
    with review:
        review_text = (
            'Team / planned roles: Bashayer Eid Alshamsi – Project Lead & Machine Learning Developer; '
            'Shaikha Ebraheem Alzaabi – Data Science & Analytics Lead; '
            'Thamna Mohamed Almenhali – Data Analysis & Documentation Support.\n'
            'Dataset: Synthetic, generated using ChatGPT-assisted Python code; no external dataset source URL.\n'
            'Licence: No third-party dataset licence; formal public distribution licence not selected.\n'
            'Approvals: Written synthetic-use approval and public code/sample/model release confirmed by the team; remaining milestone evidence pending.\n'
            f'GitHub URL: {GITHUB_URL}\nLive URL: {LIVE_APP_URL}\n'
            'AI disclosure: ChatGPT assisted with generator code; Codex assisted with project coding, debugging and technical validation. '
            'Students write their own academic explanations and disclose coding support in their report.'
        )
        st.text_area('Student review placeholders (copy edits into README to save)', review_text,height=230,key='about_review')
        st.caption('This field is a review scratchpad for this session; it does not write to README or external systems.')
        st.download_button('Download student review checklist',(ROOT/'docs/student_review_checklist.md').read_text(),file_name='student_review_checklist.md',mime='text/markdown')
    with disclosure:
        st.write((ROOT/'docs/AI_CODING_LOG.md').read_text())
        st.info('Students must write their own academic interpretations, group report, individual assessment and reflections.')

st.markdown('<div class="footer">Commerce Intelligence · CDS 4003 &nbsp; | &nbsp; USD · Recorded gross value ≠ realized revenue &nbsp; | &nbsp; Public app available</div>',unsafe_allow_html=True)
