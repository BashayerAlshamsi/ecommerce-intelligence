"""Publishable artifacts must work independently of private source data."""
import json
from pathlib import Path
import pandas as pd
from src.data_understanding import ROOT


def test_summaries_do_not_export_customer_records():
    from scripts.check_deployment import PRIVATE_FIELDS
    summary=pd.read_csv(ROOT/'outputs/metrics/descriptive_statistics.csv',index_col=0)
    assert not PRIVATE_FIELDS.intersection(summary.columns)


def test_required_cloud_files_present():
    from scripts.check_deployment import REQUIRED
    assert all((ROOT/path).is_file() for path in REQUIRED)
    assert not (ROOT/'app/requirements.txt').exists()  # A competing file would override root pins.


def test_deployment_does_not_require_secrets():
    import tomllib
    config=tomllib.loads((ROOT/'.streamlit/config.toml').read_text())
    assert config['theme']['primaryColor']=='#2463eb'
    assert not (ROOT/'app/app.py').read_text().count('st.secrets')
