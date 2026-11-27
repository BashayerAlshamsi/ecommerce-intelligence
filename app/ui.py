"""Visual components for the Commerce Intelligence workspace."""
from html import escape
import pandas as pd
import plotly.express as px
import streamlit as st

TITLE = 'E-Commerce Intelligence and Order Value Prediction'
NAV = {'Home':'⌂', 'Business Dashboard':'▦', 'Data Quality':'◇', 'EDA':'◫', 'Model Performance':'◉', 'Order Value Prediction':'↗', 'About Project':'ⓘ'}
COLORS = ['#2463eb','#153c68','#53a8e8','#83c5f4','#547ca8','#9ab4d2','#c7ddf3']
LABELS = {'product_category':'Product category','product_name':'Product name','sales_channel':'Sales channel','customer_age':'Customer age','quantity':'Quantity','state':'State','order_month':'Order month','order_weekday':'Day of week','is_weekend':'Weekend','age_group':'Age group'}


def apply_style():
    st.markdown('''<style>
    :root { --navy:#102c4e; --blue:#2463eb; --muted:#526782; }
    .stApp { background:#f5f8fc; color:#142d4e; }
    .block-container { max-width:1480px; padding:4.6rem 2.7rem 3rem; }
    h1,h2,h3 { color:#102c4e; letter-spacing:-.035em; overflow-wrap:break-word; }
    h1 { font-size:2rem !important; font-weight:750 !important; line-height:1.2 !important; }
    h2 { font-size:1.5rem !important; } h3 { font-size:1.13rem !important; }
    [data-testid="stSidebar"] { background:#102b4a; border-right:1px solid #1d4068; }
    [data-testid="stSidebar"] * { color:#edf5ff; }
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] p { color:#b9cee6; }
    [data-testid="stSidebar"] [role="radiogroup"] { gap:.45rem; }
    [data-testid="stSidebar"] [role="radiogroup"] label { border-radius:10px; padding:10px 12px; margin:0; border:1px solid transparent; }
    [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) { background:#214d7b; border-color:#568cc5; }
    [data-testid="stSidebar"] [role="radiogroup"] label:hover { background:#1b3c61; }
    [data-testid="stSidebar"] [role="radiogroup"] label p { font-size:.91rem; font-weight:550; }
    [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p { color:#b9cee6; }
    [data-testid="stSidebar"] [role="radiogroup"] label { width:100%; }
    [data-testid="stSidebar"] [role="radiogroup"] label > div:first-child { display:none; }
    .st-key-prediction_hero { background:linear-gradient(130deg,#eaf4ff,#ffffff); border-color:#bfd7f1 !important; border-radius:16px; padding:8px; }
    .st-key-prediction_hero [data-testid="stMetricValue"] { font-size:2.8rem !important; }
    .brand { display:flex; align-items:center; gap:12px; padding:8px 0 28px; }
    .brand-mark { display:grid; place-items:center; background:#3074f0; width:43px; height:43px; border-radius:12px; color:white; font-weight:800; font-size:22px; }
    .brand-name { font-size:19px; font-weight:750; letter-spacing:-.03em; color:white; line-height:1.2; }
    .brand-sub { font-size:10px; letter-spacing:.16em; color:#b9cee6; margin-top:5px; }
    .eyebrow { color:#38669a; text-transform:uppercase; font-size:.72rem; font-weight:750; letter-spacing:.15em; margin-bottom:8px; }
    .page-subtitle { color:#526782; margin-top:-3px; margin-bottom:22px; font-size:.96rem; }
    .hero { background:linear-gradient(115deg,#102b4a 0%,#174a7a 75%,#205c96 100%); border-radius:19px; padding:34px 36px; color:#edf5ff; margin:8px 0 24px; position:relative; overflow:hidden; }
    .hero::after { content:''; position:absolute; right:-80px; top:-110px; width:330px; height:330px; border-radius:50%; border:52px solid #ffffff08; pointer-events:none; }
    .hero h2 { color:white; font-size:2.25rem !important; line-height:1.13; max-width:780px; margin:14px 0 12px; }
    .hero p { color:#c7def4; max-width:760px; font-size:1rem; line-height:1.65; }
    .hero .eyebrow { color:#b2d8ff; }
    .pill { display:inline-block; padding:5px 11px; border-radius:50px; background:#eef5ff; color:#244c7a; font-size:.75rem; font-weight:650; }
    .hero .pill { background:#ffffff15; color:#d4eaff; border:1px solid #ffffff26; }
    [data-testid="stVerticalBlockBorderWrapper"]>div { border-radius:14px; background:white; }
    [data-testid="stMetric"] { padding:4px 2px; }
    [data-testid="stMetricLabel"] p { color:#526782; font-size:.81rem; font-weight:600; white-space:normal; }
    [data-testid="stMetricValue"] { color:#102c4e; font-size:1.75rem !important; font-weight:750; }
    [data-testid="stMetricValue"]>div { white-space:normal !important; overflow:visible !important; text-overflow:clip !important; overflow-wrap:anywhere; }
    [data-testid="stMetricDelta"] { color:#42678d; }
    [data-testid="stBorderedContainer"] { background:white; border-color:#dde7f2; box-shadow:0 2px 5px #14345803; }
    [data-testid="stWidgetLabel"] p { font-weight:600; color:#294866; }
    .stButton>button, .stDownloadButton>button { border-radius:9px; min-height:43px; font-weight:600; }
    .stButton>button[kind="primary"] { background:#2463eb; border-color:#2463eb; }
    .scope { display:flex; gap:8px; align-items:flex-start; background:#eaf3fe; border:1px solid #d4e5f7; border-left:3px solid #387ce0; padding:12px 16px; border-radius:9px; color:#254a72; font-size:.85rem; margin:8px 0 20px; line-height:1.55; }
    .model-name { font-size:1.28rem; color:#12375f; font-weight:750; line-height:1.45; overflow-wrap:anywhere; margin:8px 0; }
    .small-copy { color:#526782; font-size:.86rem; line-height:1.6; }
    .feature-card { min-height:144px; padding:22px; border:1px solid #dbe6f3; background:white; border-radius:14px; margin-bottom:12px; }
    .feature-card .symbol { font-size:23px; color:#2463eb; margin-bottom:8px; }
    .feature-card h3 { margin:0 0 7px; } .feature-card p { color:#526782; font-size:.87rem; line-height:1.6; margin:0; }
    .result-card { padding:24px; background:linear-gradient(130deg,#eaf4ff,#ffffff); border:1px solid #bfd7f1; border-radius:16px; margin-bottom:16px; }
    .result-card .amount { font-size:2.7rem; line-height:1.25; font-weight:800; letter-spacing:-.04em; color:#123e74; overflow-wrap:anywhere; }
    .footer { border-top:1px solid #dfe7f1; margin-top:32px; padding-top:17px; font-size:.78rem; color:#637891; }
    [data-testid="stDataFrame"] { border-radius:10px; }
    [data-testid="stAlert"] { border-radius:10px; }
    @media(max-width:800px) { .block-container { padding:4.6rem 1rem 2rem; } .hero { padding:24px; } .hero h2 { font-size:1.85rem !important; } h1 { font-size:1.65rem !important; } [data-testid="stMetricValue"] { font-size:1.5rem !important; } }
    </style>''',unsafe_allow_html=True)


