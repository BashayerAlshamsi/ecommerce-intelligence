"""Build small, anonymous UI artifacts offline. No model fitting or target repair."""
import hashlib
import json
import pandas as pd
from .data_understanding import ROOT, TARGET, save_json


def build_context():
    metadata_path = ROOT / 'models/model_metadata.json'
    meta = json.loads(metadata_path.read_text())
    d = pd.read_csv(ROOT / 'data/processed/cleaned_anonymized.csv', parse_dates=['order_date', 'ship_date'])
    # The deployed model was refitted on development rows, before this boundary.
    dev = d.loc[d[TARGET].notna() & d.order_date.notna() & (d.order_date < pd.Timestamp(meta['split']['test_start']))].copy()
    pair_counts = dev.dropna(subset=['product_name', 'product_category']).groupby(['product_name', 'product_category']).size().rename('observations').reset_index()
    evidence = []
    mapping = {c: [] for c in meta['categories']['product_category']}
    for name, group in pair_counts.groupby('product_name'):
        ranked = group.sort_values(['observations','product_category'], ascending=[False, True])
        top = ranked.iloc[0]; total = int(group.observations.sum()); share = float(top.observations / total)
        accepted = share >= .90 and int(top.observations) >= 500
        evidence.append({'product_name':name, 'dominant_category':top.product_category,'supporting_rows':int(top.observations),'observed_rows':total,'share':share,'conflicting_rows':total-int(top.observations),'accepted':accepted})
        if accepted and name in meta['categories']['product_name']:
            mapping[top.product_category].append(name)
    if not all(mapping.values()):
        raise ValueError('Insufficient mapping evidence for one or more categories. Review the mapping audit.')
    pd.DataFrame(evidence).to_csv(ROOT / 'outputs/data_quality/product_category_mapping.csv', index=False)
    pair_counts.to_csv(ROOT / 'outputs/data_quality/product_category_pairs.csv', index=False)
    full = {'orders':len(d),'recorded_value':float(d[TARGET].sum()),'average_value':float(d[TARGET].mean()),'valued_orders':int(d[TARGET].notna().sum()),'categories':int(d.product_category.nunique()),'channels':int(d.sales_channel.nunique()),'date_start':str(d.order_date.min().date()),'date_end':str(d.order_date.max().date())}
    monthly = d.groupby(d.order_date.dt.to_period('M'))[TARGET].agg(['sum','mean','count']).reset_index()
    monthly['order_date'] = monthly.order_date.astype(str)
    monthly.to_csv(ROOT / 'outputs/metrics/ui_monthly_full.csv',index=False)
    for c in ['product_category','state','sales_channel','payment_method','order_status']:
        g = d.groupby(c,dropna=False)[TARGET].agg(['size','count','sum','mean']).reset_index().rename(columns={'size':'orders','count':'valued_orders','sum':'recorded_value','mean':'average_value'})
        g[c] = g[c].fillna('Missing')
        g.to_csv(ROOT / f'outputs/metrics/ui_full_{c}.csv',index=False)
    context = {'metadata_sha256':hashlib.sha256(metadata_path.read_bytes()).hexdigest(), 'full_dataset':full,
               'training_period':{'start':str(dev.order_date.min().date()),'end':str(dev.order_date.max().date()),'rows':len(dev),'quantity_min':float(dev.quantity.min()),'quantity_max':float(dev.quantity.max())},
               'product_category_mapping':{c:sorted(names) for c,names in mapping.items()},
               'mapping_evidence':{'source':'Model development rows before the test boundary; no target values used to assign categories.', 'rule':'Unique dominant category, at least 90% agreement and 500 supporting observations per product.', 'minimum_agreement':min(r['share'] for r in evidence if r['accepted']), 'conflicting_observations':sum(r['conflicting_rows'] for r in evidence), 'note':'Empirically verified dominant associations, not a source-owner-verified catalogue. Conflicting source rows are retained; no training labels were changed.'}}
    save_json(ROOT / 'outputs/metrics/ui_context.json',context)
    print('Built UI context:',len(dev),'development records;',sum(map(len,mapping.values())),'supported products',flush=True)
    return context

if __name__ == '__main__':
    build_context()
