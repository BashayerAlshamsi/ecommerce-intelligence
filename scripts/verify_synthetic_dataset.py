"""Read-only checks against generator source. Never import or execute the generator.

This establishes structural consistency, not byte-identical regeneration or
proof of the historical seed/environment. Does not write or replace a dataset.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import sys
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.data_preparation import clean, dates


def inspect_generator(script):
    tree=ast.parse(script.read_text())
    constants={}
    for node in tree.body:
        if isinstance(node,ast.Assign) and isinstance(node.targets[0],ast.Name) and node.targets[0].id in ['CATEGORIES','CITY_STATE_ZIP']:
            constants[node.targets[0].id]=ast.literal_eval(node.value)
    make=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='make_dataset')
    defaults={a.arg:ast.literal_eval(d) for a,d in zip(make.args.args[-len(make.args.defaults):],make.args.defaults)}
    dataframe=next(n for n in ast.walk(make) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='DataFrame' and n.args and isinstance(n.args[0],ast.Dict))
    schema=[ast.literal_eval(k) for k in dataframe.args[0].keys]
    constants.update(defaults=defaults,schema=schema)
    return constants


def verify(csv_path,script_path):
    csv_digest=hashlib.sha256(csv_path.read_bytes()).hexdigest()
    script_digest=hashlib.sha256(script_path.read_bytes()).hexdigest()
    spec=inspect_generator(script_path)
    raw=pd.read_csv(csv_path,dtype=str,keep_default_na=False)
    categories=spec['CATEGORIES']
    products={f'PROD-{1000+i:04d}':(category,product) for i,(category,product) in enumerate((c,p) for c,names in categories.items() for p in names)}
    catalogue_mismatches=sum(int(((raw.product_id==key)&raw.product_name.ne(product)).sum()) for key,(category,product) in products.items())
    unknown_ids=int((~raw.product_id.isin(products)).sum())
    duplicate_count=int(raw.duplicated().sum()); expected_duplicates=round(len(raw)*spec['defaults']['duplicate_fraction'])
    original=raw.iloc[:-expected_duplicates] if expected_duplicates else raw
    tail=raw.iloc[-expected_duplicates:] if expected_duplicates else raw.iloc[0:0]
    expected_order_ids=pd.Series([f'ORD-{i:09d}' for i in range(1,len(original)+1)])
    base_order_ids_match=original.order_id.reset_index(drop=True).equals(expected_order_ids)
    duplicate_tail_matches=True
    if expected_duplicates:
        source=original.set_index('order_id',drop=False)
        duplicate_tail_matches=tail.order_id.isin(source.index).all() and tail.reset_index(drop=True).equals(source.loc[tail.order_id].reset_index(drop=True))
    parsed=dates(raw.order_date.astype('string'))
    cleaned,audit=clean(raw)
    checks={
        'schema_and_column_order':raw.columns.tolist()==spec['schema'],
        'default_row_count':len(raw)==spec['defaults']['n_rows'],
        'default_duplicate_count':duplicate_count==expected_duplicates,
        'sequential_original_order_ids':bool(base_order_ids_match),
        'tail_is_exact_copy_of_earlier_rows':bool(duplicate_tail_matches),
        'product_id_name_catalogue':catalogue_mismatches==0 and unknown_ids==0,
        'all_28_products_observed':set(raw.product_name)=={p for _,p in products.values()},
        'valid_order_dates_within_declared_range':bool(parsed.dropna().between('2024-01-01','2026-10-31').all()),
        'age_values_compatible_with_base_or_injections':set(raw.customer_age).issubset({str(i) for i in range(18,79)}|{'','-5','0','130','200','twenty','??'}),
        'quantity_values_compatible_with_base_or_injections':set(raw.quantity).issubset({'1','2','3','4','5','6','-7','-2','-1','0','two','??'}),
        'csv_unchanged_during_check':hashlib.sha256(csv_path.read_bytes()).hexdigest()==csv_digest,
        'generator_unchanged_during_check':hashlib.sha256(script_path.read_bytes()).hexdigest()==script_digest
    }
    # Generator catalogue confirms the previously inferred deployment associations.
    context_path=ROOT/'outputs/metrics/ui_context.json'
    if context_path.exists():
        context=json.loads(context_path.read_text())
        checks['existing_app_mapping_agrees_with_generator_catalogue']={k:sorted(v) for k,v in categories.items()}==context['product_category_mapping']
    report={'status':'STRUCTURALLY_CONSISTENT' if all(checks.values()) else 'REVIEW_REQUIRED','checks':checks,
        'csv_sha256':csv_digest,'generator_sha256':script_digest,'csv_rows':len(raw),'csv_columns':len(raw.columns),'script_defaults':spec['defaults'],
        'exact_duplicate_rows':duplicate_count,'distinct_products':raw.product_name.nunique(),'product_categories':len(categories),
        'product_id_name_mismatches':catalogue_mismatches,'unknown_product_ids':unknown_ids,
        'valid_order_date_min':str(parsed.min().date()),'valid_order_date_max':str(parsed.max().date()),
        'rows_after_existing_cleaner':len(cleaned),'observed_cleaning_rules':audit['rules'],
        'verification_scope':'Static AST inspection plus read-only checks of the supplied CSV. Generator not imported or run; dataset not regenerated. Historical seed, command, generation date, dependency versions and byte-identical reproduction are not independently verified.',
        'user_confirmed_origin':'Synthetic dataset generated with ChatGPT-assisted Python code; user supplied scripts/generate_dirty_ecommerce.py as original generation script.',
        'external_source_url':None,'licence':'No external third-party dataset licence; formal public distribution licence not yet selected',
        'intended_use':'Academic and educational use for CDS 4003; simulated records with no real customer information (team-confirmed)',
        'public_distribution_permission':'User authorized code, synthetic sample and trained model on GitHub and Streamlit Community Cloud; private information, credentials and unnecessary raw data excluded','instructor_approval':'Written approval for synthetic dataset use in CDS 4003 confirmed by the team; approval date/evidence reference not provided'}
    return report

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data',type=Path,default=ROOT/'data/raw/dirty_ecommerce_250k.csv')
    parser.add_argument('--script',type=Path,default=ROOT/'scripts/generate_dirty_ecommerce.py')
    parser.add_argument('--report',type=Path,default=ROOT/'outputs/data_quality/generator_consistency.json')
    args=parser.parse_args(); result=verify(args.data,args.script)
    args.report.write_text(json.dumps(result,indent=2))
    print(result['status']); print(json.dumps(result['checks'],indent=2))
    sys.exit(0 if all(result['checks'].values()) else 1)