def header(page, subtitle):
    st.markdown('<div class="eyebrow">COMMERCE INTELLIGENCE / '+escape(page.upper())+'</div>',unsafe_allow_html=True)
    st.title(TITLE)
    st.markdown('<div class="page-subtitle">'+escape(subtitle)+'</div>',unsafe_allow_html=True)


def scope(text):
    st.markdown('<div class="scope"><strong>DATA SCOPE</strong><span>'+escape(text)+'</span></div>',unsafe_allow_html=True)


def kpis(items):
    for col,item in zip(st.columns(len(items)),items):
        label,value,note=item
        with col,st.container(border=True):
            st.metric(label,value)
            if note: st.caption(note)


def metrics_cards(values, note='Held-out test · deployed model'):
    st.caption(note)
    kpis([('Mean absolute error',f"${values['MAE']:,.2f}",'MAE · USD'),('Root mean squared error',f"${values['RMSE']:,.2f}",'RMSE · USD'),('Variance explained',f"{values['R2']:.3f}",'R² · can be negative'),('Mean squared error',f"{values['MSE']:,.0f}",'MSE · USD²')])


def chart(fig, key=None):
    fig.update_layout(template='plotly_white',font=dict(family='Inter, Arial, sans-serif',size=12,color='#3a536f'),paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',margin=dict(l=16,r=16,t=44,b=20),title_font=dict(size=16,color='#123253'),colorway=COLORS,legend_title_text='',hoverlabel=dict(bgcolor='white'),height=350)
    fig.update_xaxes(showgrid=False,zeroline=False)
    fig.update_yaxes(gridcolor='#e8eff7',zeroline=False)
    st.plotly_chart(fig,width='stretch',config={'displaylogo':False,'scrollZoom':False},key=key)


def importance_chart(importance,key):
    t=importance.copy().sort_values('importance_MAE_increase')
    t['Feature']=t.feature.map(LABELS).fillna(t.feature)
    fig=px.bar(t,x='importance_MAE_increase',y='Feature',orientation='h',color_discrete_sequence=['#377ce2'],labels={'importance_MAE_increase':'Increase in MAE when shuffled (USD)'},title='What influences the model globally?')
    fig.update_traces(hovertemplate='%{y}<br>MAE increase: $%{x:,.2f}<extra></extra>',marker_line_width=0)
    fig.add_vline(x=0,line_color='#8ca2bb',line_width=1)
    chart(fig,key)
    st.caption('Global permutation importance on the existing test evaluation; not an explanation of an individual order. Values near or below zero indicate limited measured contribution.')


def model_label(name):
    return name.replace(' tuned',' · Tuned').replace('Random Forest','Random Forest Regressor').replace('Decision Tree','Decision Tree Regressor')


def model_banner(meta):
    st.markdown('<span class="pill">ACTIVE MODEL · SAVED PIPELINE</span><div class="model-name">'+escape(model_label(meta['selected_model']))+'</div>',unsafe_allow_html=True)


def quality_missing(q):
    return pd.DataFrame({'Before cleaning':q['before']['missing'],'After cleaning':q['after']['missing']}).fillna(0).rename_axis('Field').reset_index()
