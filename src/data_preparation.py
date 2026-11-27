"""Deterministic cleaning; learned imputation belongs inside the model pipeline."""
import numpy as np
import pandas as pd
from .data_understanding import quality
MAPS = {
'product_category': {'electronic':'Electronics','electrnics':'Electronics','clothing':'Apparel','home & kitchen':'Home','beauty & care':'Beauty','sport':'Sports'},
'payment_method': {'credit-card':'Credit Card','cc':'Credit Card','debit':'Debit Card','applepay':'Apple Pay','pay pal':'PayPal','paypal':'PayPal'},
'payment_status': {'payment pending':'Pending','re-funded':'Refunded'},
'order_status': {'in transit':'Shipped','return':'Returned','canceled':'Cancelled','delivred':'Delivered'},
'state': {'california':'CA','new york':'NY'},
'city': {'sf':'San Francisco','los angles':'Los Angeles','miama':'Miami'},
'sales_channel': {'mobile-app':'Mobile App','app':'Mobile App','web':'Website','website':'Website','store':'In Store'}
}
NUMERIC = ['quantity','unit_price_usd','discount_pct','shipping_cost_usd','order_total_usd','customer_age','delivery_days']

def numeric(s):
    return pd.to_numeric(s.astype('string').str.lower().replace({'two':'2','ten':'10','three':'3'}).str.replace(r'[$,%\s]', '', regex=True), errors='coerce')

def dates(s):
    # ISO and US slash formats are confirmed in the supplied file; ambiguity is documented.
    out = pd.Series(pd.NaT, index=s.index, dtype='datetime64[ns]')
    for pattern, fmt in [(r'^\d{4}-\d{2}-\d{2}$','%Y-%m-%d'), (r'^\d{4}/\d{2}/\d{2}$','%Y/%m/%d'), (r'^\d{2}/\d{2}/\d{4}$','%m/%d/%Y'), (r'^\d{2}-\d{2}-\d{4}$','%d-%m-%Y')]:
        mask = s.str.match(pattern).fillna(False)
        out.loc[mask] = pd.to_datetime(s.loc[mask], format=fmt, errors='coerce')
    return out

def clean(raw):
    d = raw.copy(); rules = []; before = quality(d)
    def record(name, count): rules.append({'rule':name,'affected_rows':int(count)})
    for c in d:
        s = d[c].astype('string').str.strip()
        mask = s.str.lower().isin(['','?','??','null','unknown','n/a'])
        record(c + ': missing token', mask.sum()); d[c] = s.mask(mask)
    record('exact duplicate removal', d.duplicated().sum()); d = d.drop_duplicates().copy()
    # Conflicting identifiers cannot safely represent independent orders. Quarantine all versions.
    conflict = d.order_id.notna() & d.order_id.duplicated(keep=False)
    record('conflicting order ID quarantine', conflict.sum()); d = d.loc[~conflict].copy()
    for c in MAPS:
        s = d[c]; canonical = {str(v).lower():str(v) for v in s.dropna().unique() if str(v).strip()==str(v)}
        if c == 'state': mapped = s.str.upper().replace({'CALIFORNIA':'CA','NEW YORK':'NY'})
        else:
            mapped = s.str.title()
            if c == 'product_name': mapped = s
            mapped = mapped.where(s.notna())
            for key,val in MAPS[c].items(): mapped = mapped.mask(s.str.lower().eq(key).fillna(False),val)
            if c == 'payment_method': mapped = mapped.replace({'Paypal':'PayPal'})
        record(c + ': normalized label', (s.fillna('') != mapped.fillna('')).sum()); d[c] = mapped
    invalid_state = d.state.notna() & ~d.state.isin(['CA','TX','AZ','MA','NY','IL','WA','FL'])
    record('invalid state',invalid_state.sum()); d.loc[invalid_state,'state'] = pd.NA
    for c in NUMERIC:
        original = d[c]; n = numeric(original)
        record(c + ': unparseable', (original.notna() & n.isna()).sum())
        if c=='quantity': bad = (n<=0) | (n%1!=0)
        elif c=='discount_pct': bad = (n<0)|(n>100)
        elif c=='customer_age': bad = (n<0)|(n>120)
        else: bad = n<0
        record(c + ': impossible',bad.sum()); d[c] = n.mask(bad)
    for c in ['order_date','ship_date']:
        parsed = dates(d[c]); bad = parsed > pd.Timestamp('2026-11-27')
        record(c + ': invalid or future', ((d[c].notna() & parsed.isna())|bad).sum()); d[c] = parsed.mask(bad)
    d['flag_ship_before_order'] = d.ship_date < d.order_date
    expected = d.quantity*d.unit_price_usd*(1-d.discount_pct/100)+d.shipping_cost_usd
    d['flag_total_inconsistent'] = ((d.order_total_usd-expected).abs()>0.02).where(expected.notna() & d.order_total_usd.notna(),False)
    d['flag_delivery_mismatch'] = ((d.ship_date-d.order_date).dt.days != d.delivery_days) & d.ship_date.notna() & d.order_date.notna() & d.delivery_days.notna()
    # Shipping duration is not delivery duration: this flag requests review, not correction.
    for c in ['order_total_usd','unit_price_usd','quantity']:
        q1,q3=d[c].quantile([.25,.75]); d['flag_outlier_'+c] = (d[c]<q1-1.5*(q3-q1)) | (d[c]>q3+1.5*(q3-q1))
    for c in d.filter(like='flag_'): record(c,d[c].sum())
    after=quality(d)
    return d, {'before':before,'after':after,'rules':rules,
               'notes':['Targets are never imputed or recalculated. Positive outliers retained.', '0.5 discount means 0.5 percent; units not guessed.', 'Conflicting IDs quarantined after exact deduplication.', 'Delivery mismatch is a review flag only.']}

def anonymize(d):
    return d.drop(columns=['order_id','customer_id','customer_email','phone_number','postal_code','city','product_id','warehouse_id'],errors='ignore')
