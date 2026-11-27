"""Export numerical summaries and reproducible static figures."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
from .data_understanding import ROOT

def run_eda(d,q):
    out=ROOT/'outputs/figures'
    from .data_preparation import anonymize
    anonymize(d).describe(include='all').to_csv(ROOT/'outputs/metrics/descriptive_statistics.csv')
    def save(name):
        plt.tight_layout(); plt.savefig(out/(name+'.png'),dpi=130); plt.close()
    missing=pd.DataFrame({k:q[k]['missing'] for k in ['before','after']}).fillna(0)
    missing.plot.bar(figsize=(12,5)); plt.ylabel('Missing records'); save('missing_before_after')
    sns.histplot(d.order_total_usd.dropna(),bins=60); plt.xlabel('Recorded gross order value (USD)'); plt.yscale('log'); save('order_value_distribution')
    for c in ['product_category','state']:
        g=d.groupby(c).order_total_usd.agg(['count','mean','sum']); g.to_csv(ROOT/f'outputs/metrics/value_by_{c}.csv')
        g['mean'].plot.bar(); plt.ylabel('Mean recorded order value (USD)'); save('order_value_by_'+c)
    g=d.groupby(d.order_date.dt.to_period('M')).order_total_usd.sum(); g.to_csv(ROOT/'outputs/metrics/monthly_value.csv'); g.plot(); plt.ylabel('Recorded gross order value (USD)'); save('monthly_order_value')
    for c in ['sales_channel','payment_method','order_status']:
        d[c].value_counts().plot.bar(); plt.ylabel('Orders'); save('orders_by_'+c)
    d.customer_age.hist(bins=25); plt.xlabel('Age'); plt.ylabel('Orders'); save('age')
    sns.heatmap(d.select_dtypes('number').corr(),cmap='coolwarm',center=0); save('correlation')
    for c in ['quantity','discount_pct']:
        v=d[[c,'order_total_usd']].dropna().sample(min(10000,len(d[[c,'order_total_usd']].dropna())),random_state=42)
        plt.scatter(v[c],v.order_total_usd,s=3,alpha=.15); plt.xlabel(c); plt.ylabel('Recorded order value (USD)'); save(c+'_versus_value')

def model_figures():
    p=pd.read_csv(ROOT/'outputs/metrics/test_predictions.csv')
    plt.scatter(p.actual,p.predicted,s=2,alpha=.2); plt.xlabel('Actual USD'); plt.ylabel('Predicted USD'); plt.tight_layout(); plt.savefig(ROOT/'outputs/figures/actual_predicted.png'); plt.close()
    plt.scatter(p.predicted,p.residual,s=2,alpha=.2); plt.axhline(0,color='red'); plt.xlabel('Predicted USD'); plt.ylabel('Residual USD'); plt.tight_layout(); plt.savefig(ROOT/'outputs/figures/residuals.png'); plt.close()
    importance=pd.read_csv(ROOT/'outputs/metrics/feature_importance.csv').sort_values('importance_MAE_increase')
    importance.plot.barh(x='feature',y='importance_MAE_increase',legend=False)
    plt.xlabel('Global permutation importance: increase in MAE (USD)'); plt.tight_layout(); plt.savefig(ROOT/'outputs/figures/feature_importance.png'); plt.close()
