"""Non-identifying audits of actual raw value formats."""
import pandas as pd
from .data_preparation import NUMERIC, numeric

def format_audit(raw):
    rows=[]
    for c in NUMERIC:
        s=raw[c].astype(str).str.strip(); n=numeric(s)
        plain=pd.to_numeric(s,errors='coerce')
        rows.append({'column':c,'nonempty':int(s.ne('').sum()),'plain_numeric':int(plain.notna().sum()),'numeric_after_parsing':int(n.notna().sum()),'converted_format_or_word':int((plain.isna()&n.notna()).sum())})
    return pd.DataFrame(rows)

def excluded_field_audit(raw):
    """Aggregate format checks for excluded fields; never export contact values."""
    result={}
    for column,pattern in [('postal_code',r'\d{5}(-\d{4})?'),('customer_email',r'[^\s@]+@[^\s@]+\.[^\s@]+'),('phone_number',r'\+?[\d\s().-]{7,25}')]:
        s=raw[column].astype(str).str.strip()
        present=~s.str.lower().isin(['','?','??','null','unknown','n/a'])
        result[column]={'missing_or_placeholder':int((~present).sum()),'format_review_rows':int((present & ~s.str.fullmatch(pattern)).sum()),'action':'Excluded from modeling and public records; not repaired. Format validity does not verify ownership or existence.'}
    return result
