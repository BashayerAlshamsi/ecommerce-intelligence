"""Read-only preflight for the files Git would publish. Never prints private values.

Run from the project root: python scripts/check_deployment.py
Exit nonzero if runtime files, size/privacy checks, model versions or schema fail.
This checks direct identifiers and high-confidence secrets; it does not certify
source/licence rights or guarantee that quasi-identifiers cannot be reidentified.
"""
import csv
import hashlib
import importlib.metadata
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import warnings

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
REQUIRED=[
    'app/app.py','app/ui.py','app/logic.py','app/project_info.py','.streamlit/config.toml','requirements.txt',
    'data/sample_data.csv','models/best_model.joblib','models/model_metadata.json',
    'outputs/metrics/ui_context.json','outputs/data_quality/quality_report.json',
    'outputs/data_quality/product_category_mapping.csv',
    *[f'outputs/metrics/{name}.csv' for name in ['validation','tuning','ablation','feature_importance','test_predictions','subgroup_errors','descriptive_statistics','ui_monthly_full','ui_full_product_category','ui_full_state','ui_full_sales_channel','ui_full_payment_method','ui_full_order_status']],
    *[f'outputs/figures/{name}.png' for name in ['order_value_distribution','age','correlation','quantity_versus_value','discount_pct_versus_value','missing_before_after']],
    'README.md','docs/AI_CODING_LOG.md','docs/student_review_checklist.md','docs/data_dictionary.csv',
    'scripts/generate_dirty_ecommerce.py','docs/dataset_provenance.md','docs/intentional_quality_issues.md'
]
PRIVATE_FIELDS={'order_id','customer_id','customer_email','phone_number','postal_code','city','product_id','warehouse_id'}
SECRET_PATTERNS={
    'private_key':re.compile(r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----'),
    'aws_access_key':re.compile(r'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b'),
    'github_token':re.compile(r'\bgh[pousr]_[A-Za-z0-9]{36,255}\b'),
    'openai_token':re.compile(r'\bsk-(?:proj-)?[A-Za-z0-9_-]{40,}\b'),
    'credential_url':re.compile(r'https?://[^\s/<>:@]+:[^\s/<>@]+@[^\s/<>]+')
}
EMAIL=re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b')
DIRECT_ID=re.compile(r'\b(?:CUST|ORD)[-_][A-Za-z0-9-]+\b',re.I)


def git(*args):
    return subprocess.check_output(['git','-C',str(ROOT),*args])


def inspect():
    errors=[]
    names=sorted(set(git('ls-files','-z','--cached','--others','--exclude-standard').decode().strip('\0').split('\0'))-{''})
    paths=[ROOT/name for name in names]
    for relative in REQUIRED:
        if relative not in names or not (ROOT/relative).is_file(): errors.append({'check':'missing_runtime_file','path':relative})
    sizes=[]
    for p in paths:
        if not p.is_file(): continue
        relative=p.relative_to(ROOT).as_posix(); size=p.stat().st_size
        sizes.append({'path':relative,'bytes':size})
        if size>=100*1024*1024: errors.append({'check':'github_100MiB_limit','path':relative})
        if p.name in {'.env','secrets.toml'} or p.name.startswith('.env.') or any(part in {'.aws','.ssh','.codex'} for part in p.relative_to(ROOT).parts) or p.suffix in {'.pem','.key'} or p.name.startswith('credentials'):
            errors.append({'check':'private_configuration_in_git_candidates','path':relative})
        if p.is_symlink(): errors.append({'check':'unreviewed_symlink','path':relative})
        if relative.startswith(('data/raw/','data/processed/')) and relative!='data/raw/.gitkeep': errors.append({'check':'private_data_in_git_candidates','path':relative})
        if p.suffix in {'.joblib','.png'}: continue
        try: text=p.read_text()
        except (UnicodeDecodeError,OSError): continue
        # Report locations/counts only, never matched values.
        for label,pattern in {**SECRET_PATTERNS,'email_value':EMAIL,'customer_or_order_id_value':DIRECT_ID}.items():
            matches=pattern.findall(text)
            if matches: errors.append({'check':label,'path':relative,'matches':len(matches)})
        if p.suffix=='.ipynb':
            notebook=json.loads(text)
            for cell in notebook.get('cells',[]):
                if any(out.get('output_type')=='error' for out in cell.get('outputs',[])):
                    errors.append({'check':'notebook_error_output','path':relative})
        if p.suffix=='.csv':
            rows=csv.DictReader(io.StringIO(text))
            if relative in {'data/sample_data.csv','outputs/metrics/descriptive_statistics.csv'}:
                bad=PRIVATE_FIELDS & set(rows.fieldnames or [])
                if bad: errors.append({'check':'private_columns_in_app_data','columns':sorted(bad)})
            # Identify complete phone-like cell values, not numbers inside source code.
            phone_hits=0
            for row in rows:
                for value in row.values():
                    if not isinstance(value,str): continue
                    v=value.strip()
                    if re.fullmatch(r'\+?\d[\d ()-]{8,20}\d',v) and 10<=len(re.sub(r'\D','',v))<=15 and any(c in v for c in ['+','(',')']):
                        phone_hits+=1
            if phone_hits: errors.append({'check':'phone_like_csv_values','path':relative,'matches':phone_hits})
    # Also inspect older staged content if the worktree has since been cleaned.
    staged=git('ls-files','-z','--cached').decode().strip('\0').split('\0')
    for name in filter(None,staged):
        blob=git('show',':'+name)
        current=ROOT/name
        if current.is_file() and blob==current.read_bytes(): continue
        if len(blob)>=100*1024*1024: errors.append({'check':'staged_100MiB_limit','path':name})
        if Path(name).suffix in {'.joblib','.png'}: continue
        try: text=blob.decode()
        except UnicodeDecodeError: continue
        for label,pattern in {**SECRET_PATTERNS,'email_value':EMAIL,'customer_or_order_id_value':DIRECT_ID}.items():
            matches=pattern.findall(text)
            if matches: errors.append({'check':label,'path':name,'version':'staged','matches':len(matches)})
        if name in {'data/sample_data.csv','outputs/metrics/descriptive_statistics.csv'}:
            fields=set(next(csv.reader(io.StringIO(text)),[]))
            if fields & PRIVATE_FIELDS: errors.append({'check':'private_columns_in_staged_data','path':name})
    ignore_probes=['data/raw/dirty_ecommerce_250k.csv','data/processed/cleaned_anonymized.csv','.env','.env.production','.streamlit/secrets.toml','.aws/credentials','credentials-private.json','secret.pem','outputs/ui_review/server.log','.venv/bin/python']
    for name in ignore_probes:
        if subprocess.run(['git','-C',str(ROOT),'check-ignore','-q','--',name]).returncode!=0:
            errors.append({'check':'private_path_not_ignored','path':name})
    meta=json.loads((ROOT/'models/model_metadata.json').read_text())
    context=json.loads((ROOT/'outputs/metrics/ui_context.json').read_text())
    digest=hashlib.sha256((ROOT/'models/model_metadata.json').read_bytes()).hexdigest()
    if digest!=context['metadata_sha256']: errors.append({'check':'stale_ui_context'})
    pins={}
    for line in (ROOT/'requirements.txt').read_text().splitlines():
        if '==' in line and not line.startswith('#'):
            key,value=line.split('=='); pins[key.strip()]=value.strip()
    versions={p:importlib.metadata.version(p) for p in pins}
    for package,expected in {**pins,**meta['versions']}.items():
        if versions.get(package)!=expected: errors.append({'check':'model_runtime_version_mismatch','package':package,'expected':expected,'installed':versions.get(package)})
    import joblib
    import numpy as np
    from app.logic import validate_order
    from src.feature_engineering import FEATURES
    with warnings.catch_warnings(record=True) as recorded:
        warnings.simplefilter('always'); model=joblib.load(ROOT/'models/best_model.joblib')
    for warning in recorded:
        if warning.category.__name__=='InconsistentVersionWarning': errors.append({'check':'sklearn_artifact_version_warning'})
    if list(model.feature_names_in_)!=FEATURES or PRIVATE_FIELDS & set(model.feature_names_in_): errors.append({'check':'unsafe_or_inconsistent_model_schema'})
    predictions=[]
    for category,products in context['product_category_mapping'].items():
        for product in products:
            row={'product_category':category,'product_name':product,'state':meta['categories']['state'][0],'sales_channel':meta['categories']['sales_channel'][0],'quantity':2,'customer_age':35,'order_date':'2025-01-01'}
            value=float(model.predict(validate_order(row,meta,context))[0]); predictions.append(value)
    if not np.isfinite(predictions).all(): errors.append({'check':'nonfinite_model_predictions'})
    result={'status':'PASS' if not errors else 'FAIL','errors':errors,'candidate_files':len(sizes),'candidate_total_bytes':sum(x['bytes'] for x in sizes),'largest_files':sorted(sizes,key=lambda x:x['bytes'],reverse=True)[:5],
        'python':sys.version.split()[0],'runtime_versions':versions,'model_predictions_checked':len(predictions),'model_sha256':hashlib.sha256((ROOT/'models/best_model.joblib').read_bytes()).hexdigest(),
        'ui_context_metadata_hash_matches':digest==context['metadata_sha256'],'git_branch':subprocess.run(['git','-C',str(ROOT),'symbolic-ref','--quiet','--short','HEAD'],capture_output=True,text=True).stdout.strip() or 'detached HEAD',
        'git_remotes_present':bool(git('remote').strip()),'private_paths_ignored':ignore_probes,
        'publication_evidence_pending':['Formal public distribution licence not selected; genuine real-dataset-search evidence pending','Written synthetic-use approval date/evidence reference and prior timing; remaining instructor milestones','Historical generation details and student-authored academic explanations','Final About-page/documentation updates must be committed and pushed; check Cloud rebuild after pushing'],
        'public_release_authorization':'User authorized code, synthetic sample and trained model on GitHub and Streamlit Community Cloud; private information, credentials and unnecessary raw data excluded',
        'privacy_scope':'Direct identifiers, contact-like values, high-confidence credentials, notebook errors and private paths checked in Git candidates. Quasi-identifiers and model artifacts still require owner/rights review.'}
    return result

if __name__=='__main__':
    report=inspect()
    print(json.dumps(report,indent=2))
    sys.exit(0 if report['status']=='PASS' else 1)
