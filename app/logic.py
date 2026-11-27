"""Pure UI logic shared with tests; existing ML transformations remain unchanged."""
import math
import pandas as pd
from src.feature_engineering import validate_input

FILTER_FIELDS = ['product_category','state','sales_channel','order_status']


def filter_orders(data, selections, span=None, include_undated=True):
    filtered=data.copy()
    for field, values in selections.items():
        if values:
            filtered=filtered.loc[filtered[field].fillna('Missing').isin(values)]
    if span and len(span)==2:
        start,end=map(pd.Timestamp,span)
        if start>end: raise ValueError('Start date must be on or before end date.')
        in_range=filtered.order_date.ge(start) & filtered.order_date.lt(end+pd.Timedelta(days=1))
        filtered=filtered.loc[in_range | (filtered.order_date.isna() & include_undated)]
    return filtered


def validate_order(row,meta,context):
    for name in ['quantity','customer_age']:
        try: value=float(row[name])
        except (ValueError,TypeError): raise ValueError(f'{name.replace("_"," ").title()} must be a number.') from None
        if not math.isfinite(value): raise ValueError(f'{name.replace("_"," ").title()} must be finite.')
    if row['product_name'] not in context['product_category_mapping'].get(row['product_category'],[]):
        raise ValueError('Choose a product from the selected category.')
    return validate_input(pd.DataFrame([row]),meta['categories'])


def input_warnings(row,context):
    warnings=[]; period=context['training_period']; date=pd.Timestamp(row['order_date'])
    if date<pd.Timestamp(period['start']) or date>pd.Timestamp(period['end']):
        warnings.append(f"Order date is outside the model training period ({period['start']} to {period['end']}). This is an extrapolation; reliability may be lower.")
    if not period['quantity_min']<=float(row['quantity'])<=period['quantity_max']:
        warnings.append(f"Quantity is outside the observed training range ({period['quantity_min']:g}–{period['quantity_max']:g} items). Estimates for unusual quantities may be unreliable.")
    return warnings
