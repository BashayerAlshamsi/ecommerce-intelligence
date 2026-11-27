"""Run the actual workflow. Default uses all eligible supplied rows."""
import argparse
import hashlib
from pathlib import Path
from src.data_understanding import ROOT, load_raw, save_json
from src.data_preparation import clean, anonymize
from src.eda import run_eda, model_figures
from src.model_training import train

def prepare(path):
    raw=load_raw(path); d,q=clean(raw)
    from src.audit import format_audit, excluded_field_audit
    save_json(ROOT/'outputs/data_quality/excluded_fields_audit.json', excluded_field_audit(raw))
    format_audit(raw).to_csv(ROOT/'outputs/data_quality/numeric_format_audit.csv',index=False)
    q['distinct_customers_cleaned'] = int(d.customer_id.nunique())
    label_counts=[]
    from src.data_preparation import MAPS
    for c in MAPS:
        for v, count in raw[c].value_counts().items():
            label_counts.append({'column':c,'raw_label':v,'count':int(count)})
    pd_labels = __import__('pandas').DataFrame(label_counts)
    pd_labels.to_csv(ROOT/'outputs/data_quality/observed_labels.csv',index=False)
    q['source_sha256']=hashlib.sha256(Path(path).read_bytes()).hexdigest()
    save_json(ROOT/'outputs/data_quality/quality_report.json',q)
    import pandas as pd
    pd.DataFrame(q['rules']).to_csv(ROOT/'outputs/data_quality/cleaning_rules.csv',index=False)
    # Public artifacts contain no contacts or stable customer identifiers.
    public=anonymize(d)
    public.to_csv(ROOT/'data/processed/cleaned_anonymized.csv',index=False)
    public.sample(min(10000,len(public)),random_state=42).to_csv(ROOT/'data/sample_data.csv',index=False)
    dictionary=pd.DataFrame({'column':raw.columns,'raw_dtype':raw.dtypes.astype(str).values,'missing_before':[q['before']['missing'][c] for c in raw], 'role':['target' if c=='order_total_usd' else 'source field; review units and provenance' for c in raw]})
    import json
    dictionary['definition'] = dictionary.column.map(json.loads((ROOT/'docs/field_definitions.json').read_text()))
    dictionary['unit'] = dictionary.column.map({'quantity':'items','unit_price_usd':'USD','shipping_cost_usd':'USD','order_total_usd':'USD recorded gross','discount_pct':'percent points','customer_age':'years','delivery_days':'days','order_date':'calendar date','ship_date':'calendar date'}).fillna('categorical / identifier')
    dictionary['predictor'] = dictionary.column.isin(['product_category','product_name','quantity','state','sales_channel','customer_age','order_date'])
    dictionary['sensitive_or_identifier'] = dictionary.column.isin(['order_id','customer_id','product_id','warehouse_id','customer_email','phone_number','postal_code','city'])
    synthetic_spec = json.loads((ROOT/'docs/synthetic_field_spec.json').read_text())
    dictionary['origin'] = 'Synthetic; user-confirmed ChatGPT-assisted Python generation'
    dictionary['generator_source'] = 'scripts/generate_dirty_ecommerce.py'
    for field in ['generator_base_rule', 'intentional_quality_issues']:
        dictionary[field] = dictionary.column.map({k: v[field] for k, v in synthetic_spec.items()})
    dictionary['role'] = dictionary.apply(lambda r: 'target' if r['column']=='order_total_usd' else ('pre-pricing predictor' if r['predictor'] else ('excluded identifier/contact' if r['sensitive_or_identifier'] else 'EDA/audit only; excluded from predictors')), axis=1)
    dictionary.to_csv(ROOT/'docs/data_dictionary.csv',index=False)
    return d,q

def main():
    p=argparse.ArgumentParser(); p.add_argument('--data',default='data/raw/dirty_ecommerce_250k.csv'); p.add_argument('--quick',action='store_true'); a=p.parse_args()
    path=Path(a.data)
    if not path.exists(): raise SystemExit('Supply the original CSV with --data PATH (see README).')
    d,q=prepare(path); run_eda(d,q); print('Cleaning completed',q['after']['rows'],flush=True)
    meta=train(d,a.quick); model_figures(); print(meta,flush=True)
if __name__=='__main__': main()
