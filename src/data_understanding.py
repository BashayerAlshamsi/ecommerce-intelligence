"""Dataset inspection; raw values never appear in public outputs."""
from pathlib import Path
import json
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]
TARGET = 'order_total_usd'

def load_raw(path):
    return pd.read_csv(path, dtype=str, keep_default_na=False)

def quality(df):
    missing = df.isna() | df.astype(str).apply(lambda s: s.str.strip().str.lower().isin(['', '?', '??', 'null', 'unknown', 'n/a', 'nan', 'nat']))
    ids = df['order_id'].dropna()
    return {'rows': len(df), 'columns': len(df.columns), 'missing': missing.sum().to_dict(),
            'exact_duplicates': int(df.duplicated().sum()),
            'repeated_order_id_rows': int(ids.duplicated(keep=False).sum()),
            'dtypes': df.dtypes.astype(str).to_dict()}

def save_json(path, obj):
    Path(path).write_text(json.dumps(obj, indent=2, default=str))
